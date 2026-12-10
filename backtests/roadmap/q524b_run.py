"""Q524b runner: genlab_orc jobs for the PA labs that have 10k draws only (orc0 control, orc0.1), seed 7. Skips finished pools; rerun after a restart."""
import os, glob, pickle, sys
os.environ.setdefault("MINU", "3"); os.environ.setdefault("MAXTE", "1")
import genlab_orc as g
from multiprocessing import Pool
labs = sorted(int(os.path.basename(f)[4:-4]) for f in glob.glob("/home/user/t375b/labs/lab_*.pkl") if os.path.exists(f"/home/user/q516/draws_b/draws_{os.path.basename(f)[4:-4]}.npz"))
meths = sys.argv[1].split(",") if len(sys.argv) > 1 else ["orc0", "orc0.1"]
jobs = [(W, 7, 400, m) for m in meths for W in labs]
print(len(labs), "labs", len(jobs), "jobs", flush=True)
with Pool(4) as p: list(p.imap_unordered(g.gen, jobs))
