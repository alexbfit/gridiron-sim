"""T3-176 setup: 2024-25 hold-out for the multi-sim union (UN1). Labs with three independent 2k draw sets on the same ladders:
a1 = the lab's own 'avg' draws, a2/a3 = draws/t375 ss2/ss3 rescaled per player to the avg mean (same joint law, independent re-draws)."""
import glob, os, pickle, numpy as np
for f in sorted(glob.glob("/home/user/t375labs/lab_*.pkl")):
    cid = os.path.basename(f)[4:-4]; l = pickle.load(open(f, "rb")); d = np.load(f"/home/user/draws/t375/draws_{cid}.npz", allow_pickle=True); col = {str(k): j for j, k in enumerate(d["ids"])}; X = {}
    for i in l["X"]:
        a = np.asarray(l["X"][i]["avg"], np.float32); X[i] = {"a1": a}; j = col.get(str(i))
        for k in ("ss2", "ss3"):
            if j is None: X[i]["a" + k[-1]] = a; continue
            x = d[k][:, j].astype(np.float32); X[i]["a" + k[-1]] = x * (float(a.mean()) / max(float(x.mean()), 1e-6)) if x.mean() > 0 else a
    P = {i: dict(p, proj=p.get("proj")) for i, p in l["P"].items()}
    pickle.dump(dict(X=X, P=P, date=l["date"], pts=l["pts"], kind="labu"), open(f"/home/user/labu/lab_{cid}.pkl", "wb"))
print("done")
