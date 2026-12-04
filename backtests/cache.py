"""Save and restore the replay working files.

  python backtests/cache.py pack      cache/ -> packed/   (run after a test, then commit packed/)
  python backtests/cache.py unpack    packed/ -> cache/   (run once in a fresh clone before any test)
  python backtests/cache.py list      what is saved, by family

Pickles, numpy files and anything over 1 MB are gzipped; small files are copied as they are. Logs, scratch folders and
the watch-pool family (its saved copy is data/pools/) are left out.
"""
import gzip, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

SKIP_DIRS = ("__pycache__", "zip")
SKIP_FAMILIES = ("watchpool",)
SKIP_EXT = (".log", ".html", ".pyc")
ALWAYS_GZIP = (".pkl", ".npy", ".npz")
BIG = 1_000_000


def _walk(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith("tmp"))
        for f in sorted(files):
            yield os.path.join(d, f)


def pack():
    n = size = 0
    for src in _walk(paths.CACHE):
        rel = os.path.relpath(src, paths.CACHE)
        if rel.split(os.sep)[0] in SKIP_FAMILIES or src.endswith(SKIP_EXT) or src.endswith(".gz"): continue
        zipped = src.endswith(ALWAYS_GZIP) or os.path.getsize(src) > BIG
        dst = os.path.join(paths.PACKED, rel + (".gz" if zipped else ""))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        data = open(src, "rb").read()
        if zipped: data = gzip.compress(data, 6, mtime=0)      # mtime=0: the same input always gives the same bytes
        if not (os.path.exists(dst) and open(dst, "rb").read() == data):
            open(dst, "wb").write(data)
        n += 1; size += len(data)
    print(f"packed {n} files, {size / 1e6:.1f} MB -> {paths.PACKED}")


def unpack(force=False):
    n = kept = 0
    for src in _walk(paths.PACKED):
        rel = os.path.relpath(src, paths.PACKED)
        if os.path.basename(src) == "README.md": continue
        zipped = src.endswith(".gz")
        dst = os.path.join(paths.CACHE, rel[:-3] if zipped else rel)
        if os.path.exists(dst) and not force: kept += 1; continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if zipped:
            with gzip.open(src, "rb") as a, open(dst, "wb") as b: shutil.copyfileobj(a, b)
        else: shutil.copyfile(src, dst)
        n += 1
    print(f"restored {n} files to {paths.CACHE}" + (f" ({kept} already there, left alone; --force to overwrite)" if kept else ""))


def listing():
    fam = {}
    for src in _walk(paths.PACKED):
        k = os.path.relpath(src, paths.PACKED).split(os.sep)[0]
        a = fam.setdefault(k, [0, 0]); a[0] += 1; a[1] += os.path.getsize(src)
    for k, (n, s) in sorted(fam.items()): print(f"{k:12} {n:4} files {s / 1e6:6.1f} MB")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    {"pack": pack, "unpack": lambda: unpack("--force" in sys.argv), "list": listing}[cmd]()
