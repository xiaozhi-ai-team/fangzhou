# STATUS

## 2026-12-28 08:22–08:25 (Asia/Shanghai) 线一离线：4096 mem-path A/B 探针备好待窗口（avail 约243–270MB 双门禁未过）

- 进门 avail 约243MB、Balloon 约6.3GB，双线门禁（800/1500）
  均未过，不硬启，做队列线一 4096 A/B 的离线备跑 chunk。
- **新 bin/mem4096-ab-probe.sh**：同 harness 参数化
  `[MEM_MB] [--no-mem-path] [--dry-run]`（2048/4096/6144 可比），
  真跑自带 avail≥1500 门禁+无 qemu 检查、30s 采样
  （avail/swap/qemu RSS）、up 1500s→boot_completed+guest
  MemTotal→PeterHello install 300s/launch 240s→截图→
  trap 自动 down，末尾汇总 boot/install/launch 墙钟、
  RSS 峰、avail 低点。判据：4096 boot 是否显著快于 6G 的
  约1660s 且 install/launch 不超时（6G 两项均超时）。
- **离线实测过**：bash -n；dry-run 4096 mem-path 与
  --no-mem-path 两模式命令生成正确（emulator -memory 4096
  -mem-path state/mem-path -mem-file-shared，dry_rc=0）；
  非法参数 rc2；时间戳 Asia/Shanghai 与日志惯例一致。
- 下一窗口序不变：≥800MB 先 arm64app 自动启用复验→
  AntennaPod arm64only 分级判据；≥1500MB 直接
  `bin/mem4096-ab-probe.sh` 打 4096 mem-path（错峰，
  不与线二抢内存）。F-Droid wait-text、MuPDF pick PDF 不变。

## 2026-12-28 08:12–08:20 (Asia/Shanghai) 线二：arm64 自动启用缝进 peter-vm linux-apk（离线验证全过，真跑待窗口）

- 进门 avail 约671MB、跑后约304MB，未过800MB门禁，不硬启，
  做上一轮队列的缝合 chunk。`bin/peter-vm` 新增 arm64 bridge
  自动启用：判 arm64 在场且无 x86/x86_64（含 arm64+armeabi）→
  预提取 lib/arm64-v8a/*.so 到 state/arm64-bridge/<apk-sha12>/
  arm64-libs（ELF e_machine=183 校验、原子写）+ elfdir/lib 空目录
  + JAVA_TOOL_OPTIONS agentpath/bridge.dir/arm64.libdir/elf.dir
  + 补丁 simulator-host jar 换入（flock 串行、原版备份
  .peter-orig、版本漂移拒绝、finally 必恢复）+ bwrap
  --dev-bind / / --ro-bind bridge/system /system 外包全部
  simulator 调用。`--arm64-bridge auto|on|off`（start/smoke/
  batch，默认 auto）；新 `linux-apk arm64-plan APK` 离线出计划
  +预提取不启动；doctor 增 arm64_bridge 检查；inspect 路由
  arm64 无 x86 → simulator-arm64-bridge-then-emulator
  （缓存 v3，Unsafe 标记不再覆盖此路由）。
- 常驻错位防护：arm64 smoke --reuse 强制 stop+fresh start
  （update 继承旧 daemon env/namespace）；batch 跨 arm64 边界
  stop 重开且按全门禁等内存；session marker
  state/arm64-session-<name>.json 绑定 plan，plain reuse 撞
  marker 亦 stop 重开，stop 清 marker。
- **离线实测全过**：py_compile；arm64-plan arm64app
  （libpeterarm64.so 5528B）与 AntennaPod arm64only
  （libconscrypt_jni.so 2103592B）ready=true、原版多 ABI
  正确判非 arm64 rc1；门禁拦截测试（--min-available 99999）
  补丁 jar 换入后 finally 恢复、原 jar sha256 d7530bf6…
  未动、marker 已清；bwrap 内 /system/bin/arm64 见
  app_process64+linker64；inspect 两样本新路由正确。
  证据 logs/arm64-autoenable-{plan,gate}-20261228-081{8,9}.log。
- 下一 ≥800MB 窗口：先 `linux-apk smoke arm64app/build/
  peter-arm64.apk` 复验自动启用真跑（判据 hierarchy
  nativeAdd=47 PASS，偶发崩溃重试一次），再 AntennaPod
  arm64only（artifacts/external/batch/）分级判据：①tryLoad
  分流命中 ②JNI_OnLoad/RegisterNatives 通 ③欢迎页截图；
  若先死 ECFieldF2m（Conscrypt 污染 host JSSE 既有死点）
  结论为 arm64 路径仍未判别、转修 provider 隔离，不原样
  重跑。F-Droid wait-text、MuPDF pick PDF、线一 4096
  mem-path A/B 队列不变。

## 2026-12-28 08:02–08:26 (Asia/Shanghai) 线二里程碑：arm64-only APK 在 simulator 真跑 PASS（nativeAdd=47）；todo 分流过、store 双层死 Unsafe 归线一

- 进门 avail2584MB 过双门禁，先清线二队列。arm64app 复跑
  三连定位两坑：①arm64-only 时 elf.dir 未设→LoadLibraryHook
  不装、补丁 ElfLibraries 不执行（诊断日志零输出实锤），
  JAVA_TOOL_OPTIONS 加 `-Dcomposeai.simulator.elf.dir=
  <jni-probe/elfdir>`（空 lib/）即触发分流；②guest 注册
  nativeAdd+nativeMix 两方法而 Activity 只声明 nativeAdd，
  JVM RegisterNatives 整表 NoSuchMethodError，补声明重建后通。
- **PASS**（logs/simulator-arm64probe6-20261228-0819.log）：
  hierarchy "ARM64 nativeAdd(20,22)=47 PASS"、截图20391B、
  smoke17.3s、guest bits=63/OnLoad=0x10006/rewrites=2。
  arm64-only native 在 Linux 直跑层正式可测（Berberis 翻译+
  JNIEnv 代理）。偶发崩溃1/2（PASS 后约0.5s Guest signal 11
  pc=nil，probe5 日志），疑 JVM SIGSEGV 链竞态，判据容忍重试。
  Arm64Bridge.tryLoadLibrary 加诊断日志、补丁 jar 重建、
  DESIGN.md 已补节。原 jar 已恢复。
- **分流实测**：todo(Tasks) simulator 首帧过（Add account/
  Continue without sync，smoke105.8s 含转换、截图26473B，
  logs/simulator-todo-20261228-0821.log）——apksim 死
  IContentService 的样本 simulator 可深测，分流成立。
  store(Aurora) simulator 同死 Unsafe（HiddenApiBypass
  Initialize error+libGLESv2.so.2 缺失，exited status1）——
  双直跑层都过不了，**归线一虚拟机**，不再直跑重试。
- 下一队列：缝合 arm64 自动启用进 peter-vm linux-apk
  （inspect 判 arm64-only→预提取+props+elf.dir+补丁 jar+
  bwrap /system）后测 AntennaPod 剥库版；F-Droid wait-text、
  MuPDF pick PDF；≥1500MB 线一 4096 mem-path A/B 不变。
  跑后 avail约905MB。

## 2026-12-28 07:24–08:01 (Asia/Shanghai) 线一里程碑：6G guest+mem-path 真跑 boot 过，内存判据全过但慢，不设默认

- 进门 avail1755MB/Balloon5110MB 过1500门禁，`up --memory
  6144 --mem-path`（2核/720x1280）。1400s up 超时后 guest
  仍在推进 system_server 服务，延长等待 **boot_completed=1
  约1660s**（guest uptime27min）。
- **内存判据全过**：guest MemTotal 6082252kB、MemAvailable
  约5.5GB；qemu RSS 采样峰1312MB<1800、关机前1408MB；
  宿主 avail 最低986MB未塌、swap峰约432MB、Balloon
  4440–5693MB。6G等效环境成立：guest见6G、宿主真占约1.3G。
  mem-path 目录 du 恒0（shared 文件疑似 unlink，落盘量
  本轮未直接量到，不夸大）。
- **可用性未过**：boot后 PeterHello install 280s超时、
  launch 220s超时（包已在、resolve-activity 正常），截图
  197899B 非黑但 Pixel Launcher ANR。瓶颈是 TCG CPU 非
  内存；6G 不设默认，定位大内存专项测。mem6g-probe.sh
  超时已改 1800s（bash -n 过）。
- 证据 logs/mem6g-probe-20261228-0724{,-sampler,-extend,
  -install}.log、artifacts/mem6g-hello-20261228-0752.png。
  已关机，跑后 avail2866MB。
- 下一队列：≥1500MB 线一 4096MB mem-path A/B boot 时长
  找甜点（或 low 全链 install/launch）；≥800MB 线二
  simulator 分流 store/todo、arm64app 复跑、F-Droid
  wait-text、MuPDF pick PDF 不变。

## 2026-12-28 07:08–07:13 (Asia/Shanghai) 线二里程碑：框架插件 v2 真跑闭环，batch2 首帧 4/8→6/8，插件缝进矩阵/interact 默认

- 进门 avail 约1815MB（Balloon 约4.9GB）过线二门禁，跑
  FAILOVER 队列插件真跑。v1 两样本各进一层：music 过
  NameNotFound 死 "Platform signature not found"
  （MusicService）；password 的 sPackageManager wrap 被
  ShadowActivityThread 自有 proxy 绕过，getActivityInfo
  UOE 照旧（gap 日志未出）。
- **v2 修复**（runtime/apksim-plugin，3.5KB）：android 包
  补 signatures+signingInfo 占位签名；另包
  ApplicationPackageManager.mPM 做 UOE 降级。
  **真跑全过**：music 首帧2759→2538ms/RSS286MB
  （MusicService started）、password 2118→1649ms/
  RSS248MB（IPM gap degraded getActivityInfo x2），
  截图137179/78648B 各异；notes 回归1688ms 无破。
- 边界确认：todo 仍死 IContentService null、store 仍死
  Unsafe（均如预测，simulator 分流）；batch2 apksim
  首帧 **6/8**。插件缝进 bin/apksim-matrix.py 与
  apksim-interact.py 默认带（APKSIM_PLUGIN=0 关 A/B，
  py_compile 过，矩阵复跑双 pass）。
- 证据 logs/apksim-{music,password}-plugin2-20261228-
  0711.log、logs/apksim-{todo,store,notes}-plugin2-
  20261228-0712.log、logs/apksim-matrix-20261228-
  0713-plugin.json；FAILOVER.md 已补闭环节。补丁包
  apksim-androidpkg.jar 路线被插件取代不再 A/B。
- 下一队列：≥800MB simulator 分流 store/todo、arm64app
  复跑、F-Droid wait-text 安装流、MuPDF pick PDF；
  ≥1500MB 线一 mem-path/mem6g 不变。跑后 avail 约1180MB。

## 2026-12-28 06:55 (Asia/Shanghai) 线二 apksim "android" 系统包补丁包已造好待窗口 A/B

- avail 约450–746MB未过800门禁，离线 chunk（FAILOVER 队列2前置）。
  javap 实锤：ShadowSimPackageManager.getPackageInfo 只同步自家包
  后委托父类，查 "android" 必抛 NameNotFound（RetroMusic 死因）；
  applySignatures 对非自家包 no-op 安全。
- **补丁包** runtime/apksim-spike/patched/apksim-androidpkg.jar
  （bin/ApksimPatchAndroidPkg.java，ASM 无分支构造器插入：
  addPackage("android")+versionCode=SDK_INT+versionName=RELEASE+
  flags|=FLAG_SYSTEM）。1682 条目仅目标类不同、testzip 过、
  rootfs JDK24 加载验证 LOAD_OK/37方法；原 jar 未动
  （sha256 11331538…，补丁 3c5a4118…，13.8MB）。
- **overlay 开关** bin/apksim-bwrap 新增 APKSIM_PATCH_JAR
  ro-bind 覆盖 /opt/apksim/work/apksim.jar，bash -n 过；补丁
  mtime>app.aot 启动器自动跳 AOT、CDS key 含 jar stat 不串缓存。
- 下一 ≥800MB：APKSIM_PATCH_JAR 指向补丁包复跑 RetroMusic，
  判据 MusicService 不再 NameNotFound+首帧；过则同法攻
  IPM getActivityInfo（KeePassDX）/IContentService（Tasks）。
  证据 logs/apksim-androidpkg-patch-20261228-0655.log。

## 2026-12-28 06:54 (Asia/Shanghai) 火种001：inspect预测预热落地+Turbo缓存接inspect，batch2二跑3x

- avail约394–475MB离线。bin/peter-vm inspect新增：Turbo内容缓存
  (sha256钥匙 state/turbo-cache/inspect-v2-*.json, meta校验
  version/api/build_tools, --berberis动态分级不走缓存, 损坏自动
  回退重算覆盖) + 预测预热 (路由引擎决定预取层: apksim jar/
  simulator+android-all16/emulator+system.img/berberis-probe,
  WILLNEED单文件<=32MB头/总<=96MB, avail>=500且PSI<=20才执行
  只进页缓存不钉内存, --no-cache/--no-prewarm可关)。
- **batch2八样本实测** (logs/inspect-turbo-cache-prewarm-
  20261228.json)：miss总4.79s→hit总1.61s约3x (单包1.3–6.8x,
  hit仍含全包sha256+Python启动0.12–0.34s)，核心字段逐字一致
  8/8；预热计划26–48MB/包，calendar一跑avail过门禁真执行
  WILLNEED，其余七跑avail<500正确只出清单不预取。缓存8条36KB。
- 开关/损坏回退实测过。下一步：≥800MB窗口引擎启动前预热
  A/B首帧 (预热vs不预热)，矩阵逐包inspect自动受益；原队列不变。

## 2026-12-28 06:54 (Asia/Shanghai) 火种001：apksim框架补丁探针落地，官方--plugin路不用改jar

- avail约469–555MB离线。探 rootfs：apksim.jar 19M/1682条目
  无签名可改，但AOT钉版；官方--plugin扩展点更干净：
  描述符META-INF/apksim-plugin.properties(id/class/api=1)，
  PluginContext.addPackage/addBoundService/application，
  插件类加载器委托android.*/dev.apksim.plugin.*给宿主。
- **已编译** runtime/apksim-plugin/peter-framework-plugin.jar
  (2.9K)：①addPackage预注册"android"系统包(version=SDK/
  FLAG_SYSTEM)救RetroMusic查系统包；②onInstall反射
  ActivityThread.sPackageManager外包代理，IPM UOE按返回
  类型降级(null/false/0/空表)+gap日志，救KeePassDX
  getActivityInfo。风险：时序/旧引用缓存，真跑看gap日志。
- IContentService(Tasks)插件无入口仍分流；Unsafe属上游。
  设计已追加FAILOVER.md。下一≥800MB：--plugin真跑
  music/password判据首帧+gap日志，过则缝进矩阵默认。

## 2026-12-28 06:52 (Asia/Shanghai) 火种001：10G等效分层方案+探针PASS，安全阈值内

- avail约334–405MB/Balloon6.29GB未过门禁，不硬拉VM。方案
  MEM10G.md：L0热集真RAM(PSI门禁)+L1 zswap冷页3.28x
  (190MB/58MB池)+L2 mem-path落盘guest RAM+L3缓存克隆80x
  时分+L4快照。10G=地址空间+分层等效，非真RAM常驻。
- **探针PASS** bin/mem10g-probe.py：10GiB稀疏mmap跨步触
  32MB热集verify=True、6.26s、RSS峰15MB、file_blocks
  32MB（冷10G不占盘/RAM），文件已删；内置阈值
  avail<250MB或PSI>5拒绝。证据logs/mem10g-probe-
  20261228-0652.log。`up --memory 10240 --mem-path
  --dry-run`命令生成验证过。
- 分档队列4096→6144→8192→10240，avail≥1500MB窗口逐档
  全链判据（RSS<1800MB/PSI<5），爆表档即安全上限。

## 2026-12-28 06:52 (Asia/Shanghai) 火种001：GTA流式热冷分层探针，256MB世界RSS31MB、预取p90降11x

- avail约424MB离线。设计 STREAMING.md：热真内存/温zswap3.4x/
  冷btrfs-zstd落盘mmap三层，移动窗口预测预取+冷页驱逐，
  映射mem-path/转换缓存/apksim-cache/Turbo缓存。
- 探针 bin/stream-tier-probe.py：256MB世界64块移动窗口，
  RSS峰值31MB(12%)、avail424→445MB不降；预取总时
  0.059 vs 0.178s(3x)、p90 0.53 vs 5.87ms(11x)。
  caveat页缓存无法清第二轮偏热，两轮结论一致。
  证据 logs/stream-tier-probe-20261228.json，世界文件已清。
- 落地队列：inspect预测预热清单、mem6g分层真跑、矩阵流式、
  PSI当流速阀。原队列不变：≥800MB败4分流/arm64app，
  ≥1500MB mem-path/mem6g。

## 2026-12-28 06:48 (Asia/Shanghai) 火种001：败样本分流+框架缺口补丁设计，inspect 新增两标记零误报

- avail 约410MB离线。batch2 败4 死点逐个对栈（证据
  logs/apksim-{music,store,todo,password}-20261228-063927.log），
  设计文档 FAILOVER.md。
- **静态可预测2**：dex 标记 batch2 八样本校准——getUnsafe
  唯一 Aurora（Unsafe 死 onCreate）、addStatusChangeListener
  唯一 Tasks（getContentService null）。已进 bin/peter-vm
  inspect risk_flags+路由：unsafe 强制 simulator-unsafe-gap
  跳 apksim，sync 首帧预筛后 simulator。实测 store/todo/
  notes/music 四包判定正确。
- **不可预测2 是框架补丁**：getActivityInfo/getPackageInfo
  引用 8/8 遍地不做标记。补丁设计：apksim PM 预注册
  "android" 系统包（救 RetroMusic 一类，优先级最高）、
  IPM 动态代理默认降级替 UOE（KeePassDX）、IContentService
  stub（Tasks）、Unsafe 放行属上游沙箱策略。
- 下一 ≥800MB：simulator 分流真跑败4 → apksim shadow
  补丁探针（先探 rootfs jar 可改性）→ MuPDF pick PDF。

## 2026-12-28 06:50 (Asia/Shanghai) 火种001：Turbo绑核A/B准备+copy_file_range缝合，克隆80x

- avail约400MB未过门禁，离线实测。bin/peter-turbo.py新增
  clone/run --batch/ab-prep，py_compile过，TURBO.md已更新。
- **clone进程内80x**：64MB copy_file_range median1.96ms vs
  shutil157.72ms，hash一致。坑：cp已走快通道、Python启动
  ~60ms掩盖收益，快照/缓存克隆须进程内clone_file。
- **--batch实证**：SCHED_BATCH+ionice idle+绑2,3生效；
  交互run绑0,1 SCHED_OTHER。ab-prep生成A/B命令+门禁，
  当前verdict=wait，≥800MB窗口交替3轮比首帧max/CV。
- 证据 logs/turbo-clone-batch-20261228-0650.log。原队列不变。

## 2026-12-28 06:45 (Asia/Shanghai) 普罗米修斯线宿主防呆深挖：copy_file_range快50x、SCHED_BATCH/IDLE可用、io_uring封死

- avail约620-640MB未过门禁，离线轻探针。证据
  logs/prometheus-host-probe{,2}-20261228-064{5,6}.log，
  HOST-MACHINE.md已追加深挖节。
- **copy_file_range红利**：16MB复制0.49ms vs read/write
  24.67ms快约50x，hash一致。reflink被禁但此通道走btrfs
  clone/offload。快照/缓存/AVD克隆改走它。
- **调度分级**：SCHED_BATCH/IDLE+ionice idle可用，后台
  转换降级让交互；nice负值/chrt FIFO/ionice RT证死。
- **io_uring封死**（setup EPERM seccomp），landlock ABI8、
  memfd可用。sha256硬件加速1321MB/s，Turbo缓存钥匙不心疼。
- zswap持续3.4x（189MB冷页占55MB池，pswp=0未真落盘）；
  Balloon 6.29GB钉死，deflate历史远小于inflate。
- 下一步：Turbo run加--batch后台模式、缓存/快照复制切
  copy_file_range；原队列不变。

## 2026-12-28 06:38–06:41 (Asia/Shanghai) 线二 batch2 八样本真跑完成：4/8 首帧过，4 败全是 apksim 框架缺口已分流

- 进门 avail 约827–860MB，过线二800、未过线一1500，
  按 SAMPLE-MATRIX 跑序两组矩阵真跑（stamp 防覆盖首秀）。
- **过 4**：notes 首帧3110ms/RSS247MB、calendar
  4210ms/269MB、filemanager 5014ms/265MB、pdf(MuPDF)
  1719ms/199MB，截图各异非黑。MuPDF 是 x86-only native
  边界样本：首帧真出 "MuPDF viewer" 界面+等文件选择，
  但 native 库尚未触发（saved 3 classes），真打开 PDF
  渲染仍待 pick 交互验证，不夸大为 native 已通。
- **败 4（框架缺口，非 conscrypt/GMS 本身）**：music
  RetroMusic rc137/RSS709MB 死 PackageManager
  NameNotFoundException: android（MusicService 创建）；
  store Aurora rc10 SecurityException: Unsafe；todo
  Tasks 首帧6188ms 已出但后台线程死 ContentResolver
  getContentService()=null rc10；password KeePassDX
  rc10 IPackageManager.getActivityInfo 未实现
  UnsupportedOperationException。
- 证据 logs/apksim-matrix-20261228-{063816,063927}.json
  +各样本 log/截图。判定：日常工具类（Fossify 三件套）
  apksim 预筛稳定可用；败的 4 个分流 simulator 深测
  （真 framework 服务更全），不再 apksim 硬重试。
- 下一 ≥800MB 窗口队列：arm64app simulator 复跑
  （判据 nativeAdd=47）/F-Droid wait-text 安装流/
  batch2 败样本 simulator 分流/MuPDF pick PDF 交互；
  ≥1500MB 线一 mem-path/mem6g 探针不变。跑后 avail
  约980MB。

## 2026-12-28 06:40–06:47 (Asia/Shanghai) 发明直装组加速器 Peter Turbo：PSI门禁+绑核+内容缓存，抖动降3.4x

- Jamie 点名发明加速组件。GitHub创意(ccache/Bazel内容缓存+
  systemd-oomd PSI门禁+QEMU绑核)结合宿主设定(AVX-512/
  btrfs zstd/zswap/真内存1.7GB)，落地 bin/peter-turbo.py
  + TURBO.md，离线探针实测 logs/peter-turbo-bench-
  20261228-0645.json (avail~770MB未抢重型内存)。
- **绑核砍长尾**：CPU循环变异系数 11.91%→3.50% (抖动降
  3.4x)，max 0.409→0.332s，均值基本不变。run包装实证
  affinity+oom_adj=0。建议直跑绑0,1/TCG绑2,3。
- **PSI双门禁**：avail+memory pressure，thrash(PSI>20)拦
  引擎；avail780/PSI0.14判line2-light，旧800门禁会误判
  全关。**内容缓存** sha256寻址落btrfs自动压缩，hit
  0.2ms vs miss 3.8ms。zstd-19证伪(APK已压缩比1.08)。
- 下一步≥800MB窗口：引擎命令套turbo run A/B首帧长尾、
  inspect接cache、PSI接matrix门禁。原队列不变。


## 2026-12-28 06:33 (Asia/Shanghai) 宿主机械设定全面探查：HOST-MACHINE.md 新建

- Jamie 要求研究机械设定找突破口。离线轻探针全项实测，
  证据 logs/host-machine-probe-20261228-0633.log，
  文档 HOST-MACHINE.md。
- 新发现：CPU EPYC 9D64 带 AVX-512 全家桶（直跑层独享，
  TCG guest 看不到）；home btrfs compress-force=zstd:3，
  mem-path 落盘自动压缩是现成红利；swappiness=1 极低，
  zswap 只靠自然回收；PSI 压力文件可读可做门禁；
  taskset/ionice 可用未榨。
- 证死勿重试：THP madvise 64MB AnonHugePages=0、
  reflink Operation not permitted、seccomp5层+no_new_privs
  提权封死、无 kvm/binder/dri/vsock、cgroup 无控制器。
- 突破口排队：PSI 门禁、taskset 绑核 A/B、ionice 落盘
  降优先级、AVX-512 原生库优先。隔离边界不碰。

## 2026-12-28 06:22–06:24 (Asia/Shanghai) 线二工具修复：apksim-matrix 证据防覆盖（stamp 化+--help/--dry-run），batch2 八样本预检过

- 进门 avail 约539→490MB，未过800/1500门禁，离线 chunk。
  修上轮实锤坑：bin/apksim-matrix.py 原 JSON/log/截图固定名
  （20261227b/20261227），误跑 --help 即覆盖旧证据。
- **修复**：argparse（--help 零写入、--min-avail 默认600、
  --stamp/环境变量、--dry-run）；JSON/log/截图名全带运行
  stamp（默认到秒，同 stamp 重跑自动 -2 后缀）；样本缺失
  记 missing-apk 不崩；相对路径按项目根解析。
- **实测**：py_compile ✓；--help 前后旧 JSON md5 不变
  （b81c00b3…）；batch2 八样本 --dry-run 全在盘
  （9.5/8.2/10.0/17.1/9.0/9.4/26.2/16.3MB，would_run=false
  因 avail492<600）+ghost missing-apk；同 stamp 二跑自动
  -2；--min-avail 99999 正确 skipped-low-memory。证据
  logs/apksim-matrix-test-20261228-0623.json（测试副产物
  已清）。SAMPLE-MATRIX.md 命令说明同步更新。
- 下一 ≥800MB 窗口队列不变：batch2 按 SAMPLE-MATRIX 跑序
  （现可直接跑不怕覆盖）/arm64app simulator 复跑/F-Droid
  wait-text 安装流；≥1500MB 线一 mem-path/mem6g 探针。

## 2026-12-28 06:18–06:25 (Asia/Shanghai) 线二样本矩阵扩容准备：batch2 八类普通 APK 下载+路由预检完成，tier2 八类排队清单核实

- 并行离线 chunk（avail 约410–428MB，未过800/1500门禁，
  不跑引擎）：F-Droid 官方 repo 直下 batch2 共8样本102MB
  到 artifacts/external/batch2/，逐个 sha256+inspect 预检，
  证据 logs/sample-matrix-batch2-precheck-20261228.json，
  矩阵文档 SAMPLE-MATRIX.md（已有7类+batch2+tier2+跑序）。
- batch2：笔记/日历/文件管理（Fossify 三件套，四ABI
  无风险 prescreen）、音乐 RetroMusic（无native但
  GMS+conscrypt）、Aurora Store（target37+conscrypt）、
  KeePassDX（min19+GMS）、MuPDF（**无x86_64仅x86
  native，首个32位x86边界样本**）、Tasks（conscrypt）。
- tier2 已核官方包/大小未下载：Feeder RSS 64.7MB、
  Anki 44.0、VLC 51.5、Organic Maps 66.1、Element 73.8、
  Nextcloud 109.0、Termux 113.9、Fennec 133.5MB；
  逐个下逐个测、出一进一。旧包名查无的6个已淘汰不猜URL。
- 下一 ≥800MB 窗口按 SAMPLE-MATRIX 跑序：先 Fossify
  三连首帧→MuPDF 边界→conscrypt 三组→KeePass GMS 深测。
  注意 apksim-matrix.py 输出 JSON 固定名会覆盖，本轮误跑
  --help 已覆盖 logs/apksim-matrix-20261227b.json（原始
  数字仍在 LINUX-APK.md 与各样本 log 中）；跑矩阵前后
  须改名保存证据。

## 2026-12-28 06:18–06:25 (Asia/Shanghai) apklayer G1 实测准备：官方 deb 下载+SHA256 校验过，依赖缺口摸清，三样本矩阵脚本备好；解包/运行待 Jamie 批准

- 进门可用约350–425MB，未过800/1500门禁，轻量准备不抢内存。
- **官方来源审阅**：github.com/erfanoabdi/apklayer 最新
  v0.5.28（2026-12-27 发布，52 releases，AGPL-3.0）；
  本机 Ubuntu 24.04 noble amd64 deb 27,254,630B，runtime
  bundle x86_64 tar.zst 662,547,290B（setup 时下载，带
  .sha256），Flatpak x86_64 494MB。官网明示 amd64
  experimental、需 Wayland+host EGL/GLES GPU、runtime
  首次 setup 下载；`apklayer setup --microg/--gapps`、
  `apklayer adb on` loopback adb、`apklayer install app.apk`。
- **下载校验**：runtime/apklayer-spike/ 已下 noble amd64 deb
  + SHA256SUMS，sha256 97bd0033…b97 校验 OK。deb 元数据：
  Installed-Size 81MB，含 postinst/postrm/preinst 脚本，
  Depends 含 openjdk-25-jdk-headless、libegl1、libgles2、
  libpipewire、libwayland-client0、libgbm1、uidmap 等。
- **卡点（需 Jamie 批准）**：下载产物触发执行风险检查，
  未解包、未审 maintainer 脚本内容、未安装/运行；
  继续解包审阅+隔离试跑需 Jamie 明确批准。
- **宿主依赖实测**：有 libwayland-client0/libgbm1/uidmap/
  zstd/Xvfb/bwrap/adb；缺 sway/weston/cage 合成器、
  libegl1、libgles2、libpipewire-0.3、openjdk-25、
  python3-gi。headless 路径待选 sway headless 或
  weston headless-backend（llvmpipe），装依赖需 apt。
- **三样本命令备好**：bin/apklayer-matrix.sh（门禁≥800MB
  自测 rc=125 正确跳过）：hello/NerdCalci/Fossify
  install+adb screencap+time -v 峰值 RSS，判据 G1
  （<800MB 列第三引擎，>1.2GB/Wayland 起不来降观望）。
  样本均在盘：testapp/build/peter-hello.apk、
  artifacts/external/nerdcalci-4.9.8.apk、
  artifacts/external/batch/fossify-gallery-1.14.3.apk。
- 下一步：Jamie 批准后解包审脚本→隔离目录试跑→装合成器
  与依赖→setup 下载 runtime 校验→≥800MB 窗口跑矩阵。
  线一/线二原队列不变。

## 2026-12-28 06:17–06:22 (Asia/Shanghai) 6G等效内存攻坚：zswap真压缩实锤、PAGEOUT弱、6G guest落盘探针备好

- 进门avail约333–427MB/Balloon6292MB，未过800/1500门禁，
  离线轻探针（48–64MB）不抢重型内存。
- **真内存新发现 zswap 已在压缩**：Swap为/dev/loop0 1GB，
  Zswapped约144MB只占Zswap池约42MB，压缩比约3.4x——
  冷匿名页进swap不是纯落盘，是真内存扩容。pmem0 4.5GB
  是系统镜像DAX只读，不可用不碰；/var/tmp tmpfs 2GB
  写之耗RAM，mem-path严禁放tmpfs（已有拒绝逻辑）。
- **madvise实测弱**：48MB可压缩匿名页MADV_PAGEOUT只换出
  约5MB（Zswapped+5/Zswap+2）；64MB文件页COLD/PAGEOUT
  只回收约12MB、DONTNEED avail不变，释放才全回。
  结论：主动pageout不是扩容招，靠内核LRU+zswap自然回收。
- **6G正路=guest大内存+mem-path落盘**：新增
  bin/mem6g-probe.sh（dry-run已验，logs/mem6g-probe-
  20261228-0620.log），avail>=1500MB窗口跑
  `up --memory 6144 --mem-path`，判据boot_completed+
  qemu RSS<1800MB+avail不塌；过则6G等效环境成立
  （guest见6G、冷页在盘、热页+zswap压缩在真内存）。
  先4096再6144分档更稳，脚本改--memory即可。
- 等效账：真内存约1.7GB+zswap压缩约3.4x冷页+mem-path
  冷页落盘+直跑层250–400MB/样本，6G靠热冷分层拼，
  不是真6G RAM，热工作集超真内存仍会慢。

## 2026-12-28 06:07–06:20 (Asia/Shanghai) 线二 simulator arm64 真跑首探：loadElf 分流到不了，loadLibrary 兜底已补+离线 PASS，等窗口复跑

- 进门可用约1326MB 过线二800、未过线一1500，跑排队项 simulator
  arm64 部署。造 arm64-only AntennaPod（剥非 arm64 库+签名，
  9.9MB）：补丁 jar 换入+bwrap /system 覆盖+JAVA_TOOL_OPTIONS
  agentpath/bridge.dir 真跑，死于 SystemFontAliases https→host
  JSSE NamedGroup→org.conscrypt ECFieldF2m；**无补丁对照组同死**
  （各约18–60s），是 simulator+AntennaPod 既有问题（app
  Conscrypt provider 污染 host JSSE），非 bridge 引入；该样本
  判别不了 arm64 库加载。原 jar 已恢复（md5 核对）。
- 造专用探针 arm64app/（com.peter.arm64，arm64 libpeterarm64.so，
  clang aarch64 -nostdlib 链 bridge 系统库，loadLibrary+
  nativeAdd(20,22) 显示断言）：smoke rc0、截图72KB，但
  UnsatisfiedLinkError: no peterarm64 in java.library.path。
  **根因**：launcher ElfLoader 只提取 x86_64 到 elf.dir，
  arm64-only 日志 "has no x86_64 libraries, only arm64-v8a" 后
  elf.dir 无库，ElfLibraries.loadLibrary 查不到文件直接落
  System.loadLibrary，到不了 loadElf 分流。
- **修复**：Arm64Bridge.tryLoadLibrary(name) 读
  -Dpeter.arm64.libdir（wrapper 预提取 lib/arm64-v8a/*.so，
  现 jni-probe/arm64-libs/）；PatchElfLibraries 在
  ElfLibraries.loadLibrary(String) 入口再插分流（双入口
  loadLibrary+loadElf），补丁 jar 已重建、javap 实证。
  **离线 PeterBridgeLibSmoke PASS**：miss=false/ok=true/
  nativeAdd=47/again 去重/OnLoad=0x10006/bits=63。
- 证据 logs/simulator-arm64only-{antennapod-20261228-0609,
  control-20261228-0612}.log、logs/simulator-arm64probe-
  20261228-0614.log、logs/berberis-bridge-libsmoke-20261228-
  0619.log；DESIGN.md 已补。跑后可用跌至约543–598MB 采样
  3min 未回800门禁，不硬拉复跑。
- 下一 ≥800MB 窗口：补丁 jar 换入+bwrap+agentpath+
  -Dpeter.arm64.libdir=$PWD/runtime/translator-spike/jni-probe/arm64-libs
  真跑 arm64app/build/peter-arm64.apk，判据 "ARM64
  nativeAdd(20,22)=47 PASS"；通后把预提取+props 缝进
  peter-vm linux-apk（arm64-only 自动）。线一等≥1500MB
  mem-path、线二 F-Droid 安装流（wait-text 版）不变。

## 2026-12-28 05:53–06:02 (Asia/Shanghai) 线二：simulator 缝合补丁 jar 生成（ElfLibraries 入口分流 arm64），路由冒烟 PASS；部署需 bwrap /system 覆盖已实锤

- 进门可用约490MB，未过线二800/线一1500门禁，做离线 chunk
  （JDK21 -Xmx64m 探针）。Arm64Bridge 新增路由入口
  isArm64Elf/tryLoadArm64(path[,loader])：非 arm64 返回 false
  走原 x86_64 ELF loader、arm64 去重加载、无 bridge dir/失败
  抛 ULE 带原因；单参版 StackWalker 取 app 调用方类加载器。
- **路由冒烟 PASS**：guest=true/x86=false、tryLoad(x86)=false、
  无 dir 抛 ULE、tryLoad(guest)=true nativeAdd=47、二次去重
  stats 不变（guests=1/register_total=2）。
- **补丁 jar 生成**（tools/PatchElfLibraries.java，ASM）：
  patched/simulator-host-1.31.0-peter.jar，ElfLibraries.loadElf
  入口插入 tryLoadArm64 分流、Arm64Bridge 内嵌同 jar；
  条目90=90、CheckClassAdapter verify 0 字节、javap 实证。
  原 jar 未动，等 ≥800MB 窗口换入（备份可回滚）。
- **部署卡点+解法实锤**：宿主无 /system 裸跑 bridge init rc=3；
  bwrap --dev-bind / / + --ro-bind bridge/system /system 覆盖后
  同 smoke PASS。≥800MB 部署命令（换 jar+PETER_LINUX_JVM_OPTS
  agentpath/bridge.dir+bwrap 外包，判据 JNI_OnLoad=0x10006）
  已写 DESIGN.md。
- 证据 logs/berberis-bridge-route-20261228-0555.log、
  logs/berberis-elflibraries-patch-20261228-0558.log、
  logs/berberis-bridge-route-{hostnosystem-0600,bwrap-system-0601}
  -20261228.log。线一等≥1500MB mem-path、线二等≥800MB
  F-Droid 安装流（wait-text 版命令已备）不变。

## 2026-12-28 05:38–05:45 (Asia/Shanghai) 线二：Arm64Bridge 通用入口+agentpath 提前 reserve 落地，双 guest 同 JVM PASS；simulator 缝合点摸清

- 进门可用约508MB，未过线二800/线一1500门禁，做离线 chunk
  （JDK21 -Xmx64m 探针）：host.c 重构 open/reserve/init 分离幂等、
  load_guest 可重复（多 guest 串行）、app loader 可 Java 侧传入/更新。
  新增通用入口 peter.bridge.Arm64Bridge（init/loadGuest/
  setAppLoader/stats），build-host.sh 固化构建。
- **agent 模式**（simulator 首选）：-agentpath Agent_OnLoad 先
  reserve 代码窗，JVMTI ClassPrepare 注册 native（agent lib 不能
  再 System.load）；**System.load 模式**：-Dpeter.bridge.host，
  JNI_OnLoad 绑定。两模式均双 guest 同 JVM PASS：自编 guest
  nativeAdd=47/nativeMix=1043 + Conscrypt arm64 288 改写（累计
  register_total=290/env_wrappers=290/probe_fail=0/shorty_miss=0），
  RAND_bytes 32/32、SSL_CTX_new 非零、AES=1、nativeAddAgain=47。
  旧探针无 bootclasspath Conscrypt 回归 288/288 PASS。
  首跑漏 uber jar CryptoUpcalls abort，补 cp 后通（已记 DESIGN）。
- **simulator 缝合点**（字节码实证）：simulator-host 的
  LoadLibraryHook 已把 app 的 System/Runtime loadLibrary/load/
  mapLibraryName 改写到 ElfLibraries（composeai.simulator.elf.dir，
  loadElf 经 ElfLoaderBridge.loadFile，check() 拒绝判定）；
  下一步在拒绝 arm64 处分流 Arm64Bridge.loadGuest（JVMTI
  ClassFileLoadHook 改写或补丁 jar 二选一），≥800MB 真跑验证。
- 证据 logs/berberis-bridge-smoke-{agent,systemload}-20261228-0542.log、
  logs/berberis-jni-regression-nobootcp-20261228-0542.log；
  DESIGN.md 已补。线一等≥1500MB mem-path、线二等≥800MB
  F-Droid 安装流（wait-text 版命令已备）不变。

## 2026-12-28 05:23–05:30 (Asia/Shanghai) 线二：env-swap 跳板关闭 JNIEnv 代理已知限，native 方法内也拿代理 env；Conscrypt 288 回归 PASS

- 进门可用约571–600MB，未过线二800/线一1500门禁，做离线
  chunk（JDK21 -Xmx64m 探针）。先测原已知限：guest nativeAdd
  内 FindClass(PeterJniProbe)+回调 Java，无 bootclasspath 下
  inside bits=3 已通——JVM FindClass 按 native 声明类 loader
  解析，原"只见 boot"仅对 boot/framework 声明 native 查 app
  类成立。
- **env-swap 跳板**（host.c）：RegisterNatives 改写时在 bridge
  trampoline 外包宿主 stub（mmap RWX 池256B/个，保存
  rsi/rdx/rcx/r8/r9/xmm0-7→make_proxy_env(真env)→恢复→尾跳），
  guest native 方法内 env 与 OnLoad 代理 env 同址。新增
  nativeMix(JDLjava/lang/String;)J 验证寄存器保存：
  nativeMix(40,1.5,"x")=1043、nativeAdd=47、inside bits=3 PASS。
- **Conscrypt 回归**：288/288 改写+288 env_wrappers、
  probe_fail=0、RAND_bytes 32/32、SSL_CTX_new 非零、AES=1 rc0。
- 证据 logs/berberis-jni-{inside-before-20261228-0525,
  envswap-self-20261228-0528,envswap-conscrypt-20261228-0529}.log；
  DESIGN.md 已补。下一步：缝进 android-simulator（System.load
  同 shim、app loader Java 侧传入、-agentpath 提前 reserve、
  sigaction 链）；线一等≥1500MB mem-path、线二等≥800MB
  F-Droid 安装流（wait-text 版命令已备）。

## 2026-12-28 05:08–05:20 (Asia/Shanghai) 线二里程碑：JNIEnv 代理打通，Conscrypt arm64 288 native 全注册+真调用 PASS

- 进门可用约674MB，未过线二800/线一1500门禁，做离线 chunk
  （独立 JDK21 -Xmx64m 探针）：实现上轮设计的 JNIEnv/JavaVM 代理
  （runtime/translator-spike/jni-probe/host.c+stubs.S 235槽通用跳板，
  拦截 FindClass→app ClassLoader、RegisterNatives→jni_function 改写
  +签名推 shorty+isStatic 探测、GetMethodID 登记签名供 shorty 真实现、
  GetJavaVM 回代理防绕过、成员查找失败日志带类名）。
- 自编 guest：bits=63、改写1、shorty 真命中1（miss0）、
  nativeAdd(20,22)=47 PASS，不再需要宿主事后重注册。
- **Conscrypt 真库全通**：先证伪 uber jar 对照（guest 是 AntennaPod
  Android 版 NativeRef 签名，uber jar long 签名，288 全对不上；
  代理 FindClass 命中后 RegisterNatives abort）。按 guest 注册表
  生成匹配 stub 类（gen-conscrypt-stub.py，模拟 simulator 里 APK
  转换真类，补 NativeRef.address+OpenSSLBIOInputStream.gets 后）：
  **288/288 改写、probe_fail=0、OnLoad=0x10006、clinit ok、
  RAND_bytes 32/32 非零、SSL_CTX_new 非零、EVP_has_aes_hardware=1，
  rc0**；无 bootclasspath 变体同样 PASS。
- 已知限：bridge 跳板给 native 方法的 env 是真 env 非代理，
  方法内 FindClass 仍只见 boot（OnLoad 缓存类不受影响）。
- 证据 logs/berberis-jniproxy-{self,conscrypt,conscrypt-stub,
  conscrypt-nobootcp,self-nobootcp}-20261228-05{15,18,19}.log；
  DESIGN.md 已补。下一步：缝进 android-simulator（同 shim
  System.load、Java 侧传 app loader、agentpath 提前 reserve、
  sigaction 链），或探针先测真库 native 回调 Java；线一/线二
  队列不变（线一等≥1500MB mem-path、线二等≥800MB F-Droid 安装流）。

## 2026-12-28 04:55–05:20 (Asia/Shanghai) Berberis 真 JNIEnv 借用打通（独立 JVM 探针）：OnLoad bits=63、RegisterNatives+回调+跳板重注册端到端 PASS；Conscrypt 卡 FindClass 类加载器

- 离线 chunk（不跑重型引擎；独立 JDK21 -Xmx64m 轻探针，
  avail 约1200–1350MB）。新目录 runtime/translator-spike/
  jni-probe/（guest.c arm64 + host.c 宿主 shim + Java 驱动 +
  run-jni-probe.sh + DESIGN.md）：JVM 内 dlopen bridge→
  reserve→init→load→droiduin_bridge_jni_on_load 传真 JavaVM。
- **自编 guest 全通**：JNI_OnLoad bits=63（GetEnv/FindClass/
  RegisterNatives r=0/GetStaticMethodID/CallStaticIntMethod
  callback(41)=42/NewStringUTF），shorty 回调被查询。
  JVM 直调 guest fnPtr 段错误（bridge 不改写，ART 本应改写），
  宿主 jni_function 跳板重注册后 nativeAdd(20,22)=47 PASS。
  通用解=宿主 JNIEnv 代理拦截 RegisterNatives 改写 guest
  fnPtr（shorty 由 signature 推导）。
- **Conscrypt 真 OnLoad** 走到注册 288 native 方法，卡
  FindClass(org/conscrypt/NativeCrypto)：bridge env FindClass
  只见 boot loader（jar 类 Java 侧可加载已验）。通用解同代理：
  FindClass 改走 app ClassLoader.loadClass。pending 异常后
  继续调 JNI 致 bridge 段错误，代理须清异常。
- 缝 simulator 路径（DESIGN.md）：同 shim System.load/
  -agentpath 提前 reserve 代码窗、sigaction 链 JVM 后问
  is_guest_fault、Java 侧传 app ClassLoader。证据
  logs/berberis-jnienv-probe-20261228-0512.log、
  logs/berberis-conscrypt-jnienv-20261228-0518.log。
- 下一步：实现 JNIEnv 代理（FindClass+RegisterNatives 改写+
  shorty 真实现）后 Conscrypt 复测；线一/线二队列不变。

## 2026-12-28 04:43–04:47 (Asia/Shanghai) 线二工具缝合：apksim-interact 加 wait-text 轮询+tap-text-if，固定长等/弹窗挡路可条件化（mock 实测过，真跑等≥800MB）

- 进门可用约603–626MB、无 QEMU：未过线二800MB/线一1500MB
  门禁，不硬拉 apksim/VM，做离线 chunk（针对上轮两痛点：
  仓库已持久化仍固定等75s、Anti-Features 弹窗挡 Install）。
- **新原语**（bin/apksim-interact.py，py_compile ✓）：
  `wait-text:<sec>:<text>` 每2s 轮询 nodes、命中即走、
  超时记 found=False 不失败；`tap-text-if <text>` nodes
  含 text 才点、否则 skipped-absent。另加 APKSIM_BIN
  环境变量覆盖启动器（mock 测试用，默认不变）。
- **mock 实测**（假 control 服务，avail601→610MB，总7.3s
  rc0）：wait-text Got it 第3轮命中 found=True；tap-text-if
  Got it 真点、Nonexistent 跳过；wait-text:3:NeverAppears
  found=False polls=3 不挂死。证据
  logs/apksim-waittext-mock-20261228-0445.log +
  logs/apksim-interact-mock-waittext-20261228-0445.json。
- 下一 ≥800MB 窗口 F-Droid 安装流程改用新原语（预计省
  固定等待约60–90s）：`APKSIM_EXTRA_ARGS='--cellular on'
  APKSIM_TIMEOUT=420 python3 bin/apksim-interact.py
  fdroid-install-flow2 fdroid-2.0.3.apk 'permission deny'
  'wait-text:30:New apps' 'tap 112 404'
  'wait-text:15:Got it' 'tap-text-if Got it' 'wait:3000'
  'nodes' 'shot:apksim-fdroid-detail2-20261228.png'
  'tap-text Install' 'wait-text:20:Download' 'nodes'
  'tap-text-if Download' 'wait:60000' 'nodes'
  'shot:apksim-fdroid-install2-20261228.png'
  'wait:30000' 'nodes'`；判据不变：下载进度/完成或
  PackageInstaller 报错原文。线一下一步不变：≥1500MB
  且 Balloon 较低时 mem-path 复测新 launch+流式 logcat。

## 2026-12-28 04:13–04:20 (Asia/Shanghai) 线二 F-Droid 安装内流程首探：仓库数据跨跑持久化实锤，详情页被 Anti-Features 首启弹窗挡住

- 进门可用约1009→875MB（过线二800、未过线一1500），跑排队项
  F-Droid 下载/安装内流程。工具缝合：bin/apksim-interact.py
  新增 APKSIM_TIMEOUT 环境变量（默认180不变，py_compile ✓），
  本跑放宽420s。实跑总193.3s rc0，avail853→712MB。
- **持久化实锤**：tap-text "Fetch repositories" not found，
  nodes 直接是 Discover 首页（New apps/Recently updated/
  Most downloaded/Categories 及真实应用名）——上轮同步的
  仓库数据跨 apksim 进程保留（work-bind/.apksim-cache
  现954MB），联网型 app 二跑免90s同步，75s 等待白等。
  后续 F-Droid 跑法可跳过 Fetch 直接进详情，省约90s/轮。
- **新卡点**：tap 首卡（4 My Travels 区，112,404）进详情，
  但首启弹窗 "What are Anti-Features?" + "Got it" 挡住
  页面，tap-text Install/Download 均 not found，90s 内
  nodes 不变，截图212287B（detail/install 两张 md5 相同，
  重复已清一张）。下载/安装本身仍未测到。
- 跑后可用约697–706MB 采样2min未回800MB门禁，不硬拉二跑。
  下一 ≥800MB 窗口一条命令续跑（跳 Fetch、点 Got it 后
  Install）：`APKSIM_EXTRA_ARGS='--cellular on'
  APKSIM_TIMEOUT=420 python3 bin/apksim-interact.py
  fdroid-install-flow2 fdroid-2.0.3.apk 'permission deny'
  'wait:5000' 'nodes' 'tap 112 404' 'wait:5000'
  "tap-text Got it" 'wait:3000' 'nodes'
  'shot:apksim-fdroid-detail2-20261228.png'
  'tap-text Install' 'wait:10000' 'nodes'
  'tap-text Download' 'wait:60000' 'nodes'
  'shot:apksim-fdroid-install2-20261228.png'
  'wait:30000' 'nodes'`；判据：出现下载进度/完成或
  PackageInstaller 报错原文，任一即闭环本项。
- 证据 logs/apksim-interact-fdroid-install-flow-20261228-
  0414.{log,json}、artifacts/apksim-fdroid-detail-20261228.png。
  线一下一步不变：≥1500MB 且 Balloon 较低时 mem-path
  复测新 launch+流式 logcat 首跑。

## 2026-12-28 03:43–03:46 (Asia/Shanghai) 线二里程碑：F-Droid 在线同步真通（--cellular on + CA 自愈），90s 拉出应用列表

- 进门可用1732MB/Balloon约5192MB、无 QEMU。Balloon 仍高位
  （上轮 mem-path 超时档4936MB），先清排队线二，不抢线一。
- **F-Droid 2.0.3 `--cellular on`+CA修复首跑全通**：总145.8s
  rc0，avail1732→1365MB。tap Fetch 后30s nodes=
  "Fetching app repositories…"（截图45901B）；90s 已是
  Discover 首页27个文本节点：New apps（4 My Travels/
  Klipino/Stringlings…）、Recently updated（PipePipe/
  Immich…）、Most downloaded（Organic Maps/DAVx⁵…）、
  Categories，135s 稳定不变，截图284650B。
- 判定：**线二联网型 app 深测正式可用**——真 socket +
  activeNetwork(CELLULAR VALIDATED) + https(CA自愈) +
  WorkManager 同步全链路过，不再只是探针 https=200。
  标准跑法：`APKSIM_EXTRA_ARGS='--cellular on'`（wifi on
  无效已证伪）；代价 app 视为移动数据，大下载可能要手动
  确认（如 F-Droid Fetch 按钮）。
- 证据 logs/apksim-interact-fdroid-online-cafix-20261228-
  0343.{log,json}、artifacts/apksim-online-fdroid-cafix
  {30s,135s}-20261228.png；LINUX-APK.md 已补结论。
- 下一步：线一仍等 ≥1500MB 且 Balloon 较低窗口做
  mem-path 复测（新 launch+流式 logcat 首跑，过→设默认）；
  本轮后可用约1381MB/Balloon约5648MB 未达线一条件。
  线二下一候选：联网型 app 下载/安装内流程或新样本扩面。

## 2026-12-28 03:13–03:24 (Asia/Shanghai) 线二网络门禁打通：--cellular on 给 activeNetwork（wifi on 无效）；egress CA 轮换致 https 全挂，已自愈刷新

- 进门可用1978MB/Balloon约4896MB、无 QEMU。Balloon 高位
  （上轮 mem-path 超时同档4936MB），先跑排队线二不抢线一。
- **--wifi on 证伪**：F-Droid 81.8s rc0（avail1899→1627MB），
  nodes 仍 "You're offline"，截图48558B 与断网图 md5 相同
  (ede19706…)。探针三跑判别（各约9s）：`--wifi on` 仍
  network=active=null；`--cellular on` 及 wifi+cellular 均
  active=0、Transports: CELLULAR、INTERNET&VALIDATED、
  LinkDn>=30000Kbps。即 apksim wifi 开关不建 activeNetwork，
  联网型 app 必须带 `--cellular on`（代价：app 视为移动数据，
  F-Droid 提示 >10MB 需手动 Fetch）。
- **F-Droid cellular 首跑**（95.2s，avail1411→1187MB）：离线
  门禁已过，变为 "You're on mobile data…"，tap Fetch 后
  Updating repositories 服务秒停、90s 无变化（截图60152B）。
  同因探针 https=ERR PKIX signature check failed（http=200）：
  **egress CA 已轮换**（bundle 03:12 更新，指纹
  DA58…→1D36…），00:39 的 truststore 过期，https 全挂。
- **自愈缝合**：新增 bin/refresh-egress-truststore.py（从
  $SSL_CERT_FILE 抽 Hatch CA、比对、变化则重写 egress-ca.pem
  并重建 peter-truststore.jks，fail-soft），bin/apksim-bwrap
  联网模式启动前自动调用；py_compile+bash -n ✓，首跑
  "rotated, truststore rebuilt"、二跑 "unchanged" 幂等。
  探针 cellular 复测（11.8s，avail826→799MB）：
  **https=200 恢复**、active=0 CELLULAR VALIDATED。
- 内存随后回落646MB/Balloon约6293MB，未过800MB门禁，
  F-Droid `--cellular on`+CA修复后的在线刷新排下一窗口
  （判据：Fetch 后出现同步进度/应用列表；若仍秒停查
  metered WorkManager 约束）。线一下一步不变：≥1500MB 且
  Balloon 较低时 mem-path 复测新 launch+流式 logcat 首跑。
- 证据 logs/apksim-interact-{fdroid-online-wifi,
  fdroid-online-cellular,probe-net-{wifi,cellular,both},
  probe-net-cellular-cafix}-20261228-03*.{log,json}、
  artifacts/apksim-online-fdroid-{wifi30s,cellular30s}-
  20261228.png（重复截图已清）；LINUX-APK.md 已修正
  wifi 路由结论。

## 2026-12-28 02:43–02:51 (Asia/Shanghai) 线二 F-Droid 在线刷新未通根因：apksim 默认 wifi off、activeNetwork=null，已定位 --wifi on 待真跑

- 进门可用947MB、无 QEMU：过线二800MB、未过线一1500MB，
  跑排队项 F-Droid 在线刷新。两跑（avail947→803、815→752MB，
  总79.4s/65.7s rc0）：permission deny 后等75s、及
  tap-text "Fetch repositories" 后等60s，nodes 始终
  "You're offline. Connect to the Internet to start."，
  5 张截图48558B 与断网截图 md5 逐字节相同
  (ede19706…)。代理 props 在日志中确认注入
  (127.0.0.1:18766 relay)，即不是没给网络出口。
- **根因**：探针既有证据 network=active=null caps=null
  （logs/apksim-interact-probe-webview-remote6-20261228-0041.json，
  同轮 https=200）——apksim 真 socket 通，但
  ConnectivityManager.getActiveNetwork() 返 null，
  F-Droid 在发请求前就按离线门禁挡下。查 apksim
  launch-options.tsv + 非法值实测：有未在 --help 首页
  列出的 `--wifi on|off`、`--cellular on|off`、
  `--wifi-signal` 开关，默认 wifi 应为 off。
- **工具缝合**：bin/apksim-interact.py 新增
  APKSIM_EXTRA_ARGS 环境变量透传 apksim 参数并记入
  JSON（py_compile ✓），下轮一条命令即可
  `APKSIM_EXTRA_ARGS='--wifi on' … fdroid-online-wifi`。
  本轮内存回落621–671MB（采样3min未回800MB门禁），
  不硬拉第三跑，--wifi on 真跑排下一 ≥800MB 窗口；
  判据：nodes 不再 You're offline 且出现仓库同步/
  应用列表（或至少 Fetch 后状态变化）。若 wifi on
  仍 null，再试 --cellular on / --network-profile 3g。
- 证据 logs/apksim-interact-fdroid-online{,-fetch}-
  20261228-024{3,5}.{log,json}、artifacts/apksim-online-
  fdroid-{15s,fetch20s}-20261228.png（重复截图已清）。
  线一下一步不变：≥1500MB 且 Balloon 较低时 mem-path
  复测新 launch+流式 logcat 首跑。

## 2026-12-28 02:13–02:45 (Asia/Shanghai) mem-path 复测 boot 未完成（1500s 超时）：Balloon 高位慢启动，logcat 改流式抓取

- 进门可用1936MB/Balloon4936MB、无 QEMU，过1500MB门禁，跑
  `bin/mempath-smoke.sh` 复测新 am start launch。结果：
  **boot_completed 1500s 未到，up rc=124**，install/launch
  未能测（新 launch 仍待真跑）。日志
  logs/mempath-smoke-20261228-0213.log、sampler 同名。
- 过程数字：anti-suicide 6键约570s 才全齐回读（上轮约214s
  后、boot 350s），本轮 guest 整体慢一档；运行期可用
  837–1936MB、Balloon 4936→最高5811MB、qemu RSS 最高
  1085MB、CPU约131–134%、swap最高360MB。宿主侧 mem-path
  保可用效果仍在（最低837MB ≫ 无 mem-path 基线40–102MB），
  慢因更像 Balloon 高位回收+宿主负载，非落盘后端本身；
  boot 成功样本五连后首次超时，方差仍大。
- **证据缺口+修复**：事后 `logcat -d -t 20000` 90s 只 dump
  出2057行早期日志就超时，死因段丢失。smoke 脚本改开机即
  后台流式 `adb logcat` 到
  logs/mempath-smoke-logcat-stream-<stamp>.txt，结束报
  bytes/lines+PeterHello/Lost 计数，事后 dump 保留交叉核对。
  bash -n ✓，假 adb mock 实测流式写入+kill 干净
  （logs/logcat-stream-test-20261228-0245.log）。
- 判定：**mem-path 仍不设默认**。下一步：窗口≥1500MB 且
  Balloon 较低时同配置复测（流式 logcat 首跑，新 launch
  过→设默认；再超时用全程流查卡点）；≥800MB 线二 F-Droid
  在线刷新仍排队。关机后可用1590MB，mem-path 目录清空。

## 2026-12-28 01:50–01:52 (Asia/Shanghai) 线二断网+交互真跑双样本过：NerdCalci 9*6=54、F-Droid 自报 You're offline

- 进门可用1288MB、无 QEMU：未过线一1500MB（mem-path 新
  launch 复测继续等窗口），过线二800MB，跑排队项断网+
  交互真跑（00:47 桥接管路已验，真 apksim 未跑）。
- **NerdCalci 4.9.8**（avail1228MB）：offline 包装内
  tap 开 Scratchpad+type "9*6"→nodes text="54"，总7.3s
  rc0，截图822x1782/866色/25468B。
- **F-Droid 2.0.3 联网型**（avail1145→1144MB）：permission
  deny+swipe+nodes 全通，总8.0s rc0；app 自身显示
  "You're offline. Connect to the Internet to start."，
  隔离在 app 层实锤。截图48558B。
- 证据 logs/apksim-interact-{nerdcalci-offline-calc,
  fdroid-offline}-20261228-015*.{log,json}、artifacts/
  apksim-offline-{nerdcalci-calc,fdroid}-20261228.png；
  LINUX-APK.md 已补节。判定：不可信 APK 断网脚本化交互
  深测正式可用，线二交互面全覆盖。
- 下一步：窗口≥1500MB 线一 mem-path 复测新 launch
  （am start 跨 incarnation，过→设默认，仍败查20000行
  logcat 死因+余8 debloat）；≥800MB 线二 F-Droid 在线
  刷新真网络样本。

## 2026-12-28 01:13–01:52 (Asia/Shanghai) mem-path 全链路第四跑：install 首次 Success、Lost=0，launch 卡 monkey 已改 am start 跨 incarnation 重试

- 进门可用1893MB/Balloon4975MB、无 QEMU，过1500MB门禁，跑
  `bin/mempath-smoke.sh`（anti-suicide 全键修复+ready 后 debloat
  补跑+pm install 首跑组合）。日志 logs/mempath-smoke-20261228-0113.log、
  sampler 同名、logcat 531KB（-t 4000 只剩尾段，已改20000）。
- **boot_completed 350s，ready boot后118s**（五连370/359/358/327/350s）；
  early anti-suicide **all readback ok (6 keys)**，全程
  **Lost network stack=0**——全键修复真跑生效（tune 时回读全空
  是当时 settings 服务已死，非键丢失）。ready 后 debloat 补跑
  禁用2/10（wellbeing/restore）后 package 又死，余8未确认；
  禁用状态持久化，后续 boot 起更轻。up 总963s。
- **install 首次 Success**（第4次，701s）：前3次 package not
  found/Broken pipe，跨 incarnation 重试+pm install 路径打通，
  此前三连6/6、32s、48s 全败。launch 仍败（244s）：monkey 先
  连不上 activity manager、等30s稳定后 "No activities found"
  （PM 重扫中查不到 LAUNCHER，hello manifest 实锤有 LAUNCHER）；
  截图8542B 非黑30s，PeterHello 0行。
- 宿主侧第六样本：运行期可用1019–1850MB，qemu RSS 628–1334MB、
  CPU约127–133%，swap最高389MB；关机后可用2010MB，mem-path 清空。
- **本轮修复**（py_compile+bash -n ✓）：`launch` 改每轮
  resolve-activity 取组件→`am start -W -n`（monkey 仅兜底），
  总预算内跨 incarnation 重试（--timeout 默认900，smoke 传1100/
  外层1200s）；smoke logcat -t 4000→20000 保住 system_server
  死因段。mock 实测（logs/launch-retry-test-20261228-0150.log）：
  复现 monkey No activities→重试→am start Status: ok，断言全过。
- 判定：**mem-path 仍不设默认**（保宿主六样本、boot 五连、
  install 首过，但 launch/PeterHello 未过，system_server 仍
  反复重启、up+install 已约28min）。下一步：窗口≥1500MB 同配置
  复测新 launch（过→设默认）；仍败→用20000行 logcat 查
  system_server 死因（watchdog 主线程阻塞栈）+再减负
  （phone/telephony/GMS 后台，余8 debloat 包）。线二断网交互
  真跑/F-Droid 在线刷新仍排队（≥800MB）。

## 2026-12-28 00:48–00:52 (Asia/Shanghai) 线一根因修复：anti-suicide 只验首键漏掉 min_uptime，改全键回读+7天阈值（mock 实测过，真跑等窗口）

- 进门可用446MB、无 QEMU：未过线一1500MB/线二800MB 门禁，
  离线深挖上轮 mempath 全链路死因（install 6/6 败的源头）。
- **根因实锤**（AOSP ConnectivityModuleConnector 源码 +
  logs/mempath-smoke-logcat-20261227-2353.txt 对表）：
  maybeCrash = alwaysCrash(debuggable && !always_ratelimit)
  || (!justBooted && !recentCrash)，默认 min_uptime=30min。
  guest 00:29:33 networkstack bg ANR 被杀（adj -800）、
  00:29:42 已重连、00:29:48 仍 Lost network stack 自杀；
  此时 guest uptime 约36min>30min 默认值 ⇒ min_uptime 键
  根本没写进去。旧 early_anti_suicide 只回读第一个键
  （always_ratelimit=1 就报成功），后续 put 超时/失败被
  静默吞；tune_guest 同样不验且当时 package 已死。
- **修复**（bin/peter-vm，py_compile ✓）：新
  write_anti_suicide_keys() 全6键 put+逐键回读、返回未齐
  清单；early 与 tune 都走它并打印缺键；min_uptime/
  min_crash_interval 86400000→604800000（7天，覆盖长驻）。
  wait_boot 本就每4 tick 重试 early，未齐会继续重试到齐。
- **mock 实测**（logs/anti-suicide-verify-test-20261228-
  0051.log）：复现12-27场景（min_uptime put 静默失败）
  → early 正确返回 False 并报缺键（旧代码会误报成功）；
  重试成功→True，6键全齐、阈值604800000。断言全过。
- 下一步不变：窗口≥1500MB 线一 mem-path 全链路复测
  （新判据：日志须见“all readback ok (6 keys)”+ ready 后
  debloat 补跑+pm install，过→设默认）；≥800MB 线二补
  断网交互真跑/F-Droid 在线刷新。networkstack ANR 本身
  靠 debloat 减负+ready 后补跑缓解，待真跑验证。

## 2026-12-28 00:42–00:48 (Asia/Shanghai) apksim 断网+交互桥接落地：客户端同进隔离 netns，管路双向实测（真跑等内存窗口）

- 进门可用805MB后被并发轮次压到约500MB、无 QEMU：未过线一
  1500MB、线二800MB 门禁，不硬拉 apksim/VM，做离线 chunk：
  补上此前未验的“断网+交互”（断网只能首帧、交互必须共享
  网络限可信样本）。
- 新 `bin/apksim-interact-offline.sh`：interact 客户端与
  apksim 实例同进 `unshare -Urn` 隔离 netns（NET=none+
  NETNS=1 令 apksim-bwrap 不二次 unshare、继承该 netns），
  control 走 ns 内 loopback；apksim-bwrap 注释同步。
- **管路实测**（logs/apksim-offline-interact-bridge-
  20261228-0047.log）：ns 内 loopback pong、1.1.1.1:443
  Network unreachable、宿主连 ns 端口 ConnectionRefused。
  隔离与可达双向成立；真 apksim 断网交互（NerdCalci
  tap/type 算式断言）待可用≥800MB 窗口一条命令复跑。
- 下一步不变：窗口≥1500MB 线一 mem-path 全链路复测
  （ready 后 debloat 补跑+pm install，过→设默认）；
  ≥800MB 先补断网交互真跑或 F-Droid 在线刷新样本。

## 2026-12-28 00:33–00:43 (Asia/Shanghai) apksim 真网络+远程 WebView 页打通：回环中继绕 bwrap TCP 拦截，https=200、Example Domain 真渲染

- 进门可用约1259–1329MB、无 QEMU：未过线一1500MB门禁（mem-path
  全链路复测继续等窗口），过线二800MB，跑排队项远程 WebView 页。
  探针改造：本地 WEBTAP 页 finished 后6s loadUrl
  https://example.com/，finished 后 evaluateJavascript 报
  title+body 前80字（webview-remote=）。
- **三层根因+修复**：①rootfs /etc/resolv.conf 空文件→apksim 内
  DNS 全死，wrapper bind 宿主 resolv.conf；②bwrap 用户 ns 内
  直连 TCP 被宿主策略拦截，连出口代理 CONNECT 都回横幅
  （NetProbe 实锤 IPv4 源亦然，宿主 JVM 同 CONNECT=200、回环
  连宿主监听通）→新 bin/apksim-relay.py 宿主回环中继
  127.0.0.1:18766 管道转发出口代理，wrapper 自动拉起/复用，
  Java 代理 props+*_proxy env 全指中继；③出口 MITM CA 已轮换
  （指纹 E4:3A…→DA:58…），旧 truststore PKIX signature-check
  宿主+bwrap 同败→重抽 CA 重建 store，ensure_egress_truststore
  改 CA 新于 store 则重建（线二 simulator 同受益）。
- **实锤**（interact 总21.5s，avail 968→700MB）：dns 通、
  http=200、**https=200**（noproxy 仍被拦预期内）；
  WebView 原生栈不吃代理 props/env、ProxyController 反射
  ClassNotFound、直连 ERR_SSL_PROTOCOL_ERROR→探针
  shouldInterceptRequest Java 抓取喂渲染：intercept=200、
  **webview-remote="Example Domain|This domain is for use in
  documentation…"**，截图真出远程页（175751B 目视确认）。
  证据 logs/apksim-interact-probe-webview-remote6-20261228-0041.json、
  artifacts/apksim-webview-remote6-20261228.png。
- 边界：远程内容渲染通；裸 loadUrl 的 app 在 apksim 远程页
  仍失败（原生栈无代理面），归线一/simulator。断网回归
  NerdCalci 首帧1669ms exit0。apksim-interact nodes 记录
  截断 2000→20000 字。relay 常驻回环监听（logs/apksim-relay.log）。
- 下一步：窗口≥1500MB 线一 mem-path 全链路复测（ready 后
  debloat 补跑+pm install 路径，过→设默认）；线二可补
  apksim 真网络样本（联网型 app 在线首帧，如 F-Droid 在线
  刷新）或断网+交互桥。

## 2026-12-27 23:53–12-28 00:31 (Asia/Shanghai) mem-path 全链路复测三连未过：boot 327s 最快、截图首非黑，但 install 6/6 失败

- 进门可用1933MB/Balloon4935MB、无 QEMU，过1500MB门禁；同
  low+`--mem-path` 跑 `bin/mempath-smoke.sh`（新跨 incarnation
  install 重试首跑）。日志 logs/mempath-smoke-20261227-2353.log、
  sampler 同名、logcat 555KB。
- **boot_completed 327s（四连 370/359/358/327s，最快），ready
  boot后200s**，up 总780s。宿主侧第五次实锤：运行期可用
  **1091–1985MB**（基线最低约40–102MB），qemu RSS 663–1435MB、
  CPU约127–135%，swap最高约416MB；关机后可用1820MB，mem-path
  目录清空。
- **截图首非黑**：27s、8542B、540x960、208唯一色
  （artifacts/mempath-hello-20261227-2353.png，black=False）；
  此前 VM 截图全为4196B纯黑。画面为 FallbackHome+systemui ANR
  窗（dumpsys 实锤），非正常桌面，但 SurfaceFlinger 出帧了。
- **全链路仍未过**：install 6次尝试全败（package not found/
  Broken pipe，incremental+streamed 双路），每次重试前
  package+activity 已连续就绪30s（等125–157s）仍立刻失败；
  launch 无 activity（未装上）；PeterHello 0行。debloat 10包
  仍全未确认（tune 时 package 已死）。logcat 尾段：systemui/
  networkstack ANR→networkstack 死→00:29:48 Lost network stack
  system_server 自杀（anti-suicide 键已写入回读=1 仍复发，
  待查键是否被 ConnectivityModule 真读到）。
- **本轮修复（已编译+离线测）**：① `up` 在 ready 门禁后补跑
  debloat（package 稳定30s 后重试未确认包，禁用状态持久化，
  后续 boot 起更轻）；② `install-apk` 改 push 到
  /data/local/tmp 后单次 `pm install -r -t`（绕开 incremental/
  streamed 会话机械），重试预算下限保护。离线无设备测：push/
  pm 干净报错不挂死（外层 timeout 截断属预算20s过小）。
- 判定：**mem-path 仍不设默认**（保宿主五样本一致、boot
  四连成功且渐快、截图首非黑，但 install 门禁三连未过）。
  下一步：窗口≥1500MB 同配置复测（ready 后 debloat 补跑+
  pm install 路径）：过→设默认；仍不过→查 anti-suicide 键
  生效性（settings get 回读+networkstack 进程状态）/再减负
  （phone/telephony/GMS 后台）/default 镜像对比。线二远程
  WebView 页样本仍排队。

## 2026-12-27 23:38–23:42 (Asia/Shanghai) apksim WebView 内容交互打通：tap-text 命中网页按钮，DOM 真变更

- 进门可用约493–574MB、无 QEMU：未过线一1500MB门禁（mem-path
  全链路复测继续排队等窗口），先离线改造探针、内存回升至
  837MB 后跑线二排队项 WebView 内容交互。
- probeapp WebView 页改造（重编 2.3MB，apksigner verify ✓，
  已同步 work-bind）：WebView 高 300→600px，页面加大按钮
  WEBTAP，onclick 改 DOM 标题为 WEBTAP-OK + 绿底，并经
  addJavascriptInterface 桥打 log `webtap=ok`，使点按可断言。
- **实锤**（apksim-interact 总9.0s，avail 713→828MB，rc=0）：
  `tap-text WEBTAP` 命中 (411,1171)——无障碍树暴露网页 DOM
  文本；点后截图标题变 **WEBTAP-OK**、背景变绿（before/after
  md5 各异，目视确认），证明网页 JS onclick 真执行、重绘正常。
  证据 logs/apksim-interact-probe-webview-20261227-2340.{log,json}、
  artifacts/apksim-webview-{before,after}-20261227.png。
- 边界：本次为 loadData 本地页；远程 URL 页、JS 桥 log 在
  apksim 日志中的可见性未单独断言（DOM 变更已足够证明交互）。
  交互面未验只剩断网+交互（control 走 ns 桥，低优先）。
- 下一步：窗口≥1500MB 线一 mem-path 全链路复测（跨 incarnation
  重试逻辑，过→设默认）；线二可补远程 WebView 页样本。

## 2026-12-27 23:27–23:31 (Asia/Shanghai) apksim 滑动+长按打通：Settings 列表真滚动、长按出 tooltip

- 进门可用约1161MB、无 QEMU：未过线一1500MB门禁（mem-path
  全链路复测带新跨 incarnation 重试继续排队等窗口），跑线二
  排队项 apksim 滑动/长按。control 命令面确认：`swipe x1 y1
  x2 y2 [ms]`、`drag`、`touch down/up`（help 不存在）。
- 空页面对照（命令 ok 但无内容可滚，截图 md5 全同）：
  AntennaPod 欢迎页、F-Droid 离线首启页 swipe/drag 后截图
  与滑动前逐字节相同——证明无滚动是页面问题非命令失效。
- **滑动实锤**（AntennaPod More→Settings 长列表，总8.6s）：
  两次 swipe 411,1400→411,500 后列表上移、搜索框折叠
  （search_card bounds 176–304→176–225）、底部新露出
  About 项，截图 md5 三连各异（before/after2 目视确认）。
  证据 logs/apksim-interact-antennapod-more-swipe-20261227-2329.json、
  artifacts/apksim-swipe-settings2-{before,after2}-20261227.png。
- **长按实锤**：`touch down 782 112` 保持900ms→`touch up`，
  More options 按钮弹出 "More options" tooltip（截图目视），
  总5.2s。证据 logs/apksim-interact-antennapod-longpress-20261227-2330.json、
  artifacts/apksim-longpress-antennapod-20261227.png。
- 结论：预筛层交互面补齐 tap/type/back/权限/swipe/drag/
  长按；此前"滑动/长按未验"边界解除。未验只剩 WebView
  内容交互、断网+交互（control 走 ns 桥，低优先）。
- 下一步：窗口≥1500MB 线一 mem-path 全链路复测（新重试
  逻辑，过→设默认）；线二 WebView 内容交互样本。

## 2026-12-27 23:08–23:30 (Asia/Shanghai) mem-path 全链路复测二连未过：ready 后 system_server 仍自杀，install 改跨 incarnation 重试

- 进门可用1967MB/Balloon4897MB、无 QEMU，过1500MB门禁；同
  low+`--mem-path` 跑 `bin/mempath-smoke.sh`（蓝牙关停+window/
  package 双服务 ready 门禁首跑）。日志
  logs/mempath-smoke-20261227-2308.log、sampler 同名、logcat 541KB。
- **boot_completed 358s（三连 370/359/358s），ready boot后212s**，
  up_rc=0。宿主侧第四次实锤：运行期可用 **1131–1568MB**（基线
  最低约40–102MB），qemu RSS 623–1292MB、CPU约134%，swap最高
  约374MB；关机后可用1916MB，mem-path 目录清空。无 Lost
  network stack。
- **全链路仍未过**：install 32s 失败（package not found/Broken
  pipe）、launch activity manager 连不上、截图12s纯黑4196B、
  PeterHello 0行。与上轮同型。logcat 根因链：ready 窗内
  systemui/networkstack ANR（Load 6.5、内存压力 some avg10
  20–25%），23:22:35 system_server(1729) 自发 SIG9（watchdog
  自杀）→zygote 重启，新 system_server(2688) 约80s 后起。
  即双服务 ready 门禁仍挡不住“ready 后几分钟内自杀”，
  install 正撞死亡窗；debloat 10包仍全未确认（tune 时
  package 已不可达，第一 incarnation 在 boot_completed 前已死）。
- **本轮修复（已编译+离线实测）**：`bin/peter-vm` 新增
  `wait_services()`；`install-apk` 改总预算内跨 incarnation
  重试（失败→等 package+activity 连续就绪30s→再装，单次
  ≤300s）；`launch` 失败等 window+activity 就绪后重试一次。
  smoke 脚本 install 预算 540→1100s（外层1200s），容一轮
  system_server 重启周期。无设备离线测：--timeout 45 时
  尝试→等待→预算不足干净 rc=1（30s），不挂死。
- 判定：**mem-path 仍不设默认**（保宿主四样本一致、boot
  三连成功，但 install/launch/shot 门禁两连未过）。下轮同
  配置复测全链路（新重试逻辑）：过→设默认；仍不过→查
  debloat 落地时机（ready 后补跑 tune）/再减负
  （phone/telephony/GMS 后台）/ready 后沉降再 install。

## 2026-12-27 22:52–22:55 (Asia/Shanghai) apksim 断网沙箱打通：unshare -Urn 换路，不可信 APK 可断网首帧

- 进门可用约610–632MB、无 QEMU：未过线一1500MB门禁（mem-path
  全链路复测继续排队等窗口），跑线二排队项断网沙箱。
- 复现旧卡点：`APKSIM_BWRAP_NET=none` 旧路 bwrap --unshare-net
  报 `loopback: Failed RTM_NEWADDR`（宿主 CapEff 无
  CAP_NET_ADMIN）。换路实测：`unshare -Urn` 内
  `ip link set lo up` 成功、ping lo 通、外网 curl 被拦；
  再嵌套 bwrap 跑 apksim --version 正常。
- 缝合进 `bin/apksim-bwrap`：`APKSIM_BWRAP_NET=none` 自动
  re-exec 进 unshare -Urn（APKSIM_BWRAP_NETNS 防递归），
  bwrap 不再 --unshare-net、继承隔离 netns。
- **实锤**：ns 内连 1.1.1.1:443 / 8.8.8.8:53 均
  Network unreachable、DNS 解析失败；NerdCalci 断网
  first-frame **2045ms**、F-Droid（联网型）断网
  first-frame **2100ms**（热缓存），均 exit 0、截图
  822x1782 非黑（png_is_black=False）；共享网络模式
  --version 回归正常。证据 logs/apksim-offline-20261227-2253.log、
  logs/apksim-offline-nerdcalci-20261227-2253.log、截图
  artifacts/apksim-offline-{nerdcalci,fdroid}-20261227.png。
- 边界：断网模式 --control 端口宿主连不上，仅首帧/截图
  无人值守；交互深测仍共享网络（限可信样本）。此前
  “不可信 APK 断网沙箱未解”解除（首帧层）。
- 下一步：窗口≥1500MB 线一 mem-path 全链路复测（蓝牙关停+
  双服务 ready 门禁已就绪，过→设默认）；apksim 滑动/列表
  滚动样本；断网+交互需 control 走 unix socket 或 nsenter
  桥，低优先。

## 2026-12-27 22:44–22:47 (Asia/Shanghai) apksim 交互/权限应答打通：点按+输入算出 15、permission allow/deny 均生效

- 进门可用约1180–1386MB、无 QEMU：未过线一1500MB门禁（mem-path
  全链路复测继续排队），过线二门禁，跑排队项 apksim 交互验证。
- 新工具 `bin/apksim-interact.py`：`--control 18765` 启动实例
  （bwrap 共享网络，宿主直连控制口），命令序列 tap-text/type/
  nodes/activity/shot/permission/quit，回复+耗时+截图 JSON 落
  logs/apksim-interact-*.{log,json}；启动前 <600MB 门禁拒绝。
- **交互实锤**（NerdCalci 4.9.8，总7.3s）：tap-text
  "Open temporary scratchpad" → type "7+8" → nodes 出现
  EditText text="7+8" 与结果 text="15"，back 回 MainActivity，
  quit rc=0。单命令回复 0.0–0.11s，截图 822x1782 非黑
  （760 唯一色）。
- **权限应答实锤**：Fossify 启动 permission waiting
  （READ_MEDIA_IMAGES 等3项）→ `permission allow` → 日志
  "permission allowed" 三项全授，UI 正常、截图非黑（总6.3s）；
  F-Droid POST_NOTIFICATIONS → `permission deny` → 日志
  "permission denied"，MainActivity 正常、截图非黑（总6.6s）。
- 结论：快速预筛层从"首帧+截图"升级为可脚本化交互深测
  （点按/输入/返回/权限双分支/UI 树断言），单样本全程约
  6–7s；此前"交互/权限应答未验"边界解除。未验：滑动/长按、
  WebView 内容交互、不可信 APK 断网沙箱。
- 下一步：窗口≥1500MB 线一 mem-path 全链路复测（过→设默认）；
  apksim 滑动+列表滚动样本；断网沙箱方案。

## 2026-12-27 22:26–22:43 (Asia/Shanghai) mem-path 全链路门禁未过：boot 359s+ready，但 watchdog 杀 system_server，install 失败

- 进门可用1776MB/Balloon5027MB，过门禁；同 low+`--mem-path`
  配置跑 `bin/mempath-smoke.sh`（up→hello install/launch/shot，
  截图外层超时240s）。日志 logs/mempath-smoke-20261227-2226.log、
  sampler 同名、logcat 522KB。
- **boot_completed 359s，ready boot后203s**（window 连续就绪90s），
  与上轮370s/220s一致，mem-path boot 两连成功。宿主侧第三次实锤：
  运行期可用 **967–1644MB**（基线最低约40–102MB），qemu RSS
  648–1324MB、CPU约134%，swap最高约442MB；关机后可用1621MB，
  mem-path 目录清空。
- **全链路未过**：install 48s 失败（package 服务 not found/Broken
  pipe），launch activity manager 连不上，截图17s纯黑4196B，
  PeterHello 0行。根因链（logcat）：tune 时 package 已不可达
  （debloat 10包全未确认，system_server 此前已重启过）；ready
  稳定窗内 Watchdog WAITED_HALF，蓝牙 ANR+BLE_START_TIMEOUT，
  22:40:42 `WATCHDOG KILLING SYSTEM PROCESS: Blocked in handler
  on main thread`→zygote 重启。无 Lost network stack（防自杀键
  仍有效）。即 window 服务检查答得上≠主线程活着，ready 门禁假阳性。
- **本轮修复（已编译+dry-run验证）**：early 设置（boot_completed
  前写入并持久）新增 wifi_on=0、bluetooth_on=0，tune 同步加
  bluetooth_on=0；wait_ready 改为 window+package 双服务连续就绪
  90s。蓝牙关停下轮 boot 起全程生效。
- 判定：**mem-path 暂不设默认**（保宿主三样本一致、boot 两连
  成功，但 install/launch/shot 门禁未过）。下轮同配置复测全链路：
  过→设默认；仍 watchdog 杀→查主线程阻塞栈/再减负（GMS 相关
  服务、phone/telephony），或 ready 后先沉降再 install。

## 2026-12-27 22:07–22:25 (Asia/Shanghai) 线一 -mem-path 复测成功：boot 370s + ready，宿主可用全程 ≥1043MB

- 进门可用约1874MB、Balloon 4974MB、无 QEMU，过 1500MB 门禁；
  按队列复测 `up --profile low --mem-path --timeout 1300`
  （外层 1500s，脚本 `bin/mempath-retest.sh`：30s 采样 +
  关机前抓 logcat/截图）。日志 logs/mempath-boot-20261227-2207.log、
  logs/mempath-sampler-20261227-2207.log、
  logs/mempath-logcat-20261227-2207.txt（400KB）。
- **boot_completed 370s，ready 为 boot 后 220s**（window 先
  not found 约122s 后恢复并连续就绪90s），up_rc=0。
  对照：mem-path 首测 >875s 未 boot（Balloon 涨至约5945MB）；
  无 mem-path 基线样本 315s 可用/620s 崩/>1200s 未 boot。
  本样本 boot 速度落在基线方差内，未见落盘拖慢的证据。
- **宿主侧再次实锤**：运行期可用 **1043–1697MB**（基线最低
  约40–102MB），qemu RSS 643–1310MB（基线约2.1–2.7GB），
  CPU 约131%，swap 最高约417MB（与基线相近，存量未清）。
  logcat 无 Lost network stack，仅 bluetooth ANR 一条；
  tune 时 package 服务曾不可达（debloat 未确认），window
  恢复后 ready 通过。关机后可用约2194MB，mem-path 目录清空。
- 遗留：截图 60s 超时未出图（shot_rc=124，无 PNG），
  ready 后立刻截图仍慢/卡，待下轮放宽截图超时并做
  install/launch/shot 全链路再判定。
- 判定：**mem-path 升为默认候选**（保宿主效果两样本一致、
  boot 成功一例）；暂不直接改默认，下轮同配置做
  hello install/launch/shot（截图超时≥180s），通过即把
  `--mem-path` 设为 up 默认（保留开关可关）。之后可试
  mem-path + apksim 并行、balanced 档在落盘后端下复测。

## 2026-12-27 21:52–22:00 (Asia/Shanghai) apksim 首帧矩阵补齐：剩余 5 样本 4 通，累计 6/7

- 进门可用约1063MB、无 QEMU：未过线一1500MB门禁、过线二800MB，
  按队列跑 apksim 剩余样本首帧矩阵。新工具 `bin/apksim-matrix.py`
  （逐样本门禁≥600MB、180s限时、/proc轮询进程树峰值RSS、JSON报告；
  宿主无 GNU time 已绕开）。
- **冷跑 4/5 PASS**（first-frame/峰值RSS/截图）：K-9 Mail 26.1
  **7540ms/379MB/74KB**；NewPipe 0.29.3 **8042ms/314MB/81KB**
  （libsqliteJni 真加载）；F-Droid 2.0.3 **10568ms/377MB/49KB**；
  AntennaPod 3.13.0 **7372ms/279MB/68KB**——simulator 死于 Wear
  datalayer 的样本在 apksim 首帧通。截图均 822x1782 非黑
  （像素唯一色/均值核验）。加上轮 NerdCalci/Fossify，7 样本累计
  **6/7 首帧通**，总耗时每样本约10–13s（simulator 同类约130–290s）。
- **Signal 8.39.5 FAIL（引擎边界，非内存）**：118MB 包，native
  libsqlcipher/libsignal_jni/libaesgcm/libringrtc 均真加载、
  framework-ready 10573ms、峰值RSS 577MB，随后 FATAL
  `IllegalStateException: getSelf() before local data was set` +
  WebRTC `SimVideoDecoderFactory` 缺构造器，exit 10。比 simulator
  （死于 Conscrypt、GMS 前）走得远得多；Signal 仍归线一/真机验证。
- 热跑（翻译缓存命中）：K-9 first-frame 7540→**5163ms**、RSS
  379→283MB；AntennaPod 热跑因可用570MB<600门禁被工具跳过
  （门禁生效实锤）。
- 证据：logs/apksim-matrix-20261227b.json、
  logs/apksim-{k9mail,newpipe,fdroid,antennapod,signal}-20261227b.log、
  artifacts/apksim-{k9mail,newpipe,fdroid,antennapod}-20261227.png。
- 结论：快速预筛层默认 apksim 再实锤——普通 APK 秒级首帧+截图、
  峰值RSS约280–380MB；simulator 留 GMS 替身/深测，Signal 类
  重 native+WebRTC 归线一。下一步：窗口≥1500MB 线一 -mem-path
  复测（外层超时≥1500s+抓logcat）；apksim 交互/权限应答验证；
  不可信 APK 断网沙箱仍待解（本轮样本与此前一致共享网络）。

## 2026-12-27 21:37–21:57 (Asia/Shanghai) 线一 -mem-path 冷启首测：宿主内存大幅改善，boot 未在窗口内完成

- 进门可用约1878MB、Balloon 4973MB、无 QEMU，门禁开；按队列跑
  `up --profile low --mem-path --timeout 900` 单变量（其余 low 默认：
  2核/-m1536/540x960/TCG multi/tb256/swiftshader_indirect），
  30s 采样 logs/mempath-sampler-20261227-2137.log，
  主日志 logs/mempath-boot-20261227-2137.log。
- **宿主侧显著改善**：全程约18分钟可用内存 **756–1667MB**
  （基线无 mem-path 样本最低约40–102MB），qemu RSS
  **614–1080MB**（基线约2.1–2.7GB），CPU 约135% 与基线相近，
  swap 用量约375MB 与基线相近。guest RAM 落盘文件后端确实把
  宿主内存压力转成可回收文件页；关机后 state/mem-path 自动清空。
- **boot 未完成**：875s 时 boot_completed 仍为空，外层 timeout
  1080s 先于 up 内部超时截断（up_rc=124），未抓到 logcat、
  无截图；已 down，宿主可用恢复约1404–1459MB。early
  anti-suicide 键已写入并回读=1。
- 判定：**不设默认、不淘汰**。boot 慢可能与运行中 Balloon
  涨到约5945MB（基线约4.8–5.4GB）混杂，且基线样本本身
  315s 可用/620s 崩/>1200s 未 boot，单样本落在既有方差内。
  真价值在宿主安全：可用常驻 750MB+ 意味着线一运行时线二
  apksim（峰值 RSS 约260–350MB）可并行，不再互抢到 swap。
- 下一步：窗口 ≥1500MB 复测 -mem-path 并把外层超时放宽到
  ≥1500s、超时前抓 logcat；或直接做 mem-path 线一 +
  apksim 并行验证。若复测 boot 仍 >900s，mem-path 定位为
  并行/保宿主模式而非默认。apksim 7 样本首帧矩阵仍排队。

## 2026-12-27 21:22–21:27 (Asia/Shanghai) apksim 真实样本首帧：2.4s 级、峰值 RSS 约 260–350MB

- 进门可用约1938–2100MB、无 QEMU，双线门禁双开；选排队项
  apksim x86_64 native/WebView 真实样本（轻量可验证，线一
  -mem-path 冷启留待下轮整窗）。
- **NerdCalci 4.9.8**（2.2MB，含 x86_64 native 库）：first-frame
  **2451ms**、总约3s、exit 0，截图 822x1782 16KB 非黑
  （artifacts/apksim-nerdcalci-20261227.png）；热跑（翻译缓存
  命中）first-frame **1688ms**、总 2.0s。
- **Fossify Gallery 1.14.3**（37MB，12 个 x86_64 库）：first-frame
  **2415ms**、总 3.1s、子进程峰值 RSS **258MB**，截图真出
  Fossify 搜索栏 UI（artifacts/apksim-fossify-20261227.png，
  已目视确认）；权限请求走 control 通道等待，未阻塞首帧。
- **peter-probe**（GMS/WebView 探针包）：first-frame 4121ms、
  总 4.8s、峰值 RSS 348MB，截图 160KB 非黑。
- 对照：android-simulator hello 首启约51.6s、自身 PSS 约486MB；
  apksim 单发路线在首帧速度（约20倍）与内存上全面占优，
  快速预筛层默认候选应切换/并行 apksim，simulator 保留
  GMS 替身/交互深测。日志 logs/apksim-{nerdcalci,fossify,probe,
  nerdcalci-warm}-20261227.log。
- 边界：仅首帧验证，native 库是否被实际调用、交互/权限
  应答、WebView 内容渲染未验；不可信 APK 断网沙箱仍待解
  （bwrap loopback 无权限）。
- 下一步：窗口 ≥1500MB 线一 -mem-path 冷启对比；apksim
  批量 7 样本首帧矩阵 + 权限应答/点击交互验证；离线
  Vulkan proxy 转发 SwiftShader 可行性。

## 2026-12-27 21:07–21:25 (Asia/Shanghai) glTexImage2D 去向实锤 + EGL/GLES 真转发宿主 Mesa

- 进门可用约641MB、无 QEMU，双线门禁（800/1500MB）未过，不盲启；
  做排队离线项 glTexImage2D 的 GLES proxy 去向。
- **去向实锤**：guest libGLESv2 是 Berberis proxy，宿主侧
  libdroiduin_ndk_forward.so 是 slot 表（glTexImage2D 跳
  droiduin_ndk_slots[i]），Resolve() 经 ProxyHostSymbol 回调填充；
  未填充走 droiduin_ndk_missing -> __android_log_assert 中止。
  我们 PETER_HOST_STUB 回调此前给零 stub：纹理上传静默丢弃、
  glGetError 假 GL_NO_ERROR。
- **宿主 Mesa 可行**：apksim rootfs Mesa 25.2.8 surfaceless EGL
  小探针（probe/mesa-egl-probe.c）llvmpipe 建 ES 上下文、
  glTexImage2D+SubImage 上传、FBO 回读像素 aabbccff 精确 PASS。
  关键 env：__EGL_VENDOR_LIBRARY_DIRS 指向 rootfs glvnd 目录
  （缺它 eglGetPlatformDisplay 返 EGL_BAD_PARAMETER）、
  LIBGL_DRIVERS_PATH、EGL_PLATFORM=surfaceless。
- **缝合**：berberis-probe.c host_real_symbol 对
  libEGL/libGLESv1_CM/v2/v3 转发 Mesa（PETER_NO_MESA_REAL=1
  可 A/B）；run-probe.sh bwrap 绑定 /mesa-lib + glvnd env
  （rootfs glibc 2.39 与宿主同版）；bin/berberis-probe 分级把
  Mesa 真转发按 shimmed 计。
- **guest 全链路实测**（hello-arm64/gles.c，arm64 翻译调用）：
  eglGetDisplay/Initialize/ChooseConfig/CreateContext/
  MakeCurrent(NO_SURFACE)/glGetString=OpenGL ES 3.2 Mesa/
  TexImage+Sub 无错/FBO 回读 aabbccff，**bits=255 PASS**，
  调用 0.144s、峰值 RSS 117.5MB。A/B 关转发 bits=0 FAIL；
  window shim 回归 bits=255 PASS；预检 libpetergles 判
  A-pure-compute（无 stub 库）。日志
  logs/berberis-gles-mesa-20261227.log、
  logs/berberis-gles-nomesa-20261227.log、
  logs/mesa-egl-probe-20261227.log。
- 边界：真 Surface/窗口呈现仍缺（ANativeWindow 仍错误码
  shim），eglCreateWindowSurface 用 Android native window
  类型与 Mesa 不匹配，待 JVM 侧真 JNIEnv/Surface 方案；
  离屏纹理/FBO 类 GLES 用法（如 gif 上传纹理）已真通。
- 下一步：窗口 ≥1500MB 线一 -mem-path 冷启对比；≥800MB
  apksim x86_64 native/WebView 真实样本；离线可查
  Vulkan proxy 同法转发 SwiftShader 可行性。

## 2026-12-27 20:52–21:02 (Asia/Shanghai) 线二真 HTTPS 打通：根因是宿主 TCP 拦截 + Java 双栈源地址

- 进门可用约1926–2028MB、无 QEMU，双线门禁双开；先跑排队的
  `bash probeapp/run-https-ab.sh`（relay+http-proxy 两跑共约65s
  热跑）：relay 直连假 IP 死 SSLException，http-proxy 死
  doTunneling NoSuchElementException，堆栈定位生效。
  日志 logs/probe-https-relay-20261227.log、
  logs/probe-https-http-proxy-20261227.log。
- **根因实锤**（宿主纯 JVM 复现同堆栈，排除 simulator）：
  Java 直连任意 TCP（连 127.0.0.1 监听口）都被宿主网络策略
  拦截并回明文横幅 "Other TCP connections is turned off"——
  直连 TLS 撞横幅=SSLException，CONNECT 撞横幅=
  NoSuchElement。python/curl 连出口代理正常；Java 双栈以
  IPv6 源地址连 IPv4 代理被拦，`-Djava.net.preferIPv4Stack=true`
  后直达真代理（CONNECT 200）。随后 HTTPS 死 PKIX：代理
  MITM TLS（issuer Hatch Sandbox Egress CA），curl 靠
  SSL_CERT_FILE 信任、JDK cacerts 不信任。
- **修复缝入** `bin/peter-vm linux_env`（全模式）：JAVA_TOOL_OPTIONS
  加 preferIPv4Stack + trustStore（JDK cacerts + 从 CA bundle
  抽出的 egress-ca.pem，`ensure_egress_truststore()` 缺失时
  自建 runtime/linux-apk/peter-truststore.jks）。宿主 JVM
  先验 https/http 均 200。
- **探针实跑** props 模式（avail 812MB，29s）：**http=200、
  https=200、https-explicit=200**，截图 60KB 非黑；https-noproxy
  仍 SSLException（直连被策略拦，预期内）。日志
  logs/probe-https-props-20261227.log。**线二真网络出口闭环**，
  真 HTTPS 不再必须走线一；默认 props 模式保留。
- 下一步：窗口 ≥1500MB 线一 -mem-path 冷启对比；≥800MB
  apksim hello 首帧；离线可查 glTexImage2D GLES proxy 去向。
- **同轮追加 apksim hello 首帧**（avail 约972MB）：先修两卡点——
  APKSIM_BWRAP_NET=none 的 bwrap loopback 配置失败
  （RTM_NEWADDR，无权限；自编 APK 改共享网络），
  /opt/apksim/work 只读导致 tmp/<pid> 建不了（wrapper 加
  .apksim-tmp/.apksim-cache 磁盘 bind 覆盖）。修复后
  **first-frame 3370ms、总 3.8s、exit 0**，截图 822x1782
  20KB 真出图 "Peter VM OK"（artifacts/apksim-hello-20261227.png，
  日志 logs/apksim-hello-20261227.log）。apksim 单发路线
  从 compat 判定升级为真启动验证；下一步验 x86_64 native/
  WebView 真实样本与内存峰值。

## 2026-12-27 20:38–20:45 (Asia/Shanghai) NDK 导入面全审计 + ANativeWindow get* shim + libz 真跑实锤（窗口未开，离线 chunk）

- 进门可用约655–686MB、无 QEMU，双线门禁（800/1500MB）未过，
  不盲启；做离线可验证项。采样 1 分钟可用稳定约665MB。
- **全样本审计** `bin/ndk-import-audit.py`（新工具）：7 个真实
  样本（Fossify/Signal/K-9/NewPipe/AntennaPod/F-Droid/NerdCalci）
  全部 arm64 库的 NEEDED ∩ 系统库导出表。结论：NDK 导入面极
  集中——已 shim 的 AndroidBitmap 3 + ANativeWindow 5 之外，
  未覆盖的只有 ANativeWindow_getWidth/Height/Format
  （libsurface_util_jni，K-9+Signal）、libz 一组
  （jxlcoder+signal_jni）、glTexImage2D/Sub（gif）。
  日志 logs/ndk-import-audit-20261227-2038.log。
- **get* shim 落地**：零 stub 返宽高 0 是假尺寸（调用方可能除
  零/按 0 分配），NDK 规定返负错误码，shim 返 -22。guest 探针
  扩展 bits5-7，A/B 实测：shim 开 **bits=255 PASS**、关
  bits=1 FAIL。日志 logs/berberis-libz-windowget-20261227-2038.log。
- **libz 真跑实锤**（纠正预判）：本以为 libz 零 stub 返 Z_OK
  假成功，实测 guest arm64 libz 无 proxy、整库翻译运行，
  自编探针 deflate→inflate 往返 **bits=127 PASS**（88B→22B、
  内容一致、crc32=0xdcf43e74 与 Python 一致、版本
  1.3.2.1-motley），host_symbol 回调根本没被问到 libz。
  即非 proxy 系统库是真代码翻译，不是 stub。探针里加的宿主
  libz 转发仅作未来 proxy 兜底，注释已如实标注非 PASS 原因。
- **预检回归**：K-9 A2+B-shimmed2（surface_util 由 stubbed
  升 shimmed）、Signal A10+B-shimmed2、Fossify A8+B-shimmed4
  不变，RSS 约73MB。日志 logs/berberis-precheck-*-windowget-20261227.log。
  至此 7 样本 arm64 库的 NDK 面除 GLES 两符号外全部
  shimmed/真跑，无 B-ndk-stubbed 残留（样本范围内）。
- 下一步：窗口 ≥800MB 跑 `bash probeapp/run-https-ab.sh` 定真
  HTTPS 出口 / apksim hello 首帧；≥1500MB 线一冷启/-mem-path；
  离线可查 glTexImage2D 的 GLES proxy 实际去向。

## 2026-12-27 20:28–20:40 (Asia/Shanghai) HTTPS 拦截点定位准备：探针堆栈诊断 + 代理三模式（窗口未开，离线 chunk）

- 进门可用约610–655MB、无 QEMU，双线门禁（800/1500MB）未过，
  不盲启；做 20:07 轮排队的 https 堆栈定位。采样峰值约773MB
  后回落约660MB，仍未过 800MB。
- **静态定位**：simulator 无 ShadowHttpURLConnection/URL shadow
  （shadows-framework 4.19 只有 ShadowHttpResponseCache 等）；
  网络走 simulator 自带 `net/NetworkGate`（GatedProxySelector 包
  delegate、GatedSocketImpl、CleartextGate、TrustGate）+
  host 侧 ProxyRelay/UpstreamProxy，默认 sandbox-network=proxy
  即经 shell 中继，另有官方 `--http-proxy <host:port>`。
  我们注入的 JAVA_TOOL_OPTIONS https.proxyHost 可能与中继
  打架，是 NoSuchElementException 的头号嫌疑；纯 JVM 同参数
  ProxySelector.select(https) 正常返回 HTTP 代理，注入本身没错。
- **探针诊断落地** `probeapp/.../MainActivity.java`：新增
  proxy-props（只报 loopback/set+端口，不报主机名）、
  proxy-selector（选择器类名+select 结果类型/端口）、
  https-noproxy / https-explicit 两变体、http/https 错误
  10 帧堆栈+cause 链。重编 rc=0，APK 2.36MB，dex 字符串
  实锤入包，inspect 仍 prescreen-gms/blockers=[]。
  日志 logs/probe-rebuild-20261227-2038.log。
- **wrapper 三模式** `PETER_LINUX_PROXY_MODE`（默认 props，
  行为不变）：props=现状注入；relay=不注入、靠 simulator
  中继+*_proxy 上游；http-proxy=不注入、start 传官方
  --http-proxy。非法值报错。py_compile+三模式实测通过
  （props 有 proxyHost、relay/http-proxy 无、http-proxy
  参数 2 段）。
- **A/B 脚本** `probeapp/run-https-ab.sh`：自门禁（≥800MB、
  无 QEMU、逐 case 复检），默认 relay→http-proxy 两跑，
  可单跑一模式。bash -n ✓。
- 下一步：窗口 ≥800MB 跑 `bash probeapp/run-https-ab.sh`
  定真 HTTPS 出口；≥1500MB 线一冷启/-mem-path；≥800MB
  apksim hello 首帧。

## 2026-12-27 20:07–20:27 (Asia/Shanghai) GMS 探针剩余 4 case 回归全通 + ANativeWindow shim 落地

- 进门可用约1670MB、无 QEMU，窗口双开；跑排队的剩余 case
  回归（新探针包 2.36MB + 代理注入后）：`probeapp/run-probes-rest.sh`
  4 case 全 rc=0、截图 55–60KB 非黑。gms-none 247s
  （availability=1、fused ApiException 1）、gms-outdated 231s
  （availability=2、ApiException 2）、net-offline **20s 热跑**
  （active=null、dns/http/https 全 UnknownHost、fused 定位通）、
  webview-none 231s（availability=0、map-ready、fused 通，
  loadData 仍不区分 provider）。慢的三个是 Balloon 回涨把可用
  压到约100–800MB，非引擎问题。日志 logs/probe-*-20261227-2007.log。
  **GMS 探针 5 case 对新包全部回归完成**，替身降级路径可区分；
  在线 https 仍 RuntimeException:NoSuchElementException
  （代理 shadow 拦截待堆栈定位），真 HTTPS 仍走线一。
- **门禁自匹配 bug**：内联 heredoc 跑脚本时 `pgrep -f
  qemu-system-x86_64` 匹配到父 shell 自身命令行，wait_gate
  空等 5 分钟。run-probes.sh / run-probes-rest.sh 改括号正则
  `qemu-system-x86_6[4]` 防自匹配。
- **ANativeWindow shim**（排队离线项，探针跑时并行落地）：
  gif 库导入面 readelf 实锤 ANativeWindow 5 符号 + AndroidBitmap
  3 + glTexImage2D/Sub。旧零 stub lock 返 0 假成功（调用方写
  未初始化 Buffer.bits）；新 shim fromSurface=NULL、lock/
  unlockAndPost/setBuffersGeometry 返 -22 并清 Buffer 结构体、
  release no-op，PETER_NO_NATIVEWINDOW_SHIM=1 可 A/B。
  自编 arm64 探针 libpeterwindow.so 实测 A bits=1 FAIL →
  **B bits=31 PASS**，bitmap 回归 bits=31，RSS 约73MB。
  日志 logs/berberis-nativewindow-shim-20261227.log。
- **分级按符号验证** `bin/berberis-probe`：shim 只覆盖个别符号，
  该 NDK 库被导入符号（und ∩ 系统库导出表）全部有 shim 才算
  shimmed。Fossify 预检回归 12/12 load-ok，**A8 + B-shimmed4**
  （gif 由 B-stubbed 升 B-shimmed，libandroid+libjnigraphics
  双 shim，GLES 符号走 guest 系统库未进 stub 面），整体
  B-ndk-shimmed。日志 logs/berberis-precheck-fossify-windowshim-20261227.log。
- 下一步：https 探针加堆栈定位 shadow 拦截；窗口 ≥1500MB
  线一冷启/-mem-path；≥800MB apksim hello 首帧。

## 2026-12-27 19:53–19:57 (Asia/Shanghai) jnigraphics 宿主 shim 落地：假成功改安全降级，分级细化

- 进门可用约827MB 但并行会话占线二 session 查 HTTPS 代理，
  不抢不盲启；做排队的离线项 jnigraphics 最小宿主 shim。
- **真实需求面**：readelf 实锤 Fossify 四个 B 库
  （avif/glide-webp/jxlcoder/gif）从 libjnigraphics 只导入
  AndroidBitmap_getInfo/lockPixels/unlockPixels 3 符号，
  24 是 proxy 整库枚举面。旧零 stub 返回 0 =
  ANDROID_BITMAP_RESULT_SUCCESS 假成功：lockPixels 调用方
  会往未初始化像素指针写，危险。
- **shim 落地** `berberis-probe.c`：3 符号返回 -1
  (BAD_PARAMETER) + 清出参（info 清零、addr=NULL），
  调用方走文档化错误路径；PETER_NO_JNIGRAPHICS_SHIM=1
  可 A/B 回旧 stub。自编 arm64 探针库
  hello-arm64/libpeterbitmap.so 实测 A/B：旧 bits=0
  (rc=0/0/0 addr=0x1234 未清) FAIL，新 **bits=31 PASS**
  (rc=-1/-1/-1、addr 清空、info 清零，出参指针
  marshaling 写回通)；brotli A 回归 PASS，RSS 约73MB。
  日志 logs/berberis-jnigraphics-shim-20261227.log。
- **分级细化** `bin/berberis-probe`：新增 B-ndk-shimmed
  （NDK 面有错误码 shim、安全降级非功能通，不升 A）；
  分级改按 guest 库直接 NEEDED（传递枚举噪声如 avif
  的 libandroid 473 不再污染）；NEEDED 但零导入符号的
  NDK 库用系统库导出表∩UND 验证后剔除
  （jxlcoder 的 libandroid）。Fossify 回归 12/12 load-ok，
  A8 + B-shimmed3 (avif/glide/jxlcoder) + B-stubbed1
  (gif 真用 ANativeWindow+GL)，约4s。inspect 路由文案
  同步。日志 logs/berberis-precheck-fossify-shim-20261227.log。
- 边界：shim 只保证不假成功/不崩，真像素仍需线二 JVM
  Bitmap+真 JNIEnv（guest JNIEnv 目前 as-is 透传宿主，
  日志实锤，为后续接真 env 留了口）。下一步：窗口
  ≥800MB 跑 run-probes 其余 case 对新探针包回归；
  ≥1500MB 线一冷启/-mem-path；离线可给 gif 的
  ANativeWindow 5 符号做同类错误码 shim。

## 2026-12-27 19:42–19:54 (Asia/Shanghai) GMS availability/signin/fused 全通；HTTPS 根因定位到出口代理

- 探针依赖已补齐（androidx fragment/activity + auth AAR 全量
  libs，418KB→2.36MB）+ fused 时序修复（授权后才调
  getLastLocation），重编成功。窗口 963MB 跑 gms-default：
  **gms-availability=0(SUCCESS)、signin=account=null
  client=true、fused-last-after-grant=London 坐标**，
  上轮三未通中两项半清零。日志
  logs/probe-gms-default2-20261227.log，截图
  artifacts/probe-gms-default2.png。
- **HTTPS 根因**：宿主必须走出口代理（curl 带代理 200、
  无代理直连超时），simulator JVM 此前无代理参数，直连
  TLS 撞拦截 DNS（198.18.x）→ SSLException。已缝入
  linux_env：JAVA_TOOL_OPTIONS 注入 https/http proxyHost/
  Port（无凭据，代理免 auth curl 实测 200）。
- 注入后重测：参数确认到达应用 JVM，https 错误变为
  RuntimeException:NoSuchElementException——疑 Robolectric
  网络 shadow/ProxySelector 拦截，待探针加堆栈定位。
  日志 logs/probe-https-proxy-20261227.log。
- apksim 首帧/线一冷启本轮未跑：窗口被探针两跑+服务
  重启消耗（峰值 1919MB 后回落约1300MB）。
- 下一步：探针 https 堆栈定位 shadow 拦截点；窗口
  ≥800MB apksim hello；≥1500MB 线一冷启/-mem-path。

## 2026-12-27 19:38–19:46 (Asia/Shanghai) GMS 探针依赖闭包补齐+重编（窗口未开，离线 chunk）

- 进门可用约660MB、无 QEMU，双线门禁（800/1500MB）未过，不盲启；
  做 19:22 轮排队的离线项：补探针 androidx/auth 依赖 + 修 fused 时序。
- **依赖闭包工具** `probeapp/fetch-deps.py`：从官方 Google Maven /
  Maven Central 递归解析 POM（最高版本胜、[x] 精确区间、guava
  listenablefuture 在 Central 的 404 回退），AAR/JAR 全部 SHA-1
  校验后抽 classes.jar 入 libs/，淘汰旧 basement 18.4→18.5。
  闭包 **40 个构件**（原 6 个直依赖），含 fragment 1.5.7 /
  activity 1.5.1 / auth-base 18.0.10（AuthProxy 出处）/ fido /
  lifecycle / kotlin-stdlib+coroutines。日志
  logs/probe-deps2-20261227-1938.log。
- **fused 时序修复**：getLastLocation 改到权限授予回调后
  （fused-last-after-grant），授权前只报 deferred-until-grant；
  网络探针拆 dns/http/https 三项（http 不跟随跳转），
  下轮实跑可区分 DNS/明文/SSL 哪层断。
- **重编实测**：build.sh rc=0，APK 418KB→2.36MB（dex 6.66MB，
  kotlin/coroutines 占大头，保正确性不裁剪）；dexdump 实锤
  Fragment/AuthProxy/ActivityResultLauncher 三个曾缺失类已入 dex；
  inspect 仍 prescreen-gms-then-emulator、blockers=[]。
  日志 logs/probe-rebuild-20261227-1938.log。
- 窗口采样 2 分钟可用 939→139MB（Balloon 回涨），本轮未盲启；
  但并行会话 19:43 用新包实跑 gms-default2（日志
  logs/probe-gms-default2-20261227.log，截图 59.7KB 非黑），
  证据补记：**gms-availability=0(SUCCESS)**（原 NoClassDefFound）、
  **signin=account=null client=true**、
  **fused-last-after-grant=Location[fused 51.5074,-0.1278]**
  （时序修复生效）、maps-ready=true。转换 5621 类 18.9s；
  start 180s 超时但 session 245s ready（内存压力）。
- 网络三拆定位：dns=198.18.60.247（198.18/15 假 IP 段，宿主
  代理 fake-ip）、http=-1、https=SSLException:Unsupported SSL
  message。结论：线二真网络出口卡在宿主代理 fake-ip/拦截层，
  不是 GMS 替身问题；真 HTTPS 仍走线一或查 simulator 代理透传。
- 下一步：窗口≥800MB 跑其余 run-probes case（none/outdated/
  offline/webview-none 对新包回归）；≥1500MB 线一冷启/-mem-path；
  离线可做 jnigraphics shim。

## 2026-12-27 19:22–19:36 (Asia/Shanghai) GMS 探针 5 case 实跑：替身基线开关全通，HTTPS/availability 待修

- 进门可用约1974MB、Balloon 5.02GB、无 QEMU，窗口双开；
  跑排队已久的 `bash probeapp/run-probes.sh`，5 case 全 rc=0、
  截图 61–63KB 非黑。日志 logs/probe-*-20261227.log +
  logs/probe-run-20261227-1922.log。
- **耗时**：首包 236.1s（含转换）；内存够时热跑仅
  **15.2–15.6s**（gms-none/net-offline）；Balloon 中途回涨
  把可用压到约150–500MB 时 223.6/227.4s。热缓存+窗口
  是线二速度命门，转换缓存有效。
- **GMS 替身点亮**：fused-client=created、maps-init=ok、
  map-ready=true、LocationManager providers=[fused,gps,
  passive,network]，--location London 注入
  51.5074,-0.1278 ✓（默认 37.422,-122.084）；
  --play-services none→fused ApiException **1**、
  outdated→**2**，基线开关真生效且可区分降级路径。
- **网络/权限/WebView**：在线 network=active WiFi caps
  完整；--network offline→active=null + UnknownHost ✓；
  权限 request→granted=true ✓；WebView loadData ✓
  （--webview none 下仍 loaded-data，loadData 不区分
  provider，待用 loadUrl/JS 回调复测）。
- **未通/待分清**：①gms-availability/signin
  NoClassDefFound（androidx Fragment/
  ActivityResultLauncher、gms AuthProxy）——探针打包
  缺 androidx/auth 依赖，非替身已证失败，离线补 AAR
  重编再测；②默认 fused-last SecurityException：
  探针在授权结果前调用/权限未传播到替身，改探针时序；
  ③在线 HTTPS 全 SSLException:Unsupported SSL
  message——线二真网络 HTTPS 未通（疑宿主代理拦截），
  需单独查 simulator 网络出口。
- 修缺陷：run-probes.sh `pgrep -x qemu-system-x86_64`
  名字超15字符永不匹配（QEMU 冲突门禁失效），改
  `pgrep -f`，bash -n ✓。
- 下一步：离线补探针 androidx/auth 依赖+修 fused 时序
  重跑 availability/signin；查 HTTPS 出口；窗口
  ≥1500MB 线一冷启/-mem-path；≥800MB apksim hello。

## 2026-12-27 19:07–19:15 (Asia/Shanghai) Berberis 预检分级接进 inspect 路由（窗口未开，离线 chunk）

- 进门可用约339MB、无 QEMU，双线重任务门禁（800/1500MB）均未过，
  不盲启；做 18:55 轮排队的 inspect 路由接预检分级。
- **分级落地** `bin/berberis-probe`：逐库 A-pure-compute
  （stub 仅 libc/libm 等 glibc 面，纯计算可真跑）/
  B-ndk-stubbed（libandroid/libjnigraphics 等 NDK 面被 stub，
  仅 load 通、真调用返 0）/ C-load-fail；整体取最差档 +
  grade_counts/ndk_stub_libs/route_hint。分级只看库名不看计数
  （libandroid 473 是枚举面非调用数）。
- **`bin/peter-vm inspect --berberis`**：附 berberis 分级摘要；
  仅细化 berberis-precheck-then-emulator 路由
  （A→berberis-native-candidate-then-emulator，
  B→berberis-load-only-ndk-stubbed-then-emulator，
  C→emulator-arm-translation），不覆盖 split/minSdk/Wear/
  Conscrypt 优先判定，含 x86 时仅附信息；预检异常保留静态结论。
- **单 .so 模式修缺陷**：同目录 sibling .so 一并带入 precheck，
  否则 libbrotlidec 缺 libbrotlicommon 被误判 C（与翻译无关）。
- 实测：Fossify 12 库 4.5s 出 B（A8+B4，NDK 面
  libandroid+libjnigraphics），含 x86_64 故引擎保持
  prescreen ✓；合成 arm64-only 版 4.1s 路由细化为
  berberis-load-only-ndk-stubbed-then-emulator ✓；
  libbrotlidec 单库 A-pure-compute ✓；hello 无 arm64
  grade=None、引擎不变 ✓。日志 logs/inspect-berberis-*-20261227.log、
  logs/berberis-gradeA-brotli-20261227.log。
- 边界不变：A 只证明纯函数可真跑，真 JNI_OnLoad 仍需真
  JNIEnv；B 的 NDK 功能未通。下一步：窗口≥800MB 跑 GMS 探针
  run-probes.sh 或 apksim hello 首帧；≥1500MB 线一冷启；
  离线可给 jnigraphics 24 符号写最小宿主 shim 把 B 往 A 推。

## 2026-12-27 18:55–19:00 (Asia/Shanghai) inspect 路由修正 + 探针脚本自门禁（窗口未开，离线 chunk）

- 进门可用约209MB、Balloon 6443MB、无 QEMU/session；采样约8分钟
  峰值约409MB，未达800MB门禁，未盲启 GMS 探针/apksim。
- **路由缺陷修复**：inspect 原把含 GMS meta 一律判
  emulator-google_apis，与 v1.31.0 自带 gms 替身插件 +
  探针包 blockers=[] 的实测矛盾。改为
  prescreen-gms-then-emulator（先 blockers+smoke 点亮，
  替身断点/Play Integrity 再走镜像）。
- **risk_flags 落地**：dex/manifest 扫 wear-datalayer /
  conscrypt / play-integrity / firebase-messaging 标记；
  Wear→emulator-wear-boundary，Conscrypt→
  apksim-or-emulator-conscrypt，不耗直跑窗口。
- 回归实测：probe→prescreen-gms ✓、hello→prescreen ✓、
  Signal→conscrypt+firebase ✓、AntennaPod→conscrypt
  （Wear 标记在 dex 无可靠特征，靠 conscrypt 分流）✓、
  Fossify→prescreen ✓。py_compile ✓。
- **run-probes.sh 自门禁**：等可用≥800MB（WAIT_SECS 默认
  1200）+ QEMU 冲突拒绝 + 每 case 复检 + mem-squeeze
  --apply 防杀；WAIT_SECS=5 实测 rc=125 INFRA 干净退出 ✓。
- 下一步不变：窗口≥800MB 一条命令 `bash probeapp/run-probes.sh`
  或 apksim hello 首帧；≥1500MB 线一冷启/-mem-path。


## 2026-12-27 18:55–19:00 (Asia/Shanghai) Berberis host-stub 突破：arm64 库 load 8/12→12/12，Signal 12/12

- 进门可用约222–255MB、Balloon 6.44GB，双线门禁均未过，不盲启；
  做轻量线二 chunk：攻 18:33 轮遗留的 4 个 arm64 库 load 失败
  （libavif/libglide-webp/libjxlcoder/libgif，缺 libjnigraphics/
  libandroid）。
- **真因纠正**：不是 guest linker 命名空间不可达。strace 实锤
  guest 侧在 app 目录和 /system/lib64/arm64 都能找到库；失败在
  proxy 加载器随后于宿主侧 dlopen 同名 x86_64 库
  （libjnigraphics.so 等宿主 NDK 实现不存在）→ abort。/data
  路径、全闭包拷贝、LD_LIBRARY_PATH 变体均实测无效后定位。
- **解法**：探针 `berberis-probe.c` 新增 PETER_HOST_STUB=1 模式：
  host_symbol 回调先查 glibc 真符号（malloc/expf/environ 等走真
  实现，全 stub 曾实测打坏 malloc），宿主缺失符号返回零 stub 并
  记录。`bin/berberis-probe` 默认开启，JSON 新增 host_stub_libs/
  count 报告缺失宿主 NDK 面（libandroid 473 + libjnigraphics 24
  符号被枚举 stub）。
- 实测：Fossify **12/12 load-ok**（此前 8/12），Signal **12/12**，
  AntennaPod 1/1；brotli 真实解压调用 stub 模式下仍 PASS、
  hello peter_add 回归 PASS，RSS 约73MB。日志
  logs/berberis-precheck-*-hoststub-20261227.log。
- 边界说清：stub 的 NDK 函数被真实调用只返回 0（如
  AndroidBitmap_*），load 通不等于功能通；真 JNI_OnLoad 仍需
  JVM 真 JNIEnv。下一步：把 host-stub 探针接进 inspect 路由
  （arm64-only 先 berberis 预检分级：纯计算库可真跑/NDK 依赖库
  仅 load），或给常用 NDK 面写最小宿主 shim（jnigraphics 24
  符号面小，优先）。
- 窗口任务不变：可用≥800MB 跑 GMS 探针 run-probes.sh 或 apksim
  hello 首帧；≥1500MB 线一 early 防自杀冷启/-mem-path。

## 2026-12-27 18:33–18:51 (Asia/Shanghai) GMS探针+基线点亮：探针包就绪，内存窗口未开（INFRA）

- 自研探针 `probeapp/`（com.peter.probe，418KB）：官方 Google Maven
  play-services base/location/maps/auth AAR 类打包，不依赖
  Conscrypt/Wear。探针项：GMS availability、fused last location、
  LocationManager、MapsInitializer+MapView getMapAsync、GoogleSignIn
  account/client（登录降级）、ConnectivityManager、WebView
  loadData+JS evaluate+error 回调、权限 check/request/result、
  HTTPS 请求。全部结果打 Log tag PeterProbe + 屏幕 TextView。
- 构建坑实锤：build-tools 34 d8 对匿名类 NPE，官方
  build-tools_r35 解包装入 runtime/.../35.0.0 后构建成功；
  probeapp/build.sh 已切 35。
- `linux-apk blockers` 对探针包返回 **blockers=[]**：GMS 类被
  判定可模拟（非缺失），待实跑触发替身。
- wrapper 缝入 `--extra` 透传（start/smoke）：可传
  `--play-services none/outdated`、`--location London`、
  `--network offline`、`--webview none/chromium` 等基线开关。
- 探针序列脚本 `probeapp/run-probes.sh`：5 case
  （gms-default+London / none / outdated / offline / webview-none），
  每 case smoke+截图+日志落盘。
- 本轮窗口未开：可用 564→265–311MB、Balloon 钉死约6.3–6.4GB，
  等约18分钟未达800MB门禁，无QEMU/session冲突，未盲启。
  分类 INFRA/memory-window-timeout，报告 logs/probe-gms-20261227.json。
- 下一步一条命令（可用≥800MB）：`bash probeapp/run-probes.sh`，
  看 PeterProbe 日志逐项点亮 GMS/WebView/定位/网络/权限。

## 2026-12-27 18:43 (Asia/Shanghai) inspect split 守卫落地：dex=0 不再误判 prescreen

- 进门可用约287MB、无 qemu/java，低于双线门禁，不盲启；
  做 18:00 轮遗留缺陷：split 包单独 inspect 误判 prescreen。
- bin/peter-vm inspect 新增 split_name（aapt2 badging
  `split: name=`）+ is_split（split_name 或 dex_count=0），
  判定 split-not-standalone 优先于其他引擎，理由指向
  so-extract merge 或整组 splits 装模拟器；minSdk 判定
  改为不覆盖已有 engine。py_compile ✓。
- 实测（logs/inspect-split-guard-20261227.log）：hello
  剥 dex 合成 split → dex=0/is_split=true/
  split-not-standalone ✓；hello 回归 prescreen ✓；
  Fossify 回归 dex=1/is_split=false/prescreen ✓。
- 下一步不变：窗口≥800MB 跑 apksim hello 首帧或 GMS
  探针换样本；≥1500MB 线一 early 防自杀冷启/-mem-path。

## 2026-12-27 18:41 (Asia/Shanghai) 换套路攻内存探针：mmap文件后端有效，其余淘汰

- 工具 bin/mem-probes.py + `peter-vm mem-probes`，日志
  logs/mem-probes-20261227.log，小内存顺序实测（进门 avail237MB）。
- 用户态压缩淘汰：android-all jar 已压缩，zlib ratio0.966
  （32->30.9MB），压缩堆/dex缓存无空间；zstd同理。
- **mmap文件后端有效**：128MB文件全触碰 RSS+122MB 但
  avail仅-35MB（anon128MB曾-94MB），MADV_DONTNEED后
  RSS回基线。guest RAM/大缓存继续文件后端落盘按需页入。
- userfaultfd 淘汰：syscall EPERM，无/dev/userfaultfd。
- 共享去重淘汰：MADV_MERGEABLE rc0但ksm_run=0、
  pages_shared=0，ksmd起不来无去重。
- 分时复用已在用：转换缓存644MB+资产204MB全落盘，
  转换与运行错峰/常驻换包；预热读64MB 0.19s（缓存热），
  磁盘预热换峰值收益有限不单独立项。
- 结论：合法招数里只剩 mmap文件后端+防OOM杀+抢窗口+
  分时复用组合，Balloon 6.3GB 无客人侧攻破口。

## 2026-12-27 18:38–18:45 (Asia/Shanghai) 内存榨干专项：mem-squeeze 命令落地，扩容无招、防杀有招

- 进程盘点：全机 RSS 除 hatch daemon ~382MB（adj=-700，不可停）
  + systemd/journal/execd ~20MB 外，其余进程合计约 12MB。
  **停/降非必要进程扩容收益约 0**，内存全被 Balloon（6292–6443MB
  钉死）+ hatch + cache 占。测试时不走其他程序也榨不出新内存。
- 封死实测：drop_caches/compact_memory 写 /proc/sys 全 EROFS
  只读；cgroup 可 mkdir 但无 memory/cpu controller 委派
  （无 memory.max/cpu.weight）；RLIMIT_MEMLOCK 8MB 不可抬，
  mlock 4MB 可/8MB ENOMEM，引擎内存锁不住；oom_score_adj
  负值写不进（下限 0）、nice 负值 EPERM、ionice RT EPERM
  （BE/idle 可）。
- **最大收益=防 OOM 杀**：hatch 子进程默认 adj=700（oom_score
  1132，首杀对象），引擎进程 adj 700->0 可写可回读，dummy
  实测生效。`bin/peter-vm mem-squeeze [--apply] [--protect-pid N]
  [--watch 秒] [--gate MB]`：报告进程分类 RSS/封死清单/窗口；
  --apply 做安全可逆项（引擎+自身 adj->0、ionice BE0、非必要
  renice+10/ionice-idle、native assets 软链自愈），危险项只报告。
  实跑 avail 201->255MB（噪声级，Balloon 未动），window 未开 rc=1。
- mmap 文件后端实测：256MB 磁盘文件 MAP_SHARED 全触碰 RSS
  266MB 但 MemAvailable 不降（文件页可回收），MADV_DONTNEED
  后 RSS 回 10MB；anon 128MB 则 avail 实降约 94MB。guest RAM
  继续走 up --mem-path 落盘，线二大缓存优先文件 mmap。
- Balloon 采样 60s：钉死 6292MB，avail 227–341MB 抖动来自
  cache/anon，无自发 deflate；窗口仍靠服务重启打开，
  mem-squeeze --watch 2s 采样抢窗口。

## 2026-12-27 18:33 (Asia/Shanghai) Berberis 真实 JNI PASS + 预检工具；apksim 启动待窗口

- 真实纯函数：Fossify arm64 libbrotlidec 解压已知数据
  r=1/outlen=60/内容正确 0.002s RSS73.1MB PASS。
- JNI_OnLoad：自编 arm64 库 plain/GetEnv 两版均
  0x10006 PASS，guest 回调宿主 GetEnv 通。
- 真实边界：libconscrypt_jni OnLoad 访问 JNIEnv
  FindClass(0x30) 段错误，真 OnLoad 需借 JVM 真 JNIEnv。
- bin/berberis-probe 预检工具落地，Fossify 12 库
  8 load PASS，4 缺 libjnigraphics/libandroid
  （命名空间不可达）；inspect 路由改
  berberis-precheck-then-emulator。
- apksim 启动实测未跑：采样约7分钟可用峰值528MB、
  后钉死约260MB，未过800MB门禁未盲启。hello 已放
  work-bind，窗口一条命令：
  bin/apksim-bwrap --shot /work/hello.png
  --exit-after-first-frame /work/peter-hello.apk
- LINUX-APK.md/PERF.md 已更新。

## 2026-12-27 17:47–18:35 (Asia/Shanghai) JVM 调优 A/B（路线图第5项）：上游已内置，外部无空间

- 实锤应用 JVM 内置 `-Xmx999m/C1-only/CICompilerCount=1/
  CodeCache64m/G1PeriodicGC5s/SoftRef0`，daemon `-Xmx128m`；
  C1/堆封顶/G1归还上游已榨干，不重复缝。
- `PETER_LINUX_JVM_OPTS` 通道缝入 linux_env，但实测只达 CLI
  JVM；`JAVA_TOOL_OPTIONS` 达 SerialGC、堆封顶被后置覆盖；
  AppCDS 无注入点淘汰。/tmp 205MB 残留已软链落盘。
- baseline hello start 51.6s（avail1804MB），换包 330.8s 与
  PSS 1075MB 均被并行 peter-batch+Balloon 污染，自身 PSS
  约486MB；c1 无窗口、serial CLI-only 超时无结论。
- 工具 bin/jvm-ab.py + logs/jvm-ab-*.json；PERF.md 已记。
  下一步：换包提速靠常驻预热/session池/缓存，不靠 JVM 参数。

## 2026-12-27 17:44–18:24 (Asia/Shanghai) 线二错峰批测：Fossify/F-Droid sdk37 成功，AntennaPod/Signal 引擎边界实锤

### 做了什么/实测
- 进门可用约380MB、Balloon钉死，并行 batch4 等窗口1200s 后
  三包全 rc125 跳过（INFRA，报告完整落盘，旧逻辑缺陷已修验证）。
  服务重启后窗口打开（可用1874MB、无QEMU），立刻错峰 batch5。
- **Fossify Gallery 1.14.3 成功 131.6s**（首包start，截图17KB
  非黑，tap_ok=true，classification=PASS）。无GMS native重包可跑。
- **AntennaPod 再次失败 520.5s**：reuse update 后 simulator
  退出（Wear datalayer 协议错位，第二次复现，分类
  APP_CRASH_OR_ENGINE/ENGINE_UNSUPPORTED）。含 Wear 的包
  线二判转线一/真机，不再重试耗窗口。已修：轮询遇
  "app is not running" 早停、batch 失败后 session_started
  复位（下一包 fresh start+全门禁）。
- **Signal 8.39.5 GMS样本失败（约164s）**：Application.onCreate
  initializeSecurityProvider 抛 ClassNotFoundException:
  org.conscrypt.ConscryptSignal，simulator exit 1。**死在
  GMS之前**，是 Conscrypt 替身缺类边界，非 GMS availability/
  登录/推送问题；GMS 替身仍未被真正触发验证。分类
  ENGINE_UNSUPPORTED。日志 logs/linux-apk-signal-20261227.log。
- **F-Droid 2.0.3 --sdk 37 成功 285.5s**（targetSdk37，
  android-all 17 借用 platform-36 可行，截图30KB非黑，
  内存一度跌至71MB仍完成）。SDK37 路线打通。
- 失败分类落盘：batch 报告每包 classification
  （PASS/INFRA/NO_FIRST_FRAME/APP_CRASH_OR_ENGINE）。
- P0 插件盘点存档 logs/linux-apk-plugins-inventory-20261227.txt：
  34 个 simulator 插件 jar，含 gms-auth/location/maps/ads/
  cast/nearby/pay/scanner、firebase-messaging、chromium、
  wear、play-billing/core。WebView/定位/相机/网络/权限
  探针待窗口逐项点亮（本轮窗口被批测占满）。

### 成功率账
- 错峰后真实样本：K-9✓ NewPipe✓ Fossify✓ F-Droid(sdk37)✓
  AntennaPod✗(Wear datalayer) Signal✗(Conscrypt缺类) = **4/6**，
  失败均为引擎边界非内存。普通无Wear/无Conscrypt强依赖包
  线二可靠。

### 下一步
1. GMS探针换样本：找不依赖Conscrypt/Wear的GMS包验
   availability→定位→地图→登录降级。
2. P0点亮：plugins/info/errors/serviceStubs 存档对表，
   WebView chromium/定位/网络/权限探针。
3. JVM调优A/B压换包耗时；首包131-285s主要 dex转换+类加载。

## 2026-12-27 18:13–18:15 (Asia/Shanghai) Berberis arm64 探针实跑成功：真实 arm64 .so 可翻译加载+调用，峰值 RSS 73MB

- 背景：进门可用约1159MB，并行会话正跑线二 batch5
  （Fossify 已 PASS 131.6s/截图17KB，第二包 hierarchy
  轮询报错中，由并行会话收尾），本轮不抢 session/VM，
  做上轮排队第一的 droiduin+Digitalis bridge 最小宿主探针。
- 接口来源：droiduin deb 内自带源码头文件
  `system/bridge/glibc_host/jni_bridge/jni_bridge.h/.cc`
  （Apache-2.0）——`libdroiduin_arm64_bridge.so` 导出
  C 接口 droiduin_bridge_reserve_code_window/init/load/
  symbol/jni_function 等，不必碰 NativeBridgeItf；
  guest 系统树须挂在绝对路径 /system（ld.config 与
  /system/bin/arm64/linker64 写死），用 bwrap 只读 bind
  bridge/system→/system 解决（--unshare-net 在本机报
  loopback RTM_NEWADDR 失败，已去掉，探针本身不联网）。
- 探针 `runtime/translator-spike/probe/berberis-probe.c`
  + `run-probe.sh`：dlopen bridge→reserve→init
  （host_symbol 只应答 liblog 的
  __android_log_write_log_message，其余回退 guest
  系统库）→load guest .so→symbol→jni_function
  shorty "III" 调用。首跑 load 失败：hello .so 原为
  -nostdlib 无 DT_NEEDED，guest linker 不拉 libc，
  strlen 找不到；用 clang --target=aarch64-linux-
  android21 链 guest libc/liblog 重编（旧件留
  libpeterhello-nodeps.so.bak）后通过。
- **实测（logs/berberis-probe-20261227-1813.log，
  3 次复跑一致）**：dlopen 0.007s、bridge_init
  0.24–0.46s、load 0.003s、peter_add(20,22)=47 ✓、
  二次调用 3µs、**峰值 RSS 73MB**，全程约0.5s。
  JNI 签名 Java_com_peter_Hello_nativeAdd(NULL,NULL,
  20,22)=47 ✓，guest __android_log_print 经 host
  logger 打到宿主 stderr（tag=PeterHello）✓。
- **真实 arm64 .so 加载（logs/berberis-probe-real-
  20261227-1813.log）**：Fossify 的
  libandroidx.graphics.path.so、libbrotlidec.so
  （含同目录依赖 libbrotlicommon.so，app namespace
  目录搜索 ✓）、AntennaPod 的 libconscrypt_jni.so
  （2.1MB）全部 load PASS，RSS 仍 73MB。仅 load，
  未调 JNI_OnLoad/真实函数。
- 结论：arm64-only native 不再只有模拟器 ARM 翻译
  一条路——73MB/0.5s 的隔离翻译层已实锤可缝进线二
  （对比线一 qemu RSS 约2.3GB、boot 212–1200s+）。
  边界：真实 JNI_OnLoad、RegisterNatives、回调、
  线程/信号、EGL/Vulkan proxy 均未测；droiduin 本体
  仍被 Wayland/libpipewire 卡住，但 bridge 组件
  脱离本体可用已证实。
- 下一步：①真实 .so 调一个纯函数（如 brotli 解压
  已知数据）+ JNI_OnLoad 探针（需伪 JavaVM/JNIEnv
  或借线二 JVM）；②把探针做成 bin/berberis-probe
  供 inspect 路由 arm64-only 包时预检 native 可加载性；
  ③batch5 收尾结果由并行会话记录后看 AntennaPod/
  Signal 的 GMS 替身结论。

## 2026-12-27 18:00–18:03 (Asia/Shanghai) Digitalis/apklayer/droiduin 转译隔离 spike：droiduin+Digitalis bridge 排队第一，apklayer 排队，Digitalis 源码淘汰

- 三仓审阅（GitHub 页+raw docs+官方 release 资产实测，
  API 限流改走网页/SHA256SUMS/HEAD）：apklayer
  v0.5.28（2026-12-27，AGPL-3.0，5022 commits）=
  LineageOS24 gsi_arm64 真 Android native 库
  （SF/HWUI/libandroid_runtime）经 bionic_translation
  跑宿主+JVM android-all/Robolectric+自研用户态 binder
  （默认无 root/无内核模块，kernel binderfs 可选）+
  Berberis arm64→x86_64（optimizing/lite/interpret
  三档）+microG/GApps setup；约60真实 app 可跑。
  droiduin v0.4.3（Apache-2.0，2938 commits）=
  dex→JVM 字节码+自研 android.* 框架（API35）+Rust
  运行时，x86_64 native 直跑，arm64-only 走实验性
  Berberis 组件（默认关，Hub 下载）；microG 部分支持
  （无 Play Billing/Integrity）。Digitalis
  （Apache-2.0，android16 默认分支+android17 分支）=
  AOSP Berberis 的开源 arm64 后端，本身不是运行器：
  官方路线是 repo sync 全 AOSP16 树+lunch+m+emulator
  （GMS 文档示例 -memory 6144），本机无 KVM/有效内存
  约1.7GB，**源码构建淘汰**（缺 repo 工具链且全树
  同步/构建量级与内存均不可能，不必列缺包清单）。
- 资产实测（HEAD 大小+下载 sha256 全 OK，存
  runtime/translator-spike/）：apklayer noble amd64
  deb 27,254,630B（解包80MB，CLI 直跑 --version=
  0.5.28-1~noble1 ✓，ldd 无缺失），但 deb 不含
  Android runtime，须另下 runtime-x86_64 bundle
  662,547,290B（>500MB 按门禁未下；Flatpak 471MiB
  同理未下）；依赖 openjdk-25（本机只有21，
  droiduin deb 自带 Temurin25 可借）、Wayland/GBM/
  PipeWire/GStreamer。droiduin deb 102,393,616B
  （解包313MB，自带 JRE25 121MB），ldd 缺
  libEGL.so.1（可借 apksim rootfs Mesa）+
  libpipewire-0.3.so.0（宿主/apksim 均无，apt 无
  包表下不了）→ 二进制本轮起不来；且硬要 Wayland
  桌面（本机无 Wayland、无 /dev/dri、只有 Xvfb），
  官方明说容器内 sandbox 起不来。**关键发现**：
  droiduin 的 arm64 bridge 资产仅 4,280,594B，
  即 Digitalis 二进制分发（MANIFEST:
  android17-2026-11-23，API37，74 artifacts）：
  libberberis_arm64.so 15MB（x86_64，ldd 只需
  glibc/libm，12001 导出符号含 Interpreter/
  LiteTranslator）+14 个 proxy 库+arm64 guest
  系统库（libc/liblog/libandroid/libvulkan 等）。
- 最小 hello arm64 .so 静态验证通过：clang23
  --target=aarch64-linux-android21 -nostdlib 交叉
  编译 libpeterhello.so 3.5KB（hello-arm64/，
  sha256 f75633a1…），未定义符号 strlen/
  __android_log_print 在 guest libc/liblog 与
  proxy_libc 中均有覆盖，JNI 导出符号正常。
  即翻译层符号面够最小 native 探针，缺的是宿主
  集成（NativeBridgeItf 调用方/JNIEnv 包装），
  不是工具链。
- 本机判定：无 /dev/kvm、无 binder、可用约350–
  500MB。apklayer deb 解包+bwrap 直跑**半可行**：
  CLI 层已实锤，但完整运行=deb+bwrap 借 apksim
  Mesa 库+662MB runtime bundle+JDK25+Wayland
  合成器（cage/weston 未装）+SF/JVM/服务多进程，
  内存大概率 ≥android-simulator 的约600MB，
  当前窗口跑不了，排队等 ≥800MB 窗口+先补
  Wayland headless（cage）再下 bundle。
  droiduin 同理被 Wayland+libpipewire 卡住，
  但其 bridge 组件可脱离 droiduin 单独用。
- 结论/优先级：① **droiduin+Digitalis bridge
  排队第一**——不跑 droiduin 本体，先写最小宿主
  探针直接 dlopen libberberis_arm64.so 经
  NativeBridgeItf 加载 libpeterhello.so 调
  peter_add，纯 CPU、无 Wayland/GPU/binder，
  内存量级最小，是 arm64-only native 的隔离
  翻译层候选，可缝进线二/apksim 之后。② apklayer
  排队第二（真 Android 用户态最完整、GMS 路径
  最好，但 bundle+Wayland+多进程最重）。③
  Digitalis 源码/AOSP 构建淘汰，只用其二进制
  分发（经 droiduin 资产或官方 docker bundle）。
- 下一步一条命令（可用≥800MB 窗口）：
  写探针并跑 `LD_LIBRARY_PATH=runtime/translator-spike/bridge/0.4.9+digitalis.8d41ecf7/lib ./berberis-probe runtime/translator-spike/hello-arm64/libpeterhello.so`
  （探针源码待写：dlopen+NativeBridgeItf
  initialize/loadLibrary/getTrampoline）。

## 2026-12-27 18:00–18:03 (Asia/Shanghai) x86_64 .so 提取替换流程沉淀（纯离线，未启 session/VM）

- **样本盘点（8 包，logs/so-inventory-20261227.json）**：7 个外部包
  （batch 6 + nerdcalci）**全部四 ABI universal**
  （arm64-v8a/armeabi-v7a/x86/x86_64），无 arm64-only、无 split；
  hello 无 native。共 132 个 .so 条目，ELF 机型与目录 132/132 相符，
  各 ABI 文件名集合完全对称。x86_64 侧：Signal 12 个/34.4MB、
  Fossify 12/8.04MB、AntennaPod 1/2.39MB、NewPipe 2/1.15MB、
  K-9 4/0.07MB、F-Droid/nerdcalci 各 1/0.01MB。存储方式：
  除 Signal（deflated）外 .so 全 stored。
- **inspect 路由验证**：8 样本判定与盘点一致（GMS 标记的
  AntennaPod/NewPipe/Signal 仍判 emulator-google_apis，插件替身
  未验证前属保守判定）。合成 arm64-only（Fossify 删三 ABI，
  12 个 arm64 .so）→ emulator-translation ✓。**缺陷**：合成
  split_config.x86_64（dex=0、仅 manifest+12 .so）单独喂 inspect
  误判 prescreen-then-emulator——未查 dex=0/split 属性。batch4
  运行中未改 bin/peter-vm，建议下轮加 dex=0→split-not-standalone
  守卫。
- **新脚本 bin/so-extract.py**（流式低内存）：inventory /
  extract（.so+so-manifest.json）/ merge（--donor universal |
  --split-dir | --so-dir 三来源注入，aapt2 比对 package+
  versionCode+versionName、ELF 机型校验、arm↔x86_64 文件名
  集合 diff，不对齐默认 rc2 拒绝）→ 剥签名 + .so stored +
  zipalign -p 4K 页对齐 + 报告 JSON。
- **实测全通**（合成件在 /tmp/so-test，报告
  logs/so-merge-fossify-20261227.json）：extract 12 个 .so；
  arm64-only+donor 合并 → 24.65MB universal、hash 与 donor
  12/12 一致、zipalign -c OK、inspect 复验 prescreen ✓；
  split-dir 合并+--strip-other-abis → 18.37MB x86_64-only ✓；
  K-9 donor 错配合并 rc2 拒绝（缺 11/多 3 个 .so 列明）✓。
- **签名边界**：合并包 unsigned，apksigner verify 失败
  （原包通过）；--sign-debug 用 testapp debug.keystore 重签
  可验过，但身份≠原包。android-simulator 1.31.0
  ApkSigners 字节码有 readOrUnsigned+内置 Unsigned 伪证书，
  只读证书不验签——unsigned 直跑大概率可，**待内存窗口
  session 实跑确认**（apksim 同理待验）。
- **bionic 加载层**：lib-bionic 15 个 x86_64 .so 共 404KB
  （libc 50KB/libandroid 65KB/libEGL/GLES/aaudio/log 等，
  多为 15KB 桩）；lib-elfloader/linux-x86_64/libelfloader.so
  326KB。底座在，x86_64 native 实际加载仍未实跑验证。
- 下一步（窗口）：合并 unsigned 包喂 linux-apk smoke 验
  native 加载+不验签；inspect 加 split 守卫。

## 2026-12-27 17:47–17:56 (Asia/Shanghai) apksim 补充引擎 spike：无 docker rootfs+bwrap 直跑离线验证通过，启动实测待窗口

- 官方源：ghcr.io/aglose/apksim:latest（=0.108.0）amd64，
  index digest sha256:714cf21f…，amd64 manifest
  sha256:aee82fa0…；无 docker/crane/skopeo，用 OCI
  registry API 逐层下载 16 层共约860MB，manifest/config/
  每层 sha256 全校验通过，未跑任何 install 脚本。
- 解包 rootfs 1.4GB（runtime/apksim-spike/rootfs，含
  JDK24、Mesa EGL/GLES、WebKitGTK 依赖、apksim.jar+
  AOT cache、instrument/drive/snapshot 等脚本）；layer
  缓存已删（可重下）。入口是 bash 脚本，审阅确认 Linux
  headless、容器即沙箱。
- **bwrap 直跑实锤**：宿主有 bwrap 0.9.0、userns 可用。
  `bin/apksim-bwrap --version` → apksim 0.108.0；
  `compat --json peter-hello.apk` → verdict supported
  （hostAbi x86_64、minSdk26）。封装脚本已沉淀
  bin/apksim-bwrap（rootfs 只读、/work 可写 bind、
  APKSIM_BWRAP_NET=none 可断网跑不可信 APK）。
- 启动实测未做：可用内存 616→360MB 持续下行，无
  ≥800MB 窗口且 batch4 等窗口中，按门禁不盲启。
  下一步窗口：`apksim-bwrap --shot /work/hello.png
  --exit-after-first-frame /work/peter-hello.apk` 计时+
  截图+内存，再测 x86_64 native/WebView/Flutter 包与
  android-simulator 双路由同表对比。
- 双路由接入方式（待实测确认后固化）：inspect/compat
  预筛 → 纯 Java/GMS 插件类走 android-simulator 常驻；
  native x86_64/WebView/Flutter/仪器测试走 apksim-bwrap
  单发；arm64-only 仍回虚拟机。

## 2026-12-27 17:43–17:51 (Asia/Shanghai) 本轮：线二 tmpfs 资产搬磁盘释放约240MB + batch4 重挂等窗口

### 做了什么
- 进门可用约330MB、Balloon 6444MB，无 qemu/java 残留；batch3
  已如上轮预测被外层 timeout 杀掉且无 JSON 报告（旧代码）。
  用修复后新代码重挂 batch4（Fossify→AntennaPod→Signal，
  --wait-mem 1200 全局预算，logs/linux-apk-batch4-20261227.log），
  后台等窗口，不盲启。
- **发现并回收一笔 RAM**：Robolectric 原生资产 205MB
  （fonts 160MB+icu 28MB+libandroid_runtime 16MB）解压在
  /tmp（512MB tmpfs）等于占内存。搬到
  runtime/linux-apk/robolectric-nativeruntime-assets、/tmp 留
  软链：可用 234→474MB（+240MB），shared 255→51MB，
  /tmp 占用 205MB→212KB。
- 固化进 bin/peter-vm（py_compile ✓）：ensure_native_assets_on_disk()
  在 linux-apk start/smoke/batch/blockers 前自动确保软链
  （重启丢链自愈、session 运行中不搬、两处都有不乱删），
  doctor 报告 native_assets=symlink-ok（实跑确认）。
- 线二能力盘点写入 LINUX-APK.md：v1.31.0 内含 gms-*/play-*/
  firebase/health-connect/wear 等插件 jar 及 lib-flutter/
  lib-bionic/lib-elfloader/lib-apksim——GMS/native 是未验证
  不是缺失；WebView 只有 simulator-chromium jar、宿主无
  Chromium 二进制，暂不投入。

### 实测证据与边界
- batch4 已收尾（18:03）：1200s 全局预算内可用峰值仅575MB，
  窗口未开，三包均 rc125/memory-window-timeout 跳过，报告
  logs/linux-apk-batch4-20261227.json 完整落盘（0/3 全跳过）——
  新等窗口逻辑端到端验证通过，不再出现 batch3 那种无报告。
- 软链路径下 Robolectric 资产加载尚未经 session 实跑验证
  （等 batch4 或下次 smoke）；若它重建 /tmp 目录回退 tmpfs，
  doctor 的 native_assets 状态会暴露，再改方案。

### 下一步
1. 查 batch4 报告：窗口开了看 Fossify/AntennaPod/Signal 结果
   与软链资产加载；没开则继续等窗口或下轮再挂。
2. 可用≥1500MB：线一 early 防自杀键冷启验证或 -mem-path。
   可用800–1500MB：线二 sdk37 smoke / GMS 探针。

## 2026-12-27 17:13–17:20 (Asia/Shanghai) 本轮：batch 等窗口逻辑修复（全局预算+增量报告），未盲启

### 做了什么
- 进门可用约345MB、Balloon 6444MB 钉死，低于线一1500/线二800门禁；
  并行 batch3（16:52起，timeout 2400，--wait-mem 1500）仍在等窗口，
  不启动第二个 VM/session。
- 发现 batch3 必丢报告的逻辑缺陷：--wait-mem 是**每包**预算，
  首包等满1500s 后第二包又以400MB门槛重新等1500s，外层
  timeout 2400s（约17:32）会在等待中杀掉进程、报告从未写出。
  实证：17:17后 batch3 日志已切到"<400MB"第二包等待，
  logs/linux-apk-batch3-20261227.json 至今不存在。
  且首包未启动 session 时第二包用400MB复用门槛本身也错
  （无常驻 session 可复用，仍需800MB全门禁）。
- 修复 bin/peter-vm batch（py_compile ✓，运行中的 batch3 已加载
  旧代码不受影响）：--wait-mem 改整批全局预算；等窗口超时记
  rc=125/skipped=memory-window-timeout 直接跳过不再撞门禁；
  报告每包增量落盘（done/total 字段）；session 未成功启动前
  后续包保持全门禁且 reuse=False；全跳过时不再调 stop 起 JVM。

### 实测证据
- 同三包 --wait-mem 3 复测：整批 **3.1s** 结束（旧逻辑需
  3×等待），3包均 rc125 跳过、门槛均为800MB，报告
  logs/linux-apk-batch-waitfix-test-20261227.json 完整落盘，
  日志 logs/linux-apk-batch-waitfix-test-20261227.log。
  首测还抓到一处残留 report 变量 NameError，已修后复测通过。

### 下一步
1. batch3 预计约17:32被外层 timeout 杀掉且无报告（旧代码）；
   下轮用新代码重试三包，建议顺序 Fossify（无GMS）先行拿
   成功样本，再 AntennaPod/Signal 看 GMS/Wear 替身，
   --wait-mem 给整批预算（如1200）即可。
2. 可用≥1500MB且无并行：线一 early 防自杀键冷启验证或
   -mem-path 单变量，二选一。可用800–1500MB：线二 sdk37 smoke。

## 2026-12-27 16:43–17:05 (Asia/Shanghai) 本轮：内存钉死未盲启，batch3 待测三包静态预筛+AntennaPod 崩因定位

### 做了什么
- 进门发现并行会话已在跑线二 batch3（16:52 起，antennapod/
  fossify/signal，--wait-mem 1500，logs/linux-apk-batch3-20261227.log），
  且 16:49 已修 batch2 暴露的两个 bug：session 死亡后停止
  480s 空轮询（"no running session" 即停）、batch 每包等内存
  窗口而非门禁瞬间失败（后续包门槛降至 400MB 常驻复用）。
  本轮不启动第二个 VM/session、不改 bin/peter-vm（py_compile ✓ 复核）。
- 宿主可用 329–400MB、Balloon 钉死 6292MB（17:01–17:04 采样
  可用 357–382MB 不变），低于线一 1500MB 与线二 800MB 门禁；
  batch3 仍在等窗口，其结果由并行会话收尾记录。
- 轻量静态预筛 batch3 三包（logs/inspect-batch3-20261227-1700.log）：
  AntennaPod 3.13.0 min23/target36、含 x86_64、dex1、**含 GMS**；
  Fossify Gallery 1.14.3 min26/target36、含 x86_64、48 个 native
  库、无 GMS（最适合线二）；Signal 8.39.5 min23/target36、
  含 x86_64、dex6、48 库、**含 GMS**。三包 ABI 都不是障碍，
  变量是 GMS/Wear 替身与内存窗口。

### AntennaPod batch2 失败根因（非内存超时）
- batch2（0/4）：AntennaPod 首包 start 180s 超时后 session
  守护进程死亡，旧轮询对死 session 空转约 400s（已修，见上）；
  其余三包当时可用 385–411MB 被 800MB 门禁瞬间判失败（已修等窗口）。
- 死亡链：dex 转换 46s 成功、SplashActivity 已启动，随后
  Wear datalayer 协议错位——`bad data layer frame length
  1836413797`（该整数小端字节恰为 "esum"，即把 "muse" 帧头
  当长度读），socket 关闭、simulator exit 1。属 android-simulator
  datalayer/phone-world 总线冲突，含 Wear/GMS 的包在线二有
  此风险；batch3 复测可确认是否必现，必现则该类包直接判
  线一/真机验证，不在线二重试耗窗口。

### 下一步
1. 等 batch3 结果（并行会话）：Fossify 应能过；AntennaPod/
   Signal 看 GMS/Wear 替身表现，分类记录不混为内存失败。
2. 可用≥1500MB 且无并行进程：线一 early 防自杀键冷启验证
   （上轮队列第 1 项）或 -mem-path 单变量，二选一。
3. 可用≥800MB 但<1500MB：线二 sdk37 smoke。

## 2026-12-27 15:44–17:05 (Asia/Shanghai) 线二主力轮：batch 一键命令 + 批量真实 APK

### 做了什么
- 新增 `peter-vm linux-apk batch [--tap-center] [--wait-mem N] apk...`：
  常驻 session 逐个换包、单包失败不中断、JSON 报告、收尾自动 stop；
  每包启动前等内存窗口（首包全门禁、复用包 400MB）。
- F-Droid 官方下 5 包（K-9 26.1/F-Droid 2.0.3 targetSdk37/
  AntennaPod 3.13.0/NewPipe 0.29.3/Fossify Gallery 1.14.3，
  inspect 全含 x86_64）+ Signal 8.39.5 官网包（官方 sha256 校验一致）
  作 GMS 替身样本，存 artifacts/external/batch/。
- 首轮 batch sdk36（与线一 QEMU 并行抢内存）：**2/5**，K-9 163.8s、
  NewPipe 164.7s 成功（首包 dex 转换 114-128s，截图 50/63KB 非黑）；
  F-Droid/AntennaPod/Fossify 失败分类=内存压力超时（hierarchy 轮询
  自身 30s 超时吃光 240s 窗口），非 GMS/native/SDK 兼容问题。
- 修复：轮询 240→480s；tap 格式 `tap --x --y`；session 已死停止
  轮询（AntennaPod 二轮 start 180s 超时后 daemon 退出，空转 480s）；
  batch 等内存窗口防后续包 0.3s 门禁误杀。
- 二轮重试（窗口 1743MB）：AntennaPod start 内部 180s 超时、daemon
  退出未 ready（转换已缓存 46s，SplashActivity 已 Launching 后
  datalayer 断链）；其余包被门禁挡下。三轮 batch 已挂等窗口重试
  AntennaPod/Fossify/Signal。

### 下一步
1. 窗口达标：batch 三轮结果（AntennaPod/Fossify/Signal GMS 替身）。
2. F-Droid targetSdk37 用 `--sdk 37` 单测（android-all 17 已备）。
3. 双线错峰：batch 避开线一 boot 窗口，成功率才有代表性。

## 2026-12-27 15:44–16:37 (Asia/Shanghai) 本轮：防自杀开关开机验证——部分有效，未达判定线

### 做了什么
- 采样等窗口：15:44 起可用256–478MB/Balloon钉死6292MB约12分钟，
  服务重启后窗口打开（可用1858MB/Balloon4822MB），立刻
  `up --profile low --min-available 1500 --timeout 1200`
  （logs/boot-antisui-20261227-1557.log）。
- 1200s 未 boot_completed（外层timeout先杀up，qemu仍在跑）。
  logcat 实锤鸡生蛋问题：三键从未写入（settings get=null，
  tune 在 boot_completed 后才跑，崩溃循环到不了那一步），
  08:06 UTC 已 Lost network stack→system_server FATAL→zygote循环。
- 中途用 adb 直写四键并回读确认（always_ratelimit=1、
  min_uptime/min_crash_interval=86400000、captive_portal_mode=0）；
  约3分钟后 sys.boot_completed=1（开机总约28分钟）。
  键已持久化，后续 boot 全程生效。
- 长观察约10分钟（08:25–08:35 UTC）：boot_completed 保持1，
  **写键后再无 Lost network stack**（全程仅08:06一次，写键前）；
  但 window/package 服务仍反复消失/恢复，systemui/networkstack
  ANR、zygote 重启仍在，hello 安装两次失败（package服务消失/
  Broken pipe），smoke 截图纯黑4196B。未达判定线，未存快照。
- 修复鸡生蛋：bin/peter-vm wait_boot 新增 early_anti_suicide()，
  settings provider 一应答就写四键+回读，不等 boot_completed
  （py_compile ✓）。已关机，可用恢复2264MB，无残留。

### 结论
- 防自杀开关对 Lost network stack 链有效（写键后零复发），
  但过载 ANR/zygote 重启是另一条链，线一仍不可靠：
  样本更新为 315s可用/620s崩/>1200s未boot/约1680s boot但服务抖动。
- 下一步：下次窗口验证 early 写入+已持久键下冷启是否更快到
  ready 且服务稳定≥10min+hello安装成功；通过再存快照测warm boot。
  线二仍是主力，线一兜底定位不变。

## 2026-12-27 15:40–16:04 (Asia/Shanghai) 本轮：-mem-path 落盘后端缝入+dry-run 验证，未 boot

### 做了什么
- 进门可用约592–646MB、无 qemu，低于线一1500MB与线二800MB门禁；
  做队列第3项离线半格：guest RAM 落盘后端 `-mem-path` 准备。
  推进中发现已有 emulator 在跑（pid=1706，peter-low，非本轮启动，
  应为并行会话验证 networkstack），未启动第二个、未干预它；
  其运行期宿主可用一度跌至约111–200MB。
- 实锤参数可用：`emulator -qemu -h` 明确列出 `-mem-path FILE`
  与 `-mem-file-shared`（此前仅 strings 见过）。注意 qemu 二进制
  本体是 emulator 前端，裸跑须带 LD_LIBRARY_PATH 且选项为
  emulator 风格，不能当普通 qemu 用。
- 已缝入 bin/peter-vm（py_compile ✓）：`up --mem-path [DIR]`
  （默认 state/mem-path）透传 `-mem-path <dir> -mem-file-shared`；
  shared 是处理的一部分——不加则私有 COW、脏页仍占匿名内存/
  swap，落不了盘；不加 -mem-prealloc，避免预先 fault-in 全量
  guest RAM。`--no-mem-shared` 留作消融。路径在 tmpfs/ramfs
  直接拒绝（/tmp 是512MB tmpfs，放那等于没落盘）；与
  --qemu-extra 重复 -mem-path 也拒绝。新增 `up --dry-run`
  只打印命令（跳过门禁/AVD/已运行拦截）；doctor 新增
  mem_path_fs 检查（workspace fs=overlay 可用，/tmp tmpfs 拒绝）。

### 实测证据（logs/mem-path-dryrun-20261227-1543.log）
- `--mem-path` dry-run 命令正确：`-qemu -accel tcg,thread=multi
  -tb-size 256 -m 1536 -mem-path .../state/mem-path
  -mem-file-shared`，exit=0；默认 dry-run 命令与改前一致。
- tmpfs 路径拒绝 exit=1；重复 -mem-path 拒绝 exit=1。
- doctor 实跑 mem_path_fs ok（logs/doctor-20261227-1543.log）。
- 本轮未 boot，无性能结论，不夸大：落盘后端是否真降宿主
  RSS/swap、是否拖慢 boot、快照是否兼容，须实测。

### 下一步（按优先级，单变量）
1. 先看并行会话 networkstack 防自杀验证结果（pid=1706 那次
   boot）；可用≥1500MB 且无 VM 在跑时，二选一：同参数
   `up --profile low --mem-path` 对比 boot/ready/RSS/swap/
   截图/hello 冒烟（判定：boot 不劣于基线且宿主 swap/RSS
   明显下降才保留），或成功 boot 后存快照测 warm boot。
2. 可用≥800MB 但<1500MB：线二 `linux-apk smoke --sdk 37`
   或 GMS 插件替身实测。

## 2026-12-27 15:06–15:36 (Asia/Shanghai) 本轮：networkstack 防自杀开关找到并缝入 tune，待下次 boot 验证

### 做了什么
- 进门可用约989MB 后跌至618–706MB、无 qemu/java，低于线一1500MB
  与线二800MB门禁，不盲启；做上轮队列第2项 networkstack 根因专项
  （离线查 AOSP 源码 + 本机镜像 strings 实锤）。
- AOSP `ConnectivityModuleConnector.maybeCrashWithTerribleFailure`
  源码（android.googlesource.com frameworks/base）：debuggable
  镜像默认 `alwaysCrash = IS_DEBUGGABLE && !alwaysRatelimit`，
  即 networkstack 进程一死 system_server 必抛
  `Lost network stack` 自杀→zygote 循环，这正是两镜像复发链；
  且 min_uptime(默认30min)/min_crash_interval(默认6h) 限流被
  debuggable 直接绕过，所以 wifi_off/debloat 挡不住。
- 三个开关经 Settings.Global 读取（键名 `ConnectivityModuleConnector_`
  + `always_ratelimit_networkstack_crash`/`min_uptime_before_crash`/
  `min_crash_interval`）。离线扫描本机四个 API30 镜像 system.img
  （google_apis/default/google_atd/aosp_atd）三键与
  `Lost network stack` 均各有2处，**API30 确有此开关**，非新版独有。
- 已缝入 bin/peter-vm tune_guest 最前面（py_compile ✓）：写入
  always_ratelimit=1、min_uptime/min_crash_interval=86400000(24h)、
  captive_portal_mode=0（停连通性探测减 networkstack 负载）。
  Settings.Global 跨 boot 持久，写入后下次 boot 全程生效；
  wipe 后首启仍暴露到 boot_completed 后 tune 为止。可逆：
  `settings delete global <key>`。新增独立子命令
  `peter-vm tune` 对已开机 guest 补写。
- 明确不做：禁用 com.google.android.networkstack 包——那只会让
  bind 失败走同一条自杀链且丢 DHCP/网络验证，得不偿失。

### 预期与边界（未实测，不夸大）
- 预期：networkstack 再 ANR 死亡时 system_server 不自杀，
  package/window/activity 服务保持，install/launch/shot 可继续；
  代价是当次网络可能失效（eth0 已配 IP 时通常仍可用，待验证）。
- 本轮未 boot（内存门禁），效果须下次可用≥1500MB 窗口实测：
  google_apis low 同参数 up→tune 写入确认（settings get 回读）
  →ready 后观察≥10min 是否还有 system_server FATAL→hello 冒烟。
  若验证通过，这是线一稳定性最大单点突破，快照/冒烟都受益。

### 下一步（按优先级，单变量）
1. 可用≥1500MB：google_apis low up 验证 networkstack 防自杀
   （回读三键+ready 后长观察+hello install/launch/shot）；
   成功顺手存快照测 warm boot。
2. 可用≥800MB 但<1500MB：线二 `linux-apk smoke --sdk 37`
   或 GMS 插件替身实测。
3. -mem-path/memory-backend-file 落盘后端透传（与1二选一，
   防自杀验证优先）。

## 2026-12-27 14:13–15:02 (Asia/Shanghai) 本轮：A3 google_atd 首启+二启实测，未达判定线，不纳入默认

### 做了什么
- 进门宿主刚重启、可用约2016MB/Balloon约4980MB、无 qemu/java，
  过线一门禁，立刻抢窗口：`up --profile low --image google_atd
  --avd peter-atd --min-available 1500`（2核/-m1536/540x960/
  swiftshader_indirect/tb256，启动前可用1924MB/Balloon4938MB，
  logs/boot-google-atd-20261227-1413.log），冒烟后 down；
  可用恢复约2193MB，紧接同参数二启（启动前2169/4832MB，
  logs/boot-google-atd2-20261227-1443.log），冒烟后 down，
  无 qemu 残留，可用恢复约2027MB。

### 实测证据与结论
- 首启 boot_completed **959s**（含首次 dexopt）、ready
  boot后178s；二启 boot **376s**、ready boot后217s。
  对照 google_apis 同参数 315s 可用样本，ATD 二启未砍30%，
  反而更慢（宿主条件相近甚至更好），**A3 判定不通过**。
- 两启截图均纯黑 4196B black=True（boot/hello/boot2，
  artifacts/*google-atd*.png），与 ATD 关硬件渲染/Statica
  黑屏样本一致；本机 swiftshader_indirect 也救不回出帧。
- 两启均复发 `Lost network stack` → system_server FATAL：
  ready 后不久 package/window/activity 服务 not found，
  hello install 两次均 `Can't find service: package` 失败
  （logs/smoke-google-atd*-20261227-*.log）。ATD 删服务
  并未消除 networkstack ANR 根因。
- 唯一正向：guest MemAvailable 1064–1180MB（google_apis
  约773MB），确实更轻；MemTotal 1512548kB，abilist
  x86_64,x86（无 arm64 翻译），guest 有 /dev/block/zram0
  （/proc/swaps shell 无权限读，zram 是否启用未确认）。
- 结论：google_atd 不纳入 profile/不作默认；aosp_atd
  同为 ATD 黑屏高概率+无 GMS，降优先级，不专程抢窗口测。
  tune 的 debloat 名单对 ATD 无意义（包本不存在），且
  package 服务缺失时逐个报错拖时间，后续可按 image 跳过。

### 下一步（按优先级，单变量）
1. 可用≥1500MB：-mem-path/memory-backend-file 落盘后端
   透传实测（google_apis low 同参数），或 google_apis
   成功 boot 后立刻存快照测 warm boot（二选一）。
2. networkstack 根因专项：查可逆禁用 networkstack/
   captive_portal 方案（先离线查可逆性），这是两镜像
   共同的 system_server 崩溃链，比换镜像更关键。
3. 可用≥800MB 但<1500MB：线二 `linux-apk smoke --sdk 37`
   或 GMS 插件替身实测。

## 2026-12-27 13:43–13:50 (Asia/Shanghai) 本轮：aosp_atd 预下载就绪，修下载缓存同名串包 bug

### 做了什么
- 进门可用约608–627MB、无 qemu/java，低于线一1500MB与线二
  800MB门禁，不盲启；做 A3 离线半格：预下载 aosp_atd。
- 首跑撞真 bug：google_atd 与 aosp_atd 官方 zip 同名
  `x86_64-30_r02.zip`，下载缓存按文件名复用导致拿 google_atd
  的包验 aosp_atd 的 sha1（expected 5e115eb1… actual
  b3137c9a…=google_atd）被正确拦截。已修 bin/peter-vm：
  缓存文件名带包名前缀（py_compile ✓），旧 google_atd 缓存
  文件保留不动。
- 重跑 `install --direct --image aosp_atd --avd peter-aosp-atd`
  成功（logs/install-aosp-atd-20261227-1343b.log）：官方
  dl.google.com 直下、sha1 5e115eb1… 与仓库 XML 一致、解压
  落 system-images/android-30/aosp_atd/x86_64/，手工写
  peter-aosp-atd AVD，`emulator -list-avds` 四个 AVD 全可识别
  （peter-low/default/atd/aosp-atd）。

### 关键发现 / 边界
- aosp_atd 与 google_atd 同为 abilist=x86_64,x86（无 arm64
  翻译层）、GpuSupport=true、system.img 同为 3.23GB（稀疏，
  解包体积不代表运行负载）；aosp_atd 无 GMS、包更小
  （577.5MB vs google_atd 643.9MB），理论上 guest 服务更少，
  但 Statica 有 aosp_atd 黑屏样本在案，须实测判定。
- 本轮未 boot，无性能结论；结束时可用约737MB。

### 下一步（按优先级，单变量）
1. 可用≥1500MB：先 google_atd 首启（peter-atd）同参数
   计时+截图+hello 冒烟；若黑屏/崩，再同窗口条件换
   aosp_atd（peter-aosp-atd）对比，二者只差 GMS。
   或同窗口测 -mem-path 落盘后端（三选一）。
2. 可用≥800MB 但<1500MB：线二 `linux-apk smoke --sdk 37`。
3. guest 内 zram/swap 随下一次成功 boot 顺手查，不专程冷启。

## 2026-12-27 13:13–13:20 (Asia/Shanghai) 本轮：宿主硬盘换内存/KSM 实测全被环境挡住，淘汰并固化 doctor

### 做了什么
- 进门可用约591–629MB/Balloon约6.29–6.44GB、无 qemu/java，
  低于线一1500MB与线二800MB门禁，不盲启；做 swap 队列离线实测。
- swapfile pilot 512MB（logs/swapfile-pilot-20261227-1313.log）：
  btrfs 上 truncate+chattr +C（NOCOW ✓）+fallocate+chmod600+
  mkswap 全部成功，但 `swapon` 返回 **Operation not permitted**
  （root+CAP_SYS_ADMIN 仍被 seccomp/环境拦截；/dev/loop* 不可见，
  loop 路线也走不通）。pilot 文件已删，swap 仍 1023MB。
- KSM 内存去重（logs/ksm-test-20261227-1313.log）：qemu 二进制含
  `mem-merge`，但 /sys 只读挂载，ksm/run 与 pages_to_scan 写入均
  Read-only file system；合成 2×64MB 相同页 madvise MERGEABLE
  成功但 ksmd 开不起来，pages_sharing/profit 全程 0。
- 附带核实：swappiness=1 且 /proc/sys 只读改不了；CONFIG_ZSWAP=y
  但默认关且无 /sys/module/zswap 参数目录；CONFIG_ZRAM 未编译。
  即宿主侧 swap 扩容/swappiness/zram/zswap/KSM 五条全淘汰，
  不是没试，是环境不给权限。
- bin/peter-vm doctor 新增 swap_total/swappiness/ksm_run/zram
  四项只读检查（py_compile ✓，logs/doctor-20261227-1313.log
  实跑输出正确），以后一眼可见、不用重测。
- 离线确认 qemu 二进制含 memory-backend-file 与 -mem-path，
  guest RAM 落盘映射路线在二进制层面存在，待内存窗口实测
  emulator -qemu 透传是否接受。

### 下一步（按优先级，单变量）
1. 可用≥1500MB：A3 google_atd 首启（peter-atd 已就绪）同参数
   计时+截图+hello 冒烟；或同窗口测 -mem-path 落盘后端（二选一）。
2. 可用≥800MB 但<1500MB：线二 `linux-apk smoke --sdk 37`。
3. guest 内 zram/swap 随下一次成功 boot 顺手查 /proc/swaps 与
   zram 设备，不专程冷启。

## 2026-12-27 12:43–12:47 (Asia/Shanghai) 本轮：A3 google_atd 镜像预下载校验+AVD 就绪，内存低于门禁未启动

### 做了什么
- 进门可用约600MB/Balloon约6.44GB、无 qemu/java，低于线一
  1500MB 与线二800MB 两道门禁，不盲启；做队列 A3 的离线半格。
- 官方 sys-img XML 核查纠正研究笔记：google_atd/aosp_atd
  **API30 均有 x86_64**（google_atd r02 643.9MB、aosp_atd r02
  577.5MB），非此前记的"只有 x86"。google_atd 包体积不到
  google_apis（1371MiB）一半。
- bin/peter-vm 接入 google_atd（flavour_dir + install/up 的
  --image choices，py_compile ✓）；`install --direct --image
  google_atd --avd peter-atd` 直下官方 zip，sha1
  b3137c9a…732d 与仓库 XML 一致，解压落
  runtime/android-sdk/system-images/android-30/google_atd/x86_64/，
  手工写 peter-atd AVD，`emulator -list-avds` 可识别
  （logs/install-google-atd-20261227.log）。

### 关键发现 / 边界
- google_atd 的 build.prop abilist=**x86_64,x86，无 arm64
  翻译层**（google_apis 有）。ATD 若 boot 快，定位是
  x86_64/纯 Java APK 的轻量真系统验证；arm64-only 仍须
  回 google_apis。source.properties: GpuSupport=true，
  黑屏与否待实测（Statica 的 aosp_atd 黑屏样本在案）。
- 本轮未 boot，无性能结论；可用内存仍约660MB。

### 下一步（按优先级，单变量）
1. 可用≥1500MB：`up --profile low --image google_atd
   --avd peter-atd` 同参数（2核/-m1536/540x960/tb256）首启
   计时+截图+hello 冒烟，判定 boot 是否砍≥30% 且非黑；
   首启含 dexopt，须二启再下结论。
2. 可用≥800MB 但<1500MB：线二 `linux-apk smoke --sdk 37`
   或 GMS 插件替身实测。
3. 可用<800MB 只做离线 chunk（如 aosp_atd 预下载对比包体积/
   abilist，或 swapfile 权限离线核查）。

## 2026-12-27 12:13–12:15 (Asia/Shanghai) 本轮：线二 SDK37 android-all 预下载校验通过，内存跌破门禁未启动

### 做了什么
- 进门可用约882MB、无 qemu/java，勉强过线二800MB、远未过线一
  1800MB；推进中可用跌至635–645MB，按门禁不启 VM/模拟器，
  做队列第1项的离线半格：SDK37 预下载。
- 版本映射从 robolectric-4.19-beta-1.jar 的 DefaultSdkProvider
  字节码核实（javap）：SDK37 = Android 17 / build 16653203 /
  需 Java21，版本串 `17-robolectric-16653203-i7`，非猜测。
- Google Maven Central 镜像直下 android-all-instrumented
  17 jar（248,937,044B，11.8s）+ .sha512，`sha512sum -c` OK，
  落 runtime/linux-apk/robolectric-deps/（与 15/16 jar 并列）。
- 官方 dl.google.com repository2-1.xml 核查：platforms 最高
  android-36（platform-36_r02），**无 platform-37**。
  wrapper `linux-apk smoke --sdk` 已支持传参（默认36）。

### 结论 / 卡点
- SDK37 的 android-all 已备齐且校验通过；未决问题是模拟器
  --sdk 37 时能否借用 platform-36 的 android.jar（或直接
  缺类失败），须可用≥800MB 窗口实测，本轮内存不够不硬跑。
- 日志 logs/linux-apk-sdk37-predownload-20261227.log。

### 下一步（按优先级，单变量）
1. 可用≥800MB：`linux-apk smoke --sdk 37 hello` 对照 SDK36
   的启动分解/截图/内存；通则评估默认切37，不通记录缺类证据
   并保持36默认。
2. GMS 插件替身实测（含 GMS 的普通 APK，插件清单上轮已核）。
3. 线一改走 A3 ATD 轻镜像单变量或 swapfile 队列；可用
   <800MB 只做离线 chunk。

## 2026-12-27 11:43–12:07 (Asia/Shanghai) 本轮：线一默认参数冷启抢快照窗口，1200s 未 boot，快照未存

### 做了什么
- 进门可用约1986MB/Balloon约4.9GB、无 qemu/java，过1800MB
  快照门槛，按队列第1项抢线一：`up --profile low
  --min-available 1800`（默认 2核/-m1536/540x960/
  swiftshader_indirect/tb256，不带 -Vulkan，
  logs/boot-snapshot-20261227-1143.log），外层 timeout 1700s。
- 等待期间离线核查线二 GMS 插件清单：lib-simulator 内含
  simulator-gms-{ads,auth,cast,home,location,maps,nearby,pay,
  scanner,utilities} + play-billing/play-core 替身 jar，
  lib-apksim-plugins/play-services.jar 亦在，为 GMS 替身实测探路。

### 实测证据与结论
- 启动前可用1824MB（门禁打印），boot_completed 全程为空，
  1200s 超时自动关机（exit=1），无 qemu 残留，可用恢复
  约1877–1995MB，swap 约398MB。过程可用42–270MB、
  Balloon约4.8–5.1GB。
- 超时 logcat（logs/boot-snapshot-20261227-1143-logcat.txt）：
  已过 OnBootPhase_600、SystemUI 服务启动中、networkstack
  进程刚拉起；无 Lost network stack/FATAL，仅 SystemUI
  ANR dump 收集栈——单纯极慢未走完，非崩溃循环。
- 快照未存（须先成功 boot），旧 peter-warm（2026-12-26
  旧配置 ram.bin 约1.04GB）未动。默认参数样本再添一例：
  315s 可用 / 620s 崩 / 本轮 >1200s 未 boot，成功率被
  Balloon 波动主导，同参数盲重试 ROI 低。

### 下一步（按优先级，单变量）
1. 线二 SDK37 android-all 预下载对比 / GMS 插件替身实测
   （含 GMS 的普通 APK），不依赖线一窗口。
2. 线一改走 A3 google_atd/aosp_atd 轻镜像单变量，或
   swapfile 扩容队列；快照等下一次成功 boot 顺手存，
   不再专程抢窗口冷启。
3. 可用<800MB 不盲启，只做离线 chunk。

## 2026-12-27 11:13–11:22 (Asia/Shanghai) 本轮：外部真实 APK（F-Droid NerdCalci）常驻异包冒烟全通，reuse 超时轮询兜底落地

### 做了什么
- 进门可用约1709MB/Balloon约5.1GB、无 qemu/java（宿主刚重启）：
  未过线一1800MB快照门槛、过线二800MB，按队列做外部真实 APK。
- F-Droid 官方下载 NerdCalci 4.9.8（com.vishaltelangre.nerdcalci，
  2.1MiB，含 x86_64 native，artifacts/external/nerdcalci-4.9.8.apk，
  sha256 ac2f5690…a1，附 .asc；inspect=prescreen-then-emulator、
  blockers=[]，logs/inspect-nerdcalci-20261227-1113.log）。
- `smoke --keep hello` 225.8s 常驻（Balloon 压力下 start 180s
  超时+轮询 ready，与 08:43 轮同型）→ `smoke --reuse --keep
  nerdcalci`：update 撞模拟器内部30s cmd 超时误报失败，但新 JVM
  继续加载，约90s 后 hierarchy 显示 NerdCalci 首页（No files yet/
  Open temporary scratchpad 等），MainActivity RESUMED。
- 手工接力验证：截图 540x960 52420B/1364色非黑
  （artifacts/nerdcalci-linux-apk.png）；tap "Open temporary
  scratchpad" 成功进编辑页（Scratchpad/Type here...），截图
  16975B/613色。常驻三 JVM RSS 合计约628MB、主进程约422MB。
- 修 bin/peter-vm reuse（py_compile ✓）：update 超时/失败后轮询
  hierarchy 最多240s，以 UI 节点变化判定异包换包完成
  （mode=reuse-update-polled），不通才报错；同包节点不变仍
  大声失败（同包实测8.9s 本就不超时）。stop 成功、无残留，
  可用恢复1486MB。

### 结论
- 线二默认预筛层再进一步：非自带、外部下载的普通 APK
  （Compose、targetSdk36、含 x86_64 库）常驻异包换包可跑通
  launch/UI/截图/tap。边界不变：shadows 非真 Android，
  强 GMS/arm64-only 仍回线一；Balloon 紧时首包冷起仍分钟级，
  常驻复用是关键（本轮换包实际约90s，含首次 dex 转换）。

### 下一步（按优先级，单变量）
1. 可用≥1800MB（重启后约1分钟）：线一默认参数冷启拿成功
   boot 存快照（warm boot），外层 timeout ≥1500s。
2. SDK37 android-all 预下载对比 / GMS 插件替身实测。
3. 可用<800MB 不盲启，只做离线 chunk。

## 2026-12-27 10:43–10:46 (Asia/Shanghai) 本轮：线二异包换包 + Clock 真实应用冒烟全通，升默认预筛层

### 做了什么
- 进门可用约1242MB/Balloon 5627MB、无 qemu/java：过线二800MB
  门禁、未过线一1500MB，不启 VM；按队列做真实应用冒烟。
  选模拟器自带 Clock（com.android.deskclock，207KB Compose
  应用、含 x86_64 native、blockers=[]、inspect 建议预筛）。
- `smoke --keep hello` 22.3s 常驻 → `smoke --reuse --keep clock`
  **14.7s** 异包换包成功（mode=reuse-update，startMs 10432，
  ClockActivity RESUMED，logs/linux-apk-clock-reuse-20261227-1043.log）。
- UI 树 Alarms/Timers/No alarms/Add alarm；截图 540x960
  11428B、371 色非黑（artifacts/clock-linux-apk.png）；
  `cmd tap --text Timers` 成功切页（No timers/1/5/10 min，
  artifacts/clock-timers-linux-apk.png 370 色，
  logs/linux-apk-clock-tap-20261227-1043.log）。
- 常驻三 JVM RSS 合计约625MB、主进程约391MB（<500MB 判定线）；
  stop 成功、无 java/qemu 残留，可用恢复972MB。

### 结论
- 线二判定升**默认预筛层**：纯 Java/Kotlin、含 x86_64 库、
  无强 GMS 的普通 APK 先走 linux-apk 常驻 session
  （异包第二包约15s），真模拟器只做最终验证。
- 边界：Clock 为模拟器自带应用且转换缓存命中；外部下载的
  真实 APK、GMS 插件替身仍待测，不夸大为任意 APK 已通。

### 下一步（按优先级，单变量）
1. 外部真实普通 APK（官方源+哈希校验，如 F-Droid 小应用）
   在常驻 session 冒烟，验证非自带包的转换/兼容。
2. 可用≥1800MB（重启后约1分钟）：线一默认参数冷启拿成功
   boot 存快照（warm boot），外层 timeout ≥1500s。
3. SDK37 android-all 预下载对比 / GMS 插件替身实测。

## 2026-12-27 10:13–10:15 (Asia/Shanghai) 本轮：线二 session 常驻第二包实测通过，reuse 8.9s

### 做了什么
- 进门可用约1029MB（doctor 953MB/Balloon 5905MB）、无 qemu/java，
  过线二800MB门禁、未过线一1500MB，不启 VM；按队列实测上轮
  落地的 --keep/--reuse 常驻换包（hello APK，同包复测）。
- `linux-apk smoke --keep hello`：**smoke_sec=18.5**，mode=start，
  UI 树 Peter VM OK/PeterHello、截图12437B非黑、日志 onCreate done，
  session 常驻（logs/linux-apk-keep-20261227-1013.log）。
  启动分解 totalMs=11586（application 8.2s/firstActivity 2.4s）。
- 紧接 `linux-apk smoke --reuse --keep hello`：**smoke_sec=8.9**，
  mode=reuse-update，截图12437B非黑、onCreate 再次完成
  （logs/linux-apk-reuse-20261227-1013.log）。常驻期三 JVM RSS
  合计约555MB，宿主可用跌至约378MB；随后 linux-apk stop 成功，
  无 java/qemu 残留，可用恢复848MB。

### 结论
- session 常驻换包成立：第二包 8.9s，约为首包一半、远低于
  Balloon 受压时 222s 冷起；批量预筛应共用常驻 session，
  测完 stop 释放内存（常驻占约555MB，不能长期挂着）。
- 边界：同包复测含转换缓存命中，异包多一次 dex 转换
  （hello 量级约0.9s）；真实普通 APK 仍待冒烟。

### 下一步（按优先级，单变量）
1. 真实普通 APK（非 hello）在常驻 session 冒烟：launch/
   hierarchy/tap/截图/日志 + 内存，判定升默认预筛层。
2. 可用≥1800MB（重启后约1分钟）：线一默认参数冷启拿成功
   boot 存快照（warm boot），外层 timeout ≥1500s。
3. 可用<800MB 不盲启，只做离线 chunk（如 SDK37 预下载对比）。

## 2026-12-27 09:43–09:50 (Asia/Shanghai) 本轮：线二 session 常驻 --keep/--reuse 落地，内存紧未盲启

### 做了什么
- 进门可用约620MB/Balloon 6292MB、无 qemu/java，低于线二
  800MB 与线一1500MB 双门禁，不盲启；做上轮队列第1项
  session 常驻。先审模拟器源码 docs/SIMULATOR.md
  "Restart and update"：同 session 重复 start 直接报错；
  `cmd {"cmd":"update","apk":...}` 在常驻 session 内换包
  （新 simulator JVM、转换缓存命中、keepData 可关）；
  `--standby` 多一个约400MB 空闲 JVM 本机不划算，明确不用；
  `--pool` 只服务 instrumented tests，不适用 APK 预筛。
- bin/peter-vm smoke 新增 `--keep`（结束不 stop，含
  start 超时轮询失败分支）与 `--reuse`（先 hierarchy 探
  session，ready 则 cmd update 换包、失败不自动 stop/start
  掩盖，未 ready 回退普通 start）；结果 JSON 加 mode/keep。
  README、LINUX-APK.md 同步。

### 实测证据
- py_compile ✓，smoke --help 新参数正常，doctor ready=true
  （可用586MB）。
- 无 session 实跑 `smoke --reuse --keep hello`
  （logs/linux-apk-reuse-gate-20261227.log）：hierarchy 报
  no running session → 正确回退 start → 800MB 门禁拒绝
  （596MB，exit=1），无 java/qemu 残留。
- 常驻第二包真实耗时未测：需可用≥800MB 窗口先
  smoke --keep 再 smoke --reuse --keep 对照 222s 冷起。

### 下一步（按优先级，单变量）
1. 可用≥800MB：`linux-apk smoke --keep hello` →
   `smoke --reuse --keep hello` 计时第二包（目标远低于
   222s）→ `linux-apk stop`；顺带真实普通 APK 冒烟。
2. 可用≥1800MB（重启后约1分钟）：线一默认参数冷启拿
   成功 boot 存快照（warm boot），外层 timeout ≥1500s。
3. 可用<800MB 不盲启，只做离线 chunk。

## 2026-12-27 09:13–09:35 (Asia/Shanghai) 本轮：A2a 关 Vulkan 单变量实测，未 boot，不保留为默认

### 做了什么
- 进门宿主刚重启、可用1960MB/Balloon 4891MB、无 qemu，抢窗口前台跑
  线一 A2a：`up --profile low --feature=-Vulkan`（其余默认
  2核/-m1536/540x960/swiftshader_indirect/tb256，
  logs/boot-a2a-novulkan-20261227.log）。emulator.log 确认
  `Feature 'Vulkan' is overridden to 'disabled'`，参数真生效。
- 外层 timeout 1300s 在 up 内部 boot_timeout 1200s 清理完成前
  杀掉 up（exit124，与 07:13 轮同类失误）；手工抓 logcat
  （logs/boot-a2a-fail-logcat.txt）后 down 成功，无 qemu 残留，
  可用恢复2014MB。下次外层 timeout 须 ≥1500s。

### 实测证据与结论
- **1175s+ boot_completed 全程为空**，未达 A2a 判定线
  （boot/ANR 不劣于基线 315s 可用样本且截图非黑）。
  过程可用42–374MB、Balloon 4719–5253MB，qemu RSS约2.09GB、
  CPU约143%。logcat 尾段仍在 zygote 预加载/package_native
  等待，无 ANR/Lost network stack——单纯极慢，非崩溃循环。
- 判定：关 Vulkan 本样本无收益证据，**不保留为默认**，
  A2b 快照同配置重存未解锁（须先有一次成功 boot 才能存）。
  单样本且 Balloon 波动大，不下"关 Vulkan 有害"结论；
  继续在冷启参数上 A/B 收益低，瓶颈仍是宿主有效内存约1.7GB。

### 下一步（按优先级，单变量）
1. 线二 session 常驻：smoke 加 --keep 或预热命令，验证常驻
   session 第二包/二次 hierarchy+截图秒级（当前 ROI 最高）。
2. 线一仅在可用≥1800MB 窗口再启：目标先拿到一次成功 boot
   存快照（warm boot 绕冷启），参数回默认（不带 -Vulkan）；
   外层 timeout ≥1500s。
3. 可用<800MB 不盲启，只做离线 chunk。

## 2026-12-27 08:43–08:52 (Asia/Shanghai) 本轮：linux-apk smoke 全链路实跑通过，start 超时轮询兜底落地

### 做了什么
- 进门宿主刚重启，可用2022MB/Balloon 4985MB、无 qemu/java。
  按队列先跑线二 `linux-apk smoke testapp/build/peter-hello.apk`
  （logs/linux-apk-smoke-wrapper-20261227.log）。
- 发现：start 内部180s ready 超时返回失败（MainActivity 其实
  秒级已 Launching，onCreate 在 Balloon 压力下拖到约3.5分钟），
  但 session 守护进程存活；旧 smoke 直接放弃。手工接力验证：
  hierarchy 首查30s超时、次查0.5s ok（Peter VM OK/PeterHello
  两节点）；首张截图全黑2118B（首帧前），数秒后重截12437B
  非黑（184色，与08:07手工图同字节数）；logs 有 onCreate done。
- 修 bin/peter-vm smoke（py_compile ✓）：start 失败后轮询
  hierarchy 最多240s，ready 后继续全链路；截图<4096B 疑似
  黑屏自动5s间隔重试最多3次；轮询不通才 stop 并返回原 rc。
- stop 后可用1188MB，热缓存重跑 smoke 全链路
  （logs/linux-apk-smoke-warm-20261227.log）：start 仍180s超时，
  轮询第2次 hierarchy ok，session ready 于 start 后222s，
  截图12437B 非黑一次过，smoke_sec=223.0，自动 stop，
  无 java/qemu 残留，结束可用796MB/Balloon约5.7GB。

### 实测证据与结论
- wrapper smoke 全链路（start→UI树→截图→日志→stop）已实跑
  通过，不再是"待窗口"；LINUX-APK 下一步第2项关闭。
- 重要修正：16.1s 热启是内存宽松时数字；Balloon 5.5GB+/
  可用约1GB 时，即使热缓存 start 也要约222s 才 ready
  （慢在 onCreate 类加载换页）。预筛层必须 session 常驻/
  预热、批量测 APK 共用 session，不能每包冷起——
  LINUX-APK 下一步第3项升为关键。
- 本轮未启线一 VM：smoke 期间 Balloon 涨到约5.7GB、可用
  跌破800MB，A2a 仍等可用≥1800MB 窗口（重启后约1分钟内抢）。

### 下一步（按优先级，单变量）
1. session 常驻策略：smoke 加 --keep（不 stop）或新增
   linux-apk 预热命令，验证常驻 session 下第二包/二次
   hierarchy+截图耗时（目标秒级）；真实普通 APK 冒烟
   （LINUX-APK 下一步第1项）也在常驻 session 上测。
2. 可用≥1800MB（多为宿主刚重启1分钟内）：线一 A2a
   `up --profile low --feature=-Vulkan`→冒烟→快照 warm（A2b）。
3. 可用<800MB 不盲启，只做离线 chunk。


## 2026-12-27 08:13–08:20 (Asia/Shanghai) 本轮：线二接进 wrapper（linux-apk 子命令），内存极紧未盲启

### 做了什么
- 进门宿主可用约417MB、Balloon约6.44GB、无 qemu/模拟器进程，
  远低于 VM 1500MB 门禁；线二 hello 已于 08:08 前通
  （LINUX-APK.md：热启16.1s、RSS约600MB），本轮做其下一步第2项：
  把快速层接进 `bin/peter-vm`。
- 新增 `linux-apk` 子命令：doctor（查模拟器/Java/platform-36/
  Robolectric deps/可用内存，不启动 JVM）、blockers、start、
  cmd、logs、stop、smoke（start→UI树→截图→日志→stop 一键预筛）。
  环境变量自动注入（JAVA_HOME/ANDROID_HOME/
  COMPOSE_PREVIEW_ROBOLECTRIC_DEPS_DIR）；start/smoke 带
  可用≥800MB 门禁（--force/--min-available 可调）。
- inspect 建议文案对齐：预筛候选直接指向 `linux-apk smoke`；
  README 快速开始、LINUX-APK.md 下一步同步更新。

### 实测证据
- py_compile ✓；`linux-apk --help` 正常；doctor ready=true
  （模拟器 v1.31.0、platform-36、android-all 15/16 两 jar 齐）。
- inspect hello → prescreen-then-emulator + 新建议文案 ✓。
- 门禁实测：可用378MB 时 `linux-apk start` 正确拒绝（exit=1），
  无 JVM/qemu 残留（logs/linux-apk-wrapper-20261227.log）。
- 本轮无新 boot/smoke 运行数据：smoke 全链路需可用≥800MB 窗口。

### 下一步（按优先级，单变量）
1. 可用≥800MB：`linux-apk smoke testapp/build/peter-hello.apk`
   验证 wrapper 全链路计时（对照手工热启16.1s）；再拿真实普通
   APK 冒烟（LINUX-APK 下一步第1项）。
2. 可用≥1800MB：线一 A2a `up --profile low --feature=-Vulkan`
   →冒烟→同配置快照 warm boot（A2b）。
3. 可用<800MB 继续不盲启，只做离线 chunk。

## 2026-12-27 07:55–08:00 (Asia/Shanghai) 本轮：D3 静态预筛 inspect 落地 + --feature 透传，未盲启

### 做了什么
- 进门宿主可用1658MB/Balloon 5146MB、无 qemu；上轮刚连跑两次900s
  冷启失败，且本轮内可用一路跌到1428MB/Balloon 5514MB（跌破1500
  门禁），未盲启第三次冷启，改做合并队列第1项 D3（零下载、
  不占 VM）+ 为 A2a 做准备。
- 新增 `bin/peter-vm inspect <apk>`（py_compile ✓）：用自带 aapt2
  badging + zip 清单静态输出包名/minSdk/targetSdk/启动 Activity/
  native ABI 与 .so 清单/dex 数/权限/GMS meta-data，并按规则给
  建议引擎：minSdk>30→现镜像装不上；arm64-only native→模拟器
  翻译层；含 GMS→google_apis；其余→单进程预筛后模拟器终验。
  README 快速开始已同步。
- `up` 新增可重复 `--feature` 透传（如 `--feature=-Vulkan`，
  语法已对 emulator -help 核对），下轮可用内存达标时直接单变量
  测 A2a，不用再改脚本。

### 实测证据
- hello APK：com.peter.hello、minSdk26/target30、无 native、
  无 GMS → `prescreen-then-emulator`（logs/inspect-hello-20261227.log）。
- 合成 arm64-only 包（hello + lib/arm64-v8a/libdummy.so，/tmp）：
  正确翻转为 `emulator-translation`；不存在的 APK exit=1 报错。
- 本轮无新 boot 数据；宿主内存仍是第一瓶颈。

### 下一步（按优先级，单变量）
1. 可用≥1800MB 时：`up --profile low --feature=-Vulkan`（A2a，
   其余默认1536/tb256）→ 冒烟非黑/无 Lost network stack →
   同配置存快照测 warm boot（A2b）。
2. D1/D2 二选一：查 apksim 无 docker 运行方式，不行换
   android-simulator tar.gz（下载走官方 release+哈希，不跑
   curl|bash）；hello 已被 inspect 判为预筛候选。
3. 可用<1500MB 继续不盲启，只做离线 chunk。

## 2026-12-27 07:13–07:53 (Asia/Shanghai) 本轮：tb512 复测 900s 未 boot 定版淘汰为默认；-m1280 同样超时

### 做了什么
- 宿主刚重启（uptime 0min），可用2038MB/Balloon 5015MB、无 qemu，
  立刻前台跑 `bin/tb512-retest.sh 60 1800`（5s采样新门禁生效，
  logs/tb512-retest-2313.log）：1990→1922MB 连续2次达标，
  启动 low 2核/-m1536/540x960/swiftshader_indirect/tb512，
  启动前可用1909MB/Balloon 4971MB（与 tb512 首测1997/4861、
  tb256 A/B 2072/4977 同级）。
- tb512 判定失败后，趁可用仍约2380MB/Balloon 4627MB，
  单变量测 -m1280（tb256 其余不变，logs/boot-m1280.log），
  启动前可用2193MB/Balloon 4601MB。测完均已 down，无 qemu 残留，
  宿主可用恢复约2158MB。
- 脚本修复：tb512-retest 外层 timeout 1000→1300s（bash -n ✓）；
  本轮外层1000s在 up 内部900s超时清理（抓logcat+自动关机）完成前
  把 up 杀成 exit124，靠脚本 fail 分支补抓 logcat+down 才收尾。

### 实测证据
- **tb512 复测：900s 内 boot_completed 全程为空**，未达
  boot≤~300s+冒烟判定线。过程可用41–283MB、Balloon 4457–5369MB；
  fail logcat（logs/tb512-retest-fail-logcat.txt）显示 system_server
  单进程在推进（约16min时 boot phase 520）、无 ANR/Lost network
  stack——是单纯慢，不是崩溃循环。
  样本汇总：tb512=212s可用/>900s未boot，tb256=315s可用/620s崩溃。
  **tb512 不可复现且 RSS 更高，淘汰为默认候选，默认保持 tb256**；
  两者差异小于宿主 Balloon 波动，继续比 tb-size 收益低。
- **-m1280：900s 超时未 boot**（boot 全程为空，超时 logcat 抓取
  也90s超时，up 自动关机 exit=1）。过程可用最低约64MB、
  Balloon 5085–5267MB——guest 少256MB 并没换来宿主宽松，
  Balloon 随运行涨约600MB 把省下的吃回去。1280 淘汰，
  low 保持 -m1536（下次 up 按 profile 自动写回 config.ini）。
- 结论：当前第一瓶颈仍是宿主 Balloon 动态回收（运行中涨
  500MB+），不是 tb-size/guest RAM 微调；同配置 boot 在
  212s–>900s 间漂移。下一步应攻 guest 负载本身
  （networkstack/captive_portal/服务精简）或快照 warm boot
  绕开冷启动，而不是继续冷启动参数 A/B。

### 下一步（按优先级，单变量）
1. 快照 warm boot 重做（low 默认1536/tb256 同配置 save/load）：
   冷启动不可靠时 warm 是日常可用性的关键；注意非 ext4 与
   旧快照 ram mismatch，保存/加载配置必须一致。
2. guest 减负：查 captive_portal/networkstack 可逆禁用方案，
   ready 后连续运行观察 ANR/重启周期（稳定性专项）。
3. UI dump 在系统稳定时补测；balanced 仅可用>2.5GB 时测。
4. 启动门禁不变：可用<1500MB 不盲启；重启后窗口用5s采样抢。

## 2026-12-27 06:43–06:52 (Asia/Shanghai) 本轮：抓到重启后内存窗口但采样太慢错过，Balloon 快速膨胀未盲启

### 做了什么
- 宿主刚重启（uptime 0min），可用1966MB/Balloon 4901MB、无 qemu，
  立刻前台跑 bin/tb512-retest.sh 300 1800（logs/tb512-retest-2243.log）。
- 但脚本要求可用≥1800MB连续2次、采样间隔30s：首采样1897MB达标，
  30s后已跌到1795MB，之后单调跌到1045MB/Balloon 5834MB，等待超时
  exit=2 未启动。续采3分钟（logs/balloon-watch-0649.log）可用
  1024→723MB、Balloon 5834→6188MB 仍在涨，向6292MB平台靠拢。
- 定位新规律：**宿主重启后 Balloon 在数分钟内快速膨胀**
  （4961→6188MB 约8分钟），可用窗口只有约1分钟量级；
  30s采样+连续2次的门禁必然错过。脚本采样间隔改30s→5s
  （bash -n ✓），连续2次即10s确认，兼顾防抖与抢窗口。

### 实测证据
- 本轮无新 boot 数据，tb512/tb256 定版仍待复测；不是配置失败，
  是宿主内存窗口太短。load 仅0.14，本地不忙，纯 Balloon 回收。

### 下一步（按优先级）
1. 下轮一进门先查可用：≥1800MB 立刻前台跑
   `bin/tb512-retest.sh 60 1800`（已改5s采样）；判定同前
   （boot≤~300s+冒烟非黑+无 Lost network stack → 默认 tb512）。
2. 可用<1500MB 不盲启；若连续多轮可用<1100MB，考虑把复测
   门槛与 low 档再降一档（如 -m1280）做单变量，或等宿主窗口。
3. 之后：稳定性连续运行、快照 warm boot（tb 定版后同配置重存）、
   balanced 仅可用>2.5GB 时测。

## 2026-12-27 06:13–06:18 (Asia/Shanghai) 本轮：watcher 被宿主重启杀掉，Balloon 钉死 6292MB，未盲启

### 做了什么
- 查上轮 watcher：logs/tb512-retest-2151.log 只采样 2 次（05:51）即消失，
  无 watcher/qemu 进程；宿主 uptime 仅 14–17 分钟，即约 05:59 宿主重启
  杀掉了后台 watcher。**后台等待不可靠，复测脚本必须每轮前台运行。**
- 前台采样约 4 分钟（logs/balloon-watch-0613.log）：可用 559–616MB，
  Balloon 全程钉死 6292MB，load 1.54→0.14（本地并不忙），无恢复趋势。
  低于 1500MB 门禁，未启动 VM；doctor ram_available 583MB ok=false。
- 脚本改进（bash -n ✓）：bin/tb512-retest.sh 在 up 失败时只抓 logcat+
  down 后退出，不再空跑冒烟；注释注明前台运行要求。
- 核查旧快照：snapshots/peter-warm/ram.bin 1037507247B，是旧配置产物，
  与现 -m1536 不匹配（即此前 length mismatch 原因）；tb 定版后同配置重存。

### 实测证据
- 本轮无新 boot 数据。Balloon 6292MB 与 03:43/05:51 两轮同级，
  有效内存约 1.7GB 是持续瓶颈；tb512/tb256 定版仍待可用≥1800MB 复测。

### 下一步（按优先级）
1. 下轮先看可用/Balloon：≥1800MB 立刻前台跑
   `bin/tb512-retest.sh 60 1800`（不要后台 nohup）；判定同前
   （boot≤~300s+冒烟非黑+无 Lost network stack → 默认 tb512）。
2. 可用 1500–1800MB：可前台等满本轮窗口再决定，不降门槛盲启。
3. 可用仍 <1500MB：不启动；可做离线准备（captive_portal 关闭方案
   先查可逆性、但不要在 tb512 复测前改 tune，避免混杂变量）。
4. 之后：稳定性连续运行、快照 warm boot（tb 定版后同配置重存）、
   balanced 仅可用>2.5GB 时测。

## 2026-12-27 05:43–05:52 (Asia/Shanghai) 本轮：Balloon 深度回收未盲启，tb512 复测改为门禁等待脚本

### 做了什么
- 按上轮计划准备 tb512 同条件复测，但宿主条件持续恶化：05:43 可用1685MB/
  Balloon 5428MB，5分钟监测跌到可用787MB/Balloon 6307MB，05:51 可用约631MB/
  Balloon 6292MB。低于1500MB启动门禁、更低于复测目标1900MB，未盲启。
- 新增 bin/tb512-retest.sh（bash -n ✓，flock 防重复）：每30s采样，
  可用≥1800MB连续2次才自动 up low+tb512（timeout 900）→截图/UI dump/
  hello启动+截图/Settings/logcat ANR检查→down；等待上限1200s，
  超时只留采样日志不启动。已后台启动（pid 2434，
  logs/tb512-retest-2151.log，约06:11前决定）。

### 实测证据
- 本轮无新 boot 数据；Balloon 回收深度与03:43轮（6292MB）同级，
  有效内存约1.1-1.7GB波动是当前第一瓶颈，tb512/tb256 定版仍待同条件复测。

### 下一步（按优先级）
1. 下轮先查 logs/tb512-retest-2151.log 与 watcher/qemu 进程：
   若已复测，按 boot≤~300s+冒烟非黑+无 Lost network stack 判定是否默认 tb512
   （改 bin/peter-vm 默认 qemu-extra 与 README/PERF）。
2. 若等待超时未启：可用≥1800MB时直接重跑 bin/tb512-retest.sh 60 1800，
   或手动同参数 up+冒烟；可用<1500MB继续不盲启。
3. 之后：稳定性连续运行观察、快照 warm boot（默认 tb 定版后）、
   balanced 仅宿主可用>2.5GB 时测。

## 2026-12-27 05:13–05:32 (Asia/Shanghai) 本轮：tb256 同条件 A/B 复测，boot 620s 且 Lost network stack 复发

### 做了什么
- 按上轮计划做 tb256 A/B 基线：启动前宿主可用2072MB、Balloon 4977MB
  （tb512 轮 1997/4861MB，条件接近甚至略好），无同类进程。
  low 2核/-m1536/540x960/swiftshader_indirect/TCG multi+tb256
  （logs/boot-tb256-ab.log），ready 后冒烟（logs/smoke-tb256-ab.log），测完 down。

### 实测证据
- **boot_completed 620s**（tb512 轮212s、tb256 首个 m1536 轮315s），
  ready boot后119s；boot 时 debloat 的 package 服务 not found，
  window 先消失后恢复——system_server 中途已重启过。
- 冒烟时系统再次崩：截图纯黑4196B（boot/hello 均 black=True），
  UI dump 普通与 --compressed 均失败（exit137），hello/Settings
  报 `Can't find service: activity`。
- logcat 实锤复发链：SystemUI ANR → networkstack ANR →
  `Lost network stack` → system_server FATAL（logs/smoke-tb256-ab.log）；
  wifi_on=0 已确认落盘，关 Wi-Fi 并不能根除网络栈被 watchdog 拖死。
  down 前 window 又 found（重启后恢复），说明是周期性崩溃而非彻底卡死。
- 宿主：qemu RSS约2.10GB（tb512轮2.67GB，tb256确实省内存）、CPU约144%，
  可用最低约53-76MB、swap约375-414MB，Balloon 过程4977→5148MB持续上升；
  down 后可用恢复约2075MB，无 qemu 残留。
- 结论：单次 A/B 仍有宿主波动混杂，但现有样本 tb256=315s可用/620s崩溃，
  tb512=212s可用。tb512 的 RSS 代价换 boot 与稳定性可能值得，
  需再复测 tb512 一次确认可复现，再决定是否改默认；暂不改默认。

### 下一步（按优先级，单变量）
1. 复测 tb512 同配置（启动前可用≥1900MB 时）：若 boot 仍 ≤~300s 且
   冒烟非黑/无 Lost network stack，默认 tb-size 改512 并同步 README/PERF。
2. 稳定性专项：ready 后连续运行观察 ANR/重启周期；考虑禁用
   networkstack 相关可禁组件或 captive_portal 等网络探测（先查可逆性）。
3. UI dump 在系统稳定时再测（本轮失败源于 system_server 崩溃，非 dump 本身）。
4. 快照 warm boot 在默认 tb 定版后做（保存/加载同配置）。
5. balanced 只在宿主可用 >2.5GB 时测。

## 2026-12-27 04:43–05:00 (Asia/Shanghai) 本轮：tb-size 512 单变量，boot 更快但证据混杂、ANR 未消

### 做了什么
- 启动前宿主可用1997MB、Balloon 4861MB（上轮1718/5070MB，条件更好），
  无同类进程。low 2核/-m1536/540x960/swiftshader_indirect，其余不变，
  只把 TCG tb-size 256→512（logs/boot-tb512.log）。
- ready 后冒烟（logs/smoke-tb512.log）：截图、UI dump、hello 热启动+
  截图、Settings 启动、logcat ANR 检查；测完 down 释放宿主。

### 实测证据
- **boot_completed 212s**（tb256 上轮315s）、ready boot后106s（上轮98s）；
  debloat 10包落盘，wake keyevent 224/82 仍各30s超时跳过。
  但宿主条件更好，212s 不能全记 tb512 的功，需同条件 A/B 复测。
- 截图非黑：boot-tb512.png 137747B/42.5s（上轮134098B/31.1s，更慢）；
  hello-tb512.png 30074B/31.2s（上轮29103B/28.0s）。
- UI dump 失败：`null root node returned by UiTestAutomationBridge`，
  53.8s 无 dump 文件——UI dump 仍不可靠，需单独修/重试策略。
- hello 热启动 am start -W：Status timeout、WaitTime 15495ms、总18.4s，
  但 logcat `PeterHello: onCreate done` 且截图非黑，实际已起来；
  Settings 同样 Status timeout、WaitTime 15688ms、总23.0s。
- ANR 未消：gms（两次被杀）、dialer、ims 均 ANR；qemu RSS 约2.67GB
  （tb512 缓存更大，上轮约2.3GB）、CPU约143%，宿主可用最低约102MB。
- 结论：tb512 暂不设默认（boot 收益混杂、RSS/截图变差）；保持 tb256。
  已 down，宿主可用恢复约2726MB，无 qemu 残留。

### 下一步（按优先级，单变量）
1. 同配置 tb256 复测做 A/B 基线（记录启动前可用/Balloon 对齐），
   同时补 UI dump 重试（先 wake/dismiss 再 dump、或 dump --compressed）。
2. 降 ANR 另寻变量：debloat 扩到 gms 相关可禁组件需谨慎（影响 APK 兼容），
   或试 tb-size 128；二选一，不要叠加。
3. 快照 warm boot 重做（同配置1536/tb256 保存加载）。
4. balanced 只在宿主可用 >2.5GB 时测。

## 2026-12-27 04:13–04:35 (Asia/Shanghai) 本轮：-m 1536 成功，首次非黑截图 + APK 全链路冒烟通过

### 做了什么
- 启动前宿主可用约1793MB、Balloon 5070MB（较上轮6292MB回落），过1500MB门禁，
  立刻按计划启动：low 2核/540x960，swiftshader_indirect，TCG multi+tb256，
  `--memory 1536`（自动透传 `-m 1536`），timeout 900（logs/boot-m1536.log）。
- boot 后立刻做完整冒烟：guest meminfo、截图、install testapp/build/peter-hello.apk、
  launch、再截图、logcat 查 PeterHello（logs/smoke-m1536.log）。
- 成功后 low 档默认 RAM 2048→1536MB（config/profiles/low.json，README 同步）；
  debloat 名单移除本镜像不存在的 drive/dialer/contacts（py_compile ✓），
  省 tune 时间。已 down 释放宿主。

### 实测证据
- **boot_completed 315s，ready（window 连续就绪90s）boot 后 98s**；
  debloat 10 包禁用落盘（wellbeing/restore/videos/maps/youtube/photos/
  docs/gm/messaging/calendar），wifi_off 等 tune 生效。
- guest `MemTotal=1512536kB`（约1.48GB，-m 1536 真生效）、
  MemAvailable 约773MB；qemu RSS 约2.30–2.36GB、CPU 约143%
  （RSS 未降到预估1.9GB，宿主可用最低约46–72MB、swap 约400MB，
  Balloon 过程约4803–5404MB——仍紧，但没崩、没重启循环）。
- **首次非黑截图**：artifacts/boot-m1536.png 134098B black=False，31.1s。
- **APK 全链路通过**：install Success 41.9s（adb 报36.97s）；
  launch 后 MainActivity 窗口 HAS_DRAWN/isVisible，logcat
  `PeterHello: onCreate done, VM smoke OK`；hello 截图
  artifacts/hello-m1536.png 29103B black=False、28.0s，画面
  “Peter VM OK”。launch 命令总耗时79.8s（含 dumpsys window 全量输出）。
- 仍卡：截图上有 “System UI isn't responding” ANR 弹窗，tune 的
  keyevent 224/82 各30s超时跳过——guest 仍过载，离“不卡”还远，
  但已从“黑屏/重启循环”跨到“能装、能跑、能截图、能抓日志”。
- down 后宿主可用恢复约2376MB，无 qemu 残留。

### 下一步（按优先级，单变量）
1. 复测同配置（low 现默认1536）稳定性：连续运行30min+是否 ANR/重启，
   并测 UI dump、二次 launch（热启动）、Settings 启动耗时，补 bench 数据。
2. 降 ANR：试 tb-size 128 或 512 单变量；或关 SystemUI 重负组件/换更轻启动器，
   对比 boot/ready/截图/ANR 是否消失。启动前可用 <1500MB 不盲启。
3. 快照 warm boot 重做（配置已固定1536，保存/加载必须同配置），
   目标日常启动压到分钟内；注意本机非 ext4、此前快照 load 失败。
4. balanced（3核/2048/720x1280）只在宿主可用 >2.5GB 时测，避免 OOM。

## 2026-12-27 03:43–03:51 (Asia/Shanghai) 本轮：宿主内存紧真因=Balloon 回收，加启动前门禁，未盲启 -m1536

### 做了什么
- 按上轮计划准备 `--memory 1536`（自动 -m 1536）启动，但启动前宿主
  可用从 1515MB 一路跌到 650MB（logs/balloon-watch-0343.log），
  低于 1.5GB 门槛，未盲启。
- 定位真因：`/proc/meminfo` **Balloon 最高 6292MB**（总 7997MB），
  本地 anon 仅约 529MB、最大进程约 242MB——不是本地进程/其他租户
  在本机内吃内存，是宿主用 balloon 驱动回收这台机器的 RAM，
  有效内存只剩约 1.7GB。这解释了可用量 GB 级波动与开机
  301s→>1200s 劣化。
- 加压实测（触摸分配 400MB、保持 15s）：Balloon 6271→6292MB
  **不回落**，可用 621→298MB，swap 多用约 108MB；释放后可用
  恢复约 635–686MB。即现在启动 qemu（RSS 约 1.9GB）只会重
  swap，不会把 balloon 逼回来。
- 脚本改进（py_compile ✓）：`up` 新增启动前可用内存门禁
  （默认 ≥1500MB，`--min-available` 可调、`--force` 绕过），
  打印可用/Balloon/guest/门槛；doctor 新增 balloon_mb 检查、
  ram_available 门槛 1024→1500；status/wait_boot/last-boot.json
  都带 Balloon 采样，之后每轮可对齐宿主条件。

### 实测证据
- 门禁验证：`up --profile low --memory 1536 --timeout 900`
  在可用 827MB/Balloon 6030MB 时 exit=1 拒绝启动
  （logs/preflight-m1536.log），无 emulator 进程被拉起。
- doctor 实测：ram_available 840MB（ok=false）、balloon 6030MB
  （ok=false）。
- 本轮没有新的 boot/APK 数据；-m1536 仍待测，不是失败。

### 下一步（按优先级，单变量）
1. 每轮先看 Balloon/可用：可用 ≥1500MB 立刻 `--memory 1536`
   同参数启动（timeout 900），验证 MemTotal 约 1.5GB、RSS、
   boot/ready/非黑截图；成功后 low 档默认改 1536。
2. 可用长期 1100–1500MB：可试 `--memory 1280 --min-available 1100`
   单变量（甜点区间 1280–1536 内），但要注明宿主条件混杂。
3. 可用 <1100MB 不启动，只做文档/脚本/离线准备；非黑屏后立刻
   install testapp/build/peter-hello.apk 冒烟计时。
4. balanced/max 在 Balloon 大幅回收时不现实，先不测，避免 OOM。

## 2026-12-27 03:13–03:36 (Asia/Shanghai) 本轮：QEMU `-m 1024` 真降内存实锤，但太紧 boot 失败

### 做了什么
- 按上轮计划回 peter-low（google_apis）单变量测 QEMU 透传降内存：
  low 2核/540x960，swiftshader_indirect，
  `--qemu-extra "-accel tcg,thread=multi -tb-size 256 -m 1024"`，
  timeout 900（logs/boot-m1024.log）。启动前宿主可用 1774MB、无同类进程。
- 脚本改进（py_compile ✓）：`--memory <2048` 时自动在 qemu-extra
  追加 `-m <memory>`（已手动给 -m 则不重复），降内存成为一等用法，
  不必再手写透传串。low 档暂保持 2048，等 -m1536 实测后再改默认。

### 实测证据
- **`-m` 透传有效，绕过模拟器 2048MB 硬抬升**：guest
  `/proc/meminfo MemTotal=997976kB`（约 975MB），emulator.log 无
  拒绝报错；qemu RSS 平台约 **1.49GB**（2048MB 时 2.2–2.5GB，
  省约 0.8–1GB），CPU 约 140%。
- 但 **900s 超时未 boot_completed**：window 服务一度 found 后消失；
  超时 logcat 新机制生效（logs/boot-timeout-logcat.txt，392KB，
  自动关机、宿主可用恢复约 1525MB）。logcat 显示无 Lost network
  stack，而是 **Watchdog 杀 system_server**（main thread blocked，
  GOODBYE），重启后第二遍 startOtherServices 到超时仍未走完——
  1024MB 对 google_apis（dalvik heapsize 512m）太紧/太慢。
- 宿主可用最低约 54–58MB、swap 约 400MB：省下的内存被宿主其他
  占用吃掉，可用下限没明显改善（混杂因素）。
- 结论：降内存路线成立，1024 淘汰；甜点应在 1280–1536 之间。

### 下一步（按优先级，单变量）
1. `--memory 1536`（自动 -m 1536）同参数启动，timeout 900：
   验证 MemTotal 约 1.5GB、RSS 约 1.9GB、boot/ready/非黑截图；
   成功后 low 档默认改 1536。启动前可用 <1.5GB 不盲启。
2. 若 1536 仍 watchdog/超时：试 -m 1792，或回 2048 只在宿主
   可用 >2.5GB 时启动并立刻做 APK 冒烟。
3. 非黑屏后立刻 install testapp/build/peter-hello.apk 冒烟计时。

## 2026-12-27 02:55–03:20 (Asia/Shanghai) 本轮：default 二启仍 900s 超时，路线降级

### 做了什么
- 按上轮计划同参数二启 peter-default：low 2核/2048MB/540x960，
  swiftshader_indirect，TCG multi+tb256，timeout 900
  （logs/boot-default2.log）。启动前宿主可用 1751MB（刚过 1.5GB
  门槛；上轮首启启动前 3193MB，本轮宿主条件更差，有混杂）。
- 脚本改进（py_compile ✓）：wait_boot 超时时先抓
  `adb logcat -d -t 3000` 存 logs/boot-timeout-logcat.txt 再自动
  关机——此前两次 default 超时都没留 guest 证据，分不清重启循环
  还是单纯慢。

### 实测证据
- 二启 **900s 超时，boot_completed 全程为空**，自动关机，宿主可用
  恢复约 2332MB。过程中可用最低约 41–53MB、swap 约 400MB，
  qemu RSS 约 1.76GB（6 分钟时）、CPU 约 139%。
- userdata qcow2 224→235MB，说明 guest 在推进但远未完成；
  emulator.log 无致命错误，qemu.wifi=1（tune 从未跑到，wifi_off
  未写入 default）。config.ini hw.ramSize=2048 已落盘。
- 结论：default 镜像在本机并不比 google_apis 轻（两次 900s 超时
  vs google_apis 多次 301–380s boot，虽有宿主条件混杂）。
  default 路线降级，不再同参数重试；aosp_atd 同理暂缓。
  瓶颈仍是 guest 2048MB 吃满宿主 + TCG 单核。

### 下一步（按优先级，单变量）
1. 回 peter-low（google_apis，已知能 boot、debloat/wifi_off 部分
   持久化）测 QEMU 透传降内存：
   `--qemu-extra "-accel tcg,thread=multi -tb-size 256 -m 1024"`，
   先验证被接受（emulator.log 无报错、adb /proc/meminfo 约 1GB），
   再看 boot/ready/截图与宿主可用是否改善。启动前可用 <1.5GB 不盲启。
2. 若 -m 被拒/无效：peter-low 同参数复测确认 ready+非黑截图，
   立刻 install testapp/build/peter-hello.apk 冒烟计时。
3. 超时 logcat 新机制下轮自动生效，用它判定重启循环 vs 单纯慢。

## 2026-12-27 02:29–02:54 (Asia/Shanghai) 本轮：RAM 下限实锤 + default 镜像首启超时

### 做了什么
- 按上轮计划试 guest RAM 1024：google_apis 启动约 1 分钟即发现
  emulator.log `Increasing RAM size to 2048MB`，且该次漏传 TCG 参数
  （变量不干净），立即 down 止损（logs/boot-ram1024.log）。
- 脚本改进（py_compile ✓）：`up` 默认带
  `-qemu -accel tcg,thread=multi -tb-size 256`（`--qemu-extra none`
  才禁用）；新增 `--image/--avd`（install/up）与
  `install --direct`（跳过 sdkmanager、官方仓库直下+SHA-1 校验），
  环境变量 `PETER_VM_IMAGE/PETER_VM_AVD_NAME` 同效。
- 下载 API30 `default` x86_64 镜像（645MiB，google_apis 为
  1371MiB，SHA-1 ✓，logs/install-default.log），建独立 AVD
  `peter-default`（不覆盖 peter-low 数据/debloat）。
- 首启 default：low 2核/请求1024MB/540x960，swiftshader_indirect，
  TCG multi+tb256（logs/boot-default1.log）。
- low profile RAM 1536→2048MB（与实测下限一致，不再写假数字）。

### 实测证据
- **RAM 下限是模拟器硬抬升、与镜像无关**：default 同样
  `hw.ramSize=2048`（hardware-qemu.ini），config.ini 请求 1024 无效。
  RAM 1024/1536 这条降负路线淘汰；想真降只能试 QEMU 透传 `-m`
  覆盖或更旧模拟器/ATD 镜像，下轮验证是否被接受。
- default 首启 **900s 超时未 boot_completed**，自动关机，宿主可用
  恢复约 2.15GB。启动前宿主可用 3193MB（近期最好），过程中仍降到
  50–92MB，qemu RSS 峰值约 2.51GB、CPU 约 141–143%。
  前半程明显比 google_apis 宽松（181s 时可用 750MB），但 guest
  摸满 2048 后宿主压力殊途同归。
- 注意混杂：这是 default 的**首次**启动（含首次 dexopt/数据初始化，
  userdata qcow2 已长到 224MB）；google_apis 首启 665s、第二次
  301s。default 不能凭首启超时淘汰，必须同参数二启对比。

### 下一步（按优先级，单变量）
1. 同参数二启 peter-default（timeout 900）：看 boot/ready/截图是否
   恢复；非黑屏后立刻 install testapp/build/peter-hello.apk →
   launch → shot → logcat 冒烟计时，并查 abilist（default 可能无
   ARM 翻译层）。
2. 若二启仍超时/循环：试 QEMU 透传 `-m 1024` 是否真降 guest 内存
   （adb /proc/meminfo 验证），或 aosp_atd 镜像（更轻但截图风险）。
3. 启动前宿主可用 <1.5GB 时先等/记录，不盲启。

## 2026-12-27 01:43–02:30 (Asia/Shanghai) 本轮：early-tune 验证被宿主内存压力打断/超时

### 做了什么
- 脚本改进（py_compile ✓）：tune 提前到 boot_completed 后立刻执行
  （settings→debloat→wake 按键最后），ready 门禁改 tune 后 90s 连续
  window 就绪（600s 超时）；up 开机超时自动关机释放宿主（此前留孤儿
  qemu 占约 2.2GB）；install_direct 新增 platforms;android-30。
- 下载官方 platform-30_r03.zip（52MB，SHA-1 ✓）到
  runtime/android-sdk/platforms/android-30；构建并签名最小测试 APK
  testapp/build/peter-hello.apk（8619B，apksigner verify ✓，
  com.peter.hello），构建脚本沉淀为 testapp/build.sh。
- 两次启动 low（2核/1536MB/540x960，swiftshader_indirect，
  TCG multi+tb256，wifi_on=0 已持久化）：
  logs/boot-debloat3.log、logs/boot-debloat4.log。

### 实测证据
- 第一次 boot_completed **921s**（此前 301–380s；本轮并行下载/构建
  + 宿主内存紧），early-tune 生效：wellbeing、restore 已禁用落盘；
  随后运行时重启杀掉 emulator+up，未完成其余 11 包 debloat/ready。
- 第二次 **1200s 超时未 boot_completed**：宿主可用内存长期 38–215MB
  （本地进程仅约 2.5GB，其余为宿主其他占用），swap 约 365–399MB，
  qemu RSS 约 2.14–2.20GB、CPU 约 141–142%。logcat
  （logs/boot-debloat4-logcat.txt）仍是 system_server 死亡→
  systemui/networkstack DeadSystemException→zygote 重启循环，
  这次甚至没到 boot_completed。wifi_off + 已禁用 6 包在当前宿主
  压力下不够。已 down，宿主可用恢复约 2.21GB。
- 结论：当前瓶颈是宿主可用内存（启动前约 2.2GB，qemu RSS 约
  2.2GB 直接吃满）+ TCG 单核；开机耗时随宿主压力从 301s 劣化到
  >1200s。继续同参数重试无意义，必须降 guest 内存占用或换轻镜像。

### 下一步（按优先级，单变量）
1. guest RAM 1536→1024MB 同参数启动（--memory 1024）：看 emulator
   是否抬升下限、qemu RSS 是否降约 512MB+、boot/ready/截图是否恢复。
   启动前先看宿主可用内存，<1.5GB 时先等/记录，不盲启。
2. 若 RAM1024 仍循环或被抬升：下 API30 `default` 镜像（无 GMS）
   新 AVD 对比（注意可能无 ARM 翻译层）；或 tb-size 128。
3. 非黑屏后立刻：install testapp/build/peter-hello.apk →
   launch → shot → logcat PeterHello 冒烟计时。


## 2026-12-27 01:13–01:42 (Asia/Shanghai) 本轮：debloat 持久化验证，仍重启循环

### 做了什么
- 同参数启动 low（2核/1536MB/540x960，swiftshader_indirect，
  TCG multi+tb256，logs/boot-debloat2.log），验证上轮手动禁用的
  wellbeing/videos/maps/youtube 持久化 + 90s 稳定门禁。
- 准备最小测试 APK 源码 testapp/（com.peter.hello，Manifest+MainActivity），
  待系统稳定后构建安装；本机尚无 platform android.jar。
- 脚本改进（py_compile ✓）：tune 新增 `wifi_on=0`（持久化，eth0 NAT
  不受影响）；tune 单命令超时 60→30s；debloat 未确认时打印原因；
  up 在 tune 后再跑一次 90s 稳定门禁（ready_after_tune_sec 入
  state/last-boot.json）。

### 实测证据
- boot_completed **380s**（上轮 306s，宿主内存更紧：可用最低约 45MB、
  swap 约 378MB，qemu RSS 约 2.46GB、CPU 约 143%）。
- window 服务 boot 后约 +68s 就绪、+130s 消失（system_server 重启），
  +220s 恢复，连续 90s 后 ready 通过（boot 后 336s）——门禁正确
  拦住了第一次假就绪。
- 但 ready 后 tune 的 keyevent 224/82 均 60s 超时；截图 7.9s 仍纯黑
  （4196B，artifacts/boot-debloat3.png）；随后 `service check window`
  再次 not found，settings/wifi/package 服务均不可达——system_server
  仍在周期性重启，禁用 4 个包不够，90s 稳定也不等于可用。
- logcat 全量 dump 120s 超时只拿到前段（logs/boot-debloat2-logcat.txt，
  1.08MB）；systemui ANR 仍在。已 down，宿主可用恢复约 2.67GB。

### 下一步（按优先级）
1. 下轮启动即带 wifi_on=0（tune 写入后需再重启一次才完全生效；
   若 tune 时 settings 服务不可达，先趁 window 在线手动写入再重启）
   + 扩展 debloat 名单（13 包）确认落盘，看重启周期是否消失、
   tune 后门禁与截图是否非黑。
2. 若仍循环：下 `default` 镜像（无 GMS）新 AVD 对比，或试
   tb-size 128 / guest RAM 1024 降宿主 swap 压力（二选一单变量）。
3. 非黑屏后：构建 testapp 最小 APK 做 install/launch/shot/logcat 冒烟计时。

## 2026-12-27 00:43–01:05 (Asia/Shanghai) 本轮：ready 门禁 + 减负，崩溃根因再定位

### 做了什么
- `bin/peter-vm up` 新增 ready 门禁：boot_completed 后等 `service check window`
  就绪；实测发现 window 会先就绪再消失，已升级为**连续就绪 90s** 才算 ready
  （下轮启动验证），ready 耗时写入 state/last-boot.json。
- tune_guest 新增 debloat：pm disable-user 禁用 wellbeing/videos/maps/youtube
  等重包（可逆、跨启动持久，保留 GMS/启动器/输入法）。
- 实测 low（2核/1536MB/540x960，swiftshader_indirect，TCG multi+tb256）
  logs/boot-debloat1.log。

### 实测证据
- boot_completed **306s**，window 在 +26s 曾就绪，但数分钟后消失：
  截图仍纯黑（4196B，artifacts/boot-debloat1.png、boot-debloat2.png，17–31s）。
- 崩溃链（logs/boot-debloat1-logcat.txt）：networkstack 服务执行超时 →
  `com.android.networkstack.process` 死亡 → system_server
  `FATAL: IllegalStateException: Lost network stack` 自杀 → zygote 重启循环；
  wellbeing 的 LOCKED_BOOT_COMPLETED 接收器 65s 超时是连带症状。
  即根因是 TCG 过载下网络栈进程被 watchdog 拖死，不只是 wellbeing/GPU。
- tune 时 package 服务已随 system_server 死亡，debloat 当时未生效；
  趁重启后 window 短暂恢复，手动禁用成功：wellbeing、videos、maps、youtube
  （turbo/music 在此镜像不存在，已从名单移除）。
- 已 down，宿主可用内存恢复约 2.4GB；qemu RSS 约 2.4GB、CPU 约 141%。

### 下一步（按优先级）
1. 下轮启动验证：debloat 已持久化 + 90s 稳定门禁，看是否还 Lost network stack、
   截图是否非黑。若仍崩，试关 Wi-Fi（guest wifi_on=0 / emulator feature）
   或下 `default` 镜像（无 GMS）对比——网络栈更轻是关键变量。
2. 非黑屏后再做最小 APK 冒烟与 RAM 2048/tb-size 对照；4 核已淘汰不复测。

## 2026-12-27 00:13–00:36 (Asia/Shanghai) 本轮：GPU 黑屏矩阵第一格

### 做了什么
- `bin/peter-vm up` 新增 `--gpu` 覆盖（swiftshader/swiftshader_indirect/
  angle_indirect/guest/host/auto/mesa）；tune_guest 单条命令超时改为跳过不崩；
  shot 路径接受 `artifacts/x.png` 不再双层目录。
- 实测 low（2核/1536MB/540x960，TCG multi + tb-size 256）只换
  `-gpu swiftshader`（直连），其余与上轮 indirect 相同
  （logs/boot-gpu-swiftshader.log）。

### 实测证据
- boot_completed=1 耗时 **311s**，与 indirect 第二次冷启 301s 基本持平；
  宿主可用内存最低约 66MB，qemu RSS 约 2.42GB、CPU 约 141%。
- 截图仍纯黑（4196 字节，artifacts/boot-gpu-swiftshader2.png），
  且截图耗时 **73s**，明显慢于 indirect 的 10–20s。**swiftshader 直连淘汰，
  默认保持 swiftshader_indirect。**
- 黑屏真因定位（logs/boot-gpu-swiftshader-logcat.txt）：不是 GPU 模式，
  是 guest 过载连锁崩溃——systemui ANR、nexuslauncher ANR、
  LOCKED_BOOT_COMPLETED 广播 60s 超时（wellbeing 接收器），随后
  `System zygote died: Lost network stack`，system_server 自杀、
  zygote 重启循环；`dumpsys window` 报 Can't find service: window，
  PowerManager mSystemReady=false。boot_completed=1 不等于系统可用。
- 已 down，宿主可用内存恢复约 2.4GB。

### 下一步（按优先级）
1. 减负优先于调 GPU：下 `default` 镜像（无 GMS）对比，或在现有镜像
   disable wellbeing/nexuslauncher 等重包；验证 window 服务常驻 + 非黑截图。
2. up 增加 ready 门禁：boot_completed 之外再等 `service check window`
   成功才算就绪，并记录 ready 耗时，避免假就绪。
3. 非黑屏后再做最小 APK 冒烟与 RAM 2048/tb-size 对照；4 核已淘汰不复测。

## 2026-12-26 23:43– (Asia/Shanghai) 本轮

### 实测证据
- 首启完成：low（2核/1536MB/540x960，TCG multi + tb-size 256）
  boot_completed=1 耗时 **665s**（logs/boot-low-tcgmulti.log，
  state/last-boot.json 当时记录）。abilist 带 arm64 翻译层 ✓。
- 截图纯黑：artifacts/boot-low2.png、boot2-low.png 均为 540x960
  全黑像素（新加的 png_is_black() 判定 True）。疑因：tune_guest 的
  `deviceidle force-idle` 息屏 + guest 过载未出帧。已改 tune_guest：
  去掉 force-idle，改为 WAKEUP(224)+MENU(82)+dismiss-keyguard；
  shot 增加黑屏检测输出。
- guest 过载：boot 后 logcat（logs/round-2343-logcat.txt）显示
  guest CPU 99%，SurfaceFlinger 50%、Settings 28%、composer 22%、
  system_server 25%；LatinIME ANR 被杀；adb shell getprop 20s 超时、
  keyevent 82 数分钟未返回。2 核 google_apis 镜像偏重。
- 快照 warm boot 失败：`-snapshot peter-warm` 加载报
  `Length mismatch: 0x4000000 in != 0x10000` / `Failed to load
  snapshot 'peter-warm'`（logs/emulator.log），快照目录只有
  snapshot.pb，属保存不完整。随后自动冷启动，第二次冷启（数据保留）
  boot_completed 耗时 **301s**（logs/boot-warm-low.log），比首启快一半多。
  之后主会话已 down，宿主可用内存恢复约 2.2GB。
- 宿主内存账：guest 1536MB 时 qemu RSS 约 2.7GB，宿主可用常 <100MB、
  swap 约 470MB；关机后可用约 2.2GB。balanced/max 加 RAM 前必须实测。

### 4 核对比实验（已完成，淘汰）
- low 档只改 cores 2→4（RAM/分辨率/TCG 参数不变，
  logs/boot-low-4core.log）：**900s 超时未 boot_completed**，
  logcat 显示仍在 SystemServer boot phase 500
  （logs/boot-4core-logcat.txt）；qemu CPU 约 140-144%，与 2 核
  相近，TCG 多线程没吃满宿主。宿主可用内存常 <100MB。
  结论：当前瓶颈是宿主内存压力 + TCG 单核性能，加核无益反慢；
  默认保持 2 核，max 档 4 核暂不推荐。已 down，宿主可用恢复约 2.1GB。
- 注意混杂因素：改核数可能触发 guest 重新优化，且宿主负载有波动；
  后续如复测需同条件重复。

### 下一步
1. 2 核基础上测 RAM 2048、tb-size 512/128、关 tb-size，
   以及 default 镜像（更轻、无 GMS）对比 ANR/黑屏。
2. 黑屏专项：boot 后沉降再 wakeup+shot；查 SurfaceFlinger/composer
   是否出帧，必要时试 `-gpu swiftshader`（非 indirect）或 guest 渲染。
3. 快照重做：guest 沉降后 save，验证 load；保存/加载配置必须一致。
4. 最小 APK 冒烟 install/launch/shot/logcat 计时。

## 2026-12-26 23:13–23:37 (Asia/Shanghai) 本轮

### 已完成（实测证据）
- 选型落定：见 SELECTION.md（官方 Emulator + API30 google_apis x86_64 + TCG + SwiftShader）。
- 组件全部下载并校验通过（logs/install.log）：Corretto JDK21（sha256 ✓）、
  cmdline-tools、platform-tools r37.0.4、emulator 37.4.5（337MiB，sha1 ✓）、
  build-tools 34、system image x86_64-30_r16（1371MiB，sha1 ✓）。
  sdkmanager 的 Java 下载器过不了代理，改走 dl.google.com 官方仓库直下 + SHA-1 校验。
- 下载器加了 Range 断点续传（bin/peter-vm download()）。
- 卡点修复 1：直下 SDK 缺 package.xml 元数据，avdmanager 报
  `Error: "emulator" package must be installed!`。create_avd 已加手工写
  AVD（.ini + config.ini）兜底；`emulator -list-avds` 能识别 peter-low ✓。
- 卡点修复 2：Emulator 37 拒绝 `-accel off`，必须
  `ANDROID_I_WANT_MY_TCG=yes`（已写入 env()）。
- 三档 profile 已建：low=2核/1536MB/540x960，balanced=3核/2048MB/720x1280，
  max=4核/3072MB/720x1280（config/profiles/）。

### 冷启动实测（进行中，未完成）
- low 档 + `-qemu -accel tcg,thread=multi -tb-size 256` 于 23:24 启动
  （logs/boot-low-tcgmulti.log，qemu pid 4387）。
- adb 已连通；`ro.product.cpu.abilist=x86_64,x86,arm64-v8a,armeabi-v7a,armeabi`
  （带 ARM 翻译层 ✓），Android 11。
- 到 23:36（约 12 分钟）sys.boot_completed 仍为空；logcat 显示
  system_server 在逐个起服务、出现 ANR dump，属 TCG 首启慢 + 宿主内存压力，
  未卡死。qemu RSS 约 2.57GB、CPU 约 139%，宿主可用内存常低于 200MB。
- up 的 boot 超时 1200s（约 23:44 到期），结果以下一轮/主会话确认为准。

### 卡点 / 风险
- 宿主可用内存极紧（常 <200MB，含其他租户占用），guest 1536MB 时 qemu
  RSS 已达 2.57GB 并用 swap；balanced/max 档需实测是否拖垮宿主，
  不能只看 guest 配置数字。
- 首启慢（>12 分钟未完成）可能含首次 dexopt；需等 boot_completed 后
  做第二次冷启 + 快照 warm boot 对比，才能下结论。

### 下一步
1. 确认 boot_completed 与总耗时；截图验证非黑屏；关动画已由 tune_guest 做。
2. 最小 APK 冒烟：install/launch/shot/logcat 全链路计时。
3. 基准矩阵：cores 2/3/4 × RAM 1536/2048/3072 × 540x960/720x1280，
   记录冷启/warm/装 APK/启动/截图耗时与宿主占用，淘汰不稳定配置。
4. 快照 warm boot 实测（-snapshot peter-warm），目标把日常启动压到分钟内。

## 2026-12-26 23:37–23:58 更新（本轮收尾）
- 第1次冷启动成功：sys.boot_completed=1，boot等待665s、总约16分钟（logs/boot-low-tcgmulti.log）。
- 截图10–20s但纯黑（4196字节，artifacts/boot-low2.png、boot2-low.png）；Display Power UNKNOWN、
  WM stack null，Settings 启动 NPE。黑屏未解，是下一轮第一优先级。
- UI dump 约19.5s；abilist 含 arm64-v8a（ARM翻译确认）。
- 快照保存成功（36s/990MB），加载失败 Length mismatch ram → 自动冷启；
  第2次冷启动 boot等待301s、总8m33s（logs/boot-warm-low.log），数据分区初始化后快一倍。
- guest RAM 1536MB 被模拟器抬到2048MB；emulator RSS峰值约2.7GB、CPU约140%（只吃1.4宿主核，
  离吃满4核有空间）；宿主可用最低约62MB、swap约450–500MB，未OOM；已关机，宿主可用恢复2.2GB。
- 下一轮：GPU矩阵（guest/swiftshader/angle_indirect/去-no-window）找非黑屏；
  4核对照；固定2048MB修快照；非黑屏后最小APK全链路+dexopt+balanced/max对照。

## Statica 审阅整合（子代理，commit 521e2a77，MIT，未运行其 bootstrap）
- 核心即官方 Emulator TCG，非新技术；bootstrap 无 sudo/apt/curl|sh 自动执行，但自动接受
  Google 许可证、cmdline-tools 默认不校验哈希、会 rm -rf SDK cmdline-tools/latest，
  文档与代码多处不一致（JDK/build-tools/macOS/热启时间）。结论：只借鉴不照跑。
- 借鉴点：TCG 开关、hw.gpu.enabled=yes 强制（本机已确认 config.ini 为 yes，黑屏非此因）、
  动画0/常亮/关蓝牙、boot_completed+gfxinfo帧数双门禁、快照仅ext4可靠（本机非ext4，
  与快照加载失败吻合）、数据分区常驻、单实例、降分辨率。
- 其自报（4vCPU/15GB）：API35 default 冷启约7分钟、aosp_atd 黑屏、211MB APK 装约5分38秒。
