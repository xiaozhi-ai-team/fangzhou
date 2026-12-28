#!/usr/bin/env python3
"""Nova 深点截图：smoke --keep 后点过引导进桌面，打开 Nova 设置截一图。

用法: nova-deep-shot.py --session NAME --shot artifacts/xxx-settings.png
经 peter-vm linux-apk cmd 透传 simulator session 命令
（hierarchy --flat / tap --text / tap --x --y / screenshot --path）。
只警告不失败：深点没走到设置页也 exit 0，首帧硬判据不被深点拖翻；
走到没走到看日志「深点结果」一行与截图文件。
"""
import argparse, json, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETTINGS_MARKS = ("桌面", "应用抽屉", "文件夹", "界面与外观", "手势与输入",
                  "通知角标", "备份与还原", "Nova 设置", "设置")
ADVANCE = ("下一步", "完成", "开始使用", "开始", "跳过", "知道了", "允许", "确定",
           "Next", "Done", "Get started", "Skip", "Finish", "Continue")
WIZARD_MARKS = ("欢迎来到", "Nova启动器", "Nova 启动器", "搜索栏位置", "应用抽屉风格",
                "图标样式", "主题", "设置向导", "Welcome")
HOME_MARKS = ("Nova 设置",)

def cmd(session, *rest):
    p = subprocess.run(
        [sys.executable, str(ROOT / "bin/peter-vm"), "linux-apk", "cmd",
         "--session", session, *rest],
        capture_output=True, text=True, timeout=300, cwd=ROOT)
    out = (p.stdout or "") + (p.stderr or "")
    print(f"$ cmd {' '.join(rest)} -> rc={p.returncode} {out[:300]}", flush=True)
    return out

def _collect(obj, acc):
    # hierarchy 实况: {"ok":true,"result":{"nodes":[{cls,text,bounds,flags}]}}
    # 节点在 result 下嵌套, 也兼容顶层 nodes / children 树 / 裸数组
    if isinstance(obj, dict):
        if any(k in obj for k in ("cls", "class", "className")) or \
           ("bounds" in obj and any(k in obj for k in
                ("text", "contentDescription", "desc", "label", "flags"))):
            acc.append(obj)
        for v in obj.values():
            _collect(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            _collect(v, acc)

def nodes(session):
    out = cmd(session, "hierarchy", "--flat")
    acc, dec, i = [], json.JSONDecoder(), 0
    while i < len(out):
        j = out.find("{", i)
        if j < 0:
            break
        try:
            data, end = dec.raw_decode(out[j:])
            _collect(data, acc)
            i = j + end
        except Exception:
            i = j + 1
    if not acc:
        print(f"hierarchy 解析无节点, 原始前500: {out[:500]}", flush=True)
    # 去重(同一节点可能被嵌套引用重复收集)
    seen, uniq = set(), []
    for n in acc:
        key = json.dumps(n, sort_keys=True, ensure_ascii=False, default=str)
        if key not in seen:
            seen.add(key); uniq.append(n)
    return uniq

def norm_bounds(n):
    b = n.get("bounds") or n.get("rect") or n.get("frame")
    if isinstance(b, (list, tuple)) and len(b) == 4:
        return [int(x) for x in b]
    if isinstance(b, dict):
        try:
            return [int(b["left"]), int(b["top"]), int(b["right"]), int(b["bottom"])]
        except Exception:
            try:
                return [int(b["x"]), int(b["y"]),
                        int(b["x"]) + int(b["width"]), int(b["y"]) + int(b["height"])]
            except Exception:
                return None
    if isinstance(b, str):
        nums = [int(x) for x in __import__("re").findall(r"-?\d+", b)]
        if len(nums) >= 4:
            return nums[:4]
    return None

def texts(ns):
    out=[]
    for n in ns:
        for k in ("text","contentDescription","content-desc","desc","label"):
            if n.get(k): out.append(str(n[k]))
    return out

def find_label(ns, labels):
    # 子串匹配：按钮常带箭头/空格，如「下一步 >」
    for label in labels:
        for n in ns:
            for k in ("text","contentDescription","content-desc","desc","label"):
                v=str(n.get(k) or "")
                if v and label.lower() in v.lower():
                    return v, n
    return None, None

def tap_text(session, ns, label):
    # 先按文字点（simulator 原生），失败再按节点 bounds 中心点坐标兜底
    out = cmd(session, "tap", "--text", label)
    if '"ok":true' in out or '"ok": true' in out:
        return True
    for n in ns:
        b = norm_bounds(n)
        if label in str(n.get("text") or "") and b:
            x1, y1, x2, y2 = b
            out = cmd(session, "tap", "--x", str((x1 + x2) // 2),
                      "--y", str((y1 + y2) // 2))
            return '"ok":true' in out or '"ok": true' in out
    return False

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", required=True)
    ap.add_argument("--shot", required=True)
    args = ap.parse_args()
    shot = Path(args.shot)
    if not shot.is_absolute():
        shot = ROOT / shot
    shot.parent.mkdir(parents=True, exist_ok=True)
    reached = False
    for step in range(14):
        ns = nodes(args.session)
        ts = texts(ns)
        print(f"深点第{step}步 节点文字: {ts[:20]}", flush=True)
        # 设置页判定：多个设置分类同时出现才算到（引导页也有单个词）
        hits = [m for m in SETTINGS_MARKS if any(m in t for t in ts)]
        if len(hits) >= 3:
            reached = True
            break
        acted = False
        label, node = find_label(ns, ADVANCE)
        if label:
            acted = tap_text(args.session, ns, label)
        if not acted:
            label, node = find_label(ns, HOME_MARKS)
            if label:
                acted = tap_text(args.session, ns, label)
        if not acted and any(any(m in t for t in ts) for m in WIZARD_MARKS):
            # 引导页按钮无文字节点时点右下角按钮区（按节点最大 bounds 推屏幕尺寸）
            bs=[b for b in (norm_bounds(n) for n in ns) if b]
            if bs:
                w=max(b[2] for b in bs); h=max(b[3] for b in bs)
                out=cmd(args.session,"tap","--x",str(int(w*0.85)),"--y",str(int(h*0.93)))
                acted='"ok":true' in out or '"ok": true' in out
                print(f"引导页坐标兜底点 {int(w*0.85)},{int(h*0.93)} acted={acted}",flush=True)
        if not acted:
            print("深点无可点目标，停", flush=True)
            break
        time.sleep(3)
    cmd(args.session, "screenshot", "--path", str(shot))
    size = shot.stat().st_size if shot.exists() else 0
    print(f"深点结果: 设置页={'到' if reached else '未到'} "
          f"截图={shot} 字节={size}", flush=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())
