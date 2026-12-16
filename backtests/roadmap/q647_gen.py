"""Q647 pools: 24 PA lab slates (q623.LABS), orc0 control seed 11 + boom-lift .2 arm (orc0L) seeds 7/11, u3t1 (env MINU=3 MAXTE=1)."""
import os, sys
os.environ.setdefault("MINU", "3"); os.environ.setdefault("MAXTE", "1")
from multiprocessing import Pool
import genlab_orc as g
from q623 import LABS
W = [int(os.path.basename(f)[4:-4]) for f in LABS]
J = [(w, 11, 400, "orc0") for w in W] + [(w, s, 400, "orc0L") for s in (7, 11) for w in W]
if __name__ == "__main__":
    print(len(J), "jobs", flush=True)
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as p: list(p.imap_unordered(g.gen, J))
