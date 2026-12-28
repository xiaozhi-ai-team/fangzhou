# 真实样本矩阵（普通非游戏 APK）

2026-12-28 准备。原则：F-Droid 官方 repo 直下、记录
versionCode/URL/sha256、inspect 离线路由预检；真跑守门禁
（apksim ≥600MB 矩阵门禁、线二深测 ≥800MB、线一 ≥1500MB），
不可信样本优先断网隔离交互。

## 已有覆盖（batch1，7 样本）

计算器 NerdCalci、邮件 K-9、应用商店 F-Droid、播客
AntennaPod、视频前端 NewPipe、相册 Fossify Gallery、
强安全通讯 Signal（边界样本）。apksim 首帧 6/7。

## batch2 已下载+预检（8 样本，102MB）

证据 logs/sample-matrix-batch2-precheck-20261228.json
（含完整 inspect 与 sha256），文件 artifacts/external/batch2/。

| 类别 | 包/版本 | MB | ABI | min/target | GMS/风险 | 路由 |
|---|---|---:|---|---|---|---|
| 笔记 | org.fossify.notes 1.7.0 | 9.1 | 四ABI | 26/36 | 无 | prescreen |
| 日历 | org.fossify.calendar 1.12.2 | 7.9 | 四ABI | 26/36 | 无 | prescreen |
| 文件管理 | org.fossify.filemanager 1.6.5 | 9.6 | 四ABI | 26/36 | 无 | prescreen |
| 音乐 | code.name.monkey.retromusic 7.0.3 | 8.6 | 无native | 24/36 | GMS+conscrypt | apksim-or-emulator-conscrypt |
| 应用商店 | com.aurora.store 4.8.4 | 8.9 | 四ABI | 23/37 | conscrypt | apksim-or-emulator-conscrypt |
| 密码库 | com.kunzisoft.keepass.libre 4.6.2 | 15.6 | 四ABI | 19/36 | GMS | prescreen-gms |
| PDF | com.artifex.mupdf.viewer.app 1.28.5a | 16.3 | arm64/v7/x86无x86_64 | 21/36 | 无 | prescreen（x86-only native 边界） |
| 待办 | org.tasks 15.15 | 25.0 | 四ABI | 26/36 | conscrypt | apksim-or-emulator-conscrypt |

价值点：补齐日常工具类；MuPDF 是首个无 x86_64、只有
x86 native 的样本，检验 apksim/simulator 对 32 位 x86 库的
处理（失败则 Berberis arm64 分流）；RetroMusic 无 native
但 GMS+Conscrypt，检验替身/安全库路径；Aurora target37
续验 SDK37；KeePass min19 老 API 兼容。

## 建议真跑顺序（窗口 ≥800MB）

1. notes/calendar/filemanager 三连首帧（小、无风险，先扩基线）
2. pdf（x86-only 边界，失败即记录分流，不重试硬跑）
3. music/store/todo（conscrypt 组，对照 Signal/AntennaPod 旧死点）
4. password（GMS 组，simulator 深测优先）

命令（矩阵门禁 600MB，逐个记录；2026-12-28 起输出
JSON/log/截图名自动带时间 stamp 防覆盖，--dry-run 可预检）：
python3 bin/apksim-matrix.py notes=artifacts/external/batch2/notes-1.7.0.apk calendar=artifacts/external/batch2/calendar-1.12.2.apk filemanager=artifacts/external/batch2/filemanager-1.6.5.apk pdf=artifacts/external/batch2/pdf-1.28.5a.apk music=artifacts/external/batch2/music-7.0.3.apk store=artifacts/external/batch2/store-4.8.4.apk todo=artifacts/external/batch2/todo-15.15.apk password=artifacts/external/batch2/password-4.6.2.apk

## tier2 排队清单（已核 F-Droid 官方包存在/大小，未下载）

| 类别 | 包/版本 | MB | 测什么 |
|---|---|---:|---|
| RSS | com.nononsenseapps.feeder.play 2.26.0 | 64.7 | 联网同步+WebView |
| 记忆卡 | com.ichi2.anki 2.25.3 | 44.0 | 大 dex/native |
| 播放器 | org.videolan.vlc 3.7.2 | 51.5 | native 解码边界 |
| 地图 | app.organicmaps 2026.12.23-1 | 66.1 | 地图渲染/GPS |
| Matrix通讯 | im.vector.app 1.6.62 | 73.8 | GMS/推送/加密 |
| 云盘 | com.nextcloud.client 35.1.1 | 109.0 | 同步/账号 |
| 终端 | com.termux 0.118.3 | 113.9 | native 工具链边界 |
| 浏览器 | org.mozilla.fennec_fdroid 162.0.1 | 133.5 | 自带引擎硬边界 |

下载纪律：tier2 逐个下、逐个 inspect、拿到结果后按
出一进一清理；不一次全下占盘/抢窗口。F-Droid API 查无
的包名（weather/obtainium/QKSMS/readera/bluecoins/
openboard 旧包名）已淘汰，不猜 URL。

## batch2 真跑结果（2026-12-28 06:38–06:41）

4/8 首帧过：notes 3110ms、calendar 4210ms、
filemanager 5014ms、pdf 1719ms（MuPDF 界面出、等文件
选择，native 未触发，待 pick PDF 验证）。
败 4 分流 simulator：music 死 PM NameNotFound(android)、
store 死 SecurityException: Unsafe、todo 首帧6188ms 后
死 getContentService()=null、password 死
IPackageManager.getActivityInfo 未实现。证据
logs/apksim-matrix-20261228-{063816,063927}.json。

分流与补丁设计见 FAILOVER.md（inspect 已加 unsafe-getunsafe/sync-status-listener 标记）。
