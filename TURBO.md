# Peter Turbo 直装组加速器（2026-12-28 发明）

GitHub 创意缝合：ccache/Bazel 内容寻址缓存 + systemd-oomd PSI 压力门禁
+ QEMU taskset 绑核调优，结合宿主设定（4 vCPU AVX-512、真内存~1.7GB、
btrfs compress-force=zstd:3、zswap 3.4x、swappiness=1）。
实现：`bin/peter-turbo.py`（gate/run/cache/bench）。

## 四组件
1. **PSI 双门禁** `gate`：avail + /proc/pressure/memory。PSI some avg10>20
   判 thrash 不开引擎（avail 好看也拦）；≥1500 线一+线二、≥800 线二、
   ≥500 线二轻量。替代只看 avail 的窗口误判。
2. **绑核调度** `run --cores 0,1 -- cmd`：taskset + ionice + oom_score_adj
   降 0 防杀（子进程继承）。建议直跑绑 0,1、TCG 绑 2,3 互不抢。
3. **内容寻址缓存** `cache_get/put`：sha256(APK)+tag → state/turbo-cache/
   （btrfs 自动 zstd 压缩）。inspect/转换结果复用，出一进一可清。
4. **bench 探针**：绑核抖动/缓存/zstd 离线实测。

## 实测（2026-12-28 06:45，avail~770MB，logs/peter-turbo-bench-20261228-0645.json）
- 绑核：CPU 循环均值 0.319→0.311s，**变异系数 11.91%→3.50%，抖动降 3.4x**，
  max 0.409→0.332s。绑核不提均速、砍长尾——首帧计时更稳、超时误判更少。
- 缓存：hello.apk miss 3.8ms → hit 0.2ms（19x；大包 inspect/转换收益更大，
  转换缓存已有 644MB 落盘先例）。
- zstd：APK 已压缩，-3 比 1.07/0.02s，-19 比 1.08/0.37s → **高级别证伪**，
  缓存靠 btrfs zstd:3 自动压缩足够，不手动压。
- run 包装实证：affinity=[2,3]、oom_adj=0 生效。
- gate 实证：avail780 + PSI mem 0.14 → line2-light（旧 800 门禁会误判全关）。

## 下一步（≥800MB 窗口）
- apksim/simulator 启动命令套 `peter-turbo run --cores 0,1`，A/B 首帧长尾。
- inspect 结果接 cache，batch2 八样本二跑验证命中。
- PSI 门禁接进 apksim-matrix --min-avail 旁路判定。

## 火种001缝合（2026-12-28 06:50，avail~400MB离线）
- `clone src dst`：copy_file_range进程内克隆，64MB median 1.96ms vs
  shutil 157.72ms（约80x，hash一致）；注意cp本身已走快通道且Python
  启动~60ms掩盖收益，快照/缓存克隆须进程内调用clone_file，别shell逐文件。
- `run --batch`：SCHED_BATCH(3)+ionice idle+绑核实证，后台转换让交互。
- `ab-prep -- <engine cmd>`：生成绑核/不绑A/B命令+PSI门禁判定，
  avail>=800窗口交替3轮比首帧max/CV（直跑0,1/TCG2,3）。
证据 logs/turbo-clone-batch-20261228-0650.log

## 火种001 inspect接线（2026-12-28 06:54）
inspect 结果接内容缓存（inspect-v2 钥匙）+ 路由预测预热 WILLNEED
（门禁 avail>=500/PSI<=20，有界96MB）。batch2 八样本 miss 4.79s
→ hit 1.61s。证据 logs/inspect-turbo-cache-prewarm-20261228.json。
