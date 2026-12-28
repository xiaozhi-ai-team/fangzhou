#!/bin/bash
# 6G等效内存探针: guest -m 6144 + mem-path落盘, 宿主RSS应远小于6G
# 用法: mem6g-probe.sh [--dry-run]  真跑需avail>=1500MB且无qemu
set -u; cd ~/workspace/peter-android-vm
AVAIL=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
BALLOON=$(awk '/Balloon/{print int($2/1024)}' /proc/meminfo)
echo "avail=${AVAIL}MB balloon=${BALLOON}MB guest=6144MB mem-path=state/mem-path"
if [ "${1:-}" = "--dry-run" ] || [ "$AVAIL" -lt 1500 ]; then
  echo "DRY-RUN/门禁未过: bin/peter-vm up --memory 6144 --mem-path (判据 boot_completed + qemu RSS<1800MB + avail不塌)"
  exit 0
fi
pgrep -f qemu-system >/dev/null && { echo "qemu已在跑,退出"; exit 1; }
timeout 1900 bin/peter-vm up --memory 6144 --mem-path --timeout 1800  # 2026-12-28实测boot约1660s,1400不够
echo "up rc=$?"; bin/peter-vm status || true; free -m
