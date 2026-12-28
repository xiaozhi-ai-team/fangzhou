# 第二条线：Linux 直接安装/运行 APK（不跑完整 Android 虚拟机）

2026-12-27 实测。结论先行：**通了**。选 android-simulator
（Robolectric 单进程模拟器），hello APK 在 Linux 宿主上直接
加载、启动、渲染、截图、UI 树、日志全通；热启动 16 秒，
运行内存约 600MB（三个 JVM 合计 RSS），对比 TCG 虚拟机
冷启 212–900s+、RSS 约 2.1–2.7GB，是数量级差距。
定位：快速预筛层；真系统行为最终验证仍回虚拟机线。

## 选型：为什么先测 android-simulator 不是 apksim

- apksim（aglose/apksim，Apache-2.0）：Linux 只有 Docker 镜像
  运行方式，源码构建要求 Apple Silicon Mac。本机无
  docker/podman，解包镜像 rootfs 直接跑未经验证且镜像约
  565MB，成本高。暂缓；且 android-simulator 发布包内含
  lib-apksim 组件，两者技术同源。
- android-simulator（yschimke/android-simulator，Apache-2.0）：
  GitHub release 有 tar.gz + 官方 .sha256，Java 21 本机已有，
  无 docker 依赖。选它先测。
- ATL（Android Translation Layer）：standalone ART + bionic
  桥 + GTK/Wayland 映射，构建依赖一大串 dev 包（gtk4/
  vulkan/wayland/webkitgtk），本机 apt/代理未知；兼容性
  实验性，随机 app 常缺实现；需图形栈，headless 截图路径
  未验证。收益与单进程模拟器重叠、成本更高，本机排最后
  兜底，D2 已通则不投入。

## 安装（可复现，不跑任何 install.sh / curl|bash）

全部落在 `runtime/linux-apk/`，官方源 + 哈希校验：

1. android-simulator v1.31.0 tar.gz（388MB）：
   `https://github.com/yschimke/android-simulator/releases/download/v1.31.0/android-simulator-1.31.0.tar.gz`
   官方 `.tar.gz.sha256` 校验 OK。解包得
   `android-simulator-1.31.0/bin/android-simulator`
   （标准 Gradle 启动脚本，已审阅）。
2. SDK platform android-36：模拟器需要 SDK platform 的
   android.jar，本机原只有 android-30，会导致 shadow 引用
   `android.app.appfunctions.AppFunctionManager` 缺类。
   从 `https://dl.google.com/android/repository/platform-36_r02.zip`
   （66MB）直下解到 `runtime/android-sdk/platforms/android-36/`。
3. Robolectric android-all：首启会从 Maven 下载约 200MB，
   但本机 Java 不走带认证的代理（SSL/隧道认证失败，curl
   可以）。改预下载到本地离线目录：Google 的 Maven Central
   镜像 `maven-central.storage-download.googleapis.com` 下
   `org/robolectric/android-all-instrumented/16-robolectric-13921718-2-i7/`
   的 jar（220MB）+ `.sha512` 校验 OK，放
   `runtime/linux-apk/robolectric-deps/`，启动时设
   `COMPOSE_PREVIEW_ROBOLECTRIC_DEPS_DIR` 指向它即离线运行。
   （API 35 的 jar 也下过，但 SDK 35 启动同样缺
   AppFunctionManager 类——该 shadow 需 API 36+，故用
   `--sdk 36`。默认 SDK 37 未测。）

运行环境变量：

```bash
export JAVA_HOME=$PWD/runtime/java
export ANDROID_HOME=$PWD/runtime/android-sdk
export COMPOSE_PREVIEW_ROBOLECTRIC_DEPS_DIR=$PWD/runtime/linux-apk/robolectric-deps
SIM=runtime/linux-apk/android-simulator-1.31.0/bin/android-simulator
$SIM start --session peter-hello --sdk 36 testapp/build/peter-hello.apk
$SIM cmd --session peter-hello hierarchy --flat
$SIM cmd --session peter-hello screenshot --path artifacts/hello-linux-apk.png
$SIM logs --session peter-hello
$SIM stop --session peter-hello
$SIM --blockers <apk>   # 静态报该 APK 用了哪些模拟不了的东西
```

## 实测证据（2026-12-27，宿主可用内存 0.5–1.9GB 波动期）

- 冷启动（首次，含 dex 转 jar 1.0s、类加载）：start 命令
  3m01s 后返回失败（session 守护进程实际还在跑），约
  3m45s 时 session ready。启动分解：jvm 240ms、sandbox
  543ms、application 8.4s、firstActivity 215.7s、total
  224.9s。慢在内存压力下从 220MB android-all jar 冷加载
  类（主线程 CPU 仅约 6.7s，其余等 I/O/换页）。日志
  `logs/linux-apk-cold.log`。
- 热启动（缓存已热）：start 全程 **16.1s** 返回 ok；
  分解 jvm 1.2s、sandbox 1.4s、application 7.5s、
  firstActivity 2.8s、total 12.9s。日志
  `logs/linux-apk-warm.log`。
- UI 树：`hierarchy --flat` 0.63s，含 TextView
  "Peter VM OK" 与标题 "PeterHello"，bounds 正常。
- 截图：`screenshot` 0.61–0.64s，540×960 PNG 12KB，
  真渲染非黑（`artifacts/hello-linux-apk.png`，画面为
  PeterHello 标题 + Peter VM OK）。
- 日志：`I/PeterHello: onCreate done, VM smoke OK`。
- 内存：运行期三个 JVM RSS 合计约 550–600MB（主进程
  约 383MB + session 守护约 142MB + CLI 约 74MB）；
  stop 后全部退出，宿主可用恢复。
- `--blockers` 对 hello APK 返回 `blockers: []`。

## 边界（不夸大）

- 系统服务是 Robolectric shadows 替身，不是真 Android：
  通过 ≠ 真机/真模拟器通过。渲染、WebView、硬件行为与
  真机有差。
- 无 GMS/Play Services 真服务（有插件替身模块，未实测）；
  强 GMS、完整性校验类 APK 仍要回虚拟机线且未必行。
- native 库须有桌面/x86_64 构建；arm64-only native APK
  在这层跑不了（`--blockers` 可预检），回虚拟机翻译层。
- SDK 只能 33+，实测 36 可用、35 缺类起不来；老 APK
  在新 API 上跑，行为差异要留意。
- 冷启动在内存紧时可达数分钟（类冷加载），热缓存后
  16s；预筛层应保持 session 常驻或预热，别每次冷起。
- 首次安装需预下载约 1.2GB 资产（tar.gz 388MB + 解包
  388MB + android-all 220MB + platform-36 66MB），磁盘
  充足可接受。

## 与虚拟机线分工（双层架构）

1. 静态预筛：`peter-vm inspect`（已落地）读 ABI/GMS/
   minSdk，决定走哪层；`--blockers` 二次确认。
2. 快速层（本线）：纯 Java/Kotlin、含 x86_64 库、无强
   GMS 的普通 APK 先在这里秒级跑逻辑/UI/截图/日志，
   大部分普通 APK 到此为止。
3. 真模拟器层（QEMU TCG 线）：需要真系统行为、arm64
   翻译、GMS、或快速层跑不了/结果可疑时，才上虚拟机
   最终验证，接受分钟级启动。

## 下一步

1. ~~真实应用冒烟~~ 已实测（2026-12-27 10:43 轮）：自带
   Clock（com.android.deskclock，Compose+ x86_64 native）
   常驻 session 异包换包 14.7s，launch/hierarchy/tap
   Timers/截图非黑全通，主进程约391MB<500MB，**判定升
   默认预筛层**。外部下载真实 APK 已实测（2026-12-27 11:13 轮）：
   F-Droid NerdCalci 4.9.8 常驻异包换包约90s（update 30s 超时
   误报、轮询 hierarchy 节点变化判定，已落地 reuse-update-polled），
   首页/截图1364色/tap 进 Scratchpad 全通，主进程约422MB。
2. ~~把快速层接进 wrapper~~ 已落地并实跑通过
   （2026-12-27 08:43 轮）：`peter-vm linux-apk
   doctor/blockers/start/cmd/logs/stop/smoke`（环境变量自动
   注入，start/smoke 带可用≥800MB 门禁）。smoke 全链路
   223s 通过：Balloon 压力下 start 内部180s ready 超时是
   常态（onCreate 类加载换页约3.5分钟，16.1s 热启只在内存
   宽松时成立），smoke 已加轮询 hierarchy 兜底（最多240s）
   + 截图<4096B 黑屏重试。日志
   `logs/linux-apk-smoke-warm-20261227.log`。
3. ~~session 常驻~~ 已实测（2026-12-27 10:13 轮）：首包
   smoke --keep 18.5s、第二包 smoke --reuse --keep **8.9s**
   （同包、转换缓存命中），常驻三 JVM RSS 约555MB，测完
   stop 释放（09:43 轮落地）：`smoke --keep` 不 stop，下一包
   `smoke --reuse --keep` 在 session ready 时用
   `cmd {"cmd":"update","apk":...,"keepData":false}` 换包
   （新 simulator JVM + 转换缓存命中，源码 docs/SIMULATOR.md
   "Restart and update"），未 ready 回退普通 start。
   `--standby` 明确不用：多一个约400MB 空闲 JVM，本机
   Balloon 下不划算；`--pool` 只服务 instrumented tests。
   无 session 时 reuse 回退+800MB 门禁已实测
   （logs/linux-apk-reuse-gate-20261227.log）。
4. SDK 37：android-all 已预下载校验（2026-12-27 12:13 轮，
   Android 17 / 17-robolectric-16653203-i7，248.9MB，
   sha512 OK，版本映射经 DefaultSdkProvider 字节码核实）；
   官方仓库无 platform-37（最高 36），待可用≥800MB 窗口
   `linux-apk smoke --sdk 37` 实测能否借用 platform-36。
   及 GMS 插件替身对含 GMS 的普通 APK 的实际表现。
5. apksim 仅当需要其 Espresso/UiAutomator 完整支持且
   docker 路线可解时再评估；ATL 兜底不投入。

## 批量真实 APK 冒烟（2026-12-27 下午，线二主力轮）

新增一键命令 `peter-vm linux-apk batch [--tap-center] app1.apk ...`：
常驻 session 逐个换包（首包 start、其余 reuse update），每包记录
rc/耗时/截图字节/tap/前后可用内存，JSON 报告默认
`logs/linux-apk-batch-report.json`，单包失败不中断整批，收尾自动 stop。

样本（F-Droid 官方 repo 直下，inspect 预筛全含 x86_64）：
K-9 Mail 26.1（邮件）、F-Droid 2.0.3（应用商店，targetSdk 37）、
AntennaPod 3.13.0（播客）、NewPipe 0.29.3（视频）、
Fossify Gallery 1.14.3（相册，37MB native 重）。
另备 Signal 8.39.5（官网 updates.signal.org，官方 sha256
2a5d2bc8…67117b 校验一致，113MB universal，含 GMS/FCM 依赖）
作 GMS 替身样本。

首轮 batch（sdk36，与线一 QEMU 验证并行抢内存，可用 870→125MB）：
**2/5 成功**。K-9 163.8s 成功（首包含 dex 转换 114s，截图 50KB，
UI 树完整）；NewPipe 164.7s 成功（转换 128s，截图 63KB）。
F-Droid/AntennaPod/Fossify 失败，分类均为**内存压力超时**而非
GMS/native/SDK 兼容：reuse 的 hierarchy 轮询命令自身 30s 超时，
240s 轮询窗口被超时吃光（新包 dex 转换本身约 2 分钟）。
已修复：轮询上限 240→480s；tap 参数格式修正为 `tap --x --y`
（首轮 tap 格式错误 tap_ok=false，非应用问题）。
日志 `logs/linux-apk-batch-20261227.log`，报告
`logs/linux-apk-batch-20261227.json`，截图 `artifacts/batch/`。

教训：双线并行时线一 QEMU（RSS 约 2.1GB）会把线二可用内存压到
100-300MB，batch 成功率大跌；批量预筛应避开线一 boot 窗口，
或先等可用 ≥800MB 且无 QEMU 再跑。失败三包 + Signal GMS +
sdk37（F-Droid targetSdk 37）待内存窗口重试。

## 能力盘点 + tmpfs 内存回收（2026-12-27 17:43 轮，离线实测）

- v1.31.0 发布包内含（lib-simulator/）：gms-auth/location/maps/
  ads/cast/nearby/pay/scanner/home/utilities、play-billing/
  play-core、firebase(+emulator/messaging/telemetry)、
  health-connect、wear/wearable、car、xr、glasses、mlkit-genai、
  splash-screen 插件 jar——GMS 替身不是缺失，是未验证；
  Signal/AntennaPod batch 结果即第一批证据。
- 另含 lib-flutter/libflutter.so、lib-bionic（bionic libc/EGL/
  GLES/aaudio 等 .so）、lib-elfloader/linux-x86_64、lib-filament、
  lib-apksim + lib-apksim-plugins（inspect/play-services）：
  native/Flutter 路径已有底座，待探针验证，不必先引 apksim。
- WebView：只有 simulator-chromium jar，宿主无 chromium/
  chrome-headless-shell 二进制，`--webview chromium` 大概率
  需下载浏览器或空白，待窗口验证，暂不投入。
- **tmpfs 吃 RAM 实锤并已修**：Robolectric 原生资产 205MB
  （fonts 160MB+icu 28MB+libandroid_runtime 16MB）解压在
  /tmp（512MB tmpfs），等于占 RAM。已搬到
  runtime/linux-apk/robolectric-nativeruntime-assets 并在
  /tmp 留软链，可用内存 234→474MB（+240MB），shared
  255→51MB。bin/peter-vm 新增 ensure_native_assets_on_disk()：
  linux-apk start/smoke/batch/blockers 前自动确保软链
  （重启丢链自愈；session 运行中不搬文件），doctor 报告
  native_assets 状态。待 batch4 session 实跑确认软链路径
  下资产加载正常（若 Robolectric 重建目录则回退 tmpfs，
  需再想办法）。

## apksim 补充引擎 spike（2026-12-27 17:47 轮，路线图 P1）

无 docker 解包直跑**离线验证通过**：官方
ghcr.io/aglose/apksim:latest（0.108.0）amd64 镜像经 OCI
registry API 逐层下载（16 层约860MB），manifest/config/
每层 sha256 全校验，解包 rootfs 1.4GB 于
`runtime/apksim-spike/rootfs`（JDK24+Mesa EGL/GLES+
WebKitGTK 依赖+apksim.jar/AOT cache+instrument/drive/
snapshot 脚本），未跑 install 脚本，layer 缓存已删。

宿主 bwrap 0.9.0 + userns 可用，封装 `bin/apksim-bwrap`
（rootfs 只读、work 目录 bind /work、APKSIM_BWRAP_NET=none
断网沙箱）：`--version` → apksim 0.108.0；
`compat --json peter-hello.apk` → verdict supported。

启动实测待可用≥800MB 且无线二 session 窗口：
`bin/apksim-bwrap --shot /work/hello.png
--exit-after-first-frame /work/peter-hello.apk`（APK 放
runtime/apksim-spike/work-bind/），再验 x86_64 native/
WebView/Flutter 与仪器测试。双路由：纯 Java/GMS 类走
android-simulator 常驻，native/WebView/Flutter/仪器走
apksim 单发，arm64-only 回虚拟机。

## x86_64 .so 提取替换流程（2026-12-27 18:00 轮，离线沉淀）

用途：拿到 arm64-only APK / base split 时，若能找到同版本
universal 包或 split_config.x86_64.apk，把 x86_64 .so 注入
base 重打包，喂单进程直跑层预筛，免走模拟器 ARM 翻译。

样本现状：现有 7 个外部包全是四 ABI universal（132 个 .so
条目，ELF 机型全对、各 ABI 文件名集合对称），无 arm64-only
与 split 样本；盘点明细 logs/so-inventory-20261227.json。

工具 bin/so-extract.py（流式、纯离线）：

```bash
bin/so-extract.py inventory app.apk...            # ABI/.so/hash 盘点
bin/so-extract.py extract donor.apk --out-dir so/ # 提取 x86_64 .so
bin/so-extract.py merge --base arm64only.apk --donor universal.apk \
    --out merged.apk --report report.json [--strip-other-abis] [--sign-debug]
# donor 也可换 --split-dir splits/ 或 --so-dir so/
```

对齐校验：aapt2 比对 package/versionCode/versionName、
ELF e_machine 与目录一致性、arm↔x86_64 .so 文件名集合
diff；不对齐默认拒绝（rc2，--allow-mismatch 放行记报告）。
同名 .so 大小/hash 记入报告，合并后逐个 hash 复核 donor。

重打包与签名：.so 以 stored 写入 + zipalign -p 4 页对齐
（mmap 直载）；原签名（v1 文件剥离、v2/v3 签名块随 zip
重写消失）必然失效，产出 unsigned APK，apksigner verify
实测失败（原包通过）。直跑引擎验签情况：
android-simulator 1.31.0 的 ApkSigners 类有 readOrUnsigned
与内置 "Android Simulator Unsigned APK" 伪证书，只读证书
供 PackageManager 身份、不做密码学验签（字节码实证）；
apksim 未查。两者都待内存窗口用合并包实跑确认。需装
模拟器/真机时 --sign-debug 以 testapp debug.keystore 重签
（验签可过、身份≠原包，过不了完整性校验与升级安装）。

实测（Fossify 合成件）：arm64-only（12 个 arm64 .so）
inspect 判 emulator-translation ✓；注入 donor 12 个
x86_64 .so → 24.65MB、hash 12/12 对齐、zipalign -c OK、
inspect 复验 prescreen-then-emulator ✓；split-dir 来源 +
剥其他 ABI → 18.37MB x86_64-only ✓；错配 donor 被拒 ✓。
~~已知缺陷：split 包单独喂 inspect 误判 prescreen~~
已修（2026-12-27 18:43 轮）：inspect 新增 split_name/
is_split（split 属性或 dex=0），判 split-not-standalone，
合成 split + hello/Fossify 回归实测通过
（logs/inspect-split-guard-20261227.log）。

bionic 加载层边界：lib-bionic 15 个 x86_64 .so 共 404KB
（libc.so 50KB、libandroid.so 65KB、libEGL/libGLESv2/v3/
libaaudio/liblog/libjnigraphics/libbionicloader 等，多个
15KB 为桩）；lib-elfloader/linux-x86_64/libelfloader.so
326KB（另有 macos-arm64 dylib 505KB 本机无用）。即
x86_64 Android .so 的加载底座存在，但真实 native 库
（conscrypt/sqlite/jxl 等）能否 dlopen+JNI 跑通未实测，
合并包 smoke 是下一步探针。

## 转译隔离 spike：Digitalis / apklayer / droiduin（2026-12-27 18:00 轮，离线审阅）

结论：**droiduin 的 arm64 bridge（=Digitalis 二进制分发）
排队第一做最小宿主探针；apklayer 排队第二；Digitalis
源码构建淘汰。** 资产存 `runtime/translator-spike/`
（dl/ 三件官方资产 sha256 全 OK + 解包目录 +
hello-arm64/ 最小 arm64 .so）。

| | apklayer v0.5.28 | droiduin v0.4.3 | Digitalis |
|---|---|---|---|
| License/活跃 | AGPL-3.0，2026-12-27 发版，5022 commits | Apache-2.0，2938 commits，19 releases | Apache-2.0，android16/17 双分支 |
| 原理 | LineageOS24 gsi_arm64 真 native 库（SF/HWUI）经 bionic_translation + JVM android-all/Robolectric + 自研用户态 binder | dex→JVM 字节码 + 自研 android.* 框架（API35）+ Rust 运行时 + 快照启动 | AOSP Berberis 开源 arm64→x86_64 后端（上游只有 RISC-V，Google 闭源版在 google_apis 镜像） |
| arm64 翻译 | Berberis 三档（optimizing/lite/interpret），armeabi-v7a 走 Dynarmic | 实验性、默认关，Hub 下载 Berberis 组件 | 本体即后端：Interpreter+Lite+optimizing，proxy 库转发 libc/EGL/GLES/Vulkan/aaudio 等 |
| binder/root | 用户态 binder 默认，无 root/无内核模块；kernel binderfs 可选 | 无 root/无内核模块/无系统镜像；每 app sandbox（userns/AppArmor） | 随 AOSP 镜像，无独立运行器 |
| GMS | microG（登录/推送/license）或 GApps setup（账号设置未通） | microG 部分（账号/登录/推送/定位/license），无 Billing/Integrity | 默认无 GMS；可选从自有 SDK 镜像提取 Core GMS 构建 gms 产品 |
| 资产 | deb 26MiB（解包80MB，CLI 直跑 ✓）+ runtime bundle 632MiB（>500MB 未下）/ Flatpak 471MiB | deb 98MiB（解包313MB，自带 JRE25）+ arm64 bridge 4.1MiB（解包34MB） | 无 release；repo sync 全 AOSP 树构建，或 docker 二进制 bundle |
| 硬依赖 | JDK25、Wayland（X11 靠 12to11）、GBM/EGL、PipeWire、GStreamer | Wayland 桌面（硬性）、PipeWire、EGL；容器内 sandbox 起不来 | 全 AOSP 构建机 + emulator（示例 -memory 6144） |
| 本机卡点 | bundle 未下 + 无 Wayland/无 /dev/dri + JDK25 需借 droiduin 的 + 多进程内存未测（估 ≥600MB） | ldd 缺 libpipewire（EGL 可借 apksim rootfs Mesa）+ 无 Wayland | 无 KVM、有效内存约1.7GB，全树构建不可能 |

关键实测：

- apklayer deb 解包后 CLI 直跑 `--version` →
  0.5.28-1~noble1（converterAbi 17），ldd 无缺失；
  类似 apksim 的 deb 解包+bwrap 路线在 CLI 层成立，
  但完整运行还差 662MB runtime bundle + Wayland
  合成器（cage/weston 未装）+ ≥800MB 内存窗口。
- droiduin arm64 bridge 的 MANIFEST 实锤是
  Digitalis binary distribution
  （android17-2026-11-23，API37）：libberberis_arm64.so
  15MB x86_64、ldd 只需 glibc/libm、12001 导出符号；
  14 个 proxy 库 + arm64 guest 系统库齐全。
  这是绕开 AOSP 全树构建拿到 Digitalis 的正道。
- 最小 hello arm64 .so：clang 23
  `--target=aarch64-linux-android21 -nostdlib`
  交叉编译 3.5KB，未定义符号 strlen/
  __android_log_print 在 guest libc/liblog 与
  proxy 中均覆盖。工具链现成，缺宿主集成代码。
- 内存线索：三者均无官方 RSS 数字；droiduin 有
  ≤8GB 低内存模式（后台进程分页出约60% RSS）、
  空闲零常驻；apklayer 是 JVM+SF+服务多进程，
  按 android-simulator 约600MB 量级估；Digitalis
  随 emulator 6144MB 示例直接出局。

下一步（单条）：可用≥800MB 窗口写最小宿主探针，
dlopen libberberis_arm64.so 经 NativeBridgeItf
加载 hello-arm64/libpeterhello.so 调 peter_add
（纯 CPU，无 Wayland/GPU/binder）；通则评估缝进
线二作 arm64-only native 隔离层。apklayer 等
cage headless Wayland + bundle 下载窗口再测。

## Berberis arm64 探针实跑（2026-12-27 18:13 轮）

上轮排队第一的 droiduin+Digitalis bridge 最小宿主探针
已实跑成功：接口用 deb 内自带 `jni_bridge.h` 的
`droiduin_bridge_*` C API，bwrap 把 bridge/system
只读 bind 到 /system。探针在
`runtime/translator-spike/probe/`（berberis-probe.c +
run-probe.sh）：bridge_init 0.24–0.46s、load 0.003s、
arm64 peter_add(20,22)=47、JNI 签名调用+guest
liblog 回调宿主均 PASS，峰值 RSS 73MB、全程约0.5s；
真实包 arm64 .so（androidx.graphics.path、brotlidec
+依赖、conscrypt_jni 2.1MB）load 全 PASS。
日志 logs/berberis-probe-20261227-1813.log 与
logs/berberis-probe-real-20261227-1813.log。
arm64-only native 隔离翻译层路线成立，待测真实
JNI_OnLoad/RegisterNatives 后缝进线二路由。

## 错峰批测与引擎边界（2026-12-27 18:xx）

窗口打开（可用1874MB、无QEMU）后错峰实测：Fossify Gallery
131.6s 成功（截图17KB、tap✓）；F-Droid 2.0.3 `--sdk 37`
285.5s 成功（android-all 17 借 platform-36 可行，SDK37
打通）；AntennaPod 第二次死于 Wear datalayer 协议错位
（simulator退出），含Wear包判转线一；Signal 死于
`ClassNotFoundException: org.conscrypt.ConscryptSignal`
（Application.onCreate 安全Provider初始化，GMS替身未被
触发，GMS边界仍待换样本验证）。真实样本累计 **4/6**，
失败均为引擎边界非内存。batch 报告每包带 classification
（PASS/INFRA/NO_FIRST_FRAME/APP_CRASH_OR_ENGINE）；
插件盘点34个jar存档 logs/linux-apk-plugins-inventory-20261227.txt
（gms-*/firebase/chromium/wear/play-* 齐全，探针待点亮）。

## Berberis 真实 JNI 探针 + inspect 预检（2026-12-27 18:33 轮）

- 真实纯函数 PASS：Fossify arm64 `libbrotlidec.so`
  BrotliDecoderDecompress 解压已知数据 r=1/outlen=60/
  内容正确，0.002s，RSS 73.1MB（shorty 指针须用 L，
  P 报 Failed to convert Dalvik char）。
- JNI_OnLoad PASS：自编 arm64 libpeteronload.so，
  plain 版与 GetEnv 版均返回 0x10006；guest 经假
  JavaVM vtable 回调宿主 GetEnv 成功（version 参数
  被清零，回调本身通）。
- 真实 JNI_OnLoad 边界：AntennaPod libconscrypt_jni
  OnLoad 调 GetEnv 后访问 JNIEnv vtable 0x30
  (FindClass) 段错误——真 OnLoad 需借线二 JVM 的真
  JNIEnv，假 VM 不够。
- 预检工具 `bin/berberis-probe <apk|.so>`：逐个
  load arm64 库出 JSON。Fossify 12 库 8 PASS，
  4 失败均缺 libjnigraphics/libandroid（guest 系统
  树里有文件但 linker 命名空间不可达，同目录拷贝
  也不行，待 ld.config/namespace 修复）。
- inspect 路由更新：arm64-only →
  berberis-precheck-then-emulator。
- 日志 logs/berberis-probe-real2-20261227-1833.log、
  logs/berberis-probe-conscrypt-onload-20261227.log、
  logs/berberis-precheck-fossify-20261227.log。

## GMS探针包就绪（2026-12-27 18:51轮，INFRA待窗口）

自研 `probeapp/build/peter-probe.apk`（官方 play-services
base/location/maps/auth，无 Conscrypt/Wear 依赖）覆盖
availability→fused定位→地图→登录降级 + WebView/网络/权限/HTTPS，
结果打 PeterProbe 日志。blockers=[]。wrapper 新增 `--extra`
透传 simulator 基线开关（--play-services/--location/--network/
--webview）。5 case 序列 `bash probeapp/run-probes.sh`，
本轮可用265–564MB未过800门禁未盲启，分类 INFRA。

## Berberis host-stub：NDK 依赖 arm64 库 load 打通（2026-12-27 18:55 轮）

真因纠正：依赖 libjnigraphics/libandroid 的 arm64 库 load 失败
不是 guest 命名空间问题（strace 实锤 guest linker 在 app 目录与
/system/lib64/arm64 均能找到库），而是 Berberis proxy 加载器在
宿主侧 dlopen 同名 x86_64 NDK 库（宿主无 libjnigraphics.so 等
实现）失败 abort。/data 路径、全系统库闭包拷贝、LD_LIBRARY_PATH
变体均无效。

解法：探针 host_symbol 回调（PETER_HOST_STUB=1，bin/berberis-probe
默认开）对宿主缺失符号返回零 stub 并记录，glibc 真符号
（malloc/expf/environ）走真实现。结果：Fossify 12/12（此前
8/12）、Signal 12/12、AntennaPod 1/1 load-ok，RSS 约73MB；
brotli 真实调用回归 PASS。JSON 新增 host_stub_libs/count：
libandroid 473 + libjnigraphics 24 符号面被 stub。

边界：stub NDK 函数真实调用只返回 0，load 通≠功能通；真
JNI_OnLoad 仍需 JVM 真 JNIEnv。下一步：inspect 路由接预检分级，
或给 jnigraphics（24 符号）写最小宿主 shim。

## Berberis 预检分级 + inspect 路由（2026-12-27 19:07 轮）

`bin/berberis-probe` 逐库分级 A-pure-compute（stub 仅 glibc 面，
可真跑）/ B-ndk-stubbed（NDK 面 stub、仅 load 通）/
C-load-fail，整体取最差档并给 route_hint；
`bin/peter-vm inspect --berberis <apk>` 一条命令附分级并细化
arm64-only 路由（不覆盖 split/Wear/Conscrypt 等优先判定）。
实测 Fossify 12 库 4.5s = B（A8+B4），合成 arm64-only 版路由
细化正确，libbrotlidec 单库 = A。单 .so 模式已修 sibling
依赖误判 C。下一步离线项：jnigraphics 最小宿主 shim。

## GMS 探针 5 case 实跑（2026-12-27 19:22 轮）

窗口可用1974MB开跑，5 case 全 rc=0：gms-default
236.1s（首包转换）、gms-none 15.6s、net-offline
15.2s（热跑）、gms-outdated 223.6s、webview-none
227.4s（后两者 Balloon 回涨压可用至150–500MB）。
GMS 替身实锤：fused client 创建、Maps init+ready、
--location London 注入 51.5074,-0.1278、
--play-services none/outdated 分别给 ApiException
1/2（降级路径可区分）；offline 给 network=null+
UnknownHost；权限 granted；WebView loadData 通
（none 下仍通，不区分 provider）。
未通：availability/signin NoClassDefFound
（androidx Fragment/ActivityResultLauncher、AuthProxy，
探针打包缺依赖待补）；默认 fused-last
SecurityException（调用时序/权限传播）；在线 HTTPS
SSLException:Unsupported SSL message（真网络出口
待查）。结论：prescreen-gms-then-emulator 路由成立
——GMS 定位/地图/降级可在直跑层测，登录/真 HTTPS
仍须线一兜底。日志 logs/probe-*-20261227.log。

## GMS 探针依赖闭包补齐（2026-12-27 19:38 轮，离线）

19:22 实跑的 gms-availability/signin NoClassDefFound 真因是探针
只打包了 6 个直依赖 AAR、没带传递闭包。新增
`probeapp/fetch-deps.py` 递归解析官方 POM（Google Maven +
Maven Central、SHA-1 校验、最高版本胜），闭包 40 个构件入
libs/；fused-last 改授权后调用；网络探针拆 dns/http/https。
重编 APK 2.36MB，dexdump 确认 Fragment/AuthProxy/
ActivityResultLauncher 已入 dex，blockers=[]。窗口未开未实跑，
点亮与否待 ≥800MB 窗口 run-probes.sh 验证。
并行实跑补证（gms-default2）：availability=0(SUCCESS)、
signin client=true、授权后 fused 定位 51.5074,-0.1278 全通；
dns 返回 198.18.x.x 假 IP、http=-1、https SSL 拦截——真网络
出口卡宿主代理层，非替身问题。

## jnigraphics 宿主 shim + 分级细化（2026-12-27 19:53 轮，离线）

真实导入面只有 AndroidBitmap_getInfo/lockPixels/unlockPixels
3 符号（readelf 实锤，24 为 proxy 枚举面）。旧零 stub 返回 0
= SUCCESS 假成功，lockPixels 调用方会写未初始化像素指针；
新 shim 返回 -1 (BAD_PARAMETER) 并清出参，调用方走错误路径。
自编 arm64 探针 A/B：旧 bits=0 FAIL、新 bits=31 PASS
（出参写回通），brotli 回归 PASS。`bin/berberis-probe` 新增
B-ndk-shimmed 档，分级改按直接 NEEDED + 导入符号交叉验证
（传递枚举/NEEDED-零导入不再污染）：Fossify A8+B-shimmed3+
B-stubbed1（gif 真用 ANativeWindow+GL）。真像素仍需 JVM
Bitmap+真 JNIEnv；guest JNIEnv 目前 as-is 透传宿主。

## GMS 探针剩余 case 回归 + ANativeWindow shim（2026-12-27 20:07 轮）

新探针包剩余 4 case 全 rc=0：gms-none 247s（availability=1/
ApiException 1）、gms-outdated 231s（2/2）、net-offline 20s
热跑（UnknownHost 全拆通）、webview-none 231s。5 case 回归
闭环；在线 https 仍 NoSuchElementException（代理 shadow 待查）。
门禁 pgrep 自匹配 bug 已修（括号正则）。

ANativeWindow 5 符号错误码 shim 落地（lock 假成功→-22+清
Buffer），A/B bits 1→31 PASS；分级改按符号验证后 Fossify
A8+B-shimmed4，gif 升 B-shimmed。真 Surface/像素仍需 JVM
真 JNIEnv，shim 只保证安全降级不假成功。

## HTTPS 出口三模式 A/B 准备（2026-12-27 20:28 轮，离线）

静态定位：无 ShadowHttpURLConnection，网络经 simulator 自带
NetworkGate（GatedProxySelector/GatedSocketImpl/CleartextGate/
TrustGate）+ host 侧 ProxyRelay/UpstreamProxy，默认
sandbox-network=proxy 走 shell 中继，官方另有 --http-proxy。
JAVA_TOOL_OPTIONS 注入 https.proxyHost 疑与中继打架（纯 JVM
同参数 select 正常）。探针新增 proxy-props/proxy-selector/
https-noproxy/https-explicit/10 帧堆栈并重编（2.36MB）；
wrapper 新增 PETER_LINUX_PROXY_MODE=props（默认）|relay|
http-proxy；A/B 脚本 probeapp/run-https-ab.sh 自门禁待
≥800MB 窗口实跑定论。真 HTTPS 在此之前仍走线一。

## NDK 导入面全审计 + get* shim + libz 真跑（2026-12-27 20:38 轮，离线）

`bin/ndk-import-audit.py` 审计 7 真实样本全部 arm64 库：
已 shim 面之外只剩 ANativeWindow_getWidth/Height/Format
（K-9/Signal surface_util）、libz 组、glTexImage2D/Sub。
get* shim 返 -22（零 stub 假尺寸），A/B bits 255 vs 1。
libz 无 proxy、guest 整库翻译真跑：deflate/inflate 往返
bits=127 PASS（crc 与 Python 一致），非 stub 假成功；
宿主 libz 转发仅兜底。预检回归 K-9 A2+B-shimmed2、
Signal A10+B-shimmed2、Fossify A8+B-shimmed4，样本内
无 B-ndk-stubbed 残留。日志 logs/ndk-import-audit-20261227-2038.log、
logs/berberis-libz-windowget-20261227-2038.log。

## 线二真 HTTPS 打通（2026-12-27 20:52 轮）

HTTPS A/B 实跑（relay/http-proxy）+ 宿主纯 JVM 复现同堆栈，
根因不在 simulator：Java 直连 TCP 被宿主网络策略拦截并回
明文横幅（直连=SSLException、CONNECT=doTunneling
NoSuchElement）；Java 双栈 IPv6 源地址连 IPv4 出口代理
同样被拦。修复两件套缝入 `bin/peter-vm linux_env` 全模式：
`-Djava.net.preferIPv4Stack=true` + trustStore（JDK cacerts
+ Hatch Sandbox Egress CA，代理 MITM TLS，ensure_egress_
truststore 自建）。探针 props 模式实跑 http=200、https=200、
https-explicit=200（noproxy 直连仍被拦，预期内），截图
60KB 非黑。线二真网络出口闭环，默认 props 模式保留；
日志 logs/probe-https-*-20261227.log。

## apksim hello 首帧真启动（2026-12-27 20:52 轮追加）

avail 约972MB 实跑 `--shot --exit-after-first-frame
peter-hello.apk`：先修两卡点——bwrap --unshare-net 的
loopback 配置无权限失败（自编 APK 改共享网络，不可信
APK 断网沙箱待另解）；/opt/apksim/work 只读、tmp/<pid>
建不了（bin/apksim-bwrap 加 .apksim-tmp/.apksim-cache
磁盘 bind 覆盖 tmp/cache，jar/AOT 保持只读）。修复后
first-frame 3370ms、总 3.8s、exit 0，截图 822x1782
20KB 真出图。apksim 从 compat 判定升级为真启动验证；
下一步 x86_64 native/WebView 真实样本 + 内存峰值。
日志 logs/apksim-hello-20261227.log，截图
artifacts/apksim-hello-20261227.png。

## EGL/GLES 真转发宿主 Mesa（2026-12-27 21:07 轮，离线）

glTexImage2D 去向：guest libGLESv2 为 Berberis proxy，宿主
libdroiduin_ndk_forward.so slot 表经 ProxyHostSymbol 回调
填充，未填充 assert 中止；零 stub 时上传静默丢弃。缝合
apksim rootfs Mesa 25.2.8 surfaceless llvmpipe 转发
libEGL/GLESv1/v2/v3（berberis-probe.c，PETER_NO_MESA_REAL
可 A/B；run-probe.sh 绑 /mesa-lib + glvnd env）。guest
arm64 探针 EGL 建上下文+TexImage/Sub+FBO 回读 aabbccff
bits=255 PASS（0.144s、RSS 117.5MB），关转发 bits=0。
离屏 GLES 真通；真 Surface 呈现仍待 JVM 真 JNIEnv。
日志 logs/berberis-gles-mesa-20261227.log。

## apksim 真实样本首帧矩阵首批（2026-12-27 21:22 轮）

avail 约1938MB 实跑三样本（--shot --exit-after-first-frame）：
NerdCalci 4.9.8 first-frame 2451ms/热跑1688ms；Fossify
Gallery 1.14.3（37MB/12 x86_64 库）2415ms、峰值 RSS 258MB、
截图真 UI；peter-probe 4121ms、RSS 348MB。对比 simulator
hello 51.6s/PSS~486MB，apksim 首帧快约20倍且更省内存，
快速预筛层默认候选切换 apksim，simulator 留 GMS/深测。
未验：native 实际调用、交互、WebView 内容、断网沙箱。
日志 logs/apksim-*-20261227.log，截图 artifacts/apksim-
{nerdcalci,fossify}-20261227.png。

## apksim 首帧矩阵补齐 6/7（2026-12-27 21:52 轮）

`bin/apksim-matrix.py` 逐样本门禁/限时/峰值RSS/JSON。冷跑：
K-9 7540ms/379MB、NewPipe 8042ms/314MB（libsqliteJni 真加载）、
F-Droid 10568ms/377MB、AntennaPod 7372ms/279MB（simulator 死于
Wear datalayer，apksim 通），截图均非黑；Signal 118MB native
四库真加载后死于 getSelf()/WebRTC SimVideoDecoderFactory 缺
构造器 exit10（比 simulator 的 Conscrypt 死点远）。累计 7 样本
6/7 首帧通，每样本总约10–13s；K-9 热跑 5163ms/283MB。
快速预筛默认 apksim，simulator 留 GMS/深测，Signal 类归线一。
日志 logs/apksim-matrix-20261227b.json 及 apksim-*-20261227b.log。

## apksim 交互/权限应答打通（2026-12-27 22:46 轮）

`bin/apksim-interact.py` 经 `--control` 通道脚本化驱动：
NerdCalci tap-text 开 scratchpad + type "7+8" → nodes 结果
text="15"（总7.3s）；Fossify `permission allow` 三项媒体权限
全授、F-Droid `permission deny` 拒通知权限，日志均确认且
UI/截图非黑（各约6.5s）。单命令回复 ≤0.11s。预筛层可做
交互深测与 UI 树断言；滑动/WebView 交互/断网沙箱未验。
证据 logs/apksim-interact-*.{log,json}、artifacts/apksim-interact-*.png。

## apksim 断网沙箱打通（2026-12-27 22:53 轮）

不可信 APK 断网此前卡在 bwrap --unshare-net 拉不起 loopback
（宿主无 CAP_NET_ADMIN，Failed RTM_NEWADDR，本轮复现）。
换路：`unshare -Urn` 用户+网络命名空间内 `ip link set lo up`
后进 bwrap（继承隔离 netns），缝入 `bin/apksim-bwrap`：
`APKSIM_BWRAP_NET=none` 自动走此路。实锤：ns 内连
1.1.1.1:443/8.8.8.8:53 均 Network unreachable、DNS 失败；
NerdCalci 断网首帧 2045ms、F-Droid（联网型）断网首帧
2100ms 均 exit 0、截图 822x1782 非黑，共享网络模式回归
--version 正常。边界：断网时 --control 端口宿主连不上，
仅适合首帧/截图无人值守；交互深测仍共享网络（可信样本）。
日志 logs/apksim-offline-20261227-2253.log、
logs/apksim-offline-nerdcalci-20261227-2253.log，截图
artifacts/apksim-offline-{nerdcalci,fdroid}-20261227.png。

## apksim 滑动+长按打通（2026-12-27 23:27 轮）

control 命令面：`swipe x1 y1 x2 y2 [ms]`、`drag`、
`touch down/up`（长按=down 保持约900ms）。空页面对照
AntennaPod 欢迎页/F-Droid 离线页 swipe 后截图 md5 不变
（无内容可滚）；AntennaPod Settings 长列表两次 swipe 后
列表上移、搜索框折叠、底部露出 About，截图三连 md5
各异，总8.6s。长按 More options 弹出 tooltip，总5.2s。
交互面至此：tap/type/back/权限 allow-deny/swipe/drag/
长按全通；未验仅 WebView 内容交互与断网+交互。
日志 logs/apksim-interact-antennapod-{more-swipe,longpress}-20261227-*.json。

## apksim WebView 内容交互打通（2026-12-27 23:41 轮）

probeapp WebView 页加大按钮 WEBTAP（onclick 改 DOM 为
WEBTAP-OK+绿底、JS 桥打 log），重编后 apksim-interact 实跑
总9.0s：tap-text 命中网页按钮 (411,1171)（无障碍树暴露
DOM），点后截图标题 WEBTAP-OK、背景变绿，JS 真执行。
本地 loadData 页已验；远程 URL 页未验。证据
logs/apksim-interact-probe-webview-20261227-2340.json、
artifacts/apksim-webview-{before,after}-20261227.png。

## apksim 真网络 + 远程 WebView 页打通（2026-12-28 00:33 轮）

远程 WebView 样本排队项实跑，连续挖出三层根因并修复：
① rootfs `/etc/resolv.conf` 是空文件，apksim 内 DNS 全死
（UnknownHostException）；`bin/apksim-bwrap` 改 bind 宿主
resolv.conf。② bwrap 用户命名空间内直连 TCP 被宿主策略拦截，
连出口代理的 CONNECT 都回 "Other TCP connections is turned
off" 横幅（NetProbe 实锤，IPv4 源也一样；宿主 JVM 同 CONNECT
=200，回环连宿主监听通）。解法：新 `bin/apksim-relay.py`
宿主回环中继（127.0.0.1:18766，wrapper 自动拉起/复用）管道
转发到出口代理，apksim 内 Java 代理 props 与 *_proxy env
全指向中继。③ 出口 MITM CA 已轮换（指纹变化），旧
truststore https PKIX signature-check 失败（宿主+bwrap 同
败）；从 SSL_CERT_FILE bundle 重抽 CA、重建 truststore，
`ensure_egress_truststore` 改 CA 比 store 新则重建，wrapper
同步 CA bundle bind。结果 apksim 内探针：dns 通、http=200、
**https=200**（noproxy 直连仍被拦，预期内）。
WebView 原生网络栈不吃 Java 代理 props/*_proxy env，
androidx.webkit ProxyController 在 apksim 内不存在（反射
实锤 ClassNotFound），直连 loadUrl 撞横幅
ERR_SSL_PROTOCOL_ERROR。换应用层路：探针
shouldInterceptRequest 拦截远程 URL、Java HTTPS 抓取后喂
WebView 渲染——intercept=200，DOM 实锤
`webview-remote="Example Domain|This domain is for use in
documentation..."`，截图真出远程页。边界：远程内容渲染通，
WebView 原生栈直连仍不通（靠 intercept 的 app 可测，
裸 loadUrl 的 app 远程页仍会失败，归线一/simulator）。
断网模式回归：NerdCalci 首帧 1669ms exit 0（wrapper 网络
注入在 none 模式跳过）。证据
logs/apksim-interact-probe-webview-remote6-20261228-*.json、
artifacts/apksim-webview-remote6-20261228.png、
logs/apksim-relay.log。

## apksim 断网+交互桥接落地（2026-12-28 00:47 轮，管路实测）

此前断网（APKSIM_BWRAP_NET=none）时 --control 端口在隔离
netns 内、宿主连不上，只能首帧/截图无人值守，交互深测必须
共享网络（限可信样本）。新 `bin/apksim-interact-offline.sh`：
interact 客户端与 apksim 实例同进 `unshare -Urn` 隔离 netns
（设 APKSIM_BWRAP_NET=none + APKSIM_BWRAP_NETNS=1 令
apksim-bwrap 不再二次 unshare、直接继承该 netns，代理/
truststore 注入在 none 模式本就跳过），control 走 ns 内
loopback。管路实测（不拉 apksim 本体）：ns 内 loopback 服务
pong、连 1.1.1.1:443 Network unreachable、宿主连 ns 内端口
ConnectionRefused——隔离与可达性双向实锤，证据
logs/apksim-offline-interact-bridge-20261228-0047.log。
本轮进门可用 805→约500MB（并发轮次抢内存），未过线二
800MB 门禁，真 apksim 断网交互（NerdCalci tap/type 断言）
排队等窗口，命令即把 apksim-interact.py 换成本包装。

## apksim 断网+交互真跑双样本过（2026-12-28 01:51 轮）

可用 1228MB（过线二 800MB、未过线一 1500MB），用
`bin/apksim-interact-offline.sh` 真跑排队项：
- NerdCalci 4.9.8：tap 开 Scratchpad + type "9*6" →
  nodes text="54"，总 7.3s rc0，截图 822x1782/866 色/
  25468B。证据 logs/apksim-interact-nerdcalci-offline-
  calc-20261228-0150.{log,json}、artifacts/apksim-offline-
  nerdcalci-calc-20261228.png。
- F-Droid 2.0.3（联网型）：permission deny + swipe + nodes
  全通，总 8.0s rc0，avail 1145→1144MB；app 自身显示
  "You're offline. Connect to the Internet to start."——
  隔离在 app 层实锤，不只是管路层。截图 48558B，证据
  logs/apksim-interact-fdroid-offline-20261228-0151.{log,json}、
  artifacts/apksim-offline-fdroid-20261228.png。
判定：断网+交互深测正式可用，不可信 APK 不必再共享网络
做脚本化交互；线二交互面（tap/type/权限/swipe/长按/
WebView/断网）至此全覆盖。剩余线二排队：F-Droid 在线
刷新真网络样本。线一下一步不变：窗口≥1500MB 复测新
launch（am start 跨 incarnation），过→mem-path 设默认。

## F-Droid 在线刷新根因：apksim 默认 wifi off（2026-12-28 02:43 轮）

在线两跑（等75s、tap Fetch repositories 后等60s）F-Droid
始终 "You're offline"，截图与断网逐字节相同；代理 relay
props 已注入。根因是 apksim 的 ConnectivityManager
getActiveNetwork() 返 null（探针 network=active=null，
同轮 https=200），联网型 app 在发请求前被自身离线门禁
挡下。apksim 有 `--wifi on|off` / `--cellular on|off`
开关（launch-options.tsv，非法值实测确认取值），默认
wifi off。apksim-interact.py 已加 APKSIM_EXTRA_ARGS
透传；下一 ≥800MB 窗口跑
`APKSIM_EXTRA_ARGS='--wifi on'` F-Droid 在线刷新验证。
路由含义：apksim 测联网型 app 默认必须带 --wifi on，
否则会把"引擎没报网络"误判成 app 离线行为。

**2026-12-28 03:13 轮修正（实测推翻上行）**：`--wifi on`
F-Droid 仍 You're offline，探针仍 active=null；只有
`--cellular on` 给 active=0/CELLULAR/VALIDATED，F-Droid
随即过离线门禁（变 mobile data 提示）。路由改为：
联网型 app 带 `--cellular on`，wifi 开关不建
activeNetwork。同轮发现 egress CA 会轮换（指纹
DA58…→1D36…），旧 truststore 使 https 全挂 PKIX
signature check failed、F-Droid Fetch 服务秒停；
bin/apksim-bwrap 已接 bin/refresh-egress-truststore.py
启动前自愈刷新，探针 https=200 已恢复。F-Droid
cellular+CA修复在线刷新待 ≥800MB 窗口真跑。

**2026-12-28 03:43 轮真跑全通**：F-Droid `--cellular on`
+ CA 自愈，总145.8s rc0，avail1732→1365MB；Fetch 后
30s "Fetching app repositories…"，90s Discover 首页
27 文本节点（New apps/Recently updated/Most downloaded/
Categories 及真实应用名），135s 稳定，截图284650B。
证据 logs/apksim-interact-fdroid-online-cafix-20261228-
0343.{log,json}。判定：线二联网型 app 深测正式可用，
标准跑法 `APKSIM_EXTRA_ARGS='--cellular on'`。

## F-Droid 安装内流程首探：数据持久化+首启弹窗（2026-12-28 04:13 轮）

`--cellular on`+APKSIM_TIMEOUT=420（interact 新增环境变量，
默认180）实跑193.3s rc0，avail853→712MB。Fetch 按钮
not found、直接 Discover 首页：仓库同步数据跨进程持久化
（.apksim-cache 954MB），二跑免90s同步。tap 首卡进详情被
"What are Anti-Features?" 首启弹窗（Got it）挡住，
Install/Download not found，下载/安装未测到。跑后可用
约700MB 未回800MB门禁；下一窗口跳 Fetch、tap-text
"Got it" 后 Install 续跑（完整命令见 STATUS 04:13 条）。
证据 logs/apksim-interact-fdroid-install-flow-20261228-0414.json。

## Berberis 真 JNIEnv 借用（2026-12-28 05:xx）

独立 JVM 探针（runtime/translator-spike/jni-probe/，DESIGN.md）
实测：真 JavaVM 下 guest JNI_OnLoad bits=63 全通、回调通、
宿主跳板重注册后 nativeAdd=47 端到端 PASS。两缺口及通用解
（宿主 JNIEnv 代理）：RegisterNatives 须改写 guest fnPtr 为
jni_function 跳板；FindClass 只见 boot loader，须改走 app
ClassLoader（Conscrypt 288 方法注册卡此）。缝 simulator：
-agentpath 提前 reserve 代码窗 + sigaction 链 + 传 app loader。

## arm64 自动启用（2026-12-28 缝合，离线验证过）

arm64 在场且无 x86/x86_64 的 APK 跑 `peter-vm linux-apk
smoke|start|batch` 时自动启用 Berberis bridge（预提取
arm64 .so、agentpath+props+elf.dir、补丁 jar 换入/恢复、
bwrap /system），`--arm64-bridge off` 可关、`on` 强制；
`linux-apk arm64-plan APK` 离线出计划。常驻 session 跨
arm64 边界强制 stop 重开。真跑复验待 ≥800MB 窗口：
arm64app 先行，AntennaPod arm64only 分级判据见 STATUS
2026-12-28 08:12 条。
