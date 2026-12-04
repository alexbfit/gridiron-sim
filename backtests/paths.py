"""Where everything in backtests/ lives. Every script starts by importing this file.

  REPO      the repo root (jobs/ is put on the import path, so scripts use the live builder code)
  FIELDS    backtests/fields   real contest standings that the live pipeline does not read
  CACHE     backtests/cache    working files of the replays (not in git; restore with `python backtests/cache.py unpack`)
  PACKED    backtests/packed   the saved copy of the cache (in git)

Set BT_CACHE to keep the working files somewhere else.
"""
import gzip, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FIELDS = os.path.join(HERE, "fields")
PACKED = os.path.join(HERE, "packed")
CACHE = os.environ.get("BT_CACHE") or os.path.join(HERE, "cache")

for _p in (os.path.join(REPO, "jobs"), os.path.join(HERE, "harness")):
    if _p not in sys.path: sys.path.insert(0, _p)


def cache(family):
    """Working folder of one test family (weekly, watchpool, lateswap, showdown/<date>), created if missing."""
    d = os.path.join(CACHE, *family.split("/"))
    os.makedirs(d, exist_ok=True)
    return d


def enter(family):
    """For scripts that read and write plain file names: make the family's working folder the current folder."""
    d = cache(family)
    os.chdir(d)
    return d


def field(name):
    """Path of a standings file in backtests/fields."""
    return os.path.join(FIELDS, *name.split("/"))


def opentext(path, encoding="utf-8-sig"):
    """Open a text file that may be gzipped."""
    return gzip.open(path, "rt", encoding=encoding, newline="") if str(path).endswith(".gz") else open(path, encoding=encoding, newline="")
