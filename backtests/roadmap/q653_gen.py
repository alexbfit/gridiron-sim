"""Q653 pools: Sun-Mon boom lift .2 (genlab_x meth ...L). 2024-25 q400 Sun-Mon labs (avg vs avgL) + 2026 Sun-Mon labs (pp vs ppL), seeds 7/11."""
import os, glob, pickle
from multiprocessing import Pool
import genlab_x as g
J = []
for f in sorted(glob.glob("/home/user/labx/lab_*.pkl")):
    l = pickle.load(open(f, "rb")); W = int(os.path.basename(f)[4:-4])
    if l.get("kind") == "Sun-Mon 2026": meths = ("pp", "ppL")
    elif l.get("q400") and "Sun-Mon" in l["kind"] and os.path.exists(f"/home/user/q516/draws_sm/draws_{l['cid']}.npz"): meths = ("avg", "avgL")
    else: continue
    J += [(W, s, 400, m) for m in meths for s in (7, 11)]
if __name__ == "__main__":
    print(len(J), "jobs", flush=True)
    with Pool(4) as p: list(p.imap_unordered(g.gen, J))
