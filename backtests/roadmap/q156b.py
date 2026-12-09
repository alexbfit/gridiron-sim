"""Q156b: Q156's calibration check with OUR live sim (pool_W_7 matrix, 2026 weeks 3-13) on the real 2026 Milly fields.
SS pids -> our DK ids by normalised name + team (DST by team). Entries with an unmatched player are dropped."""
import os, sys, re, pickle, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B); sys.path.insert(0, B + "/sabersim"); import paths, ssload  # noqa
C = paths.cache("weekly"); nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
ix = [r for r in ssload.index() if "Main" in r["slate_name"] and r["date"].startswith("2026-") and r["date"][5:7] >= "09"]
big = {}
for r in ix:
    if r["date"] not in big or int(r["entries"]) > int(big[r["date"]]["entries"]): big[r["date"]] = r
recs = []
for date, r in sorted(big.items()):
    W = (pd.Timestamp(date) - pd.Timestamp("2026-09-13")).days // 7 + 1; f = f"{C}/pool_{W}_7.pkl"
    if not os.path.exists(f): continue
    b = pickle.load(open(f, "rb")); P, M = b["players"], b["matrix"]
    key = {}
    for i, p in P.items():
        if i in M: key[("dst" + p["team"]) if p["pos"] == "DST" else (nm(p["name"]), p["team"])] = i
    z = ssload.field(r); pl = z["pl"]; ids = list(M); col = {i: j for j, i in enumerate(ids)}; X = np.stack([np.asarray(M[i], np.float32) for i in ids])
    mp = {}
    for u, p in enumerate(pl):
        k = ("dst" + p["team"]) if p["pos"].startswith("DST") else (nm(p["name"]), p["team"])
        if k in key: mp[u] = col[key[k]]
    rng = np.random.default_rng(W); R = z["P"]; pts = np.asarray(z["pts"]); s = rng.choice(len(R), min(len(R), 30000), replace=False); R, rp = R[s], pts[s]
    ok = np.array([all(int(u) in mp for u in row) for row in R]); R, rp = R[ok], rp[ok]; J = np.vectorize(lambda u: mp[int(u)])(R)
    S = sum(X[J[:, c]] for c in range(9)); bar = np.quantile(S, .999, axis=0); p_ = (S >= bar[None, :]).mean(1)
    top01 = np.sort(pts)[::-1][max(0, int(len(pts) * .001) - 1)]
    recs.append(pd.DataFrame(dict(W=W, p=p_, hit=rp >= top01))); print(date, "wk", W, "entries kept", len(R), f"({ok.mean():.0%})", "mean p", round(p_.mean(), 5), "hit", round(recs[-1].hit.mean(), 5), flush=True)
D = pd.concat(recs, ignore_index=True); D.to_pickle(f"{B}/roadmap/q156b.pkl")
D["pb"] = pd.cut(D.p, [-1, 0, .0005, .001, .002, .005, .01, 1], labels=["0", "<.05%", ".05-.1%", ".1-.2%", ".2-.5%", ".5-1%", "1%+"])
print(f"{D.W.nunique()} weeks, {len(D)} entries; sim {D.p.mean():.4%} vs real {D.hit.mean():.4%}")
print(D.groupby("pb", observed=True).agg(n=("p", "size"), sim=("p", "mean"), real=("hit", "mean")).assign(ratio=lambda t: t.real / t.sim).round(5).to_string())
