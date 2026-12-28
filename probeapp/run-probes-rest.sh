#!/bin/bash
# Remaining probe cases regression (gms-default already done 19:42).
# Gate note: pgrep pattern uses bracket trick so it cannot match this
# script's own parent shell command line (2026-12-27 20:08 self-match
# bug burned 5 min in wait_gate).
set -u
cd "$(dirname "$0")/.."
APK=probeapp/build/peter-probe.apk
avail_mb() { awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
wait_gate() {
  local deadline=$(( $(date +%s) + ${WAIT_SECS:-600} ))
  while [ "$(avail_mb)" -lt 800 ] || pgrep -f 'qemu-system-x86_6[4]' >/dev/null; do
    [ "$(date +%s)" -ge "$deadline" ] && {
      echo "INFRA gate-timeout avail=$(avail_mb)MB gate=800MB"; return 125; }
    sleep 10
  done
}
./bin/peter-vm mem-squeeze --apply >/dev/null 2>&1 || true
run_case() {
  name=$1; shift
  wait_gate || { echo "SKIP $name INFRA avail=$(avail_mb)MB"; return 125; }
  echo "=== CASE $name extra=$* $(date +%H:%M:%S) avail=$(avail_mb)MB"
  start=$(date +%s)
  timeout 600 ./bin/peter-vm linux-apk smoke "$APK" --session peter-probe \
    --shot "artifacts/probe-$name-2007.png" "$@" \
    > "logs/probe-$name-20261227-2007.log" 2>&1
  rc=$?
  echo "rc=$rc elapsed=$(( $(date +%s)-start ))s log=logs/probe-$name-20261227-2007.log avail=$(avail_mb)MB"
  grep -aE 'PeterProbe|classification' "logs/probe-$name-20261227-2007.log" | head -40
  ./bin/peter-vm linux-apk stop --session peter-probe >/dev/null 2>&1
  sleep 5
}
run_case gms-none --extra=--play-services --extra=none
run_case gms-outdated --extra=--play-services --extra=outdated
run_case net-offline --extra=--network --extra=offline
run_case webview-none --extra=--webview --extra=none
echo "ALL DONE $(date +%H:%M:%S) avail=$(avail_mb)MB"
