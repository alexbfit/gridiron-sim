"""Q694 structure: per room class, places paying $1K/$10K/$100K+ and the chance per Sunday that at least one of our distinct lineups lands there,
if each entry beats the field rate by E (E 1 = field, E 2 ~ our measured top-0.1% rate). Copies share a finish, so t3x4+8 counts 11 distinct."""
import pandas as pd, numpy as np
D = pd.read_pickle("/mnt/project-files/research/q694/q694.pkl"); ent = D.k.sum()
print(f"per-entry top-0.1% rate {100 * D.t01.sum() / ent:.3f}% (field 0.1%), top-1% {100 * D.top1.sum() / ent:.2f}% (field 1%)")
rows = []
for (fee, mpu), g in D.groupby(["fee", "mpu"]):
    pl = {t: [] for t in (1e3, 1e4, 1e5)}
    for c in g.cid.unique():
        pay = np.load(f"/home/user/q694/b/{c}.npz")["pay"]; N = len(pay)
        for t in pl: pl[t].append(((pay >= t).sum(), N))
    k = g.k.median(); dist = 11 if k == 20 else k
    r = dict(fee=fee, mpu=mpu, k=k, cost=g.cost.mean(), N=np.median([n for _, n in pl[1e3]]), rtn_xbest=None)
    for t, nm in ((1e3, "1k"), (1e4, "10k"), (1e5, "100k")):
        sh = np.mean([p / n for p, n in pl[t]]); r["places_" + nm] = np.median([p for p, _ in pl[t]])
        for E in (1.0, 2.0): r[f"P{nm}_E{E:g}"] = 1 - (1 - min(1, E * sh)) ** dist
    rows.append(r)
T = pd.DataFrame(rows).drop(columns="rtn_xbest"); pd.set_option("display.width", 250); print(T.round(4).to_string(index=False))
T.to_csv("/mnt/project-files/research/q694/q694_structure.csv", index=False)
