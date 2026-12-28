# 败样本分流与框架缺口补丁设计（火种001）

2026-12-28 batch2 败 4 全是 apksim 框架缺口。分流原则：
可静态预测的进 inspect risk_flags 跳过注定失败的引擎；
不可预测的是框架侧补丁，补 apksim shadow 或 simulator 分流，
不硬重试。证据 logs/apksim-{music,store,todo,password}-20261228-063927.log。

## 四缺口

| 样本 | 死点 | 静态可预测 | 分流 | 补丁设计 |
|---|---|---|---|---|
| Aurora store | SecurityException: Unsafe，Application.onCreate | 是：dex getUnsafe（batch2 唯一） | simulator 深测，跳 apksim | apksim 侧需放行 sun.misc.Unsafe.getUnsafe 反射（沙箱策略），上游议题；本地不可补则维持分流 |
| Tasks todo | getContentService()=null，addStatusChangeListener 后台死，首帧已出 | 是：dex addStatusChangeListener（唯一） | apksim 首帧预筛 + simulator 深测 | shadow ContentResolver.getContentService 返回 stub IContentService（add/removeStatusChangeListener 空转、getSyncStatus 返回空 Bundle）；Robolectric ShadowContentResolver 已有部分，apksim 未接 |
| RetroMusic music | PM getPackageInfo("android") NameNotFound，MusicService 创建 | 否：getPackageInfo 引用遍地 | simulator 深测 | apksim ShadowSimPackageManager 预注册 "android" 系统包（versionCode=SDK、签名占位）；一处补丁救一类查系统包的 app，优先级最高 |
| KeePassDX password | IPackageManager.getActivityInfo 未实现 UOE | 否：getActivityInfo 引用遍地（outline stub） | simulator 深测 | ShadowActivityThread 的 IPM 动态代理补 getActivityInfo/getPackageInfo 等常用方法，委托 ShadowApplicationPackageManager 已有数据；代理默认抛 UOE 是病根，应改默认返回 null/空并记录 gap |

## inspect 落地（已实测）

risk_flags 新增 unsafe-getunsafe / sync-status-listener，
batch2 八样本校准零误报（notes 等过样本无标记）。
unsafe 强制 engine=simulator-unsafe-gap（onCreate 即死，
apksim 窗口纯浪费）；sync 保留首帧价值。
getActivityInfo/getPackageInfo 明确不做标记（误报率 8/8）。

## 下一窗口执行序（≥800MB）

1. simulator 分流真跑败 4（store/todo/music/password），
   判据首帧+截图；simulator framework 服务更全预期全过，
   不过则记录新死点进本表。
2. apksim shadow 补丁探针：先 "android" 系统包预注册
   （music 复跑判据 MusicService 创建不死），再 IPM 代理
   默认降级（password 复跑），最后 IContentService stub
   （todo 复跑 rc0）。补丁走 rootfs jar 字节码或上游
   issue，二选一先探 jar 可改性。
3. MuPDF pick PDF 交互验 x86 native 真触发。

## 补丁探针落地（2026-12-28 火种001 离线）

关键发现：不用改 rootfs jar。apksim 有官方 --plugin 扩展点
（trusted local service plugin，cold launch，APK_AOT_OFF）：
描述符 META-INF/apksim-plugin.properties（id/class/api=1），
PluginContext 提供 addPackage(PackageInfo,List<ResolveInfo>)/
addBoundService/application()；插件类加载器把 android.* 与
dev.apksim.plugin.* 委托宿主，其余隔离。apksim.jar 本身
无签名可改（1682 条目），但 AOT 缓存钉版，插件路更干净。

已编译 runtime/apksim-plugin/peter-framework-plugin.jar（2.9K，
源码 src/peter/plugin/PeterFrameworkPlugin.java，javac 对
apksim.jar+android-all-flat+robolectric libs，major65 可被
JDK24 宿主加载）：
1. android 系统包预注册：addPackage("android", version=SDK,
   FLAG_SYSTEM) —— 救 RetroMusic 一类查系统包。
2. IPM 降级 wrap：onInstall 反射 ActivityThread.sPackageManager，
   外包动态代理，UOE 时按返回类型降级（null/false/0/空表）
   并打 gap 日志 —— 救 KeePassDX getActivityInfo 一类。
   风险：onInstall 时序若 sPackageManager 未就绪则 wrap 落空
   （已判空）；ApplicationPackageManager 可能已缓存旧引用，
   真跑判据看 gap 日志是否出现。
IContentService stub（Tasks）插件无入口，仍需 shadow 补丁
或 simulator 分流；Unsafe 放行仍属上游。

下一 ≥800MB 窗口真跑（plugin 须进 work-bind 可读路径）：
apksim-bwrap --plugin /work/peter-framework-plugin.jar
--shot ... music.apk 判据 MusicService 不死+首帧；
password.apk 判据 gap 日志+不 UOE 死。过则缝进
apksim-matrix/interact 默认带 plugin。

## 2026-12-28 06:55 "android" 系统包补丁包已造（待窗口 A/B）

bin/ApksimPatchAndroidPkg.java ASM 构造器无分支插入
addPackage("android")+versionCode/versionName/FLAG_SYSTEM，
产物 runtime/apksim-spike/patched/apksim-androidpkg.jar，
1682 条目仅 ShadowSimPackageManager.class 不同，JDK24
加载验证过，原 jar 未动。bin/apksim-bwrap 新增
APKSIM_PATCH_JAR overlay 开关。≥800MB 窗口复跑 RetroMusic
判据：MusicService 不再 NameNotFound + 首帧。
证据 logs/apksim-androidpkg-patch-20261228-0655.log。

## 插件 v2 真跑闭环（2026-12-28 07:08–07:13，avail 1201–1815MB）

v1 真跑两样本各进一层：music 过 NameNotFound 后死
"Platform signature not found"（MusicService）；password
sPackageManager wrap 被 ShadowActivityThread 自有 proxy
绕过，getActivityInfo UOE 照旧。v2 修复：android 包补
signatures+signingInfo 占位签名；另包
ApplicationPackageManager.mPM。结果：music 首帧
2759/2538ms、password 2118/1649ms（gap 日志
getActivityInfo x2），notes 回归 1688ms 无破；todo
（IContentService null）/store（Unsafe）如预测仍败。
batch2 apksim 首帧 4/8 → 6/8。插件已缝进
apksim-matrix/interact 默认（APKSIM_PLUGIN=0 关，
矩阵 JSON 记 plugin 字段）。证据
logs/apksim-{music,password}-plugin2-20261228-0711.log、
logs/apksim-matrix-20261228-0713-plugin.json。
补丁包 apksim-androidpkg.jar 路线被插件路取代，不再 A/B。
