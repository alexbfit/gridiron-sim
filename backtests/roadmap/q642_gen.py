import os, glob, pickle, sys
from multiprocessing import Pool
import genlab_x as g
C = [os.path.basename(f)[6:-4] for f in glob.glob("/home/user/q642/draws/draws_*.npz")]
J = [(c, s, 400, m) for m in ("pp", "ppw") for s in (7, 11) for c in sorted(C)]
if __name__ == "__main__":
    print(len(J), "jobs", flush=True)
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 3) as p: list(p.imap_unordered(g.gen, J))
