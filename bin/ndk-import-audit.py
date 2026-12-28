import zipfile, subprocess, json, tempfile, os
from pathlib import Path
from collections import Counter, defaultdict
ROOT=Path.home()/"workspace/peter-android-vm"
SYS=ROOT/"runtime/translator-spike/bridge/0.4.9+digitalis.8d41ecf7/system/lib64/arm64"
def dynsyms(p, und):
    out=subprocess.run(["readelf","--dyn-syms","-W",str(p)],capture_output=True,text=True,timeout=20).stdout
    s=set()
    for l in out.splitlines():
        parts=l.split()
        if len(parts)>=8 and parts[0].rstrip(":").isdigit():
            name=parts[7].split("@")[0]
            if name and (parts[6]=="UND")==und: s.add(name)
    return s
def needed(p):
    out=subprocess.run(["readelf","-d",str(p)],capture_output=True,text=True,timeout=20).stdout
    return [l.split("[")[1].rstrip("]") for l in out.splitlines() if "(NEEDED)" in l and "[" in l]
GLIBC={"libc.so","libm.so","libdl.so","libpthread.so","librt.so","liblog.so"}
SHIMMED={"AndroidBitmap_getInfo","AndroidBitmap_lockPixels","AndroidBitmap_unlockPixels",
"ANativeWindow_fromSurface","ANativeWindow_lock","ANativeWindow_unlockAndPost",
"ANativeWindow_setBuffersGeometry","ANativeWindow_release"}
exports={}
def sys_exp(lib):
    if lib not in exports:
        p=SYS/lib
        exports[lib]=dynsyms(p,False) if p.exists() else set()
    return exports[lib]
apks=sorted((ROOT/"artifacts/external/batch").glob("*.apk"))+[ROOT/"artifacts/external/nerdcalci-4.9.8.apk"]
sym_counter=Counter(); sym_libs=defaultdict(set); per_apk={}
with tempfile.TemporaryDirectory() as td:
    for apk in apks:
        rows=[]
        with zipfile.ZipFile(apk) as z:
            libs=[n for n in z.namelist() if n.startswith("lib/arm64-v8a/") and n.endswith(".so")]
            for n in libs:
                dest=Path(td)/Path(n).name
                dest.write_bytes(z.read(n))
                und=dynsyms(dest,True); need=needed(dest)
                ndk={}
                for lib in need:
                    if lib in GLIBC: continue
                    imp=sorted(und & sys_exp(lib)) if sys_exp(lib) else []
                    if imp: ndk[lib]=imp
                    for s in imp:
                        sym_counter[(lib,s)]+=1; sym_libs[(lib,s)].add(f"{apk.name}:{Path(n).name}")
                if ndk: rows.append({"so":Path(n).name,"ndk_imports":ndk})
        per_apk[apk.name]={"arm64_libs":len(libs),"with_ndk":rows}
print(json.dumps(per_apk,indent=1,ensure_ascii=False))
print("=== SYMBOL FREQUENCY (lib, sym, count, shimmed?) ===")
for (lib,s),c in sym_counter.most_common():
    print(f"{c:3d} {lib} {s} {'SHIMMED' if s in SHIMMED else 'ZERO-STUB'} <- {sorted(sym_libs[(lib,s)])[:4]}")
