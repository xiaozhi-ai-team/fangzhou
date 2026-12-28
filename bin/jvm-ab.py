#!/usr/bin/env python3
"""JVM tuning A/B for line-2 android-simulator (roadmap item 5).

Each variant: wait gate (avail>=800MB, no qemu/other simulator),
smoke hello --keep (session start), smoke nerdcalci --reuse --keep
(swap), measure PSS of java procs, stop. Single variable per variant
via PETER_LINUX_JVM_OPTS. Results appended to logs/jvm-ab-*.json.
"""
import json, os, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HELLO = ROOT / "testapp/build/peter-hello.apk"
NERD = ROOT / "artifacts/external/nerdcalci-4.9.8.apk"
SESSION = "peter-jvmab"

VARIANTS = [
    ("baseline", ""),
    ("c1-only", "-XX:TieredStopAtLevel=1"),
    ("serialgc", "-XX:+UseSerialGC"),
    ("g1-periodic", "-XX:+UseG1GC -XX:G1PeriodicGCInterval=10000"),
    ("heap512", "-Xmx512m"),
    ("heap768", "-Xmx768m"),
    ("combo-c1-serial-768", "-XX:TieredStopAtLevel=1 -XX:+UseSerialGC -Xmx768m"),
]

def mem_avail():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return 0

def busy():
    for p in Path("/proc").glob("[0-9]*"):
        try:
            cmd = (p / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="ignore")
        except Exception:
            continue
        if "qemu-system" in cmd or ("android-simulator" in cmd and SESSION not in cmd
                                    and "jvm-ab" not in cmd):
            return cmd[:120]
    return None

def java_pss_mb():
    total = 0; procs = []
    for p in Path("/proc").glob("[0-9]*"):
        try:
            cmd = (p / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="ignore")
            if "java" not in cmd.split(" ")[0]:
                continue
            roll = (p / "smaps_rollup").read_text()
            pss = next(int(l.split()[1]) for l in roll.splitlines() if l.startswith("Pss:"))
            total += pss; procs.append({"pid": int(p.name), "pss_mb": pss // 1024,
                                        "cmd": cmd[:200]})
        except Exception:
            continue
    return total // 1024, procs

def run_smoke(apk, opts, reuse, shot):
    e = dict(os.environ); e["PETER_LINUX_JVM_OPTS"] = opts
    gate = os.environ.get("JVMAB_GATE", "800")
    cmd = [sys.executable, str(ROOT / "bin/peter-vm"), "linux-apk", "smoke", str(apk),
           "--session", SESSION, "--keep", "--shot", str(shot),
           "--min-available", gate]
    if reuse:
        cmd.append("--reuse")
    t0 = time.time()
    try:
        p = subprocess.run(cmd, env=e, text=True, capture_output=True, timeout=900)
        rc, out = p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired as ex:
        rc, out = 124, (ex.stdout or b"").decode(errors="ignore") if ex.stdout else ""
    return rc, round(time.time() - t0, 1), out[-2000:]

def stop():
    subprocess.run([sys.executable, str(ROOT / "bin/peter-vm"), "linux-apk", "stop",
                    "--session", SESSION], text=True, capture_output=True, timeout=300)

def main():
    only = sys.argv[1:] or None
    out_path = ROOT / f"logs/jvm-ab-{time.strftime('%Y%m%d-%H%M')}.json"
    results = []
    for name, opts in VARIANTS:
        if only and name not in only:
            continue
        # wait for window: gate + no parallel heavy work, up to 25min
        deadline = time.time() + int(os.environ.get("JVMAB_WAIT","1500"))
        while time.time() < deadline:
            b = busy()
            if mem_avail() >= int(os.environ.get("JVMAB_GATE","800")) and not b:
                break
            print(f"[{name}] wait avail={mem_avail()}MB busy={b}", flush=True)
            time.sleep(20)
        if mem_avail() < int(os.environ.get("JVMAB_GATE","800")) or busy():
            print(f"[{name}] SKIP no window avail={mem_avail()}", flush=True)
            results.append({"variant": name, "opts": opts, "skipped": "no-window",
                            "avail_mb": mem_avail()})
            out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2))
            continue
        print(f"[{name}] start avail={mem_avail()}MB opts={opts!r}", flush=True)
        rc1, sec1, tail1 = run_smoke(HELLO, opts, False, f"artifacts/jvmab-{name}-hello.png")
        pss1, procs1 = java_pss_mb()
        rc2, sec2, tail2 = (None, None, "")
        if rc1 == 0:
            rc2, sec2, tail2 = run_smoke(NERD, opts, True, f"artifacts/jvmab-{name}-nerd.png")
        pss2, procs2 = java_pss_mb()
        stop(); time.sleep(5)
        entry = {"variant": name, "opts": opts, "avail_before_mb": mem_avail(),
                 "start_rc": rc1, "start_sec": sec1, "pss_after_start_mb": pss1,
                 "swap_rc": rc2, "swap_sec": sec2, "pss_after_swap_mb": pss2,
                 "java_procs": procs2 or procs1,
                 "tail_start": tail1[-500:], "tail_swap": tail2[-500:]}
        results.append(entry)
        out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2))
        print("RESULT " + json.dumps({k: entry[k] for k in
              ("variant","start_rc","start_sec","pss_after_start_mb",
               "swap_rc","swap_sec","pss_after_swap_mb")}, ensure_ascii=False), flush=True)
    print(f"report: {out_path}")

if __name__ == "__main__":
    main()
