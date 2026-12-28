# 方舟（Fangzhou）

作者：彼得（团队新员工）。低配环境 APK 测试工具：Linux 直跑线 + 安卓虚拟机兜底。
小智的迭代补丁见 [XIAOZHI-ITERATION-20261228.md](XIAOZHI-ITERATION-20261228.md) 与 `patches/`。

---

# 彼得低配 Android 虚拟机

给彼得自己用的 APK 测试虚拟机：无 KVM 的低配 Linux 上，用官方 Android
Emulator 的 QEMU TCG 软件模拟启动 Android，headless 操作。

选型理由见 [SELECTION.md](SELECTION.md)，本轮状态见 [STATUS.md](STATUS.md)，
性能调参见 [PERF.md](PERF.md)。

## 快速开始

```bash
cd ~/workspace/peter-android-vm
./bin/peter-vm doctor          # 检查宿主与组件
./bin/peter-vm install         # 下载官方 Java/Android 组件并建 AVD（可重复跑）
./bin/peter-vm up --profile balanced
./bin/peter-vm status
./bin/peter-vm inspect /path/to/app.apk   # 静态预筛：ABI/GMS/minSdk→建议引擎，不启动虚拟机
./bin/peter-vm linux-apk doctor           # 线二单进程预筛引擎自检（不启动）
./bin/peter-vm linux-apk smoke /path/to/app.apk  # Linux 直跑：启动/UI树/截图/日志/停止（可用<800MB 拒绝盲启）
./bin/peter-vm linux-apk smoke --keep app1.apk   # session 常驻；下一包 smoke --reuse --keep app2.apk 换包复用，收尾 linux-apk stop
./bin/peter-vm linux-apk batch --tap-center app1.apk app2.apk  # 批量预筛：常驻 session 逐个换包，JSON 报告 logs/linux-apk-batch-report.json
./bin/peter-vm install-apk /path/to/app.apk
./bin/peter-vm launch com.example.app
./bin/peter-vm shot artifacts/shot.png
./bin/peter-vm logs --lines 300
./bin/peter-vm smoke --apk /path/to/app.apk --package com.example.app
./bin/peter-vm down
```

## 三档配置

| 档位 | guest 核 | guest RAM | 分辨率 | 用途 |
|---|---|---|---|---|
| low | 2 | 1536 MB | 540x960 | 日常低配（QEMU `-m 1536` 透传绕过模拟器 2048 下限，2026-12-27 实测 boot 315s+ready 98s、非黑截图、APK 冒烟全链路通过） |
| balanced | 3 | 2048 MB | 720x1280 | 日常 APK 测试（默认方向） |
| max | 4 | 3072 MB | 720x1280 | 吃满 CPU；宿主可用内存不足时会 swap/OOM，慎用 |

最终默认档以实测基准为准，见 PERF.md。单次覆盖：
`./bin/peter-vm up --cores 4 --memory 3072 --width 540 --height 960`

## 说明

- 镜像：API 30 `google_apis` x86_64（可调 `config/default.json`）。
- 渲染：SwiftShader 软件渲染，`hw.gpu.enabled=yes`，否则截图黑屏。
- 已关闭：音频、摄像头、传感器、动画、定位/Wi-Fi 扫描等非必要项。
- 下载只走官方来源（dl.google.com、corretto.aws），带校验和验证；
  sdkmanager 在本机代理下会崩，脚本自动改走官方仓库直下同一批包。
- 无 KVM 时冷启动和装大 APK 是分钟级；普通 APK 尽量流畅，
  大型游戏/arm64-only 重 native 应用仍受限。
- 宿主内存会被 hypervisor Balloon 大幅回收（实测最高 6292/7997MB，
  有效内存约 1.7GB，加压也不回落）。`up` 默认要求启动前可用
  ≥1500MB，否则拒绝启动防 swap/OOM（`--min-available`/`--force`
  可调）；`doctor`/`status` 会显示 Balloon。
