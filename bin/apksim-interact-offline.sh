#!/bin/bash
# apksim 断网+交互: interact 客户端与 apksim 实例同进 unshare -Urn
# 隔离 netns, control 端口走 ns 内 loopback, 宿主连不上、外网不可达.
# 此前 APKSIM_BWRAP_NET=none 只能首帧/截图无人值守, 交互必须共享
# 网络 (限可信样本); 本包装让不可信 APK 也能断网脚本化交互深测.
# 用法同 apksim-interact.py: apksim-interact-offline.sh <name> <apk> '<cmd>'...
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export APKSIM_BWRAP_NET=none
# 已在本脚本的 netns 内, 令 apksim-bwrap 不再二次 unshare,
# 直接继承隔离 netns (其 NET=none 分支也跳过代理/truststore 注入).
export APKSIM_BWRAP_NETNS=1
exec unshare -Urn sh -c 'ip link set lo up; exec python3 "$@"' _ \
  "$ROOT/bin/apksim-interact.py" "$@"
