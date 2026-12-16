import os, glob, pickle
from multiprocessing import Pool
import genlab_x as g
J = [(os.path.basename(f)[4:-4], s, 400, "pp") for s in (7, 11) for f in sorted(glob.glob("/home/user/labx/lab_*.pkl")) if os.path.exists(f"/home/user/q640/draws/draws_{os.path.basename(f)[4:-4]}.npz")]
if __name__ == "__main__":
    print(len(J), "jobs", flush=True)
    with Pool(5) as p: list(p.imap_unordered(g.gen, J))
