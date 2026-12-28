#!/bin/bash
# GMS + baseline probe sequence. Self-gating: waits for avail>=800MB
# (WAIT_SECS, default 1200) and refuses while QEMU runs; each case
# re-checks the gate so a Balloon refill mid-sequence stops cleanly
# as INFRA instead of burning cases. 2026-12-27 hardened.
set -u
cd "$(dirname "$0")/.."
APK=probeapp/build/peter-probe.apk
avail_mb() { awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
wait_gate() {
  local deadline=$(( $(date +%s) + ${WAIT_SECS:-1200} ))
  while [ "$(avail_mb)" -lt 800 ] || pgrep -f 'qemu-system-x86_6[4]' >/dev/null; do
    [ "$(date +%s)" -ge "$deadline" ] && {
      echo "INFRA memory-window-timeout avail=$(avail_mb)MB gate=800MB"; return 125; }
    sleep 10
  done
}
wait_gate || exit 125
./bin/peter-vm mem-squeeze --apply >/dev/null 2>&1 || true
run_case() {
  name=$1; shift
  WAIT_SECS=${CASE_WAIT_SECS:-600} wait_gate || { echo "SKIP $name INFRA"; return 125; }
  echo "=== CASE $name extra=$* $(date +%H:%M:%S) avail=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)MB"
  ./bin/peter-vm linux-apk smoke "$APK" --session peter-probe --shot "artifacts/probe-$name.png" "$@" \
    > "logs/probe-$name-20261227.log" 2>&1
  echo "rc=$? log=logs/probe-$name-20261227.log"
  grep -aE 'PeterProbe|classification|smoke|hierarchy|RESUMED' "logs/probe-$name-20261227.log" | head -40
  ./bin/peter-vm linux-apk stop --session peter-probe >/dev/null 2>&1
  sleep 5
}
run_case gms-default --extra=--location --extra=London
run_case gms-none --extra=--play-services --extra=none
run_case gms-outdated --extra=--play-services --extra=outdated
run_case net-offline --extra=--network --extra=offline
run_case webview-none --extra=--webview --extra=none
echo "ALL DONE $(date +%H:%M:%S)"
