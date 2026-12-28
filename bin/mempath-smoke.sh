#!/usr/bin/env bash
# mem-path default-candidate gate (2026-12-27 22:25 round): same low
# config as the 370s-boot sample, then hello install/launch/shot with
# screenshot outer timeout 240s (previous 60s outer cut the shot).
# Pass = boot+ready, install ok, launch, non-black shot, PeterHello log.
set -u
cd "$(dirname "$0")/.."
STAMP=$(date +%Y%m%d-%H%M)
LOG=logs/mempath-smoke-$STAMP.log
SAMP=logs/mempath-smoke-sampler-$STAMP.log
STREAM=logs/mempath-smoke-logcat-stream-$STAMP.txt
ADB=runtime/android-sdk/platform-tools/adb
echo "STAMP=$STAMP" > logs/mempath-smoke-latest.txt

avail_mb() { awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
swap_mb() { awk '/SwapTotal/{t=$2} /SwapFree/{f=$2} END{print int((t-f)/1024)}' /proc/meminfo; }
balloon_mb() { awk '/Balloon/{print int($2/1024)}' /proc/meminfo; }

(
  while :; do
    qpid=$(pgrep -f 'qemu-system-x86_6[4]' | head -1 || true)
    if [ -n "${qpid:-}" ]; then
      read -r rss cpu <<<"$(ps -o rss=,pcpu= -p "$qpid" 2>/dev/null | awk '{print int($1/1024), $2}')"
    else rss=-; cpu=-; fi
    echo "$(date +%H:%M:%S) avail=$(avail_mb)MB balloon=$(balloon_mb)MB swapused=$(swap_mb)MB qpid=${qpid:-none} rss=${rss}MB cpu=${cpu}%"
    sleep 30
  done
) > "$SAMP" 2>&1 &
SAMP_PID=$!

# Stream logcat from boot start (2026-12-28 02:13 round): post-hoc
# `logcat -d -t 20000` under a slow TCG guest only dumped 2057 early
# lines in 90s and timed out, losing the death-cause segment.
# Streaming preserves the whole run; dump below stays as cross-check.
(
  timeout 2400 $ADB wait-for-device >/dev/null 2>&1
  exec timeout 5400 $ADB logcat -v threadtime
) > "$STREAM" 2>&1 &
STREAM_PID=$!

timed() { # label timeout cmd...
  local label=$1 tmo=$2; shift 2
  local t0=$SECONDS
  echo "== $label start $(date +%H:%M:%S) avail=$(avail_mb)MB"
  timeout "$tmo" "$@"; local rc=$?
  echo "== $label rc=$rc elapsed=$((SECONDS-t0))s avail=$(avail_mb)MB"
  return $rc
}

{
  echo "start $(date -Is) avail=$(avail_mb)MB balloon=$(balloon_mb)MB"
  timed up 1500 ./bin/peter-vm up --profile low --mem-path --timeout 1300
  up_rc=$?
  echo "up_rc=$up_rc"
  if [ $up_rc -eq 0 ]; then
    timed install 1200 ./bin/peter-vm install-apk --timeout 1100 testapp/build/peter-hello.apk
    echo "install_rc=$?"
    timed launch 1200 ./bin/peter-vm launch --wait 20 --timeout 1100 com.peter.hello
    echo "launch_rc=$?"
    timed shot 240 ./bin/peter-vm shot artifacts/mempath-hello-$STAMP.png
    echo "shot_rc=$?"
    timeout 90 $ADB logcat -d -t 20000 > logs/mempath-smoke-logcat-$STAMP.txt 2>&1
    echo "logcat_rc=$? bytes=$(stat -c%s logs/mempath-smoke-logcat-$STAMP.txt 2>/dev/null || echo 0)"
    grep -c "PeterHello" logs/mempath-smoke-logcat-$STAMP.txt | sed 's/^/PeterHello_lines=/'
    grep -c "Lost network stack" logs/mempath-smoke-logcat-$STAMP.txt | sed 's/^/LostNetworkStack_lines=/'
    timeout 30 $ADB shell pidof com.peter.hello | sed 's/^/hello_pid=/'
  else
    timeout 90 $ADB logcat -d -t 20000 > logs/mempath-smoke-logcat-$STAMP.txt 2>&1
    echo "logcat_rc=$? (up failed path)"
  fi
  timed down 180 ./bin/peter-vm down
  echo "down_rc=$? final $(date -Is) avail=$(avail_mb)MB balloon=$(balloon_mb)MB"
  ls -la state/mem-path 2>&1
  echo "logcat_stream bytes=$(stat -c%s "$STREAM" 2>/dev/null || echo 0) lines=$(wc -l < "$STREAM" 2>/dev/null || echo 0)"
  grep -c "PeterHello" "$STREAM" 2>/dev/null | sed 's/^/PeterHello_stream_lines=/'
  grep -c "Lost network stack" "$STREAM" 2>/dev/null | sed 's/^/LostNetworkStack_stream_lines=/'
} > "$LOG" 2>&1
kill $SAMP_PID $STREAM_PID 2>/dev/null
echo "done stamp=$STAMP"; cat "$LOG"
