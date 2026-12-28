#!/usr/bin/env python3
"""Resolve probeapp compile dependency closure from official Maven repos.

Seeds are the play-services artifacts the probe uses directly. POMs are
fetched from dl.google.com (Google Maven) / Maven Central, the highest
version per artifact wins, AAR/JAR files are SHA-1 verified against the
repo .sha1, and classes.jar is extracted into libs/ for build.sh's d8.
2026-12-27: added after gms-availability/signin died with
NoClassDefFoundError (androidx Fragment / AuthProxy) because only the
direct AARs were packaged, not their transitive closure.
"""
import hashlib, io, os, re, sys, urllib.request, zipfile
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.abspath(__file__))
DL, LIBS = os.path.join(ROOT, "dl"), os.path.join(ROOT, "libs")
SEEDS = [
    ("com.google.android.gms", "play-services-auth", "21.4.0"),
    ("com.google.android.gms", "play-services-base", "18.5.0"),
    ("com.google.android.gms", "play-services-location", "21.3.0"),
    ("com.google.android.gms", "play-services-maps", "19.2.0"),
    ("com.google.android.gms", "play-services-tasks", "18.2.0"),
]
GOOGLE = "https://dl.google.com/dl/android/maven2"
CENTRAL = "https://repo.maven.apache.org/maven2"
NS = "{http://maven.apache.org/POM/4.0.0}"

def repo_for(group):
    return GOOGLE if group.startswith(("com.google.", "androidx.", "com.android.")) else CENTRAL

def url_for(group, art, ver, ext):
    return f"{repo_for(group)}/{group.replace('.', '/')}/{art}/{ver}/{art}-{ver}.{ext}"

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "peter-probe-deps/1"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        # e.g. com.google.guava:listenablefuture lives on Central, not Google Maven
        if e.code == 404 and url.startswith(GOOGLE):
            return fetch(CENTRAL + url[len(GOOGLE):])
        raise

def vkey(v):
    return tuple(int(x) if x.isdigit() else x for x in re.split(r"[.\-]", v))

def pom_deps(group, art, ver):
    root = ET.fromstring(fetch(url_for(group, art, ver, "pom")))
    props = {}
    pel = root.find(f"{NS}properties")
    if pel is not None:
        for c in pel:
            props[c.tag.replace(NS, "")] = c.text or ""
    out = []
    for d in root.findall(f"{NS}dependencies/{NS}dependency"):
        def txt(name):
            e = d.find(f"{NS}{name}")
            return (e.text or "").strip() if e is not None else ""
        g, a, v, scope, typ = txt("groupId"), txt("artifactId"), txt("version"), txt("scope"), txt("type") or "jar"
        if scope in ("test", "provided", "system") or not v:
            continue
        v = re.sub(r"\$\{([^}]+)\}", lambda m: props.get(m.group(1), m.group(0)), v)
        m = re.fullmatch(r"\[([0-9][^,\]]*)\]", v)  # exact range [2.5.1]
        if m:
            v = m.group(1)
        if "${" in v or v.startswith("["):
            print(f"SKIP unresolved {g}:{a}:{v}")
            continue
        out.append((g, a, v, typ))
    return out

def main():
    os.makedirs(DL, exist_ok=True); os.makedirs(LIBS, exist_ok=True)
    chosen = {}   # (g,a) -> (ver, type)
    queue = [(g, a, v, "aar") for g, a, v in SEEDS]
    seen_pom = set()
    while queue:
        g, a, v, typ = queue.pop()
        cur = chosen.get((g, a))
        if cur and vkey(cur[0]) >= vkey(v):
            continue
        chosen[(g, a)] = (v, typ)
        if (g, a, v) in seen_pom:
            continue
        seen_pom.add((g, a, v))
        try:
            deps = pom_deps(g, a, v)
        except Exception as e:
            print(f"POM-FAIL {g}:{a}:{v} {e}"); continue
        print(f"POM {g}:{a}:{v} deps={len(deps)}")
        queue.extend(deps)
    print(f"closure: {len(chosen)} artifacts")
    keep = set()
    for (g, a), (v, typ) in sorted(chosen.items()):
        ext = "aar" if typ == "aar" else "jar"
        fname = f"{a}-{v}.{ext}"
        path = os.path.join(DL, fname)
        if not os.path.exists(path):
            data = fetch(url_for(g, a, v, ext))
            try:
                want = fetch(url_for(g, a, v, ext + ".sha1")).decode().split()[0].lower()
                got = hashlib.sha1(data).hexdigest()
                assert got == want, f"sha1 mismatch {fname} {got} != {want}"
                print(f"DL+SHA1-OK {fname} {len(data)}B")
            except urllib.error.HTTPError:
                print(f"DL (no sha1 served) {fname} {len(data)}B")
            with open(path, "wb") as f:
                f.write(data)
        jar_name = f"{a}-{v}.jar"
        keep.add(jar_name)
        jar_path = os.path.join(LIBS, jar_name)
        if ext == "jar":
            if os.path.abspath(path) != os.path.abspath(jar_path):
                with open(path, "rb") as s, open(jar_path, "wb") as d:
                    d.write(s.read())
        else:
            with zipfile.ZipFile(path) as z:
                names = [n for n in z.namelist()
                         if n == "classes.jar" or (n.startswith("libs/") and n.endswith(".jar"))]
                assert names, f"no classes.jar in {fname}"
                with open(jar_path, "wb") as d:
                    d.write(z.read("classes.jar"))
                for extra in names[1:]:
                    en = f"{a}-{v}-{os.path.basename(extra)}"
                    keep.add(en)
                    with open(os.path.join(LIBS, en), "wb") as d:
                        d.write(z.read(extra))
        print(f"LIB {jar_name} {os.path.getsize(jar_path)}B")
    for old in sorted(os.listdir(LIBS)):
        if old.endswith(".jar") and old not in keep:
            os.remove(os.path.join(LIBS, old))
            print(f"PRUNE superseded {old}")
    # verify the two classes that were missing at runtime are now present
    all_classes = set()
    for j in keep:
        with zipfile.ZipFile(os.path.join(LIBS, j)) as z:
            all_classes.update(z.namelist())
    for need in ("androidx/fragment/app/Fragment.class",
                 "com/google/android/gms/auth/api/AuthProxy.class",
                 "androidx/activity/result/ActivityResultLauncher.class"):
        print(f"CHECK {need} {'OK' if need in all_classes else 'MISSING'}")
    print(f"total classes entries: {len(all_classes)}")

if __name__ == "__main__":
    main()
