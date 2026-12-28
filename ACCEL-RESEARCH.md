# 无 KVM 加速技术研究（2026-12-27，GitHub/官方文档系统搜）

本机约束（实测）：4 vCPU、7.8GiB 但 Balloon 回收后有效内存约1.7GB、
无 `/dev/kvm`、无 vmx/svm、无 binder/ashmem；内核 7.0.0-58-generic，
`CONFIG_MODULES is not set`、`CONFIG_ANDROID_BINDER_IPC is not set`、
`CONFIG_ZRAM is not set`、THP=madvise。现方案：Emulator 37.4.5 +
API30 google_apis x86_64 + TCG thread=multi + tb-size 256/512 +
swiftshader_indirect + `-m1536`，2核/540x960。已跑通全链路一次
（boot315s），tb512 一次212s，ANR/重启循环与稳定性是主问题。

结论先行：**没有魔法。** 无 KVM 时只有两条数量级路线——
(1) 让 guest 代码原生执行（容器/UML，绕开 TCG）；
(2) 在 TCG 内减负（轻镜像、关 Vulkan、dexopt、快照、调参）。
其余都是百分之几到几十的边际优化。按下面分级排队实测。

---

## A. 值得立刻实测

### A1. UML（User-Mode Linux）+ redroid：原生执行，绕开 TCG ⭐最大潜在收益
- 来源：https://github.com/petebaker17/android-without-kvm/blob/HEAD/DETAIL.md
  （与本机几乎同构的容器：无 KVM、无 binder、CONFIG_MODULES 未开；
  作者把 binder 编进 UML 内核，redroid 15 在 UML 里原生跑）
- 原理：UML 把真实 Linux 内核编译成普通 ELF 进程，自带配置开
  `ANDROID_BINDER_IPC/BINDERFS`，Android 用户态在宿主 CPU 上原生执行，
  无指令翻译。`seccomp=on` 模式比 ptrace 快约5倍。
- 实测数据（作者，4核/16GB容器，guest 3GB）：adb 可达约 **75s**
  （seccomp=on），内核构建约2min，redroid 层约730MB，磁盘约11GB。
- 预期收益：数量级。boot 从 212–315s 有机会降到 ~1–2min 量级，
  且运行期是原生速度，ANR/重启循环的根因（TCG 慢→watchdog）大概率消失。
- 适用条件/风险：guest 单 CPU（CONFIG_SMP 开启会 panic，作者实测）；
  需自编内核（gcc 在本机可用）+ 下载 redroid 镜像层（官方
  mirror.gcr.io，须校验哈希）；内存：作者给 guest 3GB，本机有效
  ~1.7GB 是硬约束，需试 1.2–1.5GB 能否起；图形为 redroid 软件渲染，
  截图路径与现方案不同需重新验证；仓库较新、单人项目，
  **build.sh 必须逐行审阅后改写为自己的脚本，不盲跑**。
- 兼容性：与本机约束兼容（正是为此场景而生）。缝合难度：高
  （新子系统），但收益也最高。建议作为并行实验线，不动现默认。

### A2. `-feature -Vulkan` 关 guest Vulkan + 快照同配置重存
- 来源：https://developer.android.com/studio/run/emulator-troubleshooting
  （官方：含 Vulkan 的快照不受支持，关 Vulkan 用 `-feature -Vulkan`；
  Chrome/API30+ 用 Vulkan 会挡快照）
- 原理：API30 google_apis 的 Vulkan HAL（ranchu/gfxstream）在 TCG 下
  是额外负担；关掉后 GLES 走 SwiftShader，SurfaceFlinger 少一条
  软件 Vulkan 管线；同时解锁快照保存/加载（此前 ram mismatch
  是旧配置产物，同配置重存后 warm boot 才有意义）。
- 预期收益：boot/ready 更稳（少 ANR 源）、快照 warm boot 从
  冷启 212–315s 降到“恢复 RAM”量级（KVM 下 2.5–3.1s，
  TCG 下估计数十秒，须实测）。
- 风险：依赖 Vulkan 的 APK 跑不了（普通 APK 多走 GLES，可接受，
  且可做成开关）；`-feature -Vulkan` 在个别版本有崩溃报告
  （AutoMobile 37.2.12 swangle 组合），须单变量验证。
  https://auto-mobile-oss.github.io/auto-mobile/devlog/2026-10-21-android-emulator-optimization-linux-gpu/
- 缝合难度：低（一个启动参数）。**立刻测。**

### A3. google_atd / aosp_atd 轻镜像（API30）
- 来源：https://developer.android.com/studio/test/managed-devices?authuser=3
  （官方 ATD：删预装应用、关后台服务、关硬件渲染，专为自动化测试
  降 CPU/内存）；社区基准称比 google_apis 高效约40%：
  https://gist.github.com/omani/879ce1a44a55fa6c139e8acab5e178e0
- 实测数据：Statica 在 4vCPU/15GB 无 KVM 容器上 API35 aosp_atd
  冷启约2min（default 约7min），但**截图纯黑、0帧**
  （https://github.com/Lynxifyy/Statica-phones-skill）。
  本机 default 镜像已实测两次900s超时淘汰，但 ATD 比 default
  更进一步删服务，值得单独一测——尤其 google_atd（带 Google 服务
  的 ATD）可能兼顾兼容与轻量。
- 预期收益：boot 有机会砍 30–50%，ANR 源更少；代价是可能黑屏
  （只适合 install/launch/logcat 模式）或缺 GMS。
- 缝合难度：低（官方镜像直下+校验，复用现有 install 管线）。

### A4. dexopt 预编译（speed-profile）+ 关后台 dexopt 抖动
- 来源：https://developer.android.com/topic/performance/memory/guide/app-code
  ；社区数据 speed-profile 降 TTID 约30–40%，全量 speed 产物
  膨胀3倍以上、低内存机慎用：
  https://info.tukangroot.com/posts/art-compilation-custom-dexopt-profiles
- 原理：TCG 下 JIT 编译本身极贵；把系统应用与被测 APK 预先
  AOT（`cmd package compile -m speed-profile -f`），运行期少
  JIT、少 dex2oat 后台抢 CPU——后台 dexopt 正是 ANR 常见推手。
  配合 `pm.dexopt` 属性与 bg-dexopt job 时机控制。
- 预期收益：应用启动与运行期卡顿改善；boot 后沉降期更短。
  编译本身在 TCG 下很慢，只做一次并靠数据分区/快照保留。
- 缝合难度：低（已有 dexopt 子命令骨架，补 speed-profile 策略）。

### A5. 渲染模式三选一实测：swangle / lavapipe / swiftshader
- 来源：AutoMobile Linux GPU 资格矩阵（37.2.12）：swiftshader_indirect
  与 angle_indirect 均干净；angle_indirect 实际回落 lavapipe
  （ANGLE on Mesa llvmpipe）；新版软件模式为 software/swiftshader/
  lavapipe/swangle，swiftshader_indirect 已弃用但映射 swiftshader。
  simee 称 lavapipe 在 KVM 下每帧 CPU 约降三分之二，无 KVM 时
  省下的 CPU 直接还给 guest：
  https://github.com/auto-mobile-oss/simee/issues/4701
- 原理：渲染器与 guest 抢同一批宿主核；谁每帧吃 CPU 少，
  guest 就快多少。本机 swiftshader 直连已淘汰（截图73s），
  但 swangle（ANGLE→SwiftShader Vulkan）与 lavapipe 未测。
- 预期收益：截图/UI 耗时与帧率改善，幅度待测（百分之几到几十）。
- 缝合难度：低（`-gpu` 参数单变量）。

---

## B. 值得排队

### B1. simee（auto-mobile-oss）软件模式：打过补丁的 QEMU TCG
- 来源：https://github.com/auto-mobile-oss/simee （Apache-2.0，19 stars，
  活跃）；基准 https://raw.githubusercontent.com/kaeawc/simee/main/docs/benchmarks.md
- 实测数据：4-vCPU Xeon VM 无 KVM，simee 软件模式 boot **168s**
  vs SDK emulator `-accel off` **2302s**；截图36.9ms、tap60.8ms
  （注意：其 SDK 对照慢得异常，与本机 212–315s 不可直接比，
  可能是配置差异；但方向值得验证）。其 profile：TCG 时间里
  guest 代码仅31%，找块27%、地址翻译18%——补丁打在这两处
  （soft-TLB 等，issue #1654）。
- 风险：新项目、需自构建 Rust+补丁 QEMU、内存占用未知；
  本机有效内存1.7GB 可能装不下其默认配置。
- 缝合难度：高。先读其 software.rs 与补丁说明，评估能否只借
  CPU model/参数层面的经验（如其 CPU model 臂 zygote 49.4s）。

### B2. QEMU CPU model / icount / split-wx
- 来源：QEMU 文档 https://frankja.gitlab.io/qemu/system/invocation.html
  ；MTTCG 设计 https://qemu.weilnetz.de/doc/8.0/devel/multi-thread-tcg.html
- 判断：`-cpu host/max` 在 TCG 下只是暴露更多 guest 特性，
  可能让 guest 走更宽的指令路径（如 AVX），也可能增加翻译负担，
  值得单变量一测（透传 `-cpu max`，先确认 emulator 接受）。
  `icount` 是确定性/回放模式，会**关掉 MTTCG 变慢**，淘汰。
  `split-wx` 是安全映射选项，非性能项，淘汰。
  `one-insn-per-tb` 明确大幅变慢，淘汰。
- 缝合难度：低（透传参数）。

### B3. tb-size 继续扫：128 / 384 / 768 与内存权衡
- 依据：QEMU 5.0 起默认 tb cache 1GB，小缓存导致反复 flush
  重译；大缓存吃宿主内存（本机 tb512 RSS 2.67GB vs tb256
  2.10GB 已实测）。Podroid 经验 tb256（<2GB）/tb512（≥2GB）：
  https://extv.github.io/Podroid/guide/performance.html
- 本机 tb256/tb512 样本各有胜负且受 Balloon 混杂；补 128
  （省内存、可能更稳）与 384 两个点，同条件 A/B 后定版。
- 缝合难度：低。

### B4. 宿主侧：THP madvise / 亲和性 / nice / swappiness
- THP 本机为 madvise 模式：给 qemu 进程的 guest RAM 映射
  madvise hugepage 可降 TLB 压力；emulator 是否已做未知，
  可查 `/proc/<pid>/smaps` 的 AnonHugePages 验证，零改动先观测。
- CPU 亲和（taskset）与 nice 已有骨架未实测：2 vCPU + 渲染线程
  绑核、主聊天留核，避免迁移抖动。预期个位数百分比。
- swappiness 本机已是1（很低），无需再调；zram 内核未编译，
  **不可用**（CONFIG_ZRAM not set 且无模块加载）。
- 缝合难度：低–中。

### B5. guest 内核参数 mitigations=off
- Podroid 称 guest 内关 Spectre/Meltdown 缓解省5–15% CPU
  （TCG 内无推测执行跨界风险）。emulator 镜像的内核参数
  透传受限（`-append` 需配合 `-kernel`），可行性待查；
  若走 UML/redroid 路线则可直接加。
- 缝合难度：中（emulator 路线）/ 低（UML 路线）。

### B6. 更低分辨率/DPI 与帧率上限
- 540x960 已低；可试 480x854 或降 DPI、SurfaceFlinger
  刷新率封顶，减少每帧软件渲染像素量。Statica 称低分辨率是
  TCG 大赢点。代价：截图/UI dump 与真实设备差异变大。
- 缝合难度：低。

---

## C. 不适用 / 淘汰（附原因，避免重复踩）

| 技术 | 淘汰原因 |
|---|---|
| redroid/Waydroid 直装（modprobe binder_linux） | 本机 `CONFIG_MODULES` 未开、无模块文件，**物理上无法加载**；Waydroid 还要 Wayland。唯一活路是 A1 的 UML |
| Cuttlefish / crosvm / microdroid | crosvm 只走 KVM（官方明示），本机无 /dev/kvm。https://github.com/google/crosvm |
| Android-x86/Bliss + virgl | 官方 QEMU 指南即假设 KVM+virgl+宿主 GPU；本机无 GPU、无 KVM，TCG 下更慢且安装 GUI 化。https://github.com/BlissRoms-x86/Documentation/blob/main/Installation/install-in-a-virtual-machine/install-in-qemu.md |
| `-gpu guest` | 官方源码注释：guest 软件 GLES 只应配硬件加速，否则“very very slow” |
| icount / one-insn-per-tb / split-wx | 变慢或非性能项（见 B2） |
| zram / hugepages 预留池 | zram 未编译；hugepage 池在 Balloon 回收下只会加剧内存紧，THP madvise 观测即可（B4） |
| 4核 / default镜像 / 1GB内存 / swiftshader直连 | 本机已实测淘汰（见 PERF.md），不重试 |
| 盲跑 Statica/任何 bootstrap | 已审阅，只借鉴参数；其底层同为 Emulator TCG，无新加速原理 |

---

## 实测队列（单变量、判定标准；每轮仍守可用内存门禁）

统一判定：boot≤~300s + ready 稳定90s + 冒烟非黑 +
logcat 无 Lost network stack/system_server FATAL；记录
boot/ready/截图/install/launch 耗时与宿主可用/RSS/Balloon。

1. **A2a**：现配置 + `-feature -Vulkan` 单变量。判定：boot/ANR
   不劣于基线且截图非黑 → 保留，并解锁下一步快照。
2. **A2b**：A2a 配置下同配置存快照→关机→warm boot 计时。
   判定：warm boot 显著 < 冷启且冒烟正常 → 设为默认启动方式。
3. **A3**：google_atd API30 x86_64（无则 aosp_atd）同参数。
   判定：boot 砍≥30% 且（非黑或明确只作无头模式）→ 纳入 profile。
4. **A4**：基线配置 + speed-profile 预编译系统应用与 hello，
   对比 launch/截图/沉降期 ANR 数。
5. **A5**：`-gpu swangle`、再 `-gpu lavapipe` 各一轮，
   对比截图/UI dump/帧与 RSS；黑屏即淘汰该模式。
6. **B3**：tb-size 128 / 384 同条件补点，与 256/512 一起定版。
7. **B2**：透传 `-cpu max` 单变量（先确认 emulator 不拒绝）。
8. **B4**：观测 AnonHugePages；taskset 绑核 + nice 一轮。
9. **B6**：480x854 一轮（可选，看截图可读性代价）。
10. **A1（并行实验线，单独排期）**：审阅 android-without-kvm
    的 build.sh 后改写自有脚本；先只编 UML 内核验证能起，
    再拉 redroid 层（校验哈希），guest 内存从1.5GB试起；
    判定：adb 可达≤180s + install/launch/shot/logcat 全通
    → 升为第二引擎，与 Emulator 线对比定默认。
11. **B1**：读 simee software-mode 文档与补丁清单，评估构建
    成本与内存占用后再决定是否实测，不盲目引入。

## 风险提示
- 所有第三方仓库只读研究，未运行其脚本、未下载二进制；
  A1/B1 落地前须逐行审阅并改写，下载走官方源+哈希校验。
- 本机第一瓶颈仍是 Balloon 有效内存~1.7GB；任何“更快但更吃
  内存”的组合（如 tb768、max档）都可能被内存反噬，判定必须
  带宿主可用/RSS 一起看。

## 用户追加（2026-12-27）：硬盘换运行内存（手机厂商虚拟内存玩法）

Jamie 提议试“用硬盘内存换运行内存”，即手机厂商的内存扩展/virtual RAM，本质是 swap/zram。
宿主实测：已有 swap 分区 1024MB（已用约372MB），swappiness=1（极不愿意用 swap），无 /dev/zram（内核未编译 zram，见淘汰清单），磁盘可用约142GB。

待单变量实测队列（加入实测队列，逐项判定）：
1. ~~宿主扩 swapfile~~ **已实测淘汰（2026-12-27 13:13）**：512MB pilot 在 btrfs 上 chattr +C/fallocate/mkswap 全成功，swapon 返回 Operation not permitted（seccomp/环境拦截，/dev/loop* 不可见），logs/swapfile-pilot-20261227-1313.log。
2. ~~swappiness 调参~~ **已实测淘汰**：=1 且 /proc/sys 只读。附带：KSM（qemu 有 mem-merge）因 /sys 只读开不起来、合成相同页 profit=0（logs/ksm-test-20261227-1313.log）；zswap 编译了但默认关且无参数目录。宿主侧内存扩展五条全灭，只剩 guest 内 zram 与 QEMU memory-backend-file/-mem-path（二进制含该选项，待窗口透传实测）。
3. guest 内 Android zram/swap：guest 内核是否支持 zram、能否加 swapfile，观察 guest 内存压力与 ANR。
4. QEMU 内存后端文件（-mem-path / memory-backend-file）：guest RAM 落盘文件映射，观察宿主 RSS 与性能影响。
判定标准：boot≤~300s + 冒烟非黑 + 无 Lost network stack，且不比无 swap 扩展时更慢/更不稳，才保留。

---

# 第二轮黑科技研究（2026-12-27）

用户原话：继续研究，不行就不停找 GitHub 黑科技拼接。本轮挖第一轮没挖的方向。
结论先行：**最大新发现是不跑完整 Android 的单进程模拟器路线**
（apksim / android-simulator），内存占用只有几十到几百 MB，
正好绕开本机 Balloon 有效内存~1.7GB 的死穴；代价是系统服务是
替身、无 GMS、native 库须匹配宿主 ABI。它不能替代真模拟器做
最终验证，但可以做“快速预筛层”：大部分普通 APK 先在它上面
秒级跑通逻辑/UI，只有它跑不了或需真系统行为时才上 TCG 模拟器。
其余方向多为边际优化或方向错误（box64/FEX 是反方向），见下。

## D. 立刻实测（第二轮新增）

### D1. apksim：单进程 APK 模拟器，Docker 无 KVM ⭐本轮最大发现
- 来源：https://apksim.dev/dev/linux-and-docker/ ；
  仓库 https://github.com/aglose/apksim （Apache-2.0，活跃，
  v0.104.0 于 2026-12-23）
- 原理：不跑模拟器/VM，APK 在宿主单进程内运行：AOSP Android 17
  (API37) 提供 Skia/HWUI/SQLite，Robolectric shadows 替身系统服务，
  DEX 类加载时转 JVM 字节码由 HotSpot 编译，预热 JVM 做 warm launch；
  Linux 镜像含 Mesa 离屏 GLES、WebKitGTK+Xvfb 跑 WebView。
- 实测数据（作者）：Linux Docker 镜像约565MB，无需 /dev/kvm、
  无 --privileged；某大 app 的 4111 个 device tests 在 GitHub
  ubuntu-24.04 runner 上 350s 全过且与 API34 模拟器结果一致；
  首帧 warm 0.2–0.5s / cold 1.1–1.6s（M4 Pro），空闲内存
  72–88MB（带 warm standby 约130MB），对比模拟器 3–4GB。
- 预期收益：数量级（启动与内存）。本机 1.7GB 有效内存下它
  绰绰有余；普通 APK 逻辑/UI/Espresso/Compose/UiAutomator 测试
  可秒级完成，TCG 模拟器只做最终真系统验证。
- 边界/风险：所有 app 跑 API37；无 Play Services；相机/传感器
  模拟；单进程（android:process 组件共享静态状态，独立进程
  provider 跳过）；native 库须匹配宿主 ABI（本机 x86_64，
  arm64-only native APK 跑不了）；split isolated/on-demand 不支持；
  作者明说发布验证仍需真机。本机无 docker/podman 在 PATH，
  需先解决运行方式：装 docker（代理/apt 未知）、或从源码构建
  Linux 版、或解包镜像 rootfs 直接跑（审阅后自写脚本）。
  **不盲跑其 install.sh（curl|bash）**，下载走 GitHub release
  并校验哈希。
- 缝合难度：中（新引擎，但与现 wrapper 并存：peter-vm 加
  engine=apksim 快速层）。判定：hello APK + 一个真实普通 APK
  在 apksim 上 launch/截图/UI 操作全通且内存<500MB → 升为
  默认预筛层。

### D2. android-simulator（yschimke）：Robolectric 模拟器跑 APK
- 来源：https://github.com/yschimke/android-simulator
  （2026-11-28 建仓，活跃；需 Java 21 + SDK platform 的 android.jar，
  本机项目 runtime 里已有 JDK21 与 platform-30）
- 原理：Robolectric simulator 在 JVM 内跑整个 APK，桌面窗口或
  JSON-lines --control stdio 给 agent 驱动，tap/text/back/
  permissions/network 命令，hierarchy 优先于截图，还有虚拟
  ADB/gRPC 设备托管。无模拟器、无设备、无 adb。
- 预期收益：与 D1 同类，启动秒级、内存几百 MB 量级；
  对 agent 驱动友好（stdio 协议）。与 D1 二选一先测，
  哪个在本机装得上、跑得稳用哪个；D1 有 Docker 镜像与
  更完整的 Espresso/UiAutomator 支持，D2 安装更轻（tar.gz）。
- 边界：Robolectric shadows 是模拟，渲染/WebView/硬件行为
  与真机有差；native 库支持弱于 D1。
- 缝合难度：低–中。判定同 D1。

### D3. 静态预筛层：aapt2/androguard/jadx 零运行分析
- 来源：https://github.com/hack-wiki/hackwiki-notes/blob/HEAD/notes/09-mobile-security/android/02-static-analysis.md
  （jadx https://github.com/skylot/jadx 、Apktool、androguard 均为
  Apache-2.0 成熟项目）
- 原理：APK 是 ZIP，先静态读 manifest/权限/组件/ABI/native 库/
  签名/minSdk/targetSdk，判断该 APK 适合哪层引擎：
  纯 Java/Kotlin+含 x86_64 库 → apksim 预筛；arm64-only native →
  直接上 TCG 模拟器（带翻译层）；强 GMS/完整性 → 模拟器也未必行，
  提前告知。避免在慢引擎上浪费 5 分钟才发现跑不了。
- 预期收益：每次测试省一次盲跑；内存占用可忽略（aapt2 已在
  build-tools 里，零新增下载即可做第一版）。
- 缝合难度：低（peter-vm 加 inspect 子命令）。
- 注意：只做自有/授权 APK 的结构分析，不做破解类用途。

## E. 排队（第二轮）

### E1. simee host ART 层（研究中，未落地）
- 来源：https://github.com/auto-mobile-oss/simee/issues/4483
- 原理：用为 Linux 宿主构建的 ART 直接跑 app 的 dex，
  无模拟器无 KVM；Google 内部天天在宿主跑 ART，R8 桶里有
  sha1 固定的预构建 Android 15 host ART 可下载。
- 状态：simee 的 epic，M0 还没做完；framework.jar/libandroid_runtime
  要从系统镜像拼，系统服务用进程内 fake。方向与 D1/D2 重叠，
  等它落地再评估，不自己从零拼 ART。
- 缝合难度：高（等上游）。

### E2. ATL（Android Translation Layer）：Linux 进程跑 Android app
- 来源：https://github.com/killerdevildog/android_translation_layer/blob/HEAD/README.md
  （上游 GitLab；fork 有统一 CMake 构建）
- 原理：standalone ART + bionic_translation 桥 native 库 +
  Android API 映射到 Linux/GTK/Wayland，不启动 Android。
- 风险：构建依赖一大串（gtk4/vulkan/wayland/webkitgtk 等 dev 包），
  本机 apt/代理未知；兼容性实验性，随机 app 常缺实现要打 stub；
  需图形栈，headless 截图路径未验证。收益与 D1 重叠但成本更高。
- 缝合难度：高。排 D1/D2 之后，仅当两者都不行再考虑。

### E3. microG 替代 GMS（guest 内减负）
- 来源：https://github.com/elmendezz/MagiskMicroGApps/
- 原理：GMS 空闲常驻 300–600MB，microG 核心常 <50MB；
  在 1.5GB guest 里省下的内存直接缓解 ANR/重启循环。
- 风险：需 signature spoofing（google_apis 镜像不支持）+
  Magisk/LSposed，模拟器上折腾成本高；或走 aosp_atd（无 GMS）
  + microG 普通安装（无 spoofing 时兼容性打折）。
  与 A3 ATD 队列合并考虑：先测 ATD，再决定要不要 microG。
- 缝合难度：中–高。

### E4. 宿主 I/O 与 qcow2 调优
- 来源：https://shakenfist.com/developer_guide/io_performance_tuning/
  ；https://brf.sh/en/blog/kvm-sanal-disk-performansi-virtio-onbellek-iothread
- 要点：cache=writeback 用宿主 page cache（本机内存紧，
  双份缓存可能反噬）；cache=none+io_uring 省内存；
  discard=unmap+detect-zeroes 防镜像膨胀；qcow2 预分配
  metadata 降分配开销。但 emulator 的磁盘参数透传受限，
  须先查 emulator 实际用的 drive 参数，能改多少算多少。
- 预期：个位数到百分之十几，且受 TCG 瓶颈掩盖。排队低优先。

### E5. 帧率封顶与渲染减负（补 A5/B6）
- 来源：https://modavd.github.io/en/develop/graphics
  （hw.lcd.vsync 控刷新率；gfxstream 环境变量如
  ANDROID_EMU_ASG_AWAKE_SPIN_US、VulkanBatchedDescriptorSetUpdate）
- 原理：headless 测试不需要 60fps，封顶 15–30fps 直接砍
  软件渲染 CPU；gfxstream 的 spin/批处理开关降往返。
  先查本机 emulator 版本是否认这些变量，单变量实测截图耗时。
- 缝合难度：低。

## F. 淘汰（第二轮，附原因）

| 技术 | 淘汰原因 |
|---|---|
| box64 / FEX-Emu | 方向反了：它们是 x86→ARM64（在 ARM 机器上跑 x86 程序），本机需要 ARM64→x86_64。https://github.com/0x06cf/open-sober/blob/HEAD/RECOMMENDATION.md 明确 FEX 不可逆。arm64 APK 在本机最快路径仍是模拟器自带 libndk_translation（已在用，abilist 含 arm64-v8a），或 D1 层只跑含 x86_64 库的包 |
| libhoudini 替代 | Intel 专有、已停更；libndk_translation 是 Google 官方且已集成在现镜像里，无需替换。redroid 场景的 libndk 注入（https://github.com/ayasa520/redroid-script）只对 UML/redroid 线有意义，记入该线备选 |
| microdroid | 无 system_server/HAL/GUI，只跑 native payload，且要 crosvm/KVM。不能测普通 APK。https://android.googlesource.com/platform/packages/modules/Virtualization/+/refs/heads/main/build/microdroid/ |
| LineageOS 轻量自构建 | 构建需大内存/磁盘/时长，本机 1.7GB 有效内存编不动 AOSP；且产物仍要在 TCG 下跑，不解决根问题。ATD（A3）是现成的轻量替代 |
| Robolectric 传统用法（写单测） | 需要 app 源码和测试代码；对“拿一个现成 APK 来测”的场景不适用。它的模拟器形态已由 D1/D2 覆盖 |
| Espresso/AndroidX Test 直跑 | 是仪器测试框架，本身需要设备/模拟器；只有经 D1 的单进程运行时才能无设备跑，已含在 D1 |
| QEMU TCG 新补丁 fork（上游外） | 上游 TCG 近期是重构/正确性补丁为主（如 MTTCG CMODX 竞态修复），无现成“快一截”的 fork；simee 的补丁 QEMU（B1）仍是唯一值得评估的，Rust 重写 translator 还在测量门禁阶段（https://github.com/auto-mobile-oss/simee/issues/4827），等数据 |
| virglrenderer 替代 gfxstream | Android guest 走 gfxstream 是官方路径，virgl 是 crosvm 的另一选择；本机无 GPU，两者都落软件渲染，换了不赚。https://aospbooks.github.io/android-emulator-internal-book/13-host-rendering/ |
| 内存压缩（宿主 zswap/zram） | 内核 CONFIG_ZRAM 未开且无模块，zswap 同理大概率不可用；swapfile 扩容已在用户追加队列里（见上），那是唯一可试的硬盘换内存 |

## 第二轮更新后的实测队列（合并第一轮，按优先级）

判定标准沿用：真模拟器 boot≤~300s+ready 稳定+冒烟非黑；
单进程层 launch/截图/UI 全通+内存<500MB。

1. **D3**：peter-vm inspect 静态预筛（aapt2 现成，零下载），
   输出 ABI/GMS 依赖/建议引擎。
2. **D1/D2 二选一**：先查 apksim Linux 产物在本机无 docker
   时的运行方式（解包镜像/源码构建），不行换 android-simulator
   tar.gz（Java21+platform 已有）。hello+真实 APK 冒烟判定。
3. **A2a/A2b**：-feature -Vulkan + 快照 warm boot（第一轮队列）。
4. ~~**A3**：google_atd/aosp_atd API30~~ **已实测不通过
   （2026-12-27 14:13）**：google_atd 首启959s/二启376s
   （未砍30%）、截图纯黑、Lost network stack 复发致
   install 失败；guest MemAvailable 1064–1180MB 更轻、
   有 zram0。aosp_atd 降优先级不专程测。详见 STATUS.md。
5. **用户 swap 队列**：~~swapfile/swappiness~~（2026-12-27 实测
   EPERM/只读淘汰）→guest 内 zram→QEMU 内存后端文件。
6. **A4** dexopt speed-profile；**A5/E5** 渲染模式与帧率封顶。
7. **B3/B2/B4/B6** tb-size 补点、-cpu max、绑核、分辨率。
8. **A1 UML/redroid 并行线**（见 UML-REDROID.md 计划，
   libndk 注入记为该线 arm64 备选）。
9. **E3** microG（与 ATD 结果联动）；**E4** qcow2/I/O；
   **B1/E1** simee 补丁 QEMU 与 host ART 等上游数据；
   **E2** ATL 最后兜底。

## 第二轮风险提示
- D1/D2 是新项目（2026 年底），下载须走官方 release+哈希校验，
  不跑 curl|bash 安装脚本；先审阅再运行。
- 单进程层是模拟：通过≠真机通过。定位是预筛+快速迭代，
  最终验证仍回 TCG 模拟器（或真机）。
- 本机当前可用内存曾低至约60MB（VM 在跑时），任何新引擎
  实测仍须守内存门禁、同一时间只跑一个引擎。

---

# 第三轮黑科技研究（2026-12-28，轻量研究未跑重型引擎）

现状锚点：apksim 秒级首帧+交互+断网隔离+F-Droid 在线同步已通；
android-simulator GMS/HTTPS 已通；Berberis arm64 12/12 加载+
离屏 GLES；线一 mem-path 开机五连、install 首通、launch 待复测。
本轮只找**新候选与补位**，不重复已通路线。结论：最大新机会是
apklayer 已从路线图 P1 候选长成完整引擎（真用户态+microG+
WebView+adb 端点），其次 Shiraz/PenguDroid 独立 ART 两条；
arm64 侧 dynarmic 路线可作 Berberis 的第二探针。

## G. 新候选分级

### G1. apklayer 升格实测 ⭐本轮第一优先
- 来源：https://github.com/erfanoabdi/apklayer
  https://erfanoabdi.github.io/apklayer/
- 新证据：LineageOS 24 gsi_arm64 真 native 库（SurfaceFlinger/
  HWUI/binder）经 bionic_translation 加载，框架 JVM android-all+
  Robolectric shadows；自有用户态 binder 无 root/内核模块；
  x86_64 跑 arm64 走 Digitalis Berberis、armeabi-v7a 走
  Dynarmic arm32；amd64 deb 标 experimental，另有 Flatpak/Nix；
  `apklayer adb on` 给 loopback adb 端点（install/screencap/
  Studio）；硬件面含 WebView、microG（Sign-In/Play license/
  push）或 Google 自家应用、相机/传感器/GNSS 插件、蓝牙/USB/NFC。
- 对本机价值：一次补齐三块短板——真 binder 服务语义、
  microG 真 GMS 替身、arm32 翻译；adb 端点可复用现有
  install/launch/shot/logcat 工具链，判定成本低。
- 风险：需 Wayland（X11 靠 12to11），本机 headless 须先验
  sway/Xvfb+llvmpipe 路径；内存占用未知（真用户态多进程，
  可能压 1.7GB 有效内存）；amd64 experimental；AGPL-3.0。
  不盲装 deb：先解包审阅 maintainer 脚本与文件清单，
  在 bwrap/隔离目录试跑，只喂可信样本。
- 判定：hello+NerdCalci+Fossify(arm64) 首帧/截图/adb 三通，
  峰值 RSS<800MB → 列第三引擎（真服务层）；>1.2GB 或
  Wayland 起不来 → 降观望，记录证据。

### G2. Shiraz：独立 ART + Landlock 沙箱 + Digitalis 可选
- 来源：https://github.com/spectre-oss/shiraz
  https://shiraz.foo/compare/
- 证据：GPL-3.0，standalone ART 跑 DEX、API35 框架面、
  15 个 NDK 库桥、SDL2/EGL/GLES 无 GTK 依赖、无 binder/root；
  Linux 有 warm ART standby daemon；Landlock+seccomp 默认开、
  `--no-network`；x86_64 上 arm64 native 经 Digitalis
  （`SHIRAZ_DIGITALIS_LIBRARY` 指向 libberberis_arm64.so，
  与本机已有 Berberis 探针同源可复用）；预构建 AppImage/
  Flatpak 在 GitHub Releases。22 个记录 app 均为 Partial。
- 价值：与 apksim（JVM/Robolectric）原理不同（真 ART），
  可交叉验证 ART 语义敏感的包；沙箱默认开适合不可信样本。
- 风险：需 unprivileged user+mount namespace（本机 bwrap
  已证明 userns 可用）；Landlock 内核支持待查；headless
  截图路径未明（SDL dummy/offscreen 待验）；兼容面 Partial。
  不跑 curl|bash 安装器，Release 产物校验哈希后解包审阅。
- 判定：hello 首帧+截图、NerdCalci 交互、峰值 RSS；
  headless 无截图路径则只作兼容对照不入主线。

### G3. PenguDroid：真 ART 进程 + WebView provider 实证
- 来源：https://github.com/denizomer10/PenguDroid
  https://github.com/TimoshN/PenguDroid
- 证据：0.3.0 AppImage 自带 Android 17/API37 runtime，
  app 作普通 Linux 进程跑真 ART/framework，arm64 native
  走 Digitalis/Berberis；headless 指南实证 sway+llvmpipe
  截图、WebView provider 安装后 WebView app（YTCache）可跑；
  NewPipe 实证。磁盘需约5GB。
- 风险：**拒绝 root 运行**（本机以 root 为主，须建非 root
  用户+隔离目录）；无沙箱，只喂可信样本；Wayland 必需；
  内存未知；独立 DexVM 路线兼容缺口大，只测 ART profile。
- 价值：WebView 裸 loadUrl 在 apksim 仍失败（归线一），
  PenguDroid 的 provider 路径是现成补位候选。
- 判定：非 root+sway headless 下 probe WebView loadUrl
  远程页渲染+截图，RSS 记录；起不来即淘汰不纠缠。

### G4. Stubuika/Lunaria：dynarmic ARM32/64 + Dalvik 解释器
- 来源：https://github.com/flessan/stubuika
  https://github.com/yui0/lunaria.git
- 证据：dynarmic JIT 翻译 ARM32+ARM64 guest 代码，桥
  JNI/EGL/GLES/MediaCodec，内置 Dalvik 解释器跑 dex，
  吃 APK/APKM/XAPK/APKS/AAB；Linux x86_64 预构建 tar.gz。
  Java UI 支持在推进中，定位偏游戏（本项目不测游戏，
  只借其 native 翻译+JNI 桥作探针）。
- 价值：Berberis 之外的第二条 arm64/arm32 翻译探针，
  尤其 armeabi-v7a-only 包目前无直跑路（apklayer 也有
  Dynarmic arm32，二选一先测 apklayer）。
- 风险：Dalvik 解释器兼容面窄、服务桥选择性实现；
  不跑其 install.sh，tar.gz 校验后解包。
- 判定：仅当 apklayer arm32 不通时启用；探针级验证
  arm32 .so 加载+纯函数调用即可，不入主引擎。

### G5. ACL（reveny）/ a4l：观望不实测
- ACL：https://github.com/reveny/Android-Compatibility-Layer
  ART+LLVM AOT 翻译 arm64→x86_64 思路独特，但明示无
  WebView/MediaCodec、仅 Wayland、早期阶段。AOT 翻译
  产物可缓存是亮点，等其 WebView/成熟度。
- a4l：https://github.com/android-4-linux/a4l
  真 ART+自有 Binder over Unix socket、WebView/Flutter
  声称支持，但需自编 AOSP host ART（本机内存编不动），
  无预构建则淘汰；有预构建再评估。

## H. GMS 替身补位（新证据）
- microG v0.3.19.252432（2026-12-21）：Ads signal/WebView
  注册、Play Integrity 不支持请求正确完成、Blockstore
  本地实现、Fitness 步数。仍需 signature spoofing，
  整包移植进 JVM 线依旧不做；**正确落点是 apklayer
  的 microG 集成**（G1），或线一 guest 减负（E3 旧队列）。
- Robolectric shadows-playservices 只有
  GoogleApiAvailability/GoogleAuthUtil 薄层，
  android-simulator 的 gms-* 插件已远超它，不重复引入。
- Play Integrity：microG 至多 Basic verdict，
  Device/Strong 原理无解，维持分流判定不变。

## I. WebView 补位（新证据）
- apksim RFC（2026-12-25）：真 Chromium WebView provider
  APK 在 apksim 内离线跑通原型（arm64 Mac），Linux 尚无
  渲染后端、renderer 约200+MB/个、网络未接 PageProxy。
  跟踪上游，Linux 落地即测；本机 x86_64 需 x86_64
  provider 包，来源与哈希须自备校验。
  https://github.com/aglose/apksim/issues/1403
- 近期可测的只有 G3 PenguDroid provider 路径与
  G1 apklayer WebView；apksim 现状（loadData+JS 桥通、
  裸 loadUrl 失败）维持分流。

## 第三轮实测队列（守内存门禁，单变量）
1. **G1 apklayer**：解包审阅 deb/Flatpak → sway headless
   起 shell → hello/NerdCalci/Fossify-arm64 三样本
   首帧+截图+adb+峰值 RSS。判据见 G1。
2. **G2 Shiraz**：Release AppImage 校验解包 → headless
   截图路径验证 → hello/NerdCalci。无截图即降对照。
3. **G3 PenguDroid**：非 root 用户+sway → probe WebView
   loadUrl 远程页。只喂可信样本。
4. **I 跟踪**：apksim WebView RFC 上游进展（每轮扫一眼
   issue 状态，不空等）。
5. G4 仅 apklayer arm32 失败时启用；G5 观望。
- 通用纪律不变：不盲跑安装脚本、产物校验哈希、
  不可信 APK 只进有沙箱的引擎（apksim 断网/Shiraz
  Landlock），PenguDroid/apklayer 先只喂可信样本。
