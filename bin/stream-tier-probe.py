#!/usr/bin/env python3
"""GTA式流式热冷分层探针: mmap文件后端+预取+冷页驱逐 vs 无预取.
世界=256MB文件(64块x4MB), 移动窗口热集5块, 预取前方3块, 驱逐后方冷块.
判据: RSS有界(~热集), 预取降访问延迟/缺页等待."""
import mmap, os, resource, time, json, sys
ROOT=os.path.expanduser("~/workspace/peter-android-vm")
WORLD=os.path.join(ROOT,"state/stream-world.bin")
CH=4*1024*1024; N=64
def rss(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024
def faults():
    r=resource.getrusage(resource.RUSAGE_SELF); return r.ru_minflt
def avail():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable"): return int(l.split()[1])//1024
def build():
    os.makedirs(os.path.dirname(WORLD),exist_ok=True)
    if os.path.exists(WORLD) and os.path.getsize(WORLD)==CH*N: return
    with open(WORLD,"wb") as f:
        for i in range(N):
            # 每块不同但可压缩: 64KB模式重复, btrfs zstd红利
            pat=bytes((i*7+j)%251 for j in range(65536))
            f.write(pat*64)
def run(prefetch):
    fd=os.open(WORLD,os.O_RDONLY)
    mm=mmap.mmap(fd,CH*N,access=mmap.ACCESS_READ)
    lat=[]; f0=faults(); t0=time.time(); cksum=0
    for pos in range(N):
        if prefetch:
            for k in range(pos+1,min(N,pos+4)):
                mm.madvise(mmap.MADV_WILLNEED,k*CH,CH)
        # 访问热窗口中心块: 全块求和抽样每页首字节(触发缺页)
        s=time.perf_counter()
        base=pos*CH
        for off in range(0,CH,4096): cksum+=mm[base+off]
        lat.append((time.perf_counter()-s)*1000)
        if pos>=3: mm.madvise(mmap.MADV_DONTNEED,(pos-3)*CH,CH)
    dt=time.time()-t0; mm.close(); os.close(fd)
    lat_s=sorted(lat)
    return dict(prefetch=prefetch,total_s=round(dt,3),median_ms=round(lat_s[len(lat)//2],2),
                p90_ms=round(lat_s[int(len(lat)*.9)],2),max_ms=round(max(lat),2),
                minflt=faults()-f0,peak_rss_mb=rss(),cksum=cksum)
if __name__=="__main__":
    build(); print(f"world {CH*N//1048576}MB avail={avail()}MB rss0={rss()}MB")
    # 冷缓存无法清(drop_caches只读): 第一跑偏冷, 第二跑偏热, 交替两轮取第二轮对比并如实标注
    res=[run(False),run(True),run(False),run(True)]
    for r in res: print(json.dumps(r))
    print(f"avail_end={avail()}MB")
    json.dump(res,open(os.path.join(ROOT,"logs/stream-tier-probe-20261228.json"),"w"),indent=1)
