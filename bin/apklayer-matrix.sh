#!/bin/bash
# apklayer G1 三样本首帧矩阵（准备稿，未实跑）
# 前置（待 Jamie 批准后执行）：解包/安装 deb、装缺失依赖、headless Wayland 合成器、
#   apklayer setup 下载 runtime bundle (x86_64 663MB, sha256 校验)
# 门禁：可用内存 >=800MB 才跑；只喂可信样本；峰值 RSS 采样
set -u
cd "$(dirname "$0")/.."
AVAIL=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
echo "avail=${AVAIL}MB"
[ "$AVAIL" -ge 800 ] || { echo "GATE: avail<800MB, skip"; exit 125; }
command -v apklayer >/dev/null || { echo "apklayer not installed"; exit 127; }
ADB=runtime/android-sdk/platform-tools/adb
mkdir -p logs artifacts
# headless 合成器（二选一，待实测）：sway headless 或 weston headless-backend
#   WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 sway &
#   weston --backend=headless --socket=wayland-peter &
# export WAYLAND_DISPLAY=wayland-1 (按合成器实际 socket)
apklayer adb on || true
for spec in \
  "hello testapp/build/peter-hello.apk com.peter.hello" \
  "nerdcalci artifacts/external/nerdcalci-4.9.8.apk com.darkempire78.opencalculator" \
  "fossify artifacts/external/batch/fossify-gallery-1.14.3.apk org.fossify.gallery" ; do
  set -- $spec; name=$1; apk=$2; pkg=$3
  echo "== $name $apk"
  /usr/bin/time -v timeout 300 apklayer install "$apk" \
    >"logs/apklayer-$name-$(date +%Y%m%d-%H%M).log" 2>&1; echo "install rc=$?"
  # 首帧判据：adb screencap 非黑 + 峰值 RSS<800MB 列第三引擎，>1.2GB 降观望
  timeout 60 "$ADB" exec-out screencap -p > "artifacts/apklayer-$name-$(date +%Y%m%d).png" || true
  ls -l "artifacts/apklayer-$name-$(date +%Y%m%d).png" 2>/dev/null
done
echo "done; 判据见 ACCEL-RESEARCH.md G1"
