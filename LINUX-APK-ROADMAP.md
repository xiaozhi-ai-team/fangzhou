# Linux 直接装 APK 完善路线图（GitHub 研究第三轮，2026-12-27）

现状：android-simulator v1.31.0 / Robolectric 直跑已通
hello/Clock/NerdCalci，常驻换包 9–15s，内存 400–600MB，
SDK 36。用户授权大投入把这套搞完善。
核心判断：**不是从零补，而是点亮已有能力 + 双引擎路由
+ 工程化**。GMS/WebView/相机/定位/网络/权限替身大概率
已在 v1.31.0 内，只是未验证；arm64 native 有开源新路
（Digitalis/apklayer）；apksim 解包可补 native/WebView/
Flutter/仪器测试。

## P0 立刻投入（收益确定、难度低-中）

### 1. 基线能力点亮验证（先测已有，再谈补）
- 做：`--help`/`info`/`plugins`/`controls`/`errors`/
  `serviceStubs` 存档，与 main 文档对表，标出
  “文档有、本机无”。
- GMS 探针：availability → fused location → maps →
  auth → `--play-services none/outdated` 降级分支。
  内置插件已覆盖 gms-auth/location/maps/ads/cast/
  nearby/pay/scanner/blockstore + play-billing/core +
  firebase + health-connect；可用性报告 SUCCESS。
- WebView：确认宿主 Chromium/`chrome-headless-shell`，
  `--webview chromium` 真引擎测 loadUrl/JS bridge/
  shouldOverrideUrlLoading/Cookie。无 Chromium 则空白。
- 相机/定位/网络/权限四件套：QR 图片注入扫码、
  location route 回放、network offline/captive+HAR
  replay、permissions ask 全分支。
- 来源：https://github.com/yschimke/android-simulator
  https://github.com/yschimke/android-simulator/raw/refs/heads/main/docs/SIMULATOR.md
- 预期：GMS/WebView/相机类普通 APK 从“未验证”变
  “主路径可测”。难度低。验证：探针 APK 逐项触发。

### 2. 失败分类 + 证据包 + 只重试非确定性类
- 分类：INFRA（重试）/ ENGINE_UNSUPPORTED（换引擎）/
  APP_CRASH / NO_FIRST_FRAME / TEST_ASSERT /
  FLAKE / NETWORK。只重试非确定性类，预算封顶。
- 每失败一份 bundle：截图/UI树/logcat/线程转储/
  退出码/引擎与 APK 哈希/阶段耗时。对齐 apksim
  `--bundles` 格式。
- 预检 compat：manifest/ABI/native 清单/GMS 特征，
  不过直接分类不浪费启动。参考 apksim `compat --json`。
- 来源：https://apksim.dev/dev/instrumented-tests/
- 预期：批量时止损无效重跑，成功率可量化。难度中。

### 3. GMS 替身补全（插件 + shadow 双面）
- 审计 android-simulator `gms-*`/`firebase*` 已覆盖面，
  按目标 app 实际调用补插件（ServiceLoader SPI，
  `--plugin` 加载，不 fork）。
- Robolectric `shadows-play-services` 骗可用性检查；
  假签名（PackageManager 本是 shadow，一行假数据）；
  FCM 假 token + 本地注入 RemoteMessage（不覆盖真投递）。
- 不做：整包移植 microG（无 binder 封顶）、
  Play Integrity/支付/DRM（服务端判定，原理无解）。
- 来源：https://github.com/yschimke/android-simulator/issues/822
  https://github.com/microg/android_packages_apps_GmsCore/wiki/Implementation-Status
- 难度中。验证：GMS 探针逐 API 触发记录断点。

### 4. x86_64 .so 提取替换 + 开源库宿主重编 + JNI 桩
- 盘点目标 APK 的 lib/<abi>/*.so：AAB/universal/
  Chromebook 版常有 x86_64 split 可提取替换（版本须
  与 Java 层对齐）；开源库（Filament/Rive/SQLite/
  MMKV 等）宿主重编，参考 host-natives 机制；
  锦上添花型 native 用 shadow 桩返回无害默认值。
- 注意 bionic .so 不能被 glibc JVM 直接 dlopen，
  依赖模拟器 ELF loader/bionic route，先验加载层。
- 来源：https://github.com/yschimke/android-simulator
  https://apksim.dev/dev/limitations/
- 难度低-中，收益最确定。验证：JNI_OnLoad+核心路径。

### 5. JVM 调优 A/B 矩阵
- 固定 20 APK × 3 轮，指标换包 p50/p95、PSS、
  CPU 秒、成功率。逐项开关：C1-only
  (`-XX:TieredStopAtLevel=1`)、SerialGC vs G1
  (+PeriodicGC 归还内存)、堆封顶 512-768m、
  `--max-heap`、`--standby`（换包 7-11s→4-6s，
  代价约 400MB，本机内存紧慎开）、AppCDS/AOT cache
  训练（启动预计 -10%~-25% 整体）。
- 清理 Robolectric native-runtime /tmp 解压残留
  （每次约 203MB 不清理，吃磁盘伪装失败）。
- 来源：https://robolectric.org/configuring/
  https://github.com/yschimke/compose-ai-tools/issues/3281
- 目标：换包 9-15s → 7-11s，PSS 压到 450MB 以下
  以便开 2 并行。难度低-中。

## P1 补充引擎（兼容性跃升）

### 6. apksim 解包 rootfs + bwrap 直跑（双引擎路由）
- 无 docker：crane export/skopeo 拆 OCI 镜像扁平
  rootfs，bwrap 沙箱直跑（必须自带隔离跑不可信 APK）。
  补：真 x86_64 native .so、Mesa GLES、WebKitGTK
  WebView、Flutter/RN、Espresso/UiAutomator runner、
  standby 预热、AOT cache。内存约 523-545MB/会话。
- 与现有引擎互补：apksim 补 native/WebView/Flutter/
  仪器测试；现有保留多 API/GMS 插件/常驻换包。
  按 APK 特征路由。
- 来源：https://github.com/aglose/apksim
  https://apksim.dev/dev/linux-docker/
- 难度中。验证：10 APK 语料双引擎同表对比
  冷/热首帧、PSS、成功率。

### 7. arm64 native：apklayer 试跑 + Digitalis spike
- apklayer：用户态 binder + Berberis/Digitalis 翻译
  arm64 native + microG 可选，amd64 deb/Flatpak，
  无 root/内核模块。最值得试的 arm64 补位。
- Digitalis（开源 Berberis ARM64 后端）经 Droiduin
  式 glibc/JVM 桥：唯一证明能在 OpenJDK 进程内跑
  arm64 .so 的开源转译。先静态比对目标 .so 导入
  符号与 proxy 覆盖率，过线再 JNI_OnLoad 最小样本。
  隔离 spike，不直接并主线。仅 64 位。
- 不做：搬 libndk_translation/libhoudini 进 JVM
  （无 ART/NativeBridge 落点 + 专有授权）、
  Box64/FEX（方向反）。
- 来源：https://github.com/erfanoabdi/apklayer
  https://github.com/DigitalisX64/digitalis
  https://github.com/allenguarnes/droiduin
- 难度中（apklayer）/高（Digitalis）。收益上限最高：
  打开 arm64-only 天花板。

### 8. Google droidsim 兼容性对照
- Android CLI 隐藏功能，桌面 ART 跑 Android 17，
  x86_64 Linux，约 0.5GB 内存，安装最简单。
  未正式发布、闭源、接口随时变，只作对照不押注。
- 来源：https://mobile.androidauthority.com/apksim-run-android-apps-on-mac-without-emulator-3746024/
- 难度低。

## P2 工程化与长尾

### 9. Session 池 + 内容寻址缓存 + 数据模板
- 1 活跃 + 1 standby 预热（内存账：1.7GB 总量，
  会话 PSS 400-600MB）；池大小按 PSS p95 动态算。
- 缓存 key=APK sha256+引擎版本+API，存翻译产物/
  资源/native 解压，LRU 上限；框架层 mmap 共享；
  app 数据目录 CoW 模板克隆。
- 进程级分片并行，不在同一 JVM 内并行 Robolectric。
- 目标热换包个位数秒。难度中。

### 10. 传感器缺口补 shadow
- 手机端传感器是真短板：未见通用注入命令。
  先探针列传感器+监听，试 `--adb` gRPC sensor 通道；
  缺失则自定义插件补 SensorManager shadow
  （Robolectric ShadowSensorManager 有测试 API）。
- 来源：https://robolectric.org/extending/
- 难度中。

### 11. SDK 37 实测 + 兼容性档案
- android-all 17 已预下载校验，待窗口
  `linux-apk smoke --sdk 37` 验借用 platform-36。
- 每新 APK 固定记录 blockers/errors/serviceStubs，
  建“可直跑/需插件/转模拟器”三分法档案。
- 统一验收语料 ≥20 APK（纯Java/Compose/native
  x86_64/native arm64-only/WebView/Flutter/GMS），
  每引擎记首帧 p50/p95、PSS、CPU秒、成功率、
  失败类别分布。

## 观望/淘汰
- ATL：依赖链重、headless 非一等公民、兼容面窄，
  排 apksim/apklayer 后。https://shiraz.foo/compare/
- Innkeeper（完整 AOSP 用户态 binder）：内存大概率
  压爆 1.7GB。Shiraz/PenguDroid AppImage 备选。
- Waydroid/Anbox/redroid/Lepton：binder 内核硬门槛，
  本机无新招，整体放弃。
- microG 整包、houdini/ndk-translation 搬运、
  Box64/FEX：见上，明确不做。

## 推进顺序
1. 基线点亮（GMS/WebView/相机/定位/网络/权限探针）
2. 失败分类+证据包+预检
3. GMS 插件补全 + .so 盘点替换
4. JVM A/B 调优
5. apksim rootfs 双引擎对照
6. apklayer arm64 试跑 / Digitalis spike
7. session 池+缓存、传感器 shadow、SDK37
