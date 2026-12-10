"""STK2: which stack ranking picks the week's best QB stack? Single features + 2024-fit within-slate ridge, held out on 2025 and 2026."""
import numpy as np, pandas as pd
D = pd.read_pickle("/home/user/stk/stk1.pkl"); D["lown"] = -D.sown; D["p95m"] = D.p95 - D["mean"]
F = ["mean", "p95", "p99", "sd", "qbm", "imp", "tot", "spr", "sal", "sown", "lown", "p95m"]
def score(D, col):
    out = []
    for d, g in D.groupby("date"):
        o = g.sort_values(col, ascending=False); best = g.real.max(); rk = int((o.real.values == best).argmax()) + 1
        out.append(dict(tag=g.tag.iloc[0], top1=rk == 1, top3=rk <= 3, rank=rk, n=len(g), regret=best - o.real.iloc[0], top3best=best - o.real.iloc[:3].max(), sp=g[col].corr(g.real, method="spearman")))
    return pd.DataFrame(out)
def z(g): return (g - g.mean()) / (g.std() + 1e-9)
Z = D.copy()
for c in F: Z[c] = D.groupby("date")[c].transform(z)
Z["realz"] = D.groupby("date").real.transform(lambda x: x - x.mean())
res = {}
for c in F + ["rand"]:
    if c == "rand": D["rand"] = np.random.default_rng(0).random(len(D))
    res[c] = score(D, c)
for combo in (["mean", "imp"], ["p95", "imp"], ["mean", "tot"], ["mean", "imp", "sown"], ["mean", "p95m", "imp", "tot", "sown"], F[:-2]):
    tr = Z[Z.tag == "2024"]; Xt = tr[combo].values; lam = 5.0
    w = np.linalg.solve(Xt.T @ Xt + lam * np.eye(len(combo)), Xt.T @ tr.realz.values); nm = "fit:" + "+".join(combo)
    D[nm] = Z[combo].values @ w; res[nm] = score(D, nm); print(nm, dict(zip(combo, np.round(w, 2))))
rows = []
for k, s in res.items():
    for t, g in s.groupby("tag"): rows.append(dict(rule=k, tag=t, top1=g.top1.mean(), top3=g.top3.mean(), rank=g["rank"].mean(), regret=g.regret.mean(), sp=g.sp.mean()))
T = pd.DataFrame(rows); print(T.pivot(index="rule", columns="tag", values=["top1", "top3", "rank", "sp"]).round(2).to_string())
T.to_pickle("/home/user/stk/stk2.pkl")
