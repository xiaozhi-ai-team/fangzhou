# 性能压榨记录

目标：无 KVM 前提下尽量吃满 4 vCPU 与可用内存，又不把宿主拖到 OOM
或影响主聊天。所有结论以基准实测为准，黑屏/不稳定的组合直接淘汰。

## 已落地（配置层）

- x86_64 guest 与宿主同架构，避免跨架构全模拟；API 30 google_apis
  比 33/35 轻，又带 Google 服务与（待实测确认的）ARM 翻译层。
- SwiftShader 软件渲染 + `hw.gpu.enabled=yes`（关掉会永久黑屏）。
- 关闭音频、摄像头、传感器、开机动画、窗口/过渡动画、定位、
  Wi-Fi/蓝牙扫描；headless 无窗口。
- 三档 profile：low（2核/1536MB/540x960）、balanced（3核/2048MB/720x1280）、
  max（4核/3072MB/720x1280），可单次覆盖核/RAM/分辨率。
- 支持透传 QEMU 参数（`--qemu-extra`）、CPU 亲和（`--taskset`）、
  nice 优先级、warm-boot 快照（`--snapshot` + `snapshot save`）、
  dexopt 预编译（`dexopt` 子命令）。
- `bench` 子命令测：冷启动墙钟、截图、UI dump、Settings 启动、
  宿主可用内存、emulator RSS、abilist、截图非纯色采样。

## 待实测矩阵（每半小时一轮推进）

| 变量 | 对比 | 判定指标 |
|---|---|---|
| guest vCPU | 2 / 3 / 4 | 冷启动、应用启动、宿主 CPU |
| guest RAM | 1536 / 2048 / 3072 / 4096 MB | 冷启动、swap、OOM、宿主可用内存 |
| 分辨率 | 540x960 / 720x1280 | 截图/UI dump、帧渲染 |
| TCG | 默认 / `-accel tcg,thread=multi` / `+ -tb-size 256/512` | 冷启动、稳定性 |
| 快照 | 冷启动 / warm boot | boot 时间、黑屏检测 |
| dexopt | 前 / 后 | 应用启动时间 |
| 镜像 | API30 google_apis / default / aosp_atd / API33 | 启动、截图、APK 兼容 |
| 亲和/nice | 无 / taskset 0-3 / nice -5 | 吞吐与主聊天影响 |

## 实测结果

（随基准运行填写，原始 JSON 在 artifacts/bench-*.json）

| 日期 | 组合 | 冷启动 | 截图 | UI dump | 应用启动 | 宿主可用内存 | 结论 |
|---|---|---|---|---|---|---|---|
| 2026-12-26 | low 2核/1536MB/540x960 TCGmulti tb256 首启 | 665s | 纯黑 | 未测 | 未测 | ~65-81MB，qemu RSS 2.7GB | 能 boot，guest CPU 99%、LatinIME ANR、adb shell 迟缓 |
| 2026-12-26 | 同上第二次冷启（快照加载失败后） | 301s | 纯黑 | 未测 | 未测 | ~69-75MB | 数据保留后快一半；快照 peter-warm 保存不完整，load 报 ram length mismatch |
| 2026-12-26 | low 4核/1536MB/540x960 TCGmulti tb256 | >900s 未完成 | 未测 | 未测 | 未测 | 常 <100MB，qemu CPU ~144% | 淘汰：加核不加速，瓶颈在宿主内存+TCG 单核；默认保持 2 核 |
| 2026-12-27 | low 2核/1536MB/540x960 TCGmulti tb256 gpu=swiftshader(直连) | 311s | 纯黑,截图73s | 未测 | 未测 | 最低~66MB,qemu RSS 2.42GB/CPU~141% | 淘汰:黑屏未解且截图更慢;真因是guest过载system_server重启循环,非GPU模式 |
| 2026-12-27 | low 同上 gpu=swiftshader_indirect+ready门禁 | 306s,window+26s曾就绪后消失 | 纯黑17-31s | 未测 | 未测 | 可用~100-179MB,qemu RSS~2.4GB/CPU~141% | networkstack超时死亡→Lost network stack→system_server自杀循环;已禁用wellbeing/videos/maps/youtube待下轮验证 |
| 2026-12-27 | low 同上 debloat4包持久化+90s门禁 | 380s,ready=boot后336s(中途重启一次) | 纯黑7.9s | 未测 | 未测 | 可用最低~45MB,swap~378MB,qemu RSS~2.46GB/CPU~143% | ready后window再消失,keyevent超时;禁用4包不够,下轮wifi_on=0+13包debloat+tune后门禁 |
| 2026-12-27 | low 同上 early-tune+wifi_off+debloat部分 | 921s 后被运行时重启打断;复启 1200s 超时未 boot | 未测 | 未测 | 未测 | 可用长期38-215MB,swap~399MB,qemu RSS~2.2GB/CPU~142% | 宿主内存压力主导劣化(301s→>1200s);同参数重试淘汰,下轮 RAM1024 单变量 |
| 2026-12-27 | RAM1024 请求(google_apis/default 均试) | — | — | — | — | 淘汰:模拟器硬抬升到2048MB,与镜像无关;low档改2048 |
| 2026-12-27 | default镜像首启 low 2核/2048(抬升)/540x960 TCGmulti tb256 | 900s超时未boot | 未测 | 未测 | 启动前可用3193MB→最低50MB,qemu RSS~2.51GB/CPU~142% | 首启含dexopt不可直接淘汰;下轮同参数二启对比 |
| 2026-12-27 | default镜像二启同上 | 900s超时未boot(boot全程为空) | 未测 | 未测 | 启动前可用1751MB→最低~41MB,swap~400MB,qemu RSS~1.76GB/CPU~139% | default不比google_apis轻,路线降级;下轮回peter-low测QEMU透传-m 1024真降内存 |
| 2026-12-27 | google_apis low + QEMU透传 -m 1024 | 900s超时未boot,watchdog杀system_server后重启未走完 | 未测 | 未测 | 启动前可用1774MB→最低~54MB,swap~400MB,qemu RSS~1.49GB/CPU~140% | -m真绕过2048下限(MemTotal 997976kB,RSS省~0.9GB)但1024太紧淘汰;下轮-m 1536找甜点,--memory<2048已自动追加-m |
| 2026-12-27 | 宿主 Balloon 诊断(未启动VM) | — | — | — | Balloon最高6292/7997MB,可用1515→650MB,本地anon仅~529MB;加压400MB时Balloon不回落、swap+~108MB | 宿主内存紧真因=balloon回收,有效内存~1.7GB;up新增可用≥1500MB启动门禁(--force绕过),-m1536待可用恢复再测 |
| 2026-12-27 | google_apis low 2核/-m1536/540x960 TCGmulti tb256 +debloat10包+wifi_off | 315s,ready boot后98s | 非黑134KB/31s(首次) | 未测 | install 41.9s,launch窗口HAS_DRAWN,hello截图非黑29KB/28s,logcat PeterHello OK | 启动前可用1718MB→最低~46MB,swap~400MB,qemu RSS~2.3GB/CPU~143%,Balloon~4.8-5.4GB | **当前最优,low默认改1536**;仍有SystemUI ANR弹窗,下一步tb-size单变量/稳定性/快照 |

| 2026-12-27 | google_apis low 2核/-m1536/540x960 TCGmulti **tb512** | 212s,ready boot后106s | 非黑137KB/42.5s,hello非黑30KB/31.2s | 失败(null root,53.8s) | hello热启Wait15.5s/总18.4s,Settings Wait15.7s/总23s(均Status timeout但实际起来) | 启动前可用1997MB/Balloon4861→最低~102MB,qemu RSS~2.67GB/CPU~143% | boot快于tb256的315s但宿主条件更好(上轮1718/5070)混杂;截图更慢、RSS更高、gms/dialer/ims ANR未消;**不设默认,待tb256同条件A/B** |
| 2026-12-27 | google_apis low 2核/-m1536/540x960 TCGmulti **tb256 A/B复测** | 620s,ready boot后119s | 纯黑4196B | 失败(普通+compressed均exit137) | activity服务消失,hello/Settings起不来 | 启动前可用2072MB/Balloon4977→最低~53MB,qemu RSS~2.10GB/CPU~144% | Lost network stack复发(systemui/networkstack ANR→system_server FATAL),wifi_on=0也挡不住;tb256样本=315s可用/620s崩 vs tb512=212s可用,下轮复测tb512确认后定默认 |
| 2026-12-27 | google_apis low 2核/-m1536/540x960 TCGmulti **tb512复测** | >900s未boot(boot全程为空,phase520推进中,无ANR/Lost network) | 未测 | 未测 | 未测 | 启动前可用1909MB/Balloon4971→过程可用41-283MB,Balloon4457-5369MB | **tb512淘汰为默认候选**:样本212s可用/>900s未boot不可复现且RSS更高,默认保持tb256;差异小于Balloon波动 |
| 2026-12-27 | google_apis low 2核/**-m1280**/540x960 TCGmulti tb256 | 900s超时未boot | 未测 | 未测 | 未测 | 启动前可用2193MB/Balloon4601→最低~64MB,Balloon5085-5267MB | 1280淘汰:guest少256MB被Balloon运行中上涨吃回,宿主未变宽松;low保持-m1536 |
| 2026-12-27 | google_apis low 2核/-m1536/540x960 TCGmulti tb256 **-feature -Vulkan (A2a)** | >1175s未boot(boot全程为空,zygote预加载中,无ANR/Lost network) | 未测 | 未测 | 未测 | 启动前可用1960MB/Balloon4891→过程可用42-374MB,qemu RSS~2.09GB/CPU~143% | **A2a未达判定线,不保留为默认**;单样本+Balloon波动,不下有害结论;A2b快照未解锁 |
| 2026-12-27 | google_apis low 默认参数抢快照窗口(同315s可用样本配置) | 1200s超时未boot(已过phase600/SystemUI启动中,无Lost network,仅SystemUI ANR dump) | 未测 | 未测 | 未测 | 启动前可用1824MB→过程42-270MB,Balloon~4.8-5.1GB,swap~398MB | 快照未存;默认样本315s可用/620s崩/>1200s未boot,Balloon波动主导,不再专程抢窗口,下轮A3 ATD或线二SDK37/GMS |
| 2026-12-27 | 宿主内存扩展离线实测(swapfile/KSM/swappiness/zswap) | — | — | — | — | 可用~610MB,Balloon~6.3GB | **全淘汰**:swapon EPERM、/sys 与 /proc/sys 只读、zram 未编译;doctor 已固化检查,剩 guest zram 与 -mem-path 待窗口 |
| 2026-12-27 | guest RAM 落盘后端 -mem-path 准备(未boot) | — | — | — | — | 进门可用~592-646MB低于门禁;并行VM运行期可用~111-200MB | `emulator -qemu -h` 确认 -mem-path/-mem-file-shared 可用;`up --mem-path`+`--dry-run` 已缝入并验证(tmpfs/重复拒绝);真 boot 对比待≥1500MB窗口 |
| 2026-12-27 | google_apis low 默认 + networkstack 防自杀四键验证 | ~1680s boot_completed(1200s超时后中途adb写键,约3min后boot) | 纯黑4196B | 未测 | hello安装2次失败(package消失/Broken pipe) | 启动前可用1858MB/Balloon4822→最低~47MB | 写键前Lost network stack 1次(08:06UTC),写键后长观察~10min零复发=该链已断;但ANR/zygote重启/服务抖动仍在,未达判定线未存快照;鸡生蛋已修:wait_boot early_anti_suicide() 提前写键 |
| 2026-12-27 | google_apis low 默认 + **-mem-path 落盘后端** | >1076s未boot(外层超时截断,无logcat) | 未测 | 未测 | 未测 | 启动前可用1878MB/Balloon4973→过程可用756-1667MB(基线最低~40-102MB),qemu RSS 614-1080MB(基线2.1-2.7GB),CPU~135%,swap~375MB,Balloon最高~5945MB | **宿主内存大幅改善但boot未完成,不设默认不淘汰**;价值在双线并行保宿主,待≥1500MB窗口复测(外层超时≥1500s+抓logcat) |
| 2026-12-27 | google_apis low 默认 + **-mem-path 复测** | **370s,ready boot后220s** | 60s超时未出图 | 未测 | 未测 | 启动前可用1874MB/Balloon4974→运行期可用1043-1697MB(基线最低~40-102MB),qemu RSS 643-1310MB,CPU~131%,swap最高~417MB | **升默认候选**:保宿主两样本一致、boot落在基线方差内、无Lost network stack;下轮install/launch/shot(截图≥180s)通过即设默认 |
| 2026-12-27 | google_apis low 默认 + **-mem-path 全链路门禁** | **359s,ready boot后203s** | 纯黑4196B/17s | 未测 | install 48s失败(package not found),launch连不上activity | 启动前可用1776MB→运行期967-1644MB,qemu RSS 648-1324MB/CPU~134% | **门禁未过不设默认**:Watchdog主线程阻塞杀system_server(蓝牙ANR/BLE超时在前,无Lost network);已修early wifi/bluetooth_off+ready双服务门禁,下轮复测 |

## 真实边界

无 KVM 时 CPU 是软件翻译：普通 APK 尽量流畅可用；大型游戏、
arm64-only 重 native 应用仍受限。max 档在宿主可用内存不足时
会 swap 甚至 OOM——吃满性能的前提是不拖垮宿主。

## 实测结果（2026-12-26 第1轮）
| 配置 | 冷启boot等待 | 总耗时 | 截图 | UI dump | 宿主RSS/CPU | 结论 |
|---|---|---|---|---|---|---|
| low 2核/1536→2048MB/540x960 MTTCG+tb256 首启 | 665s | ~16min | 10s 纯黑 | 19.5s | 2.7GB/140% | 能boot，黑屏淘汰待修GPU |
| 同上 第2次冷启（快照加载失败回退） | 301s | 8m33s | 20s 纯黑 | - | 2.3GB/138% | 初始化后快一倍 |
| 快照保存 | - | 36s/990MB | - | - | - | 保存OK，加载ram mismatch待修 |
balanced/max 未测：宿主可用内存启动期最低62MB，下一轮先解黑屏再测4核，避免盲目OOM。

## 线二批量预筛（2026-12-27 下午）

| 样本 | 结果 | 耗时 | 截图 | 备注 |
|---|---|---|---|---|
| K-9 Mail 26.1 | 成功 | 163.8s | 50KB 非黑 | 首包含 dex 转换 114s，UI 树完整 |
| NewPipe 0.29.3 | 成功 | 164.7s | 63KB 非黑 | 转换 128s，与 QEMU 并行仍成功 |
| F-Droid 2.0.3 | 失败-内存超时 | 292.2s | 无 | targetSdk37，轮询被 30s 超时吃光 |
| AntennaPod 3.13.0 | 失败-内存/daemon退出 | 32s/670s 两轮 | 无 | 二轮转换缓存 46s，Splash 已启动后 datalayer 断链 |
| Fossify Gallery 1.14.3 | 失败-内存超时 | 279.3s | 无 | 37MB native 重包 |

首轮 2/5，与线一 QEMU 并行抢内存（可用 870→125MB）是主因，
失败分类全是内存压力超时，非 GMS/native/SDK 兼容。修复：轮询
480s、tap --x/--y、session 死停止轮询、batch 等内存窗口。
Signal GMS 替身与 sdk37 待窗口重试。详见 LINUX-APK.md。

## 线二错峰批测（2026-12-27 18:xx）

| 样本 | 结果 | 耗时 | 截图 | 分类 |
|---|---|---|---|---|
| Fossify Gallery 1.14.3 | 成功 | 131.6s | 17KB 非黑 tap✓ | PASS |
| AntennaPod 3.13.0 | 失败 | 520.5s | 无 | ENGINE_UNSUPPORTED（Wear datalayer 第二次复现） |
| Signal 8.39.5 | 失败 | ~164s | 无 | ENGINE_UNSUPPORTED（ConscryptSignal 缺类，死在GMS前） |
| F-Droid 2.0.3 sdk37 | 成功 | 285.5s | 30KB 非黑 | PASS（SDK37打通） |

错峰真实样本累计 4/6，失败均为引擎边界。batch 报告新增
classification 字段；轮询早停+session复位已修。

## 线二 JVM 调优 A/B（2026-12-27 晚，路线图第5项）
- 关键发现：android-simulator 1.31.0 应用 JVM 已内置调优：
  `-Xmx999m -XX:TieredStopAtLevel=1(C1-only) -XX:CICompilerCount=1
  -XX:ReservedCodeCacheSize=64m -XX:G1PeriodicGCInterval=5000
  -XX:SoftRefLRUPolicyMSPerMB=0`；daemon JVM `-Xmx128m`。
  路线图 C1/堆封顶/G1归还三项上游已做，不重复缝。
- 外部通道实测：`PETER_LINUX_JVM_OPTS`→`ANDROID_SIMULATOR_OPTS`
  只作用 CLI JVM，不传播 daemon/应用 JVM（SerialGC 变体进程
  cmdline 实锤）；`JAVA_TOOL_OPTIONS` 可传播 SerialGC，但
  `-Xmx512m` 被应用 JVM 后置 `-Xmx999m` 覆盖（PrintFlagsFinal
  实锤 MaxHeap=1048576000）。堆封顶 512/768 外部不可达，淘汰。
- baseline（avail1804MB 起）：hello start 51.6s、换 nerdcalci
  330.8s（Balloon 回涨+并行 peter-batch 抢内存污染，非代表值）；
  PSS 合计 1075/1138MB 含并行 session，自身约 486MB
  （daemon50+应用386+CLI50）。c1-only 无窗口跳过（已内置）；
  serialgc(CLI-only) avail909MB 起、被外层 timeout 杀，无结论。
- /tmp 残留：已解决，robolectric-nativeruntime-assets 205MB
  软链落盘 runtime/，不吃 tmpfs RAM（doctor native_assets）。
- AppCDS：应用 JVM 由 daemon 以巨型 classpath 动态拉起且
  外部 opts 不传播，训练归档无注入点，淘汰（除非上游支持）。
- 工具：bin/jvm-ab.py（等窗口/单变量/PSS/JSON 报告，
  logs/jvm-ab-*.json）；bin/peter-vm linux_env 新增
  PETER_LINUX_JVM_OPTS 通道（仅 CLI，文档注明）。
- 结论：换包 9-15s→7-11s 靠 JVM 参数无空间（已榨干）；
  下一步靠常驻预热/session 池/转换缓存与错峰窗口。

## Berberis 真实函数/JNI（2026-12-27 18:33）
- brotli 真实解压 0.002s PASS，JNI_OnLoad+GetEnv 回调
  PASS，RSS 73MB；Fossify arm64 库预检 8/12 load，
  4 缺系统库命名空间不可达。

- 2026-12-27 GMS探针：probeapp 418KB blockers=[]；窗口未开 INFRA（avail265-564MB/Balloon6.3-6.4GB），待≥800MB跑 run-probes.sh 5case。
- 2026-12-27 Berberis host-stub：Fossify arm64 load 8/12→12/12、Signal 12/12（RSS~73MB）；真因是宿主缺 x86_64 NDK 库而非 guest 命名空间，stub 调用只返回0，功能面待 shim。

## apksim 首帧基准（2026-12-27 21:22）
| 样本 | first-frame | 总耗时 | 峰值RSS | 截图 |
|---|---|---|---|---|
| NerdCalci 4.9.8 冷/热 | 2451/1688ms | ~3/2.0s | - | 16KB 非黑 |
| Fossify 1.14.3 37MB | 2415ms | 3.1s | 258MB | 21KB 真UI |
| peter-probe 2.36MB | 4121ms | 4.8s | 348MB | 160KB 非黑 |
对照 android-simulator hello 51.6s/PSS~486MB；QEMU 冷启
300s+。apksim 为快速预筛层速度/内存最优。

## apksim 首帧矩阵补齐（2026-12-27 21:52）
| 样本 | first-frame | 总耗时 | 峰值RSS | 截图 | 结果 |
|---|---|---|---|---|---|
| K-9 Mail 26.1 冷/热 | 7540/5163ms | 10.0/5.8s | 379/283MB | 74KB 非黑 | PASS |
| NewPipe 0.29.3 | 8042ms | 10.4s | 314MB | 81KB 非黑 | PASS(libsqliteJni真加载) |
| F-Droid 2.0.3 | 10568ms | 13.3s | 377MB | 49KB 非黑 | PASS |
| AntennaPod 3.13.0 | 7372ms | 9.7s | 279MB | 68KB 非黑 | PASS(simulator曾FAIL) |
| Signal 8.39.5 118MB | —(framework 10573ms) | 16.0s | 577MB | 无 | FAIL WebRTC替身缺构造器 |
累计 7 样本 6/7 首帧通；对照 simulator 同类 130–290s、QEMU 冷启 300s+。

## apksim 交互基准（2026-12-27 22:46）
| 样本 | 动作 | 总耗时 | 结果 |
|---|---|---|---|
| NerdCalci 4.9.8 | tap-text+type 7+8+nodes+shot+back | 7.3s | 结果节点 text=15，截图非黑 |
| Fossify 1.14.3 | permission allow+nodes+shot | 6.3s | 3项媒体权限全授 |
| F-Droid 2.0.3 | permission deny+shot | 6.6s | 通知权限被拒，UI正常 |
单命令回复 0.0–0.11s；对照 QEMU 同类交互需 boot 300s+ 且服务常抖动。
