# UML + redroid 并行实验线：审阅与可行性（2026-12-27）

## 结论先行

**这条路能走，但不是数量级加速，且本机内存是最大风险。**
值得作为并行实验线排队实测，不动现 QEMU 默认。预期收益主要是
“仪器更稳”（uiautomator/dumpsys 不易崩、运行期纯计算接近原生），
不是 boot 大幅变快。

## 审阅对象

- 仓库：https://github.com/petebaker17/android-without-kvm
  （已克隆到 `research/android-without-kvm/`，仅做文本审阅）
- 许可证：MIT（Copyright 2026 Pete Baker）
- 方案：自编 ARCH=um 内核（开 binder/binderfs、SELinux、BPF/BTF
  等 Android 需要的配置，含 6 处内核补丁）+ redroid 官方镜像层
  做成 ext4 根文件系统，UML 以普通进程方式跑 Android init，
  seccomp userspace 模式，tap 网络 + adb over TCP。
- Android 版本：redroid 15.0.0_64only / 14.0.0_64only 可用；
  16 无显示；**无 32 位 userspace**（ARCH=um x86_64 无 IA32
  模拟），32 位 APK/二进制直接跑不了；无 GMS、无 GPU、无真传感器。

## 对 ACCEL-RESEARCH.md A1 的重要修正（以仓库原文为准）

1. **boot 不是 75s 完成**：作者数据是“adb 可达约75s”
   （seccomp=on，guest 3GB，宿主 4核/16GB）；README 明说
   boot 总时长与 TCG 模拟器相当、约五分钟量级。真正的优势是
   运行期仪器稳定：TCG 下 uiautomator 几次调用就失效、
   dumpsys 数小时后 segfault，UML 下可持续工作。
2. **syscall 极贵**：作者实测纯 CPU 约0.40x 原生，但 syscall
   约0.0026x（约400倍慢，32us/个）、文件 I/O 约0.032x。
   boot/install 这类 syscall 密集活不会快；UI 可用；
   纯计算接近正常。单 CPU（CONFIG_SMP 开启必 panic，作者实测）。
3. **内存需求比预期高**：脚本 guest 固定 mem=3072M，README
   要求“约4GB RAM 给 guest”；磁盘约8–11GB。本机 Balloon 后
   有效约1.7GB，1.2–1.5GB 能否起 Android 15 **完全未验证**，
   是本路线第一风险。Android 14（旧回收器）可能更省，可作备选 tag。
4. 构建依赖本机缺件：gcc/make/mkfs.ext4/ip/curl/python3 在，
   但 flex、bison、bc、pahole（dwarves）、libelf-dev、dnsmasq
   **缺失**；脚本靠 apt-get 补装，本机代理环境下 apt 能否装上未验证。
5. 下载校验缺口：内核源码走 cdn.kernel.org、redroid 层走
   mirror.gcr.io（Google 镜像的 Docker Hub redroid 官方镜像），
   来源可信，但脚本**不校验哈希**。自有脚本必须补：
   内核 tarball 对 kernel.org 发布的 sha256、redroid 层对
   registry manifest digest 校验后再解包。
6. 宿主网络改动：需要建 tap 设备、配宿主 IP、dnsmasq 发 DHCP、
   iptables NAT/FORWARD。本机是 root 且 /dev/net/tun 存在，
   但容器 capability 是否允许建 tap/改 iptables **未验证**
   （本轮有 VM 在跑、内存紧，未做任何网络改动测试）。

## 安全状态（重要）

克隆内容触发了执行风险检查：**不得直接运行仓库的 build.sh /
amx-fixes.sh / pull-image.py，不得在其目录内构建**。落地方式只能是：
理解原理后用自有脚本重写（内核配置项、补丁点、镜像处理、
网络与启动参数均需自己实现并逐项验证），下载走官方源+哈希校验。
若要直接运行其脚本，须先经 Jamie 明确同意。

## 本机可行性评估

| 项 | 判断 |
|---|---|
| 编译 UML 内核 | gcc 在；缺 flex/bison/bc/pahole/libelf-dev，先解决 apt 或找预装路径。作者称内核构建约2min（16GB 容器）；本机内存紧，编译须等内存窗口、限并行度（如 -j2）防 Balloon 反噬 |
| redroid 镜像 | 层约730MB、解包 rootfs 约1.6GB、ext4 约4GB；磁盘 142GB 可用，够。下载走 mirror.gcr.io，须 digest 校验 |
| 运行时内存 | guest 3GB 原配本机给不起；试 1536M→1280M 阶梯，起不来或 ANR 循环即淘汰本路线。UML 进程本身还有开销，宿主 RSS 须实测 |
| 单核性能 | 纯计算约0.4x 原生单核，syscall 密集约400x 慢；普通 APK UI 可用预期成立，install/boot 不会比现方案快多少 |
| adb 链路 | adb connect <guest-ip>:5555（TCP），与现方案 USB 式 adb 不同，wrapper 需适配 serial |
| 截图 | guest 内 screencap（作者验证有真实帧）；无 GPU 软件渲染，分辨率/帧率待测 |
| APK 安装 | adb install 作者验证 Success；仅 64 位（arm64-only 靠翻译？redroid x86_64 镜像的 native bridge 情况待验证，32 位确定不行） |
| 与现方案并存 | 独立目录/独立 adb serial/独立端口，不共享数据分区；同一时间只跑一个引擎（内存只够一个），wrapper 加 engine 开关切换 |

## 实测计划（等宿主内存窗口，单变量、逐步判定）

前置：可用内存 ≥1800MB 且无 QEMU VM 在跑；每步失败即停并记录。

1. **工具链**：验证 apt 能否装 flex/bison/bc/dwarves/libelf-dev
   （或找到免 apt 路径）。判定：`make ARCH=um` 能过配置阶段。
2. **内核**：自有脚本下载 kernel.org 官方源码+sha256 校验，
   按审阅理解的配置清单与补丁点自编 ARCH=um 内核（限 -j2）。
   判定：UML 内核能以普通进程启动到 shell/打印版本。
3. **镜像**：拉 redroid 15.0.0_64only（备选 14），digest 校验，
   解包、做 ext4、写必要的 build.prop/init 调整（自有实现）。
4. **网络**：验证 tap 创建与 iptables 权限；不通则评估
   UML 其他网络后端（slirp 类）或放弃本路线。
5. **首启阶梯**：guest mem 1536M 起，adb 可达计时、
   boot_completed 计时、宿主 RSS/Balloon 记录；
   起不来试 14 tag，再不行淘汰。
6. **冒烟**：hello APK install/launch/screencap/logcat/uiautomator
   全链路计时，与现 QEMU 基线（boot212–315s、install41.9s、
   截图28–31s）同表对比。
7. **稳定性**：连续运行 30min+，dumpsys/uiautomator 反复调用，
   看是否真比 TCG 稳；ANR/重启循环即降级。

判定标准：adb 可达≤180s + boot_completed≤600s +
install/launch/shot/logcat 全通 + 30min 不崩 +
宿主不被拖进 swap 死亡螺旋 → 升为第二引擎；
否则记录原因淘汰，资源回 QEMU 线。

## 最大风险排序

1. 内存：guest 1.5GB 未验证，Android 15 可能根本起不来。
2. 工具链：apt 装不上构建依赖则整条线卡死在第一步。
3. 网络权限：tap/iptables 在本容器可能被 capability 挡住。
4. 收益落差：boot 不比现方案快，价值只在运行期稳定性，
   若现方案稳定性打磨成功，本路线优先级自动下降。
