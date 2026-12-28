#!/bin/bash
# tb512 同条件复测: 等宿主可用内存恢复再启动, 避免 Balloon 回收期盲启。
# 用法: bin/tb512-retest.sh [等待上限秒=1200] [可用门槛MB=1800]
set -u
cd "$(dirname "$0")/.." || exit 1
WAIT_MAX="${1:-1200}"; THRESH="${2:-1800}"
LOG="logs/tb512-retest-$(date +%H%M).log"
exec >>"$LOG" 2>&1
echo "=== tb512 retest watcher $(date '+%F %T %Z') wait_max=${WAIT_MAX}s thresh=${THRESH}MB pid=$$ ==="
exec 9>state/tb512-retest.lock
if ! flock -n 9; then echo "已有 watcher 在跑, 退出"; exit 0; fi
avail_mb() { awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
balloon_mb() { awk '/^Balloon/{print int($2/1024)}' /proc/meminfo; }
if pgrep -f qemu-system >/dev/null; then echo "已有 qemu 在跑, 退出"; exit 0; fi
deadline=$(( $(date +%s) + WAIT_MAX )); ok=0
while [ "$(date +%s)" -lt "$deadline" ]; do
  a=$(avail_mb); b=$(balloon_mb)
  echo "$(date '+%T') available=${a}MB balloon=${b}MB"
  if [ "$a" -ge "$THRESH" ]; then ok=$((ok+1)); else ok=0; fi
  [ "$ok" -ge 2 ] && break
  sleep 5  # 2026-12-27: 宿主重启后 Balloon 数分钟内快速膨胀(4961->5834MB/5min), 30s采样错过窗口, 改5s
done
a=$(avail_mb); b=$(balloon_mb)
if [ "$ok" -lt 2 ]; then
  echo "等待超时: available=${a}MB balloon=${b}MB, 未启动 (门槛 ${THRESH}MB 连续2次)"
  exit 2
fi
echo "条件达标 available=${a}MB balloon=${b}MB, 启动 tb512 复测"
uptime
timeout 1300 ./bin/peter-vm up --profile low --timeout 900 \
  --qemu-extra "-accel tcg,thread=multi -tb-size 512"
UP_EXIT=$?
echo "up exit=$UP_EXIT"
if [ "$UP_EXIT" -ne 0 ]; then
  # boot 失败/超时时 up 已自动关机; 只留 logcat 证据, 不跑冒烟浪费时间。
  # 2026-12-27: 上一 watcher 被宿主重启杀掉 (uptime 14min), 后台等待不可靠,
  # 本脚本应由每轮前台运行, 不要 nohup 后指望它活过宿主重启。
  ADB=runtime/android-sdk/platform-tools/adb
  timeout 120 "$ADB" logcat -d -t 3000 > logs/tb512-retest-fail-logcat.txt 2>&1 || true
  timeout 300 ./bin/peter-vm down; echo "down exit=$?"
  grep -E 'MemAvailable|Balloon' /proc/meminfo
  echo "=== tb512 retest FAILED up_exit=$UP_EXIT $(date '+%F %T %Z') ==="
  exit "$UP_EXIT"
fi
grep -E 'MemAvailable|Balloon' /proc/meminfo
ps -eo pid,pcpu,rss,etime,cmd | grep -E 'qemu-system' | grep -v grep || true
ADB=runtime/android-sdk/platform-tools/adb
step() { echo "=== $1 ==="; s=$(date +%s); timeout "$2" bash -c "$3"; echo "exit=$? elapsed=$(( $(date +%s)-s ))s"; }
step shot_boot 180 "./bin/peter-vm shot artifacts/boot-tb512b.png"
step uidump 180 "$ADB shell uiautomator dump /sdcard/window_dump.xml; $ADB shell cat /sdcard/window_dump.xml | head -c 500; echo"
step hello_launch 180 "$ADB shell am start -W -n com.peter.hello/.MainActivity"
step shot_hello 180 "./bin/peter-vm shot artifacts/hello-tb512b.png"
step settings_launch 180 "$ADB shell am start -W -a android.settings.SETTINGS"
step logcat_check 180 "$ADB logcat -d -t 4000 | grep -E 'ANR in|Lost network stack|FATAL EXCEPTION|PeterHello' | tail -30"
timeout 300 ./bin/peter-vm down; echo "down exit=$?"
grep -E 'MemAvailable|Balloon' /proc/meminfo
echo "=== tb512 retest done $(date '+%F %T %Z') ==="
