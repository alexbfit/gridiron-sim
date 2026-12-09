"""Q379: Showdown room selection on the 53 real 2024 contests (q240 dumps, near97 u2, halves a+b): ROI per room by room type, field size and top-prize share; ex-1st ROI. Run from backtests/sabersim."""
import sys, os; sys.path.insert(0, os.getcwd())
import pickle, csv, numpy as np, pandas as pd, sdload
IX = {r["contest_id"]: r for r in csv.DictReader(open("/home/user/lb/contests_index.csv"))}
rows = []
for h in "ab":
    D = pickle.load(open(f"{sdload.CACHE}/q240_ours+{h}.pkl", "rb"))
    for n in (150, 20):
        for x in D[f"{n} base u2"]:
            r = IX[str(x["cid"])]
            if r["max_per_user"] != str(n): continue
            fee = float(r["entry_fee"]); pay = np.asarray(x["pay"]); pz = np.asarray(x["pz"]) / fee; ab = np.asarray(x["above"])
            rows.append(dict(h=h, n=n, cid=x["cid"], NF=x["NF"], top=pay[0] / pay.sum(), ret=pz.sum(), ex1=pz[ab > 0].sum(), cost=n, w1=int((ab == 0).sum())))
df = pd.DataFrame(rows)
for n, g in df.groupby("n"):
    g = g.copy(); g["sz"] = pd.qcut(g.NF, 3, labels=["small", "mid", "big"]); g["tp"] = pd.qcut(g.top, 2, labels=["flat", "top-heavy"])
    print(f"\n== {n}-max rooms: {g.cid.nunique()} rooms, ROI {g.ret.sum()/g.cost.sum()-1:+.1%}, ex-1st {g.ex1.sum()/g.cost.sum()-1:+.1%}, 1sts {g.w1.sum()} (over 2 halves)")
    for col in ("sz", "tp"):
        for k, q in g.groupby(col, observed=True):
            rr = q.groupby("cid").apply(lambda z: z.ret.sum() / z.cost.sum() - 1)
            print(f"  {col} {k:9} rooms {q.cid.nunique():2d} entries {int(q.NF.min())}-{int(q.NF.max())} ROI {q.ret.sum()/q.cost.sum()-1:+.1%} ex-1st {q.ex1.sum()/q.cost.sum()-1:+.1%} 1sts {q.w1.sum()} median room {rr.median():+.0%} P(room>0) {(rr>0).mean():.2f}")
