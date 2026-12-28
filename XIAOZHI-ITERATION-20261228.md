# 小智迭代记录 2026-12-28（团队授权：工具问题可直接迭代）

## 改动 1：smoke --arm64-bridge off 被内层 start 吞掉
- 文件：bin/peter-vm（原版备份 bin/peter-vm.orig-xiaozhi）
- 现象：`linux-apk smoke --arm64-bridge off <arm64-only apk>` 仍报
  「arm64 bridge 缺件 [...]」rc=1，off 不生效。
- 根因：smoke 内层递归 linux_apk(Namespace(action="start",...))
  未传 arm64_bridge，getattr 默认 auto，重新走 bridge 检查。
  batch 内层（约 2081 行）传了，smoke 这处漏了。
- 修法：该 Namespace 加
  `arm64_bridge=getattr(args, "arm64_bridge", "auto")`。
- 证据：改前 rc=1 缺件退出；改后 Nova 三包 smoke 均正常跑完
  （rc=0，smoke_sec 199–201s）。

## 改动 2：Robolectric ShadowLauncherApps 两个方法改 no-op
- 文件：runtime/linux-apk/android-simulator-1.31.0/lib-robolectric/
  shadows-framework-4.19-beta-1.jar 内
  org/robolectric/shadows/ShadowLauncherApps.class
  （原 jar 备份 runtime/patch-xiaozhi/shadows-framework-4.19-beta-1.jar.orig，
  补丁器 runtime/patch-xiaozhi/PatchShadow.java，ASM 改字节码）
- 现象：NovaLauncher.onCreate 调
  LauncherApps.registerPackageInstallerSessionCallback，
  Robolectric shadow 抛 UnsupportedOperationException，
  桌面类 APK 首帧前必死，截图全白、hierarchy 空。
- 修法：register/unregisterPackageInstallerSessionCallback
  方法体改 return（真机上是正常 API，模拟层 no-op 无副作用）。
- 证据：javap 确认两方法 Code 仅 `0: return`。
  **真跑复验未完成**：补丁后宿主 Balloon 涨到 6.44GB、
  可用内存跌至约 355MB，低于 800MB 门禁，按铁律未 --force 硬启。
  待可用 ≥800MB 窗口重跑 Nova 对照包验证首帧。

## 未改但记录的问题
- 发布包不含 runtime：arm64 bridge 三件
  （libpeter_jni_host.so、patched simulator-host jar、
  bridge/*/system）不在 tarball 内，也无下载/构建入口，
  新机 arm64-only 路由开箱即缺件。建议彼得把 bridge 资产
  打进包或给构建脚本。
- 直跑线依赖（simulator 388MB、platform-36 66MB、
  android-all 220MB）需手工按 LINUX-APK.md 下载，
  peter-vm install 只管虚拟机线。建议 install 增加线二资产。
- smoke 无断网开关：本次靠外层 unshare -Urn + lo up +
  清代理环境变量隔离（日志 UnknownHostException 证隔离生效）。
  建议 smoke/start 加 --offline 直接进 netns。
  注：本机 bwrap --unshare-net 报 loopback RTM_NEWADDR 失败，
  unshare -Urn 可用。
- 本机已有 JDK21/build-tools 时可软链复用
  （runtime/java、runtime/android-sdk/build-tools/34.0.0），
  省下载；doctor 只认 runtime 路径，建议支持环境变量指向现成工具链。

## 本机安装实账（2026-12-28）
- 工具装到 ~/workspace/peter-android-vm/（peter-audit 原件保留）。
- 下载（直连系统出口，未挂节点）：android-simulator-1.31.0.tar.gz
  387,619,814B，官方 sha256 一致；platform-36_r02.zip 65,878,410B；
  android-all-instrumented-16 jar 219,890,011B，sha512 一致。
  合计约 673MB。JDK21 与 build-tools 软链本机现成，未下载。
- 虚拟机线（emulator/system image/AVD）未装：本次只需直跑线，
  且可用内存远低于虚拟机 1500MB 门禁。

## 改动 2 复验 + 改动 3：同族两方法补丁（2026-12-28 09:28–09:36 CST）
- 窗口：可用内存约 1648MB（Balloon 约 4.89GB）开跑，全程断网
  unshare -Urn + 清代理、--arm64-bridge off，未 --force。
- 对照包 control-v0：真首帧。smoke_sec 150.3，截图
  artifacts/nova-control-v0-patched2.png 113,779B（首次运行引导
  Search 页，hierarchy 有节点、FirstRunActivityCompose RESUMED），
  日志 logs/nova-control-v0-patched2-smoke.log。改动 2 补丁坐实。
- 新缺口（非致命，后台 iconCache 线程）：ShadowLauncherApps.
  getAllPackageInstallerSessions 同样抛 UnsupportedOperationException。
  改动 3：该方法改 return Collections.emptyList()，
  startPackageInstallerSessionDetailsActivity 同族预防性改 no-op
  （javap 确认原体同为抛 UOE）。补丁器 PatchShadow.java 已扩展，
  补丁1版 jar 备份 runtime/patch-xiaozhi/*.jar.patched1。
- slim1（删 Amplitude）：真首帧，smoke_sec 144.4，截图 113,779B，
  与对照包 md5 一致（8cb4289d…），UOE 计数 0，FATAL 0。
- slim2（再删 APM）：真首帧，smoke_sec 140.5，截图 113,779B，
  md5 与对照包一致，UOE 0，FATAL 0（hierarchy 抓取时点落在
  Welcome 页、截图落在 Search 页，时序差，非包差异）。
- 边界：直跑首帧过 ≠ 真机不闪退；只证明三包在模拟层启动到
  首次运行引导页且减法未引入启动期差异。桌面主屏、抽屉、设置
  深点未测；no-op 补丁遮住安装会话监听真行为，该功能面未验。
