# HOST-MACHINE 宿主机械设定（2026-12-28 实测）

## 结论先行
这台机械是 KVM 里的 4 核 x86_64 虚拟机，名义 8GB、Balloon 回收后真内存约1.7GB。
突破口不在硬抢内存，在：直跑层、mem-path 落盘（btrfs zstd 压缩加持）、zswap 冷页压缩、
AVX-512/AVX2 原生指令、bwrap/userns 隔离、PSI 感知调度。隔离边界不碰。

## CPU
- 4 vCPU，AMD EPYC 9D64（family25 model160），1 线程/核，L3 16MiB，NUMA 单节点
- 指令集：AVX2、AVX-512F/DQ/CD/BW/VL/VBMI/VNNI/BF16、AES、SHA-NI、VAES、GFNI
  → 原生 .so/翻译层/压缩可吃宽向量；TCG guest 看不到这些，直跑层独享
- hypervisor=KVM 但无 vmx/svm flag、无 /dev/kvm → 嵌套虚拟化关死，TCG 是唯一 VM 路
- 无 cpufreq 接口，频率宿主侧管；sched_autogroup=1
- PSI 可读：/proc/pressure/{cpu,memory,io} → 调度可按压力而非只看 avail

## 内存
- MemTotal 8.0GB，Balloon 本轮 5.1GB（历史 4.9–6.4GB 波动），avail 本轮 1.72GB
- swappiness=1（极低，内核几乎不主动换出匿名页）→ zswap 收益靠自然回收，别指望主动 pageout
- Swap 1GB /dev/loop0 + zswap 压缩（历史 144MB 冷页占 42MB 池，约3.4x）
- overcommit=0 启发式，min_free=67MB，dirty_ratio=20/10
- THP=madvise：实测 madvise HUGEPAGE 64MB 后 AnonHugePages=0（Balloon 压力下不给大页），
  THP 路基本死，别再投入
- mlock 上限 8MB，cgroup v2 在根、无 memory/cpu/pids 限额文件（无控制器委托）
- pmem0 4.4GB 系统镜像只读 DAX，不可用

## 文件系统
- home = btrfs 150G，**compress-force=zstd:3**、noatime、ssd、discard=async
  → mem-path 落盘文件自动压缩，冷 guest 页落盘成本更低，这是现成红利
  → 但 32MB 全零文件 st_blocks 仍 32MB（稀疏/压缩不反映在 blocks，勿用 du 判）
- reflink/clone 被禁（Operation not permitted，seccomp/权限）→ 快照复制不能靠 reflink
- 随机 4K 写 2000 次+fsync 0.099s，落盘随机写够快
- /tmp tmpfs 512M、/var/tmp tmpfs 2G、/dev/shm 800M：写之耗 RAM，mem-path/大缓存严禁放
- overlay 根 fsync=volatile

## 隔离/权限
- uid=0 但 cap 阉割：当前无 net_admin/sys_admin/ptrace，bounding 有 sys_admin 但
  no_new_privs=1 + seccomp 5 层过滤 → 提权路封死，不碰
- namespace 齐全，userns 可用（bwrap/unshare -Urn 已实证断网隔离）
- 无 /dev/kvm、binder、ashmem、dri → redroid/Waydroid/GPU 直通全死
- LSM：landlock,lockdown,yama,integrity,apparmor,bpf；memfd 可用

## 网络
- host0 /30 私网 + 默认网关，出口必须走代理（env proxy 全套，CA 会轮换需自愈）
- 直连 TCP 被拦截回横幅；apksim 靠回环 relay、simulator 靠 props+truststore 已打通
- 无 vsock 设备

## 工具
- 有：bwrap、unshare、nsenter、taskset、ionice、chrt、prlimit、systemd-run、Xvfb、gcc、clang
- 缺（系统层）：qemu、docker、podman、adb、java、sway/weston（项目 runtime 内有自备版）
- taskset/ionice/chrt 可用 → 引擎进程绑核/IO 优先级是未榨的合法招（chrt 实时需权限待测）

## 突破口清单（按性价比）
1. PSI 感知门禁：avail 之外加 memory.pressure，避免窗口误判
2. taskset 绑核：TCG 2 vCPU 绑 2 核、直跑绑另 2 核，减迁移抖动（待 A/B）
3. mem-path 吃 btrfs zstd：已自动生效，6G guest 冷页落盘更便宜
4. AVX-512 原生库：直跑层 .so 优先 x86_64 原生、翻译层吃宽向量
5. ionice 给落盘/转换降 IO 优先级，保交互
6. 已死勿重试：THP、reflink、主动 pageout、mlock、cgroup 限额、嵌套 KVM、binder

## 普罗米修斯深挖（2026-12-28 06:45，avail~620-640MB 离线轻探针）
证据 logs/prometheus-host-probe{,2}-20261228-064{5,6}.log
- **copy_file_range 红利**：16MB 随机数据复制 median 0.49ms vs read/write 24.67ms，
  **快约 50x**，hash 校验一致。reflink ioctl 被禁但 copy_file_range 走 btrfs
  clone/offload 通道。用途：AVD/快照/转换缓存/apksim-cache 克隆、mem-path
  文件复制，全部改走 copy_file_range，别 read/write 硬拷。
- **调度分级可用**：SCHED_BATCH、SCHED_IDLE 可设（后台转换/落盘降级让交互）；
  ionice idle(c3) 可用。证死：nice 负值、chrt FIFO、ionice RT 全 EPERM。
  Turbo 建议：交互引擎 OTHER+绑核，后台转换 BATCH+ionice idle。
- **io_uring 封死**：io_uring_disabled=0 但 setup syscall EPERM（seccomp 拦），
  别投入 io_uring 路线。landlock ABI 查询返回 8（沙箱可用，Shiraz 类路线受益），
  memfd 可用。
- **哈希硬件加速**：sha256 1321MB/s（SHA-NI）、blake2b 612MB/s。Turbo 内容缓存
  钥匙用 sha256 不心疼；大包校验/去重走 sha256。
- **zswap 现状**：Zswapped 189MB 冷页占 Zswap 池 55MB（约3.4x 持续），
  pswpin/out=0（还没真落 swap 盘，全在压缩池）。swappiness=1 下靠自然回收。
- Balloon 6.29GB 钉死本轮，balloon_deflate 历史仅 49k 页 vs inflate 1.62M 页，
  窗口靠服务重启/自然波动，不指望主动放气。
- fadvise SEQUENTIAL 预读有效（缓存态读 0.31ms）；大文件顺序读（镜像/转换缓存）
  加 POSIX_FADV_SEQUENTIAL/WILLNEED 预热。
