#!/usr/bin/env python3
"""apksim 交互验证: --control 通道发命令序列, 记录回复/截图/耗时.

用法: apksim-interact.py <name> <apk-in-work-bind> '<cmd>' ['<cmd>' ...]
特殊 cmd: wait:<ms> 本地睡眠; shot:<file.png> 存到 artifacts/(经 /work 中转)
wait-text:<sec>:<text> 轮询 nodes 直到含 text 或超时(不失败,记录 found/elapsed);
tap-text-if <text> nodes 含 text 才 tap-text, 否则跳过(弹窗类条件点按)
门禁: 启动前宿主可用 <600MB 拒绝. 实例 --timeout 180 兜底, 结束发 quit.
证据: logs/apksim-interact-<name>-<stamp>.log + .json
"""
import json, os, shlex, socket, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "runtime/apksim-spike/work-bind"
PORT = 18765

def avail_mb():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) // 1024
    return 0

def main():
    name, apk, cmds = sys.argv[1], sys.argv[2], sys.argv[3:]
    stamp = time.strftime("%Y%m%d-%H%M")
    extra = shlex.split(os.environ.get("APKSIM_EXTRA_ARGS", ""))
    # Peter framework plugin default-on (see apksim-matrix.py note);
    # APKSIM_PLUGIN=0 disables. Jar must be in work-bind for /work path.
    _jar = ROOT / "runtime/apksim-plugin/peter-framework-plugin.jar"
    if os.environ.get("APKSIM_PLUGIN", "1") != "0" and _jar.is_file() \
            and "--plugin" not in extra:
        import shutil as _sh
        _sh.copy2(_jar, ROOT / "runtime/apksim-spike/work-bind" / _jar.name)
        extra = ["--plugin", f"/work/{_jar.name}", *extra]
    rec = {"name": name, "apk": apk, "extra_args": extra, "avail_before_mb": avail_mb(), "steps": []}
    if rec["avail_before_mb"] < 600:
        rec["result"] = "skipped-low-memory"
        print(json.dumps(rec, ensure_ascii=False)); return
    log_path = ROOT / f"logs/apksim-interact-{name}-{stamp}.log"
    logf = open(log_path, "w")
    t0 = time.time()
    proc = subprocess.Popen(
        [os.environ.get("APKSIM_BIN", str(ROOT / "bin/apksim-bwrap")),
         "--control", str(PORT),
         "--timeout", os.environ.get("APKSIM_TIMEOUT","180"), *extra, f"/work/{apk}"],
        stdout=logf, stderr=subprocess.STDOUT, text=True)
    sock = None
    deadline = t0 + 90
    while time.time() < deadline and proc.poll() is None:
        try:
            sock = socket.create_connection(("127.0.0.1", PORT), timeout=2)
            break
        except OSError:
            time.sleep(0.25)
    if sock is None:
        rec.update(result="fail-no-control", rc=proc.poll())
        proc.kill()
        print(json.dumps(rec, ensure_ascii=False)); return
    rec["control_connect_sec"] = round(time.time() - t0, 2)
    f = sock.makefile("rw")
    sock.settimeout(60)

    def send(cmd):
        ts = time.time()
        f.write(cmd + "\n"); f.flush()
        reply = f.readline().strip()
        step = {"cmd": cmd, "reply": reply[:20000],
                "elapsed_sec": round(time.time() - ts, 2)}
        rec["steps"].append(step)
        print(f"{cmd} -> {reply[:300]} ({step['elapsed_sec']}s)", flush=True)
        return reply

    try:
        for cmd in cmds:
            if cmd.startswith("wait:"):
                time.sleep(int(cmd[5:]) / 1000)
                rec["steps"].append({"cmd": cmd, "reply": "slept"})
                continue
            if cmd.startswith("wait-text:"):
                sec, _, text = cmd[len("wait-text:"):].partition(":")
                t_end = time.time() + float(sec); found = False; polls = 0
                while True:
                    polls += 1
                    if text in send("nodes"):
                        found = True; break
                    if time.time() >= t_end:
                        break
                    time.sleep(min(2, max(0, t_end - time.time())))
                rec["steps"].append({"cmd": cmd, "reply":
                    f"found={found} polls={polls}"})
                print(f"{cmd} -> found={found} polls={polls}", flush=True)
                continue
            if cmd.startswith("tap-text-if "):
                text = cmd[len("tap-text-if "):]
                if text in send("nodes"):
                    send(f"tap-text {text}")
                else:
                    rec["steps"].append({"cmd": cmd, "reply": "skipped-absent"})
                    print(f"{cmd} -> skipped-absent", flush=True)
                continue
            if cmd.startswith("shot:"):
                png = cmd[5:]
                (WORK / png).unlink(missing_ok=True)
                send(f"shot /work/{png}")
                src = WORK / png
                if src.exists():
                    dest = ROOT / "artifacts" / png
                    dest.write_bytes(src.read_bytes())
                    rec.setdefault("shots", {})[png] = dest.stat().st_size
                continue
            send(cmd)
    except (OSError, socket.timeout) as e:
        rec["error"] = repr(e)
    finally:
        try:
            send("quit")
        except Exception:
            pass
        try:
            rec["rc"] = proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill(); rec["rc"] = "killed-after-quit-timeout"
    rec["wall_sec"] = round(time.time() - t0, 1)
    rec["avail_after_mb"] = avail_mb()
    logf.close()
    rec["log"] = str(log_path.relative_to(ROOT))
    rec["result"] = "done" if "error" not in rec else "error"
    out = ROOT / f"logs/apksim-interact-{name}-{stamp}.json"
    out.write_text(json.dumps(rec, ensure_ascii=False, indent=2))
    print(json.dumps({k: rec[k] for k in
          ("name", "result", "rc", "wall_sec", "avail_before_mb",
           "avail_after_mb") if k in rec}, ensure_ascii=False))
    print("shots:", rec.get("shots"))

if __name__ == "__main__":
    main()
