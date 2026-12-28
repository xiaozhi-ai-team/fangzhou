#!/usr/bin/env python3
"""10G等效分层轻探针: 10GiB稀疏mmap文件后端,只触<=48MB热集。
安全阈值: avail<250MB或PSI some avg10>5 直接拒绝; 探针文件跑后删除。
证明的是地址空间/落盘分层可行, 不是10G真RAM常驻。"""
import mmap, os, resource, sys, time, hashlib
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH=os.path.join(ROOT,"state","mem10g-probe.bin")
SIZE=10*1024**3; HOT_PAGES=8192  # 32MB scattered hot set
def meminfo():
 d={}
 for l in open("/proc/meminfo"):
  k,v=l.split(":"); d[k]=int(v.split()[0])//1024
 return d
def psi():
 for l in open("/proc/pressure/memory"):
  if l.startswith("some"): return float(l.split("avg10=")[1].split()[0])
 return 0.0
def rss(): return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024
m0=meminfo(); p0=psi()
print(f"avail={m0['MemAvailable']}MB balloon={m0.get('Balloon',0)}MB zswap_pool={m0.get('Zswap',0)}MB zswapped={m0.get('Zswapped',0)}MB ratio={m0.get('Zswapped',0)/max(1,m0.get('Zswap',1)):.2f}x psi_some_avg10={p0}")
if m0['MemAvailable']<250 or p0>5:
 print("REFUSE: below safe threshold (avail>=250MB and PSI<=5 required)"); sys.exit(125)
os.makedirs(os.path.dirname(PATH),exist_ok=True)
t=time.time()
try:
 with open(PATH,"wb") as f: f.truncate(SIZE)
 fd=os.open(PATH,os.O_RDWR)
 mm=mmap.mmap(fd,SIZE,access=mmap.ACCESS_WRITE)
 # hot set: 8192 pages strided across full 10GiB (GTA-style streaming window)
 stride=SIZE//HOT_PAGES
 for i in range(HOT_PAGES):
  off=i*stride; mm[off:off+64]=hashlib.sha256(str(i).encode()).digest()*2
 mm.flush()
 ok=all(mm[i*stride:i*stride+32]==hashlib.sha256(str(i).encode()).digest() for i in (0,1,4096,HOT_PAGES-1))
 st=os.stat(PATH); m1=meminfo()
 print(f"virtual={SIZE//1024**3}GiB hot_touched={HOT_PAGES*4//1024}MB verify={ok} elapsed={time.time()-t:.2f}s")
 print(f"file_apparent={st.st_size//1024**2}MB file_blocks={st.st_blocks*512//1024**2}MB rss_peak={rss()}MB avail_after={m1['MemAvailable']}MB avail_delta={m1['MemAvailable']-m0['MemAvailable']}MB")
 mm.close(); os.close(fd)
finally:
 if os.path.exists(PATH): os.unlink(PATH); print("probe file removed")
print("PASS" if ok else "FAIL")
