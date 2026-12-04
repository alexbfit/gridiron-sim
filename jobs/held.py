"""Hold a file back until kickoff.

The game-day refresh commits what it builds to the repository, and the repository is public. Lineups built before the
first kickoff (the watch pool, the shadow build with its copy of the entered lineups) must not be readable there while
the contest is still open. So before kickoff those files are written sealed, as <name>.json.hold; the first run after
kickoff (the 3:20 PM refresh or the nightly run) opens them into the plain <name>.json and removes the sealed copy.

  python jobs/held.py release data/pools data/shadow      # open every sealed file whose kickoff has passed

The key is HOLD_KEY if set, else the service key the workflows already have. Without a key nothing can be sealed and
callers refuse to write (fail closed), and nothing can be opened (the sealed file just waits).

Format: b"GSHOLD1\\n" + one line of JSON (slate_key, built_at, not_before; readable without the key) + 16-byte nonce +
32-byte HMAC-SHA256 + the gzipped content XORed with a SHA-256 counter keystream. Standard library only.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path

MAGIC = b"GSHOLD1\n"
SUFFIX = ".hold"


def secret():
    return os.environ.get("HOLD_KEY") or os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or None


def _keys(key):
    k = hashlib.sha256(b"gridiron-hold-v1|" + key.encode()).digest()
    return hashlib.sha256(k + b"|enc").digest(), hashlib.sha256(k + b"|mac").digest()


def _xor(data, ke, nonce):
    stream = b"".join(hashlib.sha256(ke + nonce + i.to_bytes(8, "big")).digest() for i in range(len(data) // 32 + 1))[:len(data)]
    return (int.from_bytes(data, "big") ^ int.from_bytes(stream, "big")).to_bytes(len(data), "big") if data else b""


def seal(data, header, key):
    ke, km = _keys(key)
    head = json.dumps(header, separators=(",", ":"), sort_keys=True).encode() + b"\n"
    nonce = os.urandom(16)
    ct = _xor(gzip.compress(data), ke, nonce)
    return MAGIC + head + nonce + hmac.new(km, head + nonce + ct, hashlib.sha256).digest() + ct


def _split(blob):
    if not blob.startswith(MAGIC):
        raise ValueError("not a held file")
    head, rest = blob[len(MAGIC):].split(b"\n", 1)
    return head + b"\n", json.loads(head), rest[:16], rest[16:48], rest[48:]


def header(blob):
    return _split(blob)[1]


def unseal(blob, key):
    head, hdr, nonce, tag, ct = _split(blob)
    ke, km = _keys(key)
    if not hmac.compare_digest(tag, hmac.new(km, head + nonce + ct, hashlib.sha256).digest()):
        raise ValueError("wrong key or damaged file")
    return hdr, gzip.decompress(_xor(ct, ke, nonce))


def hold_path(path):
    return Path(str(path) + SUFFIX)


def write(path, data, slate_key, built_at, not_before, key=None):
    """Seal `data` (bytes) next to `path` and remove any plain copy. Raises RuntimeError without a key."""
    key = key or secret()
    if not key:
        raise RuntimeError("no key to hold the file with (HOLD_KEY or SUPABASE_SERVICE_ROLE_KEY)")
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    hold_path(path).write_bytes(seal(data, {"slate_key": slate_key, "built_at": built_at, "not_before": not_before}, key))
    if path.exists():
        path.unlink()
    return hold_path(path)


def built_at(path):
    """When the file at `path` (plain or held) was built, without needing the key; None if there is none or it is unreadable."""
    path = Path(path)
    try:
        if hold_path(path).exists():
            return dt.datetime.fromisoformat(header(hold_path(path).read_bytes())["built_at"])
        if path.exists():
            return dt.datetime.fromisoformat(json.load(open(path))["built_at"])
    except Exception:
        return None
    return None


def load(path, key=None):
    """The document at `path` whether plain or held (held needs the key); None if absent or unreadable."""
    path = Path(path)
    try:
        if hold_path(path).exists():
            key = key or secret()
            return json.loads(unseal(hold_path(path).read_bytes(), key)[1]) if key else None
        if path.exists():
            return json.load(open(path))
    except Exception:
        return None
    return None


def release(dirs, now=None, key=None, log=print):
    """Open every held file under `dirs` whose not_before has passed. Returns the plain paths written."""
    now = now or dt.datetime.now(dt.timezone.utc)
    key = key or secret()
    done = []
    for d in dirs:
        for hp in sorted(Path(d).glob("*" + SUFFIX)):
            try:
                blob = hp.read_bytes(); hdr = header(blob)
                nb = hdr.get("not_before")
                if not nb:
                    log(f"held {hp.name}: no kickoff time recorded - left sealed"); continue
                if dt.datetime.fromisoformat(nb) > now:
                    log(f"held {hp.name}: sealed until {nb}"); continue
                if not key:
                    log(f"held {hp.name}: no key in this run - left sealed"); continue
                _, data = unseal(blob, key)
                plain = Path(str(hp)[:-len(SUFFIX)])
                plain.write_bytes(data); hp.unlink(); done.append(plain)
                log(f"held {hp.name}: opened")
            except Exception as e:                       # never print the exception text
                log(f"held {hp.name}: could not be opened ({type(e).__name__}) - left sealed")
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("release"); r.add_argument("dirs", nargs="+")
    args = ap.parse_args(argv)
    release(args.dirs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
