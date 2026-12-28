# 选型结论（2026-12-26 实测宿主）

宿主：Linux x86_64，4 vCPU，约 7.8 GiB RAM（可用常在 1.1–1.5 GiB），约 149 GiB 磁盘；
无 `/dev/kvm`，无 vmx/svm 标志，无 `/dev/binder*`、`/dev/ashmem`；
初始无 qemu/docker/podman/adb/java，有 python3/gcc/git。

## 结论

**底子：Google 官方 Android Emulator（内部是 QEMU 的 fork）+ API 30
`google_apis` x86_64 镜像，QEMU TCG 软件模拟（`-accel off`）+ SwiftShader
软件渲染，headless。** 我们自己写 `bin/peter-vm` 封装，不盲跑第三方 bootstrap，
不反编译任何东西——开源/官方组件直接用源码与官方二进制、靠配置定制。

为什么适合本机：

- 不需要 KVM、binder、docker，本机缺的它都不依赖。
- x86_64 guest 与宿主同架构，TCG 只做动态翻译，不做跨架构全模拟。
- API 30 是低配甜点：比 33/35 轻，`google_apis` 带 Google Play 服务，
  且该版本通常带 ARM native 翻译层（装好后以 `ro.product.cpu.abilist` 实测为准）。
- `default` 镜像更小、无 Google 服务；`aosp_atd` 更快但禁用硬件渲染、
  截图容易黑屏，只适合 install/logcat 快速模式，不作默认。

## 对比

| 方案 | 本机可行性 | 说明 | 许可证 |
|---|---|---|---|
| Android Emulator（QEMU fork）+ TCG | ✅ 采用 | 官方模拟器，adb/截图/logcat 齐全；无 KVM 时冷启动以分钟计 | SDK 受 Android SDK License Agreement 约束；QEMU 本体以 GPL-2.0 为主 |
| QEMU 官方版 + Android-x86/Bliss | ❌ 不划算 | ISO 安装偏 GUI，图形假设 KVM/virgl，TCG 下渲染与安装都痛苦；Android-x86 基本停更 | QEMU GPL-2.0；Bliss GPLv3/商业双许可证 |
| redroid | ❌ 缺 binder | Android 跑在特权容器里共享宿主内核，需要 binder_linux/ashmem + docker，本机全缺 | Apache-2.0（内核模块 GPL v2） |
| Waydroid | ❌ 缺 binder | LXC 容器 + binder + Wayland，headless 很别扭 | GPL-3.0 |
| Statica（Lynxifyy/Statica-phones-skill） | ⚠️ 只借鉴 | MIT 的封装层，底层仍是 Android Emulator TCG；仓库很新、0 stars，bootstrap 会 apt 装包并下载 SDK，不盲跑；借鉴其无 KVM 调参经验（SwiftShader、关动画、低分辨率、黑屏检测） | MIT |

## 性能边界（说实话）

- 无 KVM 时 CPU 是软件翻译，冷启动、装大 APK 都是分钟级，这是物理现实。
- 优化目标是把 4 vCPU 和可用内存尽量吃满又不拖垮宿主：guest 核数/RAM/
  分辨率/TCG 参数用基准对比选，不凭感觉（见 STATUS.md 与 bench 结果）。
- 普通 APK（Java/Kotlin、轻量 native）可以做到尽量流畅可用；
  大型游戏、arm64-only 且重 native 的 APK 仍受限，不承诺所有 APK 都不卡。

## 来源

- QEMU 官方仓库：https://github.com/qemu/qemu
- Android command-line tools 下载页：https://developer.android.com/studio
- Android SDK 仓库（直下包与校验和）：https://dl.google.com/android/repository/repository2-1.xml
- redroid 文档：https://github.com/remote-android/redroid-doc
- Waydroid：https://github.com/waydroid/waydroid
- Statica：https://github.com/Lynxifyy/Statica-phones-skill
- Amazon Corretto 17/21 下载：https://docs.aws.amazon.com/corretto/latest/corretto-17-ug/downloads-list.html
