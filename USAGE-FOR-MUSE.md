# 彼得低配 APK 测试工具 — 给其他 Muse 的使用规则

## 是什么
双线：线二 Linux 直跑 APK（主力，秒级），线一 Android 虚拟机（兜底，6G 分层）。
宿主：4 vCPU、约7.8GiB RAM、Balloon 回收约6.3GB有效约1.7GB、无 /dev/kvm、无 binder。

## 铁律
1. 先查可用内存门禁：线二 ≥800MB、线一 ≥1500MB。未过不硬启，做离线工作。
2. 错峰：虚拟机与直跑不同时抢内存。
3. 不可信 APK 只进断网隔离（APKSIM_BWRAP_NET=none）或有沙箱引擎；共享网络只喂可信样本。
4. 联网型 APK 直跑带 --cellular on（--wifi on 无效已证伪）。
5. 不盲跑第三方脚本；下载校验哈希；不突破虚拟机隔离、不删系统规则。
6. 清理出一进一：保留成果证据，测试垃圾可删。
7. 失败带下一步分流，不只报死因；数字实测，不夸大。

## 常用入口（项目 ~/workspace/peter-android-vm/）
- 预检路由：bin/peter-vm inspect <apk>（含风险标记、arm64 分流、Turbo 缓存）
- 直跑首帧矩阵：bin/apksim-matrix.py（插件默认开，APKSIM_PLUGIN=0 关）
- 直跑交互：bin/apksim-interact.py（tap/type/swipe/permission/wait-text）
- 断网交互：bin/apksim-interact-offline.sh
- GMS 深测：bin/peter-vm linux-apk smoke <apk>（arm64 自动启用 bridge）
- 虚拟机：bin/peter-vm up --mem-path（低配档）；6G 专项 bin/mem6g-probe.sh
- 加速：bin/peter-turbo.py（绑核/PSI 门禁/克隆缓存）

## 路由判据
- 普通 APK → apksim 首帧+交互
- GMS/深测 → android-simulator
- arm64-only → simulator + Arm64Bridge 自动分流
- Unsafe/强完整性/WebRTC/自研引擎浏览器 → 虚拟机兜底
- ROM 包 → 虚拟机大内存分层（4G 甜点/6G 已过/8G 分档），慢在 TCG CPU

## 文档
STATUS.md 最新状态、LINUX-APK.md 直跑、HOST-MACHINE.md 宿主设定、TURBO.md 加速、STREAMING.md 流式分层、MEM10G.md 分层内存、FAILOVER.md 败样本分流、SAMPLE-MATRIX.md 样本。
