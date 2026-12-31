#!/bin/bash
# 真 emulator 启动验收：安装 -> 点图标等价启动 -> 进程存活 + logcat 无 FATAL + 截图。
# 用法: emulator-smoke.sh <apk路径>
set -u
APK="$1"
PKG=com.teslacoilsw.launcher
mkdir -p artifacts logs
LOG="logs/emulator-smoke.log"
: > "$LOG"
echo "APK 文件: $(basename "$APK")" | tee -a "$LOG"
echo "APK 字节: $(stat -c%s "$APK")" | tee -a "$LOG"
echo "APK sha256: $(sha256sum "$APK" | cut -d' ' -f1)" | tee -a "$LOG"
adb wait-for-device
adb shell getprop ro.build.version.release | tee -a "$LOG"
# slim45 假过教训: 默认 logcat 缓冲被 GMS 噪音冲轮转, FATAL 行丢失,
# 截图是 "Hero keeps stopping" 弹窗却判 PASS。加大缓冲 + 单抓 crash 缓冲。
adb logcat -G 16M || true
adb logcat -c || true
adb logcat -b crash -c || true
echo "--- install ---" | tee -a "$LOG"
adb install -r "$APK" 2>&1 | tee -a "$LOG"
echo "--- launch (monkey LAUNCHER, 等价点图标) ---" | tee -a "$LOG"
adb shell monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 2>&1 | tee -a "$LOG"
sleep 8
PID1=$(adb shell pidof "$PKG" | tr -d '\r' || true)
echo "pid after monkey: ${PID1:-none}" | tee -a "$LOG"
echo "--- launch (HOME intent) ---" | tee -a "$LOG"
adb shell am start -a android.intent.action.MAIN -c android.intent.category.HOME -n "$PKG/com.teslacoilsw.launcher.NovaLauncher" 2>&1 | tee -a "$LOG"
sleep 8
PID2=$(adb shell pidof "$PKG" | tr -d '\r' || true)
echo "pid after HOME: ${PID2:-none}" | tee -a "$LOG"
TOP1=$(adb shell dumpsys activity activities 2>/dev/null | grep -E "topResumedActivity" | head -1 | tr -d '\r' || true)
echo "topResumedActivity: $TOP1" | tee -a "$LOG"
adb exec-out screencap -p > artifacts/emulator-screen.png || true
echo "截图字节: $(stat -c%s artifacts/emulator-screen.png 2>/dev/null || echo 0)" | tee -a "$LOG"
# 崩溃弹窗检测: uiautomator dump 抓当前窗口文本 (keeps stopping 等)
adb shell uiautomator dump /sdcard/ui1.xml >/dev/null 2>&1 || true
adb exec-out cat /sdcard/ui1.xml > logs/ui-screen.xml 2>/dev/null || true
adb logcat -d > logs/logcat.txt || true
adb logcat -b crash -d > logs/logcat-crash.txt || true
echo "--- logcat 崩溃摘录 ---" | tee -a "$LOG"
grep -E "FATAL EXCEPTION|AndroidRuntime|VerifyError|Process: $PKG" logs/logcat.txt | head -40 | tee -a "$LOG" || true
# slim38: 首跑页正常不等于桌面正常。预置 did_quickstart 后复跑桌面路径
# (真机空白壁纸即此路径; alpha 恢复靠 bindWorkspace B 回调)。
echo "--- preset did_quickstart, relaunch desktop ---" | tee -a "$LOG"
adb shell am force-stop "$PKG" || true
adb root 2>&1 | tee -a "$LOG" || true
adb wait-for-device
adb shell "mkdir -p /data/data/$PKG/shared_prefs" || true
printf '%s' '<?xml version="1.0" encoding="utf-8" standalone="yes" ?><map><boolean name="did_quickstart" value="true" /></map>' \
  | adb shell "cat > /data/data/$PKG/shared_prefs/nova.xml" || true
adb shell "chown \$(stat -c %u:%g /data/data/$PKG) /data/data/$PKG/shared_prefs/nova.xml; chmod 660 /data/data/$PKG/shared_prefs/nova.xml; cat /data/data/$PKG/shared_prefs/nova.xml" 2>&1 | tee -a "$LOG" || true
# slim40: grant HOME role first, else RequestRoleActivity foreground
# and desktop never actually verified (slim38/39 desktop segment)
adb shell cmd role add-role-holder android.app.role.HOME "$PKG" 2>&1 | tee -a "$LOG" || true
adb shell cmd package set-home-activity "$PKG/com.teslacoilsw.launcher.NovaLauncher" 2>&1 | tee -a "$LOG" || true
adb logcat -G 16M || true
adb logcat -c || true
adb logcat -b crash -c || true
adb shell am start -a android.intent.action.MAIN -c android.intent.category.HOME -n "$PKG/com.teslacoilsw.launcher.NovaLauncher" 2>&1 | tee -a "$LOG"
sleep 12
PID3=$(adb shell pidof "$PKG" | tr -d '\r' || true)
echo "pid after desktop relaunch: ${PID3:-none}" | tee -a "$LOG"
TOP=$(adb shell dumpsys activity activities 2>/dev/null | grep -E "topResumedActivity" | head -1 | tr -d '\r' || true)
echo "desktop topResumedActivity: $TOP" | tee -a "$LOG"
adb exec-out screencap -p > artifacts/emulator-desktop.png || true
echo "桌面截图字节: $(stat -c%s artifacts/emulator-desktop.png 2>/dev/null || echo 0)" | tee -a "$LOG"
adb shell uiautomator dump /sdcard/ui2.xml >/dev/null 2>&1 || true
adb exec-out cat /sdcard/ui2.xml > logs/ui-desktop.xml 2>/dev/null || true
adb logcat -d > logs/logcat-desktop.txt || true
adb logcat -b crash -d > logs/logcat-crash-desktop.txt || true
grep -E "FATAL EXCEPTION|AndroidRuntime|VerifyError|NullPointerException|LoaderTask|Process: $PKG" logs/logcat-desktop.txt | head -40 | tee -a "$LOG" || true
# 深点段 (slim52 起): 桌面活着不等于深处不崩 (总督真机一堆 bug 打不开)。
# 设置七路由直拉 + 上滑抽屉 + 左滑负一屏 + 长按桌面, 每步截图/UI/崩溃三查。
# 深点失败单独标 DEEP-FAIL 并计入总 FAIL, 堆栈打印供定位逐个修。
DEEPFAIL=0
# slim59 #27 误报教训: 本包无 FATAL、pid 全程存活, 10 项 DEEP-FAIL 全因
# Pixel Launcher isn't responding 弹窗残留被检出。崩溃弹窗只认本包
# (Hero/Nova/包名) 文本判 FAIL; 其他包 ANR 只记录 WARN 不判 FAIL。
# 返回: 0=本包弹窗 1=无弹窗 2=其他包弹窗
check_crash_dialog() {
  local UI="$1" LABEL="$2" TEXTS HITS
  [ -s "$UI" ] || return 1
  TEXTS=$(grep -oE 'text="[^"]*"' "$UI" | sed 's/^text="//; s/"$//' || true)
  [ -z "$TEXTS" ] && TEXTS=$(cat "$UI")
  HITS=$(printf '%s\n' "$TEXTS" | grep -iE "keeps stopping|has stopped|isn.{0,8}t responding|已停止运行|屡次停止|无响应" || true)
  [ -z "$HITS" ] && return 1
  printf '%s\n' "$HITS" | head -3 | sed "s/^/弹窗文本[$LABEL]: /" | tee -a "$LOG"
  if printf '%s\n' "$HITS" | grep -qiE "Hero|Nova|teslacoilsw"; then
    return 0
  fi
  return 2
}
# 深点前清场: 本包已是 HOME, 强停系统桌面并 dismiss 残留弹窗,
# 免得其他包 ANR 弹窗盖住深点界面/污染截图 (判据侧另有分类兜底)。
for OTHER in com.google.android.apps.nexuslauncher com.android.launcher3; do
  adb shell am force-stop "$OTHER" >/dev/null 2>&1 || true
done
adb shell input keyevent 4 || true; sleep 1
echo "deep: 已强停系统桌面并 dismiss 残留弹窗" | tee -a "$LOG"
WM=$(adb shell wm size 2>/dev/null | tr -d '\r' | grep -oE '[0-9]+x[0-9]+' | tail -1 || true)
SW=${WM%x*}; SH=${WM#*x}
[ -z "${SW:-}" ] && SW=1080; [ -z "${SH:-}" ] && SH=2400
echo "deep: screen ${SW}x${SH}" | tee -a "$LOG"
deep_check() {
  # $1=名字; 调用前已执行动作并 sleep
  local NAME="$1"
  local DPID DTOP
  DPID=$(adb shell pidof "$PKG" | tr -d '\r' || true)
  DTOP=$(adb shell dumpsys activity activities 2>/dev/null | grep -E "topResumedActivity" | head -1 | tr -d '\r' || true)
  adb exec-out screencap -p > "artifacts/deep-${NAME}.png" || true
  adb shell uiautomator dump "/sdcard/ui-${NAME}.xml" >/dev/null 2>&1 || true
  adb exec-out cat "/sdcard/ui-${NAME}.xml" > "logs/ui-deep-${NAME}.xml" 2>/dev/null || true
  adb logcat -b crash -d > "logs/logcat-crash-deep-${NAME}.txt" || true
  echo "deep[$NAME] pid=${DPID:-none} top=$DTOP shot=$(stat -c%s "artifacts/deep-${NAME}.png" 2>/dev/null || echo 0)" | tee -a "$LOG"
  if [ -z "${DPID}" ]; then echo "DEEP-FAIL[$NAME]: 进程死亡" | tee -a "$LOG"; DEEPFAIL=1; fi
  check_crash_dialog "logs/ui-deep-${NAME}.xml" "deep-${NAME}"; DRC=$?
  if [ "$DRC" -eq 0 ]; then
    echo "DEEP-FAIL[$NAME]: 本包崩溃/无响应弹窗" | tee -a "$LOG"; DEEPFAIL=1
  elif [ "$DRC" -eq 2 ]; then
    echo "WARN[$NAME]: 其他包崩溃/无响应弹窗残留, 不判 FAIL (见上弹窗文本)" | tee -a "$LOG"
  fi
  if [ -s "logs/logcat-crash-deep-${NAME}.txt" ] && grep -q "FATAL EXCEPTION" "logs/logcat-crash-deep-${NAME}.txt" && grep -A2 "FATAL EXCEPTION" "logs/logcat-crash-deep-${NAME}.txt" | grep -q "$PKG"; then
    echo "DEEP-FAIL[$NAME]: crash 缓冲本包 FATAL" | tee -a "$LOG"
    grep -A18 "FATAL EXCEPTION" "logs/logcat-crash-deep-${NAME}.txt" | head -22 | tee -a "$LOG" || true
    DEEPFAIL=1
  fi
  adb logcat -b crash -c || true
}
# 设置七路由 (destination 白名单实查 SettingsActivity)
for DEST in Desktop Drawer Dock Gesture LookFeel FeedPage SearchBar; do
  adb shell am start -n "$PKG/com.teslacoilsw.launcher.preferences.SettingsActivity" --es destination "$DEST" >/dev/null 2>&1 || true
  sleep 4
  deep_check "settings-${DEST}"
  adb shell input keyevent 4 || true; sleep 1
done
# 回桌面
adb shell am start -a android.intent.action.MAIN -c android.intent.category.HOME -n "$PKG/com.teslacoilsw.launcher.NovaLauncher" >/dev/null 2>&1 || true
sleep 4
# 上滑抽屉 (不应弹键盘, slim43)
adb shell input swipe $((SW/2)) $((SH*3/4)) $((SW/2)) $((SH/4)) 300 || true
sleep 4
deep_check "drawer"
adb shell input keyevent 4 || true; sleep 2
# 左滑负一屏 (左边缘右滑开 feed overlay, 再左滑关)
adb shell input swipe 10 $((SH/2)) $((SW*3/4)) $((SH/2)) 300 || true
sleep 4
deep_check "minusone"
adb shell input swipe $((SW*3/4)) $((SH/2)) 10 $((SH/2)) 300 || true
sleep 2
# 长按桌面空白 (编辑/壁纸/小部件菜单)
adb shell input swipe $((SW/2)) $((SH/3)) $((SW/2)) $((SH/3)) 900 || true
sleep 4
deep_check "longpress"
adb shell input keyevent 4 || true; sleep 1
echo "deep segment DEEPFAIL=$DEEPFAIL" | tee -a "$LOG"
FAIL=0
if [ "$DEEPFAIL" -ne 0 ]; then echo "FAIL: 深点段有崩溃 (见 DEEP-FAIL)" | tee -a "$LOG"; FAIL=1; fi
if [ -z "${PID2}" ]; then echo "FAIL: 进程未存活" | tee -a "$LOG"; FAIL=1; fi
if [ -z "${PID3}" ]; then echo "FAIL: 桌面复跑进程未存活" | tee -a "$LOG"; FAIL=1; fi
case "$TOP" in
  *NovaLauncher*) echo "桌面 前台=NovaLauncher OK" | tee -a "$LOG" ;;
  *) echo "FAIL: 桌面复跑前台不是 NovaLauncher" | tee -a "$LOG"; FAIL=1 ;;
esac
if grep -q "FATAL EXCEPTION" logs/logcat-desktop.txt && grep -A2 "FATAL EXCEPTION" logs/logcat-desktop.txt | grep -q "$PKG"; then
  echo "FAIL: 桌面复跑 logcat 有本包 FATAL EXCEPTION" | tee -a "$LOG"; FAIL=1
fi
DSHOT=$(stat -c%s artifacts/emulator-desktop.png 2>/dev/null || echo 0)
if [ "$DSHOT" -le 10240 ]; then echo "FAIL: 桌面截图过小 $DSHOT" | tee -a "$LOG"; FAIL=1; fi
if grep -q "FATAL EXCEPTION" logs/logcat.txt && grep -A2 "FATAL EXCEPTION" logs/logcat.txt | grep -q "$PKG"; then
  echo "FAIL: logcat 有本包 FATAL EXCEPTION" | tee -a "$LOG"; FAIL=1
fi
SHOT=$(stat -c%s artifacts/emulator-screen.png 2>/dev/null || echo 0)
if [ "$SHOT" -le 10240 ]; then echo "FAIL: 截图过小 $SHOT" | tee -a "$LOG"; FAIL=1; fi
# slim45 假过三判据:
# 1) 首段前台必须是本包 (slim45 首段前台是系统桌面 + 崩溃弹窗, 旧判据没查)
case "$TOP1" in
  *"$PKG"*) echo "首段 前台=本包 OK" | tee -a "$LOG" ;;
  *) echo "FAIL: 首段前台不是本包: $TOP1" | tee -a "$LOG"; FAIL=1 ;;
esac
# 2) 截图时点崩溃/无响应弹窗文本 (uiautomator dump 与截图同刻)
for UI in logs/ui-screen.xml logs/ui-desktop.xml; do
  check_crash_dialog "$UI" "$UI"; DRC=$?
  if [ "$DRC" -eq 0 ]; then
    echo "FAIL: $UI 检出本包崩溃/无响应弹窗" | tee -a "$LOG"
    FAIL=1
  elif [ "$DRC" -eq 2 ]; then
    echo "WARN: $UI 检出其他包崩溃/无响应弹窗残留, 不判 FAIL (见上弹窗文本)" | tee -a "$LOG"
  fi
done
# 3) crash 缓冲区本包 FATAL (主缓冲会被噪音轮转冲掉, crash 缓冲独立)
for CF in logs/logcat-crash.txt logs/logcat-crash-desktop.txt; do
  if [ -s "$CF" ] && grep -q "FATAL EXCEPTION" "$CF" && grep -A2 "FATAL EXCEPTION" "$CF" | grep -q "$PKG"; then
    echo "FAIL: $CF 有本包 FATAL EXCEPTION" | tee -a "$LOG"
    grep -A15 "FATAL EXCEPTION" "$CF" | head -20 | tee -a "$LOG" || true
    FAIL=1
  fi
done
if [ "$FAIL" -eq 0 ]; then echo "PASS: emulator 真启动硬判据全过" | tee -a "$LOG"; else echo "FAIL: emulator 真启动未过" | tee -a "$LOG"; fi
exit "$FAIL"
