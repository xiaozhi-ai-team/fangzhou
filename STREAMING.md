# GTA式流式加载：热冷分层设计（火种001，2026-12-28）

美学：小内存调动大世界。热集常驻真内存，温层 zswap 压缩，冷层落盘
mmap 按需页入，移动窗口预测预取，后方冷页主动驱逐。安全阈值内要性能。

## 三层映射（本机实测红利）
- 热：真内存 ~1.7GB。引擎工作集、当前 Activity、热 dex/native 页。
  防 OOM 杀 adj=0（Turbo run），绑核 0,1 砍长尾。
- 温：zswap 压缩池 3.4x。冷匿名页自然回收进池，swappiness=1 不主动驱逐。
- 冷：btrfs zstd:3 落盘 + mmap 文件后端。mem-path guest RAM、转换缓存
  644MB、apksim-cache 954MB、Turbo 内容缓存全走此层；copy_file_range
  克隆 80x 做快照/缓存复制；fadvise WILLNEED 预热顺序读。

## 探针实测（bin/stream-tier-probe.py，avail~424MB）
世界 256MB（64块x4MB），移动窗口热集5块、预取前方3块、驱逐后方冷块：
- RSS 峰值仅 31MB（世界 256MB 的 12%），avail 不降反升 424→445MB
- 预取 vs 无预取（第二轮）：总时 0.059 vs 0.178s（3x），
  中位延迟 0.43 vs 1.35ms，p90 0.53 vs 5.87ms（11x），max 2.91 vs 18ms
-  caveat：drop_caches 只读无法清页缓存，第二轮偏热；但 RSS 有界与
  预取降长尾两结论在两轮一致（首轮 p90 1.02 vs 6.97ms）。
证据 logs/stream-tier-probe-20261228.json；世界文件已按出一进一清除。

## 落地队列
1. 引擎预热预测：已落地（2026-12-28 inspect 输出 prewarm 清单 +
   门禁内 WILLNEED 有界预取）；剩 ≥800MB 窗口 A/B 首帧验证。
2. mem-path 6G guest：冷页落盘自动压缩，热页+zswap 分层（mem6g-probe 已备）。
3. 样本矩阵流式：batch 逐个测、结果落盘、缓存克隆走 copy_file_range，
   不全量驻留；败样本分流不重试（FAILOVER.md）。
4. PSI 门禁当流速阀：压力高降预取深度/停后台转换（SCHED_BATCH+ionice idle）。
