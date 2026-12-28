# 10G 等效分层方案（火种001，2026-12-28）

实话账：真 RAM 有效约1.7GB，Balloon 宿主回收6.1–6.4GB 钉死。
10G 是 guest 地址空间 + 热冷分层等效环境，不是 10G 常驻真内存。
热工作集超真内存仍慢；防呆阈值内要性能，不硬闯隔离。

## 分层（GTA 流式加载式）
- L0 热集真 RAM：avail 窗口内 0.8–1.3GB 工作集（直跑样本250–400MB，
  qemu RSS 历史628–1435MB）。PSI 门禁守：some avg10>5 拒绝新引擎。
- L1 zswap 冷匿名压缩：实测190MB冷页占58MB池=3.28x；swap总1GB，
  安全预算池≤256MB ≈ 840MB 逻辑冷页。swappiness=1 靠自然回收，
  主动 PAGEOUT 已证弱，不用。
- L2 mem-path 文件后端 guest RAM：`up --memory 10240 --mem-path`
  dry-run 命令已生成验证（-memory 10240 + -mem-path + shared）。
  冷 guest 页落盘、文件页可回收；home btrfs compress-force=zstd:3
  （findmnt 实证，wrapper fs 探测显示 overlay 为上层挂载名）。
- L3 转换/资产缓存落盘：copy_file_range 克隆80x、Turbo内容缓存、
  直跑多样本时分复用（同一时刻只热一个）。
- L4 快照/AVD 克隆：copy_file_range 进程内克隆，冷状态全在盘。

## 探针实测（logs/mem10g-probe-20261228-0652.log）
bin/mem10g-probe.py：10GiB 稀疏 mmap 文件后端，跨全地址空间
跨步触32MB热集，verify=True，6.26s，RSS峰值15MB，
file_blocks=32MB（只落热页，冷10G不占盘不占RAM），探针文件已删。
avail 405→789MB（窗口自然波动，非探针释放，不夸大）。
安全阈值内置：avail<250MB 或 PSI>5 拒绝（rc125）。

## 分档真跑队列（每档过才升）
4096 → 6144（mem6g-probe.sh 已备）→ 8192 → 10240，
均 `--mem-path`，门禁 avail≥1500MB 且 Balloon 较低、无 qemu 在跑。
每档判据：boot_completed + install/launch/shot 全链 +
qemu RSS<1800MB + avail 不塌（运行期≥500MB）+ PSI some avg60<5。
任一档 RSS/PSI 爆表即停在上一档，那档就是安全阈值上限。
待查：guest 内 zram/swappiness（adb 读 /proc/swaps）——guest
压缩与宿主落盘叠加还是互斥，真跑时单变量测，不预设。
