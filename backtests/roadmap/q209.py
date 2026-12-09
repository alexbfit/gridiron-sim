"""Q209 (roadmap, game theory): are real Showdown duplicates the top outputs of public optimizers? 53 real 2024 boards (sd2024).
Optimizer = SaberSim projection under DK rules (top 26 players by SS proj; dupes using anyone else count as misses). Arms: top-N by SS mean; top-N within each team split
(5-1/4-2/3-3 either way, N/6 each); top-N by SS p85 ceiling; top-N by ownership product (proj_own_mme, CPT x FLEX). Target: the real
top-20 most-duplicated lineups (count >= 2). Hit share = share of those 20 found in the arm's top N (N 20/50/200)."""
import os, sys, pickle, collections, numpy as np
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(B, "showdown"))
import replay
Z = [z for z in pickle.load(open(os.path.join(B, "cache", "sabersim", "sd2024.pkl"), "rb")) if z.get("g")]
fl = lambda x: float(x) if x not in ("", None) else np.nan
res = collections.defaultdict(list)
for z in Z:
    ss = z["ss"]; byn = collections.defaultdict(list)
    for i, r in enumerate(ss):
        if r["salary"]: byn[(r["name"], r["team"])].append(i)
    P = []
    for (nm, tm), ii in byn.items():
        pj = [fl(ss[i]["proj"]) for i in ii if ss[i]["proj"]]
        if not pj or min(pj) < 1: continue
        j = min(ii, key=lambda i: int(ss[i]["salary"])); P.append(((nm, tm), j, min(pj)))
    P.sort(key=lambda t: -t[2]); allp = {t[0] for t in P}; P = P[:26]
    pl = [dict(team=ss[j]["team"], sal=int(ss[j]["salary"]), csal=int(1.5 * int(ss[j]["salary"])), proj=pj, p85=fl(ss[j]["p85"]),
               own=max(fl(ss[j]["proj_own_mme"]) if ss[j]["proj_own_mme"] else 0.1, 0.1)) for (_, j, pj) in P]
    names = [t[0] for t in P]; nm_of = lambda i: (ss[i]["name"], ss[i]["team"])
    L, sal = replay.enumerate_lineups(pl, 0)
    mu = np.array([p["proj"] for p in pl]); p85 = np.nan_to_num(np.array([p["p85"] for p in pl])); ow = np.log(np.array([p["own"] for p in pl]))
    mean = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1); ceil = 1.5 * p85[L[:, 0]] + p85[L[:, 1:]].sum(1); own = ow[L[:, 0]] + ow[L[:, 1:]].sum(1)  # CPT own ~ FLEX own proxy
    t0 = pl[0]["team"]; nt = (np.array([p["team"] for p in pl])[L] == t0).sum(1)
    cnt = collections.Counter(); ok = 0
    for r in z["lu"]:
        nr = [nm_of(int(i)) for i in r]
        if all(n in allp for n in nr): cnt[(nr[0], tuple(sorted(nr[1:])))] += 1; ok += 1
    dup = [k for k, c in cnt.most_common(20) if c >= 2]
    if len(dup) < 5: continue
    Lk = {(names[int(r[0])], tuple(sorted(names[int(x)] for x in r[1:]))): j for j, r in enumerate(L)}; rk = {}
    for nm, sc in (("ss_mean", mean), ("ss_p85", ceil), ("own_prod", own)):
        o = np.argsort(-sc); rk[nm] = np.empty(len(L), int); rk[nm][o] = np.arange(len(L))
    # split-balanced: rank within each team split, interleave
    r_split = np.empty(len(L), int)
    for s in np.unique(nt):
        m = np.where(nt == s)[0]; o = m[np.argsort(-mean[m])]; r_split[o] = np.arange(len(o)) * len(np.unique(nt))
    rk["split_mean"] = r_split
    for nm, r in rk.items():
        for N in (20, 50, 200):
            res[(nm, N)].append(np.mean([k in Lk and r[Lk[k]] < N for k in dup]))
    res["cov"].append(ok / len(z["lu"])); res["ndup"].append(len(dup)); res["dupshare"].append(sum(cnt[k] for k in dup) / max(ok, 1))
    print(z["cid"], z["NF"], f"cov {ok / len(z['lu']):.2f} dups {len(dup)} top dup count {cnt[dup[0]]}", {nm: round(float(np.mean([k in Lk and rk[nm][Lk[k]] < 50 for k in dup])), 2) for nm in rk}, flush=True)
print(f"\ncontests {len(res['cov'])}, field coverage {np.mean(res['cov']):.2f}, top-20 dupes hold {np.mean(res['dupshare']):.3f} of entries")
for N in (20, 50, 200): print(f"N {N}: " + "  ".join(f"{nm} {np.mean(res[(nm, N)]):.2f}" for nm in ("ss_mean", "split_mean", "ss_p85", "own_prod")))
