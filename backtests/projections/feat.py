import pandas as pd, numpy as np, sys; sys.path.insert(0, "/home/user/work"); from ladder import feats
from multiprocessing import Pool
M = pd.read_pickle("/home/user/work/pw.pkl")
def f(r): return feats(r[0], r[1], r[2])
with Pool(8) as p: F = p.map(f, list(zip(M.lines, M.td, M.ladders)), chunksize=50)
F = pd.DataFrame(F, index=M.index); M = pd.concat([M, F], axis=1); M.to_pickle("/home/user/work/pwf.pkl"); print(F.notna().mean().round(3)); print(F.describe().T.round(2))
