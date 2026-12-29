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
adb logcat -c || true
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
adb shell dumpsys activity activities 2>/dev/null | grep -E "topResumedActivity|ResumedActivity" | head -5 | tee -a "$LOG" || true
adb exec-out screencap -p > artifacts/emulator-screen.png || true
echo "截图字节: $(stat -c%s artifacts/emulator-screen.png 2>/dev/null || echo 0)" | tee -a "$LOG"
adb logcat -d > logs/logcat.txt || true
echo "--- logcat 崩溃摘录 ---" | tee -a "$LOG"
grep -E "FATAL EXCEPTION|AndroidRuntime|VerifyError|Process: $PKG" logs/logcat.txt | head -40 | tee -a "$LOG" || true
FAIL=0
if [ -z "${PID2}" ]; then echo "FAIL: 进程未存活" | tee -a "$LOG"; FAIL=1; fi
if grep -q "FATAL EXCEPTION" logs/logcat.txt && grep -A2 "FATAL EXCEPTION" logs/logcat.txt | grep -q "$PKG"; then
  echo "FAIL: logcat 有本包 FATAL EXCEPTION" | tee -a "$LOG"; FAIL=1
fi
SHOT=$(stat -c%s artifacts/emulator-screen.png 2>/dev/null || echo 0)
if [ "$SHOT" -le 10240 ]; then echo "FAIL: 截图过小 $SHOT" | tee -a "$LOG"; FAIL=1; fi
if [ "$FAIL" -eq 0 ]; then echo "PASS: emulator 真启动硬判据全过" | tee -a "$LOG"; else echo "FAIL: emulator 真启动未过" | tee -a "$LOG"; fi
exit "$FAIL"
