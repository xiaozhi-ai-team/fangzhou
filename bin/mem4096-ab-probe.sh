#!/usr/bin/env bash
# 线一内存甜点 A/B 探针 (2026-12-28 离线备好, 窗口一开直接打)
# 用法: mem4096-ab-probe.sh [--dry-run] [MEM_MB] [--no-mem-path]
#   默认 4096MB + mem-path; MEM_MB 可传 2048/4096/6144 做同 harness 对比
# 真跑门禁: avail>=1500MB 且无 qemu; 判据 boot_completed=1 /
#   guest MemTotal≈MEM / qemu RSS 峰<1800MB / avail 低点>600MB /
#   PeterHello install+launch 在超时内 / 截图非空; 无论成败自动 down
# 背景: 6G mem-path boot 约1660s 且 install/launch 超时 (STATUS
#   2026-12-28 07:24), 本探针找 4096 是否 boot 更快且可用
set -u
cd "$(dirname "$0")/.."
DRY=0; MEM=4096; MEMPATH=1
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    --no-mem-path) MEMPATH=0 ;;
    [0-9]*) MEM="$a" ;;
    *) echo "unknown arg: $a" >&2; exit 2 ;;
  esac
done
STAMP=$(TZ=Asia/Shanghai date +%Y%m%d-%H%M)
TAG="mem${MEM}$([ "$MEMPATH" = 1 ] && echo -mempath || echo -ram)-$STAMP"
LOG="logs/$TAG.log"; SAMP="logs/$TAG-sampler.log"
SHOT="artifacts/$TAG-hello.png"
ADB=runtime/android-sdk/platform-tools/adb
avail_mb() { awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
swap_mb() { awk '/SwapTotal/{t=$2} /SwapFree/{f=$2} END{print int((t-f)/1024)}' /proc/meminfo; }
UP_ARGS="--memory $MEM --timeout 1500"
[ "$MEMPATH" = 1 ] && UP_ARGS="$UP_ARGS --mem-path"
echo "plan: peter-vm up $UP_ARGS ; install testapp/build/peter-hello.apk (300s); launch com.peter.hello (240s); shot $SHOT; down"
echo "avail=$(avail_mb)MB gate=1500MB log=$LOG"
if [ "$DRY" = 1 ] || [ "$(avail_mb)" -lt 1500 ]; then
  echo "DRY-RUN/门禁未过, 只验启动命令生成:"
  ./bin/peter-vm up $UP_ARGS --dry-run 2>&1 | tail -n 5
  echo "dry_rc=$?"
  exit 0
fi
pgrep -f qemu-system >/dev/null && { echo "qemu已在跑,退出"; exit 1; }
[ -f testapp/build/peter-hello.apk ] || { echo "缺 peter-hello.apk"; exit 1; }

( while :; do
    qpid=$(pgrep -f 'qemu-system-x86_6[4]' | head -1 || true)
    if [ -n "${qpid:-}" ]; then
      rss=$(ps -o rss= -p "$qpid" 2>/dev/null | awk '{print int($1/1024)}')
    else rss=-; fi
    echo "$(date +%H:%M:%S) avail=$(avail_mb)MB swapused=$(swap_mb)MB rss=${rss}MB"
    sleep 30
  done ) > "$SAMP" 2>&1 &
SAMP_PID=$!
cleanup() { kill $SAMP_PID 2>/dev/null; timeout 120 ./bin/peter-vm down >>"$LOG" 2>&1; }
trap cleanup EXIT

{
  echo "start $(date -Is) avail=$(avail_mb)MB mem=$MEM mempath=$MEMPATH"
  T0=$(date +%s)
  timeout 1600 ./bin/peter-vm up $UP_ARGS; UP_RC=$?
  echo "up_rc=$UP_RC boot_wall_s=$(( $(date +%s) - T0 )) avail=$(avail_mb)MB"
  timeout 20 $ADB shell getprop sys.boot_completed 2>&1 | sed 's/^/boot_completed=/'
  timeout 20 $ADB shell cat /proc/meminfo 2>&1 | head -n 3 | sed 's/^/guest /'
  T0=$(date +%s)
  timeout 320 ./bin/peter-vm install-apk --timeout 300 testapp/build/peter-hello.apk
  echo "install_rc=$? install_wall_s=$(( $(date +%s) - T0 ))"
  T0=$(date +%s)
  timeout 260 ./bin/peter-vm launch --timeout 240 com.peter.hello
  echo "launch_rc=$? launch_wall_s=$(( $(date +%s) - T0 ))"
  timeout 60 ./bin/peter-vm shot "$SHOT" 2>&1; echo "shot_rc=$? bytes=$(stat -c%s "$SHOT" 2>/dev/null || echo 0)"
  echo "sampler_peak_rss_mb=$(awk -F'rss=|MB' '/rss=[0-9]/{if($2>m)m=$2} END{print m+0}' "$SAMP")"
  echo "sampler_min_avail_mb=$(awk -F'avail=|MB' '/avail=/{if(m==""||$2<m)m=$2} END{print m+0}' "$SAMP")"
  echo "end $(date -Is) avail=$(avail_mb)MB"
} > "$LOG" 2>&1
trap - EXIT; cleanup
echo "done $TAG"; grep -E 'up_rc|boot_completed|install_rc|launch_rc|shot_rc|peak|min_avail|guest Mem' "$LOG"
