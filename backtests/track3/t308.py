"""T3-08 Showdown audit (queue Q05 favored captain, Q06 captain position by total, Q07 pass-game bring-back, Q08 DST,
Q09 team split by spread) on the 107-game synthetic set (synth13 salary map: ladder by projection). Spread / total are
proxied by the two teams' summed projections (top-20 players). Groups: the optimum lineup (actual), the 10 best actual
lineups, and near97 u1's 150 picks (the live Showdown rule)."""
import os, sys, pickle, collections, json
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(H), "showdown")); sys.path.insert(0, os.path.dirname(H))
import paths  # noqa
import numpy as np
import replay
from select_lab import pick
from synth import LADDER
rows = []
for W in (3, 4, 5, 6, 7, 8, 9, 10, 11, 12):
    b = pickle.load(open(os.path.join(paths.cache("weekly"), f"pool_{W}_7.pkl"), "rb")); P, M = b["players"], b["matrix"]
    games = collections.defaultdict(list)
    for i in M:
        p = P[i]
        if p.get("act") is None or (p.get("status") or "").upper() in ("O", "OUT", "IR") or p["proj"] < 1.0: continue
        games[p["game"]].append(i)
    for g, ids in sorted(games.items()):
        ids = sorted(ids, key=lambda i: -P[i]["proj"])[:20]; pls = [P[i] for i in ids]
        teams = sorted({p["team"] for p in pls})
        if len(teams) < 2: continue
        order = sorted(range(len(pls)), key=lambda k: (-pls[k]["proj"], -float(pls[k]["salary"]))); so = {k: LADDER[min(r, 19)] for r, k in enumerate(order)}
        pl = [dict(name=p["name"], pos=p["pos"], team=p["team"], sal=so[k], csal=int(1.5 * so[k]), proj=float(p["proj"])) for k, p in enumerate(pls)]
        L, sal = replay.enumerate_lineups(pl, 0); keep = sal >= min(42000, sal.max() - 8000); L, sal = L[keep], sal[keep]
        mu = np.array([p["proj"] for p in pl], np.float32); act = np.array([p["act"] for p in pls], np.float32)
        z = dict(L=L, sal=sal, mean=1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)); A = 1.5 * act[L[:, 0]] + act[L[:, 1:]].sum(1)
        X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1); S = X.shape[0]; best = np.full(S, -1e9, np.float32)
        for a in range(0, len(L), 8000): best = np.maximum(best, replay.lscores(X, L[a:a + 8000]).max(1))
        near = np.concatenate([(replay.lscores(X, L[a:a + 8000]) >= .97 * best[:, None]).sum(0) for a in range(0, len(L), 8000)])
        picks = pick(np.lexsort((-z["mean"], -near)), z, None, 150, min_uniq=1)
        tp = {t: sum(p["proj"] for p in pls if p["team"] == t) for t in teams}; fav = max(tp, key=tp.get)
        pos = np.array([p["pos"] for p in pls]); team = np.array([p["team"] for p in pls])
        def desc(j):
            l = L[j]; c = l[0]; ct = team[c]; n_ct = int((team[l] == ct).sum())
            pg = pos[c] in ("QB", "WR", "TE"); opp_pg = any(team[k] != ct and pos[k] in ("QB", "WR", "TE") for k in l[1:])
            return dict(cfav=ct == fav, cpos=pos[c], dst=bool((pos[l] == "DST").any()), pgbb=(not pg) or opp_pg,
                        split=max(n_ct, 6 - n_ct), favheavy=int((team[l] == fav).sum()) >= 4)
        top10 = np.argsort(-A)[:10]
        rows.append(dict(game=g, wk=W, total=sum(tp.values()), spread=abs(tp[teams[0]] - tp[teams[1]]), opt=desc(int(np.argmax(A))),
                         top10=[desc(int(j)) for j in top10], ours=[desc(int(j)) for j in picks]))
    print(W, len(rows), flush=True)
pickle.dump(rows, open(os.path.join(paths.cache("showdown"), "t308.pkl"), "wb"))
tot = np.array([r["total"] for r in rows]); spr = np.array([r["spread"] for r in rows]); tb = np.quantile(tot, [1 / 3, 2 / 3]); sb = np.quantile(spr, [1 / 3, 2 / 3])
def share(grp, key, val=True, sel=None):
    v = []
    for k, r in enumerate(rows):
        if sel is not None and not sel[k]: continue
        d = [r["opt"]] if grp == "opt" else r[grp]
        v += [x[key] == val for x in d]
    return round(100 * np.mean(v), 1)
print("games", len(rows))
for key, val in (("cfav", True), ("dst", True), ("pgbb", True), ("favheavy", True)):
    print(key, {g: share(g, key, val) for g in ("opt", "top10", "ours")})
for lab, sel in (("low total", tot <= tb[0]), ("mid total", (tot > tb[0]) & (tot <= tb[1])), ("high total", tot > tb[1])):
    print(lab, {g: {p: share(g, "cpos", p, sel) for p in ("QB", "RB", "WR", "TE", "DST")} for g in ("opt", "top10", "ours")})
for lab, sel in (("close", spr <= sb[0]), ("mid spread", (spr > sb[0]) & (spr <= sb[1])), ("lopsided", spr > sb[1])):
    print(lab, {g: {f"{s}-{6-s}": share(g, "split", s, sel) for s in (3, 4, 5)} for g in ("opt", "top10", "ours")}, "favheavy", {g: share(g, "favheavy", True, sel) for g in ("opt", "top10", "ours")})
