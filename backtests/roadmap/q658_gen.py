"""Q658 pools: 24 PA lab slates, props weight .55/.85/1.0 with live boom lift .2 (pw<w>L), seeds 7/11, u3t1."""
import os, sys
os.environ.setdefault("MINU", "3"); os.environ.setdefault("MAXTE", "1")
from multiprocessing import Pool
import genlab_orc as g
from q623 import LABS
W = [int(os.path.basename(f)[4:-4]) for f in LABS]
J = [(w, s, 400, f"pw{p}L") for s in (7, 11) for p in ("0.85", "1.0", "0.55") for w in W]
if __name__ == "__main__":
    print(len(J), "jobs", flush=True)
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as p: list(p.imap_unordered(g.gen, J))
