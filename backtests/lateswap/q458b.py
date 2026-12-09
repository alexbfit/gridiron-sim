import pickle, itertools, numpy as np, sys
rows = pickle.load(open(f"/home/user/q391_rows_{__import__('os').environ.get('SEED','7')}.pkl", "rb"))
T1 = np.mean([r["top1"] for r in rows if r["yr"] == 2024]); T01 = np.mean([r["top01"] for r in rows if r["yr"] == 2024])
print("T1 %.1f T01 %.1f" % (T1, T01))
def legal(pos):
    c = {p: pos.count(p) for p in ("QB", "RB", "WR", "TE", "DST")}
    return c["QB"] == 1 and c["DST"] == 1 and 2 <= c["RB"] <= 3 and 3 <= c["WR"] <= 4 and 1 <= c["TE"] <= 2 and c["RB"] + c["WR"] + c["TE"] == 7
ARMS = ["none", "mean", "k3", "pT1", "pT01", "oracleT1"]
out = {a: [] for a in ARMS}
for r in rows:
    P, D, act = r["P"], r["D"], r["act"]
    cache = {}
    for e in r["E"]:
        if e not in cache:
            lock = [i for i in e if not r["ismon"][i]]; k = len(e) - len(lock)
            S = sum(act[i] for i in lock); sal = sum(P[i]["salary"] for i in lock)
            res = {"none": S + sum(act[i] for i in e if r["ismon"][i])}
            if k == 0:
                for a in ARMS[1:]: res[a] = res["none"]
            else:
                cands = [i for i in r["monP"] if i not in lock]
                best = {a: (-1e9, None) for a in ARMS[1:]}
                lp = [P[i]["pos"] for i in lock]
                for comb in itertools.combinations(cands, k):
                    if sal + sum(P[i]["salary"] for i in comb) > 50000: continue
                    if not legal(lp + [P[i]["pos"] for i in comb]): continue
                    M = sum(D[i] for i in comb)
                    sc = {"mean": M.mean(), "k3": M.mean() + 3 * M.std(), "pT1": (S + M >= T1).mean() + 1e-6 * M.mean(),
                          "pT01": (S + M >= T01).mean() + 1e-6 * M.mean(), "oracleT1": (S + M >= r["top1"]).mean() + 1e-6 * M.mean()}
                    for a in sc:
                        if sc[a] > best[a][0]: best[a] = (sc[a], comb)
                for a in ARMS[1:]: res[a] = S + sum(act[i] for i in best[a][1])
            cache[e] = (res, k)
        res, k = cache[e]
        for a in ARMS: out[a].append((r["yr"], r["cid"], res[a], res[a] >= r["top1"], res[a] >= r["top01"], (r["pts"] > res[a]).sum() + 1, k))
    print(r["date"], " ".join("%s %.1f" % (a, np.mean([x[2] for x in out[a] if x[1] == r["cid"]])) for a in ARMS), file=sys.stderr, flush=True)
pickle.dump(out, open(f"/home/user/q391_out_{__import__('os').environ.get('SEED','7')}.pkl", "wb"))
for yrs in ((2024,), (2025, 2026), (2025,), (2026,)):
    print(yrs)
    for a in ARMS:
        x = [o for o in out[a] if o[0] in yrs]
        print("  %-9s pts %.2f top1 %.3f top01 %.3f  best-rank mean %.0f  win %d" % (a, np.mean([o[2] for o in x]), np.mean([o[3] for o in x]) * 20, np.mean([o[4] for o in x]) * 20,
              np.mean([min(o[5] for o in x if o[1] == c) for c in {o[1] for o in x}]), sum(o[5] == 1 for o in x)))
