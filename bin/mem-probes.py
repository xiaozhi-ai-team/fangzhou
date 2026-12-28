#!/usr/bin/env python3
"""换套路内存探针: 压缩/mmap/userfaultfd/mergeable/分时/预热, 小内存顺序实测"""
import ctypes, os, time, zlib, subprocess, mmap, gc, json, sys
libc=ctypes.CDLL("libc.so.6",use_errno=True)
def avail():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable"): return int(l.split()[1])//1024
def rss():
    for l in open("/proc/self/status"):
        if l.startswith("VmRSS"): return int(l.split()[1])//1024
R={}
#1 用户态压缩: 真实dex/jar样本
samples=[]
for root,_,fs in os.walk("runtime/linux-apk/robolectric-deps"):
    for f in fs:
        if f.endswith(".jar"): samples.append(os.path.join(root,f))
samples=sorted(samples,key=lambda p:-os.path.getsize(p))[:2]
for p in samples:
    data=open(p,"rb").read(32*1024*1024)
    t=time.time(); c=zlib.compress(data,1); dt=time.time()-t
    t=time.time(); d=zlib.decompress(c); dt2=time.time()-t
    R[f"compress:{os.path.basename(p)}"]={"in_mb":round(len(data)/1048576,1),"out_mb":round(len(c)/1048576,1),"ratio":round(len(c)/len(data),3),"comp_s":round(dt,2),"decomp_s":round(dt2,2)}
    del data,c,d; gc.collect()
# zstd CLI on same head
if samples:
    t=time.time(); out=subprocess.run(["zstd","-1","-c","--no-check"],stdin=open(samples[0],"rb"),stdout=subprocess.PIPE); R["zstd_cli_jar"]={"out_mb":round(len(out.stdout)/1048576,1),"s":round(time.time()-t,2)}
#2 mmap文件后端 + madvise
path="/tmp/peter-memprobe.bin"; SZ=128*1024*1024
with open(path,"wb") as f: f.truncate(SZ)
a0=avail(); r0=rss()
f=open(path,"r+b"); mm=mmap.mmap(f.fileno(),SZ,access=mmap.ACCESS_WRITE)
for i in range(0,SZ,4096): mm[i]=1
R["mmap_file_128mb"]={"avail_delta":avail()-a0,"rss_delta":rss()-r0}
libc.madvise(ctypes.c_void_p(ctypes.addressof(ctypes.create_string_buffer(1))),0,0) # placeholder no-op check symbol
# real madvise via ctypes on mmap address: use ctypes from buffer
buf=(ctypes.c_char*SZ).from_buffer(mm); addr=ctypes.addressof(buf)
MADV_DONTNEED=4; MADV_MERGEABLE=12; MADV_RANDOM=1; MADV_WILLNEED=3
rc=libc.madvise(ctypes.c_void_p(addr),ctypes.c_size_t(SZ),MADV_DONTNEED)
R["madvise_dontneed"]={"rc":rc,"errno":ctypes.get_errno(),"rss_delta_after":rss()-r0,"avail_delta_after":avail()-a0}
del buf; mm.close(); f.close(); os.unlink(path); gc.collect()
#3 userfaultfd syscall 323
fd=libc.syscall(323,0); R["userfaultfd"]={"fd":fd,"errno":ctypes.get_errno()}
if fd>=0: os.close(fd)
#4 mergeable anon
SZ2=64*1024*1024
ptr=libc.mmap(None,SZ2,3,0x22,-1,0)  # RW, PRIVATE|ANON
libc.mmap.restype=ctypes.c_void_p
ptr=libc.mmap(None,SZ2,3,0x22,-1,0)
if ptr and ptr!=-1:
    ctypes.memset(ptr,0x41,SZ2)
    rc=libc.madvise(ctypes.c_void_p(ptr),ctypes.c_size_t(SZ2),MADV_MERGEABLE)
    ksm=open("/sys/kernel/mm/ksm/run").read().strip() if os.path.exists("/sys/kernel/mm/ksm/run") else "?"
    shared=None
    try: shared=open("/sys/kernel/mm/ksm/pages_shared").read().strip()
    except Exception as e: shared=str(e)
    R["madvise_mergeable_64mb"]={"rc":rc,"errno":ctypes.get_errno(),"ksm_run":ksm,"pages_shared":shared}
    libc.munmap(ctypes.c_void_p(ptr),ctypes.c_size_t(SZ2))
#5 分时复用: 转换缓存体积
for d in ["runtime/linux-apk/robolectric-deps","runtime/linux-apk/robolectric-nativeruntime-assets"]:
    tot=sum(os.path.getsize(os.path.join(r,f)) for r,_,fs in os.walk(d) for f in fs)
    R[f"cache:{d}"]={"mb":round(tot/1048576)}
#6 预热: readahead/willneed timing cold-ish (page cache may be warm, honest note)
p=samples[0] if samples else path
t=time.time(); data=open(p,"rb").read(64*1024*1024); R["read64mb"]={"s":round(time.time()-t,3),"mb":round(len(data)/1048576)}
print(json.dumps(R,indent=1,ensure_ascii=False))
