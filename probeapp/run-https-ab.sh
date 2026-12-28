#!/bin/bash
# HTTPS egress A/B (2026-12-27): props mode died
# RuntimeException:NoSuchElementException. Test the simulator's own
# plumbing instead: relay (sandbox proxy relay + *_proxy upstream)
# vs http-proxy (--http-proxy <egress>), same probe APK, which now
# logs proxy-props/proxy-selector/https stack frames.
# Self-gating like run-probes.sh: avail>=800MB, no QEMU, re-check
# per case; a Balloon refill stops cleanly as INFRA.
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
run_mode() {
  mode=$1
  WAIT_SECS=${CASE_WAIT_SECS:-600} wait_gate || { echo "SKIP $mode INFRA"; return 125; }
  echo "=== HTTPS-AB mode=$mode $(date +%H:%M:%S) avail=$(avail_mb)MB"
  PETER_LINUX_PROXY_MODE=$mode ./bin/peter-vm linux-apk smoke "$APK" \
    --session peter-probe --shot "artifacts/probe-https-$mode.png" \
    --extra=--location --extra=London \
    > "logs/probe-https-$mode-20261227.log" 2>&1
  echo "rc=$? log=logs/probe-https-$mode-20261227.log"
  grep -aE 'PeterProbe: (dns|http|https|proxy)' "logs/probe-https-$mode-20261227.log" | head -30
  ./bin/peter-vm linux-apk stop --session peter-probe >/dev/null 2>&1
  sleep 5
}
# Optional arg: single mode (relay|http-proxy|props); default relay then http-proxy.
if [ $# -ge 1 ]; then
  run_mode "$1"
else
  run_mode relay
  run_mode http-proxy
fi
echo "ALL DONE $(date +%H:%M:%S) avail=$(avail_mb)MB"
