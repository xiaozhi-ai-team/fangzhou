#!/usr/bin/env bash
# -mem-path retest (2026-12-27 22:07 round): longer outer timeout than
# the 21:37 run (which was truncated at 1080s before up's own timeout),
# capture logcat + screenshot attempt before down either way.
set -u
cd "$(dirname "$0")/.."
STAMP=20261227-2207
LOG=logs/mempath-boot-$STAMP.log
SAMP=logs/mempath-sampler-$STAMP.log
ADB=runtime/android-sdk/platform-tools/adb

avail_mb() { awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
swap_mb() { awk '/SwapTotal/{t=$2} /SwapFree/{f=$2} END{print int((t-f)/1024)}' /proc/meminfo; }

# sampler: 30s, avail/swap/qemu rss+cpu
(
  while :; do
    qpid=$(pgrep -f 'qemu-system-x86_6[4]' | head -1 || true)
    if [ -n "${qpid:-}" ]; then
      read -r rss cpu <<<"$(ps -o rss=,pcpu= -p "$qpid" 2>/dev/null | awk '{print int($1/1024), $2}')"
    else rss=-; cpu=-; fi
    echo "$(date +%H:%M:%S) avail=$(avail_mb)MB swapused=$(swap_mb)MB qpid=${qpid:-none} rss=${rss}MB cpu=${cpu}%"
    sleep 30
  done
) > "$SAMP" 2>&1 &
SAMP_PID=$!

{
  echo "start $(date -Is) avail=$(avail_mb)MB"
  free -m
  timeout 1500 ./bin/peter-vm up --profile low --mem-path --timeout 1300
  echo "up_rc=$? end_up $(date -Is) avail=$(avail_mb)MB"
  # evidence before down, whatever state boot reached
  timeout 20 $ADB shell getprop sys.boot_completed 2>&1 | sed 's/^/boot_completed=/'
  timeout 90 $ADB logcat -d -t 3000 > logs/mempath-logcat-$STAMP.txt 2>&1
  echo "logcat_rc=$? bytes=$(stat -c%s logs/mempath-logcat-$STAMP.txt 2>/dev/null || echo 0)"
  timeout 60 ./bin/peter-vm shot artifacts/mempath-$STAMP.png 2>&1 || echo "shot_rc=$?"
  timeout 120 ./bin/peter-vm down
  echo "down_rc=$? final $(date -Is) avail=$(avail_mb)MB"
  free -m
  ls -la state/mem-path 2>&1; du -sh state/mem-path 2>&1
} > "$LOG" 2>&1
kill $SAMP_PID 2>/dev/null
echo done; tail -n 30 "$LOG"
