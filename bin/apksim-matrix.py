#!/usr/bin/env python3
"""apksim 首帧矩阵: 逐样本 --shot --exit-after-first-frame, 记录
first-frame/总耗时/峰值RSS/截图字节, JSON 落 logs/。
用法: apksim-matrix.py [--min-avail MB] [--stamp STAMP] [--dry-run]
       name=path.apk [name=path.apk ...]
门禁: 每样本启动前宿主可用 <min-avail(默认600)MB 则跳过并记录。
证据防覆盖: JSON/log/截图名都带运行 stamp(默认当前时间到秒,
同秒重跑自动加后缀), 不再用固定名; --help 不写任何文件。"""
import argparse, json, os, re, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "runtime/apksim-spike/work-bind"

def avail_mb():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return 0

def unique_stamp(stamp):
    base, n = stamp, 2
    while (ROOT / f"logs/apksim-matrix-{stamp}.json").exists():
        stamp = f"{base}-{n}"; n += 1
    return stamp

def tree_rss_kb(root_pid):
    ppid, rss = {}, {}
    for p in Path("/proc").glob("[0-9]*"):
        try:
            stat = (p / "stat").read_text().rsplit(") ", 1)[-1].split()
            ppid[int(p.name)] = int(stat[1])
            for line in (p / "status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    rss[int(p.name)] = int(line.split()[1])
        except (OSError, ValueError, IndexError):
            continue
    total, frontier = 0, [root_pid]
    while frontier:
        pid = frontier.pop()
        total += rss.get(pid, 0)
        frontier += [c for c, par in ppid.items() if par == pid]
    return total

def run_one(name, apk, stamp, min_avail, dry_run=False):
    before = avail_mb()
    rec = {"name": name, "apk": str(apk), "avail_before_mb": before, "stamp": stamp}
    if not apk.is_file():
        rec.update(result="missing-apk")
        return rec
    rec["size_mb"] = round(apk.stat().st_size/1e6, 1)
    if dry_run:
        rec.update(result="dry-run", would_run=before >= min_avail, min_avail_mb=min_avail)
        return rec
    if before < min_avail:
        rec.update(result="skipped-low-memory", min_avail_mb=min_avail)
        return rec
    WORK.mkdir(parents=True, exist_ok=True)
    dst = WORK / apk.name
    if not dst.exists() or dst.stat().st_size != apk.stat().st_size:
        shutil.copy2(apk, dst)
    # Peter framework plugin default-on (2026-12-28: fixes RetroMusic
    # android-pkg + KeePassDX IPM gaps, batch2 4/8 -> 6/8 first-frame).
    # APKSIM_PLUGIN=0 disables for A/B.
    plugin_args = []
    jar = ROOT / "runtime/apksim-plugin/peter-framework-plugin.jar"
    if os.environ.get("APKSIM_PLUGIN", "1") != "0" and jar.is_file():
        shutil.copy2(jar, WORK / jar.name)
        plugin_args = ["--plugin", f"/work/{jar.name}"]
    rec["plugin"] = bool(plugin_args)
    shot_work = WORK / f"apksim-{name}.png"
    shot_work.unlink(missing_ok=True)
    log = ROOT / f"logs/apksim-{name}-{stamp}.log"
    t0 = time.time()
    proc = subprocess.Popen(
        ["timeout", "180", str(ROOT/"bin/apksim-bwrap"), *plugin_args,
         "--shot", f"/work/apksim-{name}.png",
         "--exit-after-first-frame", f"/work/{apk.name}"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    peak_kb = 0
    while proc.poll() is None:
        peak_kb = max(peak_kb, tree_rss_kb(proc.pid))
        if time.time() - t0 > 200:
            proc.kill(); break
        time.sleep(0.1)
    out = proc.stdout.read() if proc.stdout else ""
    rc = proc.returncode if proc.returncode is not None else 124
    rec["wall_sec"] = round(time.time() - t0, 1)
    rec["rc"] = rc
    log.write_text(out)
    rec["log"] = str(log.relative_to(ROOT))
    m = re.search(r"first-frame\s+(\d+)\s*ms", out)
    rec["first_frame_ms"] = int(m.group(1)) if m else None
    rec["peak_rss_mb"] = round(peak_kb/1024) if peak_kb else None
    if shot_work.exists():
        dest = ROOT / f"artifacts/apksim-{name}-{stamp}.png"
        shutil.copy2(shot_work, dest)
        rec["shot_bytes"] = dest.stat().st_size
        rec["shot"] = str(dest.relative_to(ROOT))
    else:
        rec["shot_bytes"] = 0
    rec["avail_after_mb"] = avail_mb()
    rec["result"] = "pass" if rc == 0 and rec["first_frame_ms"] else "fail"
    rec["tail"] = [l for l in out.splitlines() if "apksim" in l or "Exception" in l or "Error" in l][-6:]
    return rec

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--min-avail", type=int, default=600, help="每样本启动门禁 MB (默认600)")
    ap.add_argument("--stamp", default=os.environ.get("APKSIM_MATRIX_STAMP"), help="证据文件名 stamp (默认当前时间)")
    ap.add_argument("--dry-run", action="store_true", help="只查样本存在+门禁, 不启动 apksim")
    ap.add_argument("samples", nargs="+", metavar="name=path.apk")
    args = ap.parse_args(argv)
    stamp = unique_stamp(args.stamp or datetime.now().strftime("%Y%m%d-%H%M%S"))
    results = []
    for arg in args.samples:
        name, sep, path = arg.partition("=")
        if not sep or not name or not path:
            ap.error(f"样本须为 name=path.apk: {arg!r}")
        p = Path(path)
        if not p.is_absolute():
            p = ROOT / p
        rec = run_one(name, p, stamp, args.min_avail, args.dry_run)
        results.append(rec)
        print(json.dumps(rec, ensure_ascii=False), flush=True)
    out = ROOT / f"logs/apksim-matrix-{stamp}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2))
    print(f"wrote {out}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
