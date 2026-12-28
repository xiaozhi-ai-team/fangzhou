#!/usr/bin/env python3
"""x86_64 .so 提取/替换流程（纯离线、流式、低内存）。

场景：手里是 arm64-only APK（或 base split），另有同版本 universal APK
或 split_config.x86_64.apk / 已提取 .so 目录。把 x86_64 .so 注入 base，
重打包成单进程直跑层（android-simulator / apksim）可预筛的 APK。

子命令：
  inventory APK...                 lib/<abi> 盘点（数量/大小/ELF机型/hash）
  extract   APK --out-dir DIR      提取指定 ABI .so + manifest.json
  merge     --base APK (--donor APK | --split-dir DIR | --so-dir DIR)
            --out APK [--report JSON] [--strip-other-abis]
            [--allow-mismatch] [--sign-debug]
            注入 x86_64 .so、去签名、zipalign、输出报告

签名说明：改 zip 后原 v1/v2/v3 签名必然失效，默认剥离 META-INF 签名文件
产出 unsigned APK。android-simulator 1.31.0 的 ApkSigners 有
readOrUnsigned + 内置 "Android Simulator Unsigned APK" 伪证书，只读证书
做 PackageManager 身份、不做密码学验签（字节码实证，运行时待窗口验证）；
apksim 同理待验。真机/模拟器安装则必须重签：--sign-debug 用
testapp/build/debug.keystore + apksigner 重签（签名身份改变，装不上
原包的升级位、过不了完整性校验，仅供本地预筛/模拟器）。
版本对齐：merge 时用 aapt2 比对 base/donor 的 package+versionCode+
versionName，不一致默认拒绝（--allow-mismatch 放行并记入报告）；
另比对 arm64 与 x86_64 的 .so 文件名集合，缺/多记入报告。
"""
import argparse, hashlib, json, os, re, shutil, struct, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV = {**os.environ, "JAVA_HOME": str(ROOT / "runtime/java"),
       "PATH": str(ROOT / "runtime/java/bin") + os.pathsep + os.environ.get("PATH", "")}
ELF_MACHINE = {0x03: "x86", 0x3E: "x86_64", 0x28: "armeabi-v7a", 0xB7: "arm64-v8a"}
SIG_RE = re.compile(r"^META-INF/[^/]+\.(SF|RSA|DSA|EC)$|^META-INF/MANIFEST\.MF$", re.I)
CHUNK = 1 << 20


def elf_machine(z, name):
    with z.open(name) as f:
        head = f.read(20)
    if len(head) < 20 or head[:4] != b"\x7fELF":
        return "not-elf"
    return ELF_MACHINE.get(struct.unpack("<H", head[18:20])[0],
                           hex(struct.unpack("<H", head[18:20])[0]))


def sha256_stream(f):
    h = hashlib.sha256()
    for chunk in iter(lambda: f.read(CHUNK), b""):
        h.update(chunk)
    return h.hexdigest()


def badging(apk):
    """aapt2 包名/版本；找不到 aapt2 时返回 {}（不阻断）。"""
    cands = sorted((ROOT / "runtime/android-sdk/build-tools").glob("*/aapt2"))
    if not cands:
        return {}
    p = subprocess.run([str(cands[-1]), "dump", "badging", str(apk)],
                       text=True, capture_output=True, timeout=120, env=ENV)
    if p.returncode != 0:
        return {"badging_error": p.stderr.strip()[:200]}
    def field(pat):
        m = re.search(pat, p.stdout, re.M)
        return m.group(1) if m else None
    return {"package": field(r"package: name='([^']+)'"),
            "version_code": field(r"versionCode='([^']*)'"),
            "version_name": field(r"versionName='([^']*)'"),
            "split": field(r"split='([^']*)'")}


def inventory(apk, with_hash=True):
    apk = Path(apk)
    abis = {}
    with zipfile.ZipFile(apk) as z:
        names = z.namelist()
        for info in z.infolist():
            parts = info.filename.split("/")
            if len(parts) == 3 and parts[0] == "lib" and parts[2].endswith(".so"):
                entry = {"name": parts[2], "size": info.file_size,
                         "stored": info.compress_type == zipfile.ZIP_STORED,
                         "elf_machine": elf_machine(z, info.filename)}
                if with_hash:
                    with z.open(info.filename) as f:
                        entry["sha256"] = sha256_stream(f)
                abis.setdefault(parts[1], []).append(entry)
    for v in abis.values():
        v.sort(key=lambda e: e["name"])
    has_x64 = "x86_64" in abis
    kind = ("no-native" if not abis else
            "universal-x86_64" if has_x64 and len(abis) > 1 else
            "x86_64-only" if has_x64 else
            "arm64-only" if set(abis) <= {"arm64-v8a", "armeabi-v7a"} else "other-abi")
    return {"apk": str(apk), "size_mb": round(apk.stat().st_size / 1048576, 2),
            "entries": len(names),
            "dex_count": sum(1 for n in names if re.fullmatch(r"classes\d*\.dex", n)),
            "kind": kind, "abis": {k: {"count": len(v),
                                       "size_mb": round(sum(e["size"] for e in v) / 1048576, 3),
                                       "libs": v} for k, v in sorted(abis.items())},
            "signed_v1_files": [n for n in names if SIG_RE.match(n)],
            **badging(apk)}


def cmd_inventory(args):
    out = [inventory(a, with_hash=not args.no_hash) for a in args.apks]
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def collect_donor_libs(args):
    """返回 ({文件名: (来源描述, 打开函数)}, donor_inventory或None)。"""
    libs, donor_inv = {}, None
    if args.donor:
        donor_inv = inventory(args.donor)
        zpath = Path(args.donor)
        for e in donor_inv["abis"].get(args.abi, {}).get("libs", []):
            name = e["name"]
            libs[name] = (f"{zpath}!lib/{args.abi}/{name}",
                          lambda n=name: zipfile.ZipFile(zpath).open(f"lib/{args.abi}/{n}"),
                          e)
    elif args.split_dir:
        for apk in sorted(Path(args.split_dir).glob("*.apk")):
            inv = inventory(apk)
            if args.abi in inv["abis"]:
                donor_inv = inv
                for e in inv["abis"][args.abi]["libs"]:
                    name = e["name"]
                    libs[name] = (f"{apk}!lib/{args.abi}/{name}",
                                  lambda n=name, a=apk: zipfile.ZipFile(a).open(f"lib/{args.abi}/{n}"),
                                  e)
    elif args.so_dir:
        for so in sorted(Path(args.so_dir).glob("*.so")):
            data_head = so.read_bytes()[:20]
            machine = ELF_MACHINE.get(struct.unpack("<H", data_head[18:20])[0], "?") \
                if data_head[:4] == b"\x7fELF" else "not-elf"
            with open(so, "rb") as f:
                digest = sha256_stream(f)
            libs[so.name] = (str(so), lambda s=so: open(s, "rb"),
                             {"name": so.name, "size": so.stat().st_size,
                              "elf_machine": machine, "sha256": digest})
    return libs, donor_inv


def cmd_extract(args):
    inv = inventory(args.apk)
    libs = inv["abis"].get(args.abi, {}).get("libs", [])
    out = Path(args.out_dir); out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.apk) as z:
        for e in libs:
            with z.open(f"lib/{args.abi}/{e['name']}") as src, \
                    open(out / e["name"], "wb") as dst:
                shutil.copyfileobj(src, dst, CHUNK)
    manifest = {"source": inv["apk"], "package": inv.get("package"),
                "version_code": inv.get("version_code"),
                "version_name": inv.get("version_name"),
                "abi": args.abi, "libs": libs}
    (out / "so-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2))
    print(json.dumps({"extracted": len(libs), "out_dir": str(out),
                      "abi": args.abi, "package": inv.get("package"),
                      "version_name": inv.get("version_name")},
                     ensure_ascii=False, indent=2))
    return 0 if libs else 1


def cmd_merge(args):
    base_inv = inventory(args.base)
    libs, donor_inv = collect_donor_libs(args)
    report = {"base": {k: base_inv.get(k) for k in
                       ("apk", "package", "version_code", "version_name", "kind")},
              "donor": ({k: donor_inv.get(k) for k in
                         ("apk", "package", "version_code", "version_name", "kind", "split")}
                        if donor_inv else None),
              "abi_injected": args.abi, "warnings": []}
    if not libs:
        report["error"] = f"donor/split/so-dir 中没有 lib/{args.abi}/*.so"
        print(json.dumps(report, ensure_ascii=False, indent=2)); return 1
    # 版本对齐校验
    if donor_inv and base_inv.get("package"):
        for k in ("package", "version_code", "version_name"):
            if donor_inv.get(k) and base_inv.get(k) and donor_inv[k] != base_inv[k]:
                report["warnings"].append(
                    f"版本不对齐 {k}: base={base_inv[k]} donor={donor_inv[k]}")
    bad_elf = [n for n, (_, _, e) in libs.items() if e["elf_machine"] != args.abi]
    if bad_elf:
        report["warnings"].append(f"ELF 机型与目录 {args.abi} 不符: {bad_elf}")
    arm_names = {e["name"] for abi in ("arm64-v8a", "armeabi-v7a")
                 for e in base_inv["abis"].get(abi, {}).get("libs", [])}
    report["so_set_vs_arm"] = {"missing_x86_64": sorted(arm_names - set(libs)),
                               "extra_x86_64": sorted(set(libs) - arm_names)}
    if report["warnings"] and not args.allow_mismatch:
        report["error"] = "对齐校验未过，加 --allow-mismatch 放行"
        print(json.dumps(report, ensure_ascii=False, indent=2)); return 2

    out = Path(args.out); tmp = out.with_suffix(".tmp.apk")
    injected, stripped_sig, dropped_abis = [], [], []
    with zipfile.ZipFile(args.base) as zin, \
            zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            name = info.filename
            if SIG_RE.match(name):
                stripped_sig.append(name); continue
            parts = name.split("/")
            if len(parts) == 3 and parts[0] == "lib":
                if parts[1] == args.abi:
                    continue  # 用 donor 版覆盖
                if args.strip_other_abis:
                    dropped_abis.append(name); continue
            zi = zipfile.ZipInfo(name, info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            with zin.open(name) as src, zout.open(zi, "w") as dst:
                shutil.copyfileobj(src, dst, CHUNK)
        for name in sorted(libs):
            src_desc, opener, e = libs[name]
            zi = zipfile.ZipInfo(f"lib/{args.abi}/{name}")
            zi.compress_type = zipfile.ZIP_STORED  # mmap 直载需 stored+对齐
            with opener() as src, zout.open(zi, "w") as dst:
                shutil.copyfileobj(src, dst, CHUNK)
            injected.append({"name": name, "size": e["size"],
                             "sha256": e.get("sha256"), "from": src_desc})
    # zipalign -p: .so 4K 页对齐（直跑引擎 mmap 需要）
    zipalign = sorted((ROOT / "runtime/android-sdk/build-tools").glob("*/zipalign"))
    report["zipalign"] = None
    if zipalign:
        p = subprocess.run([str(zipalign[-1]), "-f", "-p", "4", str(tmp), str(out)],
                           text=True, capture_output=True, timeout=300, env=ENV)
        report["zipalign"] = {"rc": p.returncode, "stderr": p.stderr.strip()[:200]}
        tmp.unlink(missing_ok=True)
        if p.returncode != 0:
            print(json.dumps(report, ensure_ascii=False, indent=2)); return 1
    else:
        tmp.replace(out); report["warnings"].append("无 zipalign，.so 未页对齐")
    report["signing"] = "unsigned（已剥离原签名）"
    if args.sign_debug:
        apksigner = sorted((ROOT / "runtime/android-sdk/build-tools").glob("*/apksigner"))
        ks = ROOT / "testapp/build/debug.keystore"
        signed = out.with_suffix(".signed.apk")
        p = subprocess.run([str(apksigner[-1]), "sign", "--ks", str(ks),
                            "--ks-pass", "pass:android", "--key-pass", "pass:android",
                            "--out", str(signed), str(out)],
                           text=True, capture_output=True, timeout=300, env=ENV)
        report["signing"] = {"debug_sign_rc": p.returncode,
                             "stderr": p.stderr.strip()[:200],
                             "note": "debug 签名身份≠原包，仅本地预筛/模拟器"}
        if p.returncode == 0:
            signed.replace(out)
    out_inv = inventory(out)
    report.update({"out": str(out), "out_size_mb": out_inv["size_mb"],
                   "out_kind": out_inv["kind"],
                   "out_abis": {k: v["count"] for k, v in out_inv["abis"].items()},
                   "injected": injected, "stripped_signature_files": stripped_sig,
                   "dropped_other_abi_libs": len(dropped_abis),
                   "hash_match_donor": all(
                       e["sha256"] == next((x["sha256"] for x in
                                            out_inv["abis"][args.abi]["libs"]
                                            if x["name"] == e["name"]), None)
                       for e in injected)})
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("inventory"); p.add_argument("apks", nargs="+")
    p.add_argument("--no-hash", action="store_true"); p.set_defaults(fn=cmd_inventory)
    p = sub.add_parser("extract"); p.add_argument("apk")
    p.add_argument("--out-dir", required=True); p.add_argument("--abi", default="x86_64")
    p.set_defaults(fn=cmd_extract)
    p = sub.add_parser("merge"); p.add_argument("--base", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--donor"); g.add_argument("--split-dir"); g.add_argument("--so-dir")
    p.add_argument("--out", required=True); p.add_argument("--report")
    p.add_argument("--abi", default="x86_64")
    p.add_argument("--strip-other-abis", action="store_true")
    p.add_argument("--allow-mismatch", action="store_true")
    p.add_argument("--sign-debug", action="store_true")
    p.set_defaults(fn=cmd_merge)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
