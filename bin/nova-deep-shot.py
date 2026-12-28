#!/usr/bin/env python3
"""Nova 深点截图：smoke --keep 后直拉 Nova 设置 Activity 截一图。

用法: nova-deep-shot.py --session NAME --shot artifacts/xxx-settings.png
经 peter-vm linux-apk cmd 透传 simulator session 命令。
主路（2026-12-28 slim12 四种点法引导页都不推进后改）: simulator 控制
通道支持 startActivity（--help 明说 start activities and services），
JSON 命令 {"cmd":"startActivity","intent":{"component":...}} 直拉
com.teslacoilsw.launcher/.preferences.SettingsActivity（清单 exported=true，
APPLICATION_PREFERENCES 入口），绕开 Compose 触摸不推进。
直拉前先写引导完成偏好（2026-12-28 直拉被向导重定向教训）:
NovaLauncher 门控读 did_quickstart, 但偏好文件不是默认名!
smali 全量实查(2026-12-28 did_quickstart=true 重启保留仍 FirstRun 教训):
门控读 Lg40/h2;->a, 由 NovaAppInit 经 Lr40/o1;(Context,5) 构造,
packed-switch case5=:pswitch_17 打开 getSharedPreferences("nova",0);
默认名 com.teslacoilsw.launcher_preferences 只在 nova 为空且旧库
存在时一次性迁移进 nova。写默认文件门控永远读不到。双写两文件,
回读以 "nova" 为准。onboarding_completed 只是埋点事件名不是键。
simulator session 命令面有 prefs（host 分发 PrefsInspector.handle,
op=list/get/set/remove/clear, 字段 name/key/value/type/store）,
写完回读核验再直拉。
写偏好后必须 stop/start 重启 session 再直拉（2026-12-28 教训）:
did_quickstart 回读坐实但向导仍前台——运行中进程已把门控读进内存,
改偏好不重启不生效。重启后先回读核数据保留: 保留则新进程启动读
true 跳过向导; 丢了补写再重启一次封顶, 还丢只警告照直拉。
nova 文件 did_quickstart=true 重启保留仍 FirstRun 教训（2026-12-28）:
simulator start 不是写死 FirstRun——host jar 用 getLaunchIntentForPackage
取 MAIN+LAUNCHER, Nova 包里是 NovaShortcutHandler（NovaLauncher 是
MAIN+HOME, FirstRunActivityCompose 无 intent-filter）, Handler 转发
MAIN+HOME 到 NovaLauncher; 门控在 NovaLauncher.onCreate:
!did_quickstart(nova 文件) && !x00/c0.c() 才拉 FirstRun 并 finish,
x00/c0.c()=z50/m3.d(配置字符串)!=null, 离线为 null, 实际只看
did_quickstart。true 保留仍向导说明 prefs 写入面与 app 读取面可能
不一致, 或重启 start 又走 Handler 旧任务。改法: 写偏好重启后先
直拉 NovaLauncher 桌面组件（绕 Handler 入口）, 查 hierarchy 非向导
再直拉设置; 桌面仍向导也照直拉设置并日志坐实。
桌面已立顺序（2026-12-28 直拉杀 session 教训定版）: 桌面立住后
先走不杀 session 的路——上滑抽屉三路（搜索 Nova 设置/长按 Nova
Launcher 图标菜单/点图标, JSON swipe {x1,y1,x2,y2,durationMs}）,
再长按桌面空白出菜单点「设置」（simulator JSON longPress
{x,y,durationMs}, host jar Session 命令面实证; 抽屉可能弄乱桌面,
长按前先重新立桌面）, 再无 component 的安全直拉与旧点法,
杀 session 的 component 直拉形式全部放最后垫底——先试它会把
session 弄死, 后面抽屉/长按全没机会跑。
直拉没到设置页才回退旧点法（点过引导进桌面开设置）。
只警告不失败：深点没走到设置页也 exit 0，首帧硬判据不被深点拖翻；
走到没走到看日志「深点结果」一行与截图文件。
"""
import argparse, json, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETTINGS_MARKS = ("桌面", "应用抽屉", "文件夹", "界面与外观", "手势与输入",
                  "通知角标", "备份与还原", "Nova 设置")
# 跳过向导优先: 直达桌面, 比一步步走引导少踩 Compose 点击不推进的坑
ADVANCE = ("跳过设置向导", "跳过", "下一步", "完成", "开始使用", "开始", "知道了",
           "允许", "确定", "Skip", "Next", "Done", "Get started", "Finish", "Continue")
WIZARD_MARKS = ("欢迎来到", "Nova启动器", "Nova 启动器", "搜索栏位置", "应用抽屉风格",
                "图标样式", "主题", "设置向导", "Welcome")
HOME_MARKS = ("Nova 设置",)
HOME_COMPONENT = ("com.teslacoilsw.launcher/"
                  "com.teslacoilsw.launcher.NovaLauncher")
# 直拉桌面形式轮换: 先 am 组件, 再 startActivity 组件, 再 MAIN+HOME 显式组件
HOME_TRIES = [
    ("am-home", {"cmd": "am", "args": ["start", "-n", HOME_COMPONENT]}),
    ("component-home", {"cmd": "startActivity",
                        "intent": {"component": HOME_COMPONENT}}),
    ("main-home", {"cmd": "startActivity", "intent": {
        "action": "android.intent.action.MAIN",
        "categories": ["android.intent.category.HOME",
                       "android.intent.category.DEFAULT"],
        "component": HOME_COMPONENT,
        "flags": ["FLAG_ACTIVITY_NEW_TASK"]}}),
]
SETTINGS_COMPONENT = ("com.teslacoilsw.launcher/"
                      "com.teslacoilsw.launcher.preferences.SettingsActivity")
LEGACY_COMPONENT = ("com.teslacoilsw.launcher/"
                    "com.teslacoilsw.launcher.preferences.SettingsActivityLegacy")
# 直拉形式轮换(2026-12-28 startActivity component形式 rc=1 后 session 死亡教训):
# 每试一种先探活, 死了 ensure_session 重拉再试下一种, 不连环杀。
# 2026-12-28 artifact日志坐实: pkg-class rc=0真拉起(落壁纸选择进程),
# component rc=0但节点空(白屏,session未死), legacy/am rc=1无动作,
# action-prefs rc=1后no running session(simulator真死,放最后)。
# 2026-12-28 字节码坐实(simulator-core Intents.fromJson javap):
# 只认 action/data/type/package/component/categories/flags/extras,
# 不认 class 字段! pkg-class 实际只剩 package-only intent, extras
# 虽透传(putExtras 纯字符串 putExtra, typed 形式 {type,value} 亦可)
# 但无 component 被 Navigator 解析去壁纸页。destination=Desktop 本身
# 合法(SettingsActivity getStringExtra("destination") 路由表实证)。
# 2026-12-28 后续实测: component 直拉杀 session, pkg-class(package-only)
# 不杀但落壁纸页。故改无 component: 首试 package+APPLICATION_PREFERENCES
# action+extras destination=Desktop(SettingsActivity 清单带该入口,
# 按 destination 路由), 备选 package+MAIN+extras; component 形式
# 杀 session, 全部垫底兜底。
DIRECT_TRIES = [
    ("pkg-action-prefs-extras", {"cmd": "startActivity", "intent": {
        "action": "android.intent.action.APPLICATION_PREFERENCES",
        "package": "com.teslacoilsw.launcher",
        "extras": {"destination": "Desktop"},
        "flags": ["FLAG_ACTIVITY_NEW_TASK",
                  "FLAG_ACTIVITY_CLEAR_TOP"]}}),
    ("pkg-main-extras", {"cmd": "startActivity", "intent": {
        "action": "android.intent.action.MAIN",
        "package": "com.teslacoilsw.launcher",
        "extras": {"destination": "Desktop"},
        "flags": ["FLAG_ACTIVITY_NEW_TASK",
                  "FLAG_ACTIVITY_CLEAR_TOP"]}}),
    ("legacy-component", {"cmd": "startActivity", "intent": {
        "component": LEGACY_COMPONENT,
        "flags": ["FLAG_ACTIVITY_NEW_TASK"]}}),
    ("component-extras", {"cmd": "startActivity", "intent": {
        "component": SETTINGS_COMPONENT,
        "extras": {"destination": "Desktop"},
        "flags": ["FLAG_ACTIVITY_NEW_TASK",
                  "FLAG_ACTIVITY_CLEAR_TOP"]}}),
    ("component", {"cmd": "startActivity",
                   "intent": {"component": SETTINGS_COMPONENT}}),
]
# 安全/杀 session 分档: 无 component 的 pkg-* 不杀 session 可先试;
# 带 component 的 legacy/component-* 实测杀 session, 必须放全流程最后
SAFE_DIRECT_TRIES = [t for t in DIRECT_TRIES
                     if "component" not in t[1]["intent"]]
KILL_DIRECT_TRIES = [t for t in DIRECT_TRIES
                     if "component" in t[1]["intent"]]
# 壁纸页判定词: destination 未生效落壁纸选择器时出现, 设置判定须排除
WALLPAPER_MARKS = ("设置壁纸", "壁纸选择", "选择壁纸", "主题与壁纸")
# 长按桌面菜单判定词: 菜单项出现任一即菜单已出(设置项另点)
MENU_MARKS = ("壁纸", "小部件", "主屏幕设置", "桌面设置", "Nova 设置", "设置")
MENU_SETTINGS = ("Nova 设置", "主屏幕设置", "桌面设置", "设置")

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

LAST_RAW = ""
def nodes(session):
    global LAST_RAW
    out = cmd(session, "hierarchy", "--flat")
    LAST_RAW = out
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

def tap_label(session, ns, label, method):
    # method=text: simulator 按文字点; coord: bounds 中心坐标点(原始触摸派发,
    # 与按文字点的派发路径不同, Compose 按钮一种不推进时换另一种)
    # bounds 为像素坐标(实况: 540x960 屏, 开始! bounds 中心 270,657 与截图同系, 无缩放)
    if method == "text":
        out = cmd(session, "tap", "--text", label)
        return '"ok":true' in out or '"ok": true' in out
    for n in ns:
        b = norm_bounds(n)
        if label in str(n.get("text") or "") and b:
            x1, y1, x2, y2 = b
            print(f"坐标点 [{label}] bounds={b} 中心={(x1+x2)//2},{(y1+y2)//2}", flush=True)
            out = cmd(session, "tap", "--x", str((x1 + x2) // 2),
                      "--y", str((y1 + y2) // 2))
            return '"ok":true' in out or '"ok": true' in out
    return False

def candidates(ns, labels):
    # 页面上实际存在的推进按钮, 按 ADVANCE 优先级去重列出
    out = []
    for lab in labels:
        v, _ = find_label(ns, (lab,))
        if v and v not in out:
            out.append(v)
    return out

def ensure_session(session, apk):
    # smoke --keep 后 session 应常驻; 实测直拉首查报 no running session
    # (daemon 已退出) 时, 用同一 session 名 start 重拉包再深点, 不空跑。
    out = cmd(session, "hierarchy", "--flat")
    if "no running session" not in out:
        print("深点 session 存活", flush=True)
        return True
    if not apk:
        print("深点 session 已退出且无 --apk 可重启", flush=True)
        return False
    return start_session(session, apk)

def start_session(session, apk):
    print(f"深点 start 重拉 {apk}", flush=True)
    p = subprocess.run(
        [sys.executable, str(ROOT / "bin/peter-vm"), "linux-apk", "start",
         "--arm64-bridge", "off", "--session", session,
         "--extra=--qualifiers", "--extra=zh-rCN-w360dp-h640dp-hdpi", apk],
        capture_output=True, text=True, timeout=600, cwd=ROOT)
    print(f"深点 start rc={p.returncode} "
          f"{((p.stdout or '') + (p.stderr or ''))[-500:]}", flush=True)
    for wait in range(20):
        out = cmd(session, "hierarchy", "--flat")
        if '"ok":true' in out or '"ok": true' in out:
            print(f"深点 session 重启 ready（第{wait}查）", flush=True)
            return True
        if "no running session" in out and wait >= 2:
            break
        time.sleep(5)
    print("深点 session 重启未 ready", flush=True)
    return False

def stop_session(session):
    p = subprocess.run(
        [sys.executable, str(ROOT / "bin/peter-vm"), "linux-apk", "stop",
         "--session", session],
        capture_output=True, text=True, timeout=300, cwd=ROOT)
    print(f"深点 stop rc={p.returncode} "
          f"{((p.stdout or '') + (p.stderr or ''))[-300:]}", flush=True)
    return p.returncode == 0

# 门控实际读 "nova" 文件(见头注 smali 链); 默认名一并写防迁移面
PREFS_NAMES = ("nova", "com.teslacoilsw.launcher_preferences")

def write_wizard_done(session):
    # 写 did_quickstart=true 到默认偏好, 回读核验; 失败只警告不拦直拉
    for name in PREFS_NAMES:
        payload = {"cmd": "prefs", "op": "set", "store": "sharedprefs",
                   "name": name, "key": "did_quickstart",
                   "value": True, "type": "boolean"}
        print(f"深点写偏好 {json.dumps(payload, ensure_ascii=False)}",
              flush=True)
        cmd(session, json.dumps(payload))
    return read_wizard_done(session)

def read_wizard_done(session):
    ok = False
    for name in PREFS_NAMES:
        back = {"cmd": "prefs", "op": "get", "store": "sharedprefs",
                "name": name, "key": "did_quickstart"}
        out = cmd(session, json.dumps(back))
        hit = "did_quickstart" in out and "true" in out.lower()
        print(f"深点偏好回读 {name} did_quickstart="
              f"{'true坐实' if hit else '未坐实'}", flush=True)
        if name == "nova":
            ok = hit
    return ok

def restart_with_pref(session, apk):
    # 写偏好后重启 session 让新进程重读门控; 回读核数据保留,
    # 丢了补写再重启一次封顶。无 apk 无法重拉时只警告返回 False。
    if not apk:
        print("深点无 --apk, 写偏好后无法重启 session, 照直拉", flush=True)
        return False
    for attempt in range(2):
        print(f"深点写偏好后重启 session（第{attempt}次）", flush=True)
        stop_session(session)
        if not start_session(session, apk):
            print("深点重启未 ready, 照直拉轮换探活", flush=True)
            return False
        if read_wizard_done(session):
            print("深点重启后偏好保留坐实, 新进程应跳过向导", flush=True)
            return True
        print("深点重启后偏好丢失（数据未保留）, 补写", flush=True)
        write_wizard_done(session)
    print("深点重启两轮偏好仍未保留, 照直拉", flush=True)
    return False

def direct_home(session, apk):
    # 写偏好重启后先直拉 NovaLauncher 桌面(绕 simulator start 的
    # ShortcutHandler 入口), hierarchy 非向导即桌面已立, 再直拉设置。
    # 桌面仍向导只警告, 不拦设置直拉(设置可能独立于门控)。
    for name, payload_obj in HOME_TRIES:
        if not ensure_session(session, apk):
            print(f"深点直拉桌面[{name}] session 拉不活, 跳过", flush=True)
            continue
        write_wizard_done(session)
        print(f"深点直拉桌面[{name}] "
              f"{json.dumps(payload_obj, ensure_ascii=False)}", flush=True)
        cmd(session, json.dumps(payload_obj))
        for wait in range(3):
            time.sleep(3)
            ts = texts(nodes(session))
            wizard = [m for m in WIZARD_MARKS if any(m in t for t in ts)]
            print(f"深点直拉桌面[{name}]第{wait}查 节点文字: {ts[:20]} "
                  f"向导命中: {wizard}", flush=True)
            if ts and not wizard:
                print("深点桌面已立(非向导), 转直拉设置", flush=True)
                return True
            if not ts:
                print(f"深点直拉桌面[{name}] 无节点, 换下一种", flush=True)
                break
    print("深点桌面未立(仍向导或无节点), 照直拉设置", flush=True)
    return False

def check_settings(session, label, waits=5):
    # 轮询 hierarchy 判设置页: 多个分类同时出现才算到; 无节点=session疑似死亡
    for wait in range(waits):
        time.sleep(3)
        ns = nodes(session)
        ts = texts(ns)
        hits = [m for m in SETTINGS_MARKS if any(m in t for t in ts)]
        wallpaper = [m for m in WALLPAPER_MARKS if any(m in t for t in ts)]
        wizard = [m for m in WIZARD_MARKS if any(m in t for t in ts)]
        print(f"深点{label}第{wait}查 节点文字: {ts[:20]} 命中: {hits} "
              f"壁纸命中: {wallpaper}", flush=True)
        # destination=Desktop 落桌面设置子页, 分类词凑不满3个;
        # 命中>=1且非壁纸页非向导即算到设置(子页也是设置页)
        if len(hits) >= 3 or (hits and not wallpaper and not wizard
                               and len(ts) >= 5):
            return True
        if not ns:
            # 空节点≠session死亡(component白屏教训): 只有明确
            # no running session才判死, 空节点等下一查渲染
            if "no running session" in LAST_RAW:
                print(f"深点{label} session真死亡", flush=True)
                return False
            print(f"深点{label} 空节点等渲染(非死亡)", flush=True)
            continue
    return False

def try_direct(session, name, payload_obj):
    print(f"深点直拉[{name}] {json.dumps(payload_obj, ensure_ascii=False)}",
          flush=True)
    cmd(session, json.dumps(payload_obj))
    return check_settings(session, f"直拉[{name}]")

def screen_size(ns):
    bs = [b for b in (norm_bounds(n) for n in ns) if b]
    if bs:
        return max(b[2] for b in bs), max(b[3] for b in bs)
    return 540, 960

def tap_menu_settings(session, ns, label):
    # 菜单/抽屉里点设置项: 先按文字点, 不到换坐标点
    for method in ("text", "coord"):
        v, _ = find_label(ns, MENU_SETTINGS)
        if not v:
            return False
        print(f"深点{label} 点设置项[{v}] 方式={method}", flush=True)
        tap_label(session, ns, v, method)
        if check_settings(session, f"{label}点设置[{method}]", waits=2):
            return True
        ns = nodes(session)
    return False

def blank_points(ns, w, h):
    # 长按空白点校准(2026-12-28 固定比例点中图标出应用菜单教训):
    # 按 hierarchy 节点 bounds 占用图选点——网格候选逐个查是否落在
    # 任一节点 bounds(外扩12px)内, 只留真空白; 排序偏中上部
    # (避状态栏/搜索条/底栏), 最多6点。无空白退回固定比例点。
    occupied = [b for b in (norm_bounds(n) for n in ns) if b]
    pts = []
    for fy in (0.35, 0.45, 0.55, 0.25, 0.65, 0.75):
        for fx in (0.5, 0.25, 0.75, 0.12, 0.88):
            x, y = int(w * fx), int(h * fy)
            if any(b[0] - 12 <= x <= b[2] + 12 and
                   b[1] - 12 <= y <= b[3] + 12 for b in occupied):
                continue
            pts.append((x, y))
    print(f"深点长按空白点校准: 占用节点{len(occupied)} 空白候选{pts[:6]}",
          flush=True)
    return pts[:6] or [(int(w * fx), int(h * fy)) for fx, fy in
                        ((0.5, 0.45), (0.5, 0.30), (0.25, 0.45), (0.75, 0.60))]

def long_press_menu(session):
    # 长按桌面空白出菜单点设置: JSON longPress {x,y,durationMs}
    # (host jar Session 命令面实证); 空白点按占用图校准轮换,
    # 菜单判定词命中即点设置
    ns = nodes(session)
    w, h = screen_size(ns)
    for x, y in blank_points(ns, w, h):
        payload = {"cmd": "longPress", "x": x, "y": y, "durationMs": 900}
        print(f"深点长按桌面 {json.dumps(payload)}", flush=True)
        cmd(session, json.dumps(payload))
        time.sleep(3)
        ns = nodes(session)
        ts = texts(ns)
        menu = [m for m in MENU_MARKS if any(m in t for t in ts)]
        print(f"深点长按后 节点文字: {ts[:20]} 菜单命中: {menu}", flush=True)
        if len([m for m in menu if m != "设置"]) >= 1 and \
                any(any(s in t for t in ts) for s in MENU_SETTINGS):
            if tap_menu_settings(session, ns, "长按菜单"):
                return True
        if not ns:
            print("深点长按后无节点, session 疑似死亡", flush=True)
            return False
    print("深点长按桌面未出菜单或点设置未到", flush=True)
    return False

def tap_exact(session, ns, label):
    # 精确文字节点点: 先坐标(bounds中心)后按文字, 防子串误点
    # (抽屉里 Nova Launcher 与 Nova 设置并存, 子串 Nova 会点错)
    for n in ns:
        b = norm_bounds(n)
        vals = [str(n.get(k) or "") for k in
                ("text", "contentDescription", "content-desc", "desc", "label")]
        if label in vals and b:
            x, y = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2
            print(f"深点精确点[{label}] bounds={b} 中心={x},{y}", flush=True)
            out = cmd(session, "tap", "--x", str(x), "--y", str(y))
            if '"ok":true' in out or '"ok": true' in out:
                return True
    out = cmd(session, "tap", "--text", label)
    return '"ok":true' in out or '"ok": true' in out

def drawer_search_settings(session, ns):
    # 抽屉已到(2026-12-28 节点 主屏幕/Nova Launcher/搜索应用 实况):
    # 点搜索框输入 Nova 设置过滤, 点结果; 输入命令面未实证,
    # 多形式轮换(inputText/typeText/text/key), 任一生效节点会出现结果
    if not tap_exact(session, ns, "搜索应用"):
        print("深点抽屉搜索框点不到", flush=True)
        return False
    time.sleep(2)
    for payload in ({"cmd": "inputText", "text": "Nova 设置"},
                    {"cmd": "typeText", "text": "Nova 设置"},
                    {"cmd": "text", "text": "Nova 设置"},
                    {"cmd": "input", "text": "Nova 设置"}):
        print(f"深点抽屉搜索输入 {json.dumps(payload, ensure_ascii=False)}",
              flush=True)
        cmd(session, json.dumps(payload))
        time.sleep(2)
        ns = nodes(session)
        ts = texts(ns)
        print(f"深点抽屉搜索后 节点文字: {ts[:30]}", flush=True)
        if any(t == "Nova 设置" for t in ts):
            if tap_exact(session, ns, "Nova 设置") and \
                    check_settings(session, "抽屉搜索点Nova设置", waits=3):
                return True
            ns = nodes(session)
        if "no running session" in LAST_RAW:
            print("深点抽屉搜索 session死亡", flush=True)
            return False
    print("深点抽屉搜索未出 Nova 设置结果", flush=True)
    return False

def drawer_route(session):
    # 上滑开抽屉: JSON swipe {x1,y1,x2,y2,durationMs}
    # 抽屉实况节点 主屏幕/Nova Launcher/搜索应用(无 Nova 设置图标直达):
    # 路1 搜索 Nova 设置; 路2 点 Nova Launcher 图标(可能进设置/桌面,
    # 进桌面则长按该图标出菜单点设置); 路3 长按 Nova Launcher 图标
    ns = nodes(session)
    w, h = screen_size(ns)
    payload = {"cmd": "swipe", "x1": w // 2, "y1": int(h * 0.80),
               "x2": w // 2, "y2": int(h * 0.30), "durationMs": 400}
    print(f"深点上滑抽屉 {json.dumps(payload)}", flush=True)
    cmd(session, json.dumps(payload))
    time.sleep(3)
    ns = nodes(session)
    ts = texts(ns)
    print(f"深点抽屉 节点文字: {ts[:30]}", flush=True)
    if any(t == "Nova 设置" for t in ts):
        if tap_exact(session, ns, "Nova 设置") and \
                check_settings(session, "抽屉点Nova设置", waits=3):
            return True
        ns = nodes(session); ts = texts(ns)
    if any("搜索应用" in t for t in ts):
        if drawer_search_settings(session, ns):
            return True
        ns = nodes(session); ts = texts(ns)
    if any(t == "Nova Launcher" for t in ts):
        # 长按图标先于点图标: 长按菜单含设置入口概率高, 点图标只回桌面
        v, n = find_label(ns, ("Nova Launcher",))
        b = norm_bounds(n) if n else None
        if b:
            x, y = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2
            payload = {"cmd": "longPress", "x": x, "y": y, "durationMs": 900}
            print(f"深点抽屉长按Nova Launcher {json.dumps(payload)}",
                  flush=True)
            cmd(session, json.dumps(payload))
            time.sleep(3)
            ns = nodes(session); ts = texts(ns)
            print(f"深点抽屉长按后 节点文字: {ts[:30]}", flush=True)
            if any(any(s in t for t in ts) for s in MENU_SETTINGS):
                if tap_menu_settings(session, ns, "抽屉长按菜单"):
                    return True
                ns = nodes(session); ts = texts(ns)
        if any(t == "Nova Launcher" for t in ts):
            print("深点抽屉点 Nova Launcher 图标", flush=True)
            tap_exact(session, ns, "Nova Launcher")
            if check_settings(session, "抽屉点NovaLauncher", waits=3):
                return True
    print("深点抽屉三路未到设置", flush=True)
    return False

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", required=True)
    ap.add_argument("--shot", required=True)
    ap.add_argument("--apk", default="")
    args = ap.parse_args()
    ensure_session(args.session, args.apk)
    shot = Path(args.shot)
    if not shot.is_absolute():
        shot = ROOT / shot
    shot.parent.mkdir(parents=True, exist_ok=True)
    reached = False
    # 先写引导完成偏好再直拉, 免被向导重定向回欢迎页
    if ensure_session(args.session, args.apk):
        write_wizard_done(args.session)
        restart_with_pref(args.session, args.apk)
    # 先直拉 NovaLauncher 桌面立住, 再直拉设置(绕 Handler 入口教训)
    home_up = False
    if ensure_session(args.session, args.apk):
        home_up = direct_home(args.session, args.apk)
    if home_up:
        # 桌面已立顺序定版: 先抽屉三路, 再长按菜单, 杀 session 直拉垫底
        # (先直拉会弄死 session, 抽屉/长按全没机会跑)
        print("深点顺序: 桌面已立, 先抽屉三路", flush=True)
        reached = drawer_route(args.session)
        if not reached and ensure_session(args.session, args.apk):
            # 抽屉可能把桌面弄乱, 长按前先重新立桌面
            print("深点顺序: 抽屉未到, 重新立桌面走长按菜单", flush=True)
            direct_home(args.session, args.apk)
            reached = long_press_menu(args.session)
    # 安全直拉(无 component 不杀 session): 每试一种探活, 每试前补写偏好
    for name, payload_obj in SAFE_DIRECT_TRIES:
        if reached:
            break
        if not ensure_session(args.session, args.apk):
            print(f"深点直拉[{name}] session 拉不活, 跳过", flush=True)
            continue
        write_wizard_done(args.session)
        reached = try_direct(args.session, name, payload_obj)
    prev_sig, stuck = None, 0
    for step in range(14 if not reached else 0):
        ns = nodes(args.session)
        ts = texts(ns)
        print(f"深点第{step}步 节点文字: {ts[:20]}", flush=True)
        # 设置页判定：多个设置分类同时出现才算到（引导页也有单个词）
        hits = [m for m in SETTINGS_MARKS if any(m in t for t in ts)]
        if len(hits) >= 3:
            reached = True
            break
        sig = tuple(sorted(set(ts)))
        stuck = stuck + 1 if sig == prev_sig else 0
        prev_sig = sig
        if stuck:
            print(f"同页未推进第{stuck}次, 换策略", flush=True)
        acted = False
        cands = candidates(ns, ADVANCE) or candidates(ns, HOME_MARKS)
        if cands:
            # 策略轮换: 第0轮首选按钮按文字点; 卡住后依次换坐标点/次选按钮/次选坐标点...
            label = cands[(stuck // 2) % len(cands)]
            method = "coord" if stuck % 2 else "text"
            print(f"深点策略 stuck={stuck} 按钮={cands} 点[{label}] 方式={method}", flush=True)
            acted = tap_label(args.session, ns, label, method)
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
    # 杀 session 的 component 直拉放全流程最后: 前面抽屉/长按/安全直拉/
    # 旧点法全试完才轮到它, 每试一种探活重拉+补写偏好, 不连环杀
    for name, payload_obj in KILL_DIRECT_TRIES:
        if reached:
            break
        if not ensure_session(args.session, args.apk):
            print(f"深点直拉[{name}] session 拉不活, 跳过", flush=True)
            continue
        print(f"深点顺序: 杀session直拉垫底试[{name}]", flush=True)
        write_wizard_done(args.session)
        reached = try_direct(args.session, name, payload_obj)
    cmd(args.session, "screenshot", "--path", str(shot))
    size = shot.stat().st_size if shot.exists() else 0
    print(f"深点结果: 设置页={'到' if reached else '未到'} "
          f"截图={shot} 字节={size}", flush=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())
