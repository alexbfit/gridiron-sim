"""SEL1 (Alex 12/16): selection / diversity rules that catch the real top-10 cores our pool already holds. 2026 wk 4-14 main
(wk 6 skipped: no big PA board), real big PA boards (wk 4-9 archive, wk 10-13 Alex's standings, wk 14 final zip; standings weeks
use the wk 9 payout ladder scaled by field size). Pools: 'live' = stored live 400-candidate pools (cache/weekly pool_<w>_<s>, s 7/11/13,
wk 4-13) scored on track 3's as-of 10k re-sim of the same seed; 'watch' = the 1,000-lineup watch pool (data/pools, wk 4-14) on the
3 re-sims (wk 14: the live 10k matrix). Fit block wk 4-9, hold-out wk 10-14 (arms and settings are fixed before looking at hold)."""
import os, sys, json, gzip, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sel_data import board
from q279 import prize
C = "/home/user/gridiron-sim/backtests/cache/weekly"; WP = "/root/gridiron-sim/data/pools"
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
def mats(w):
    if w == 14: return [("live", "/home/user/sel/sim_14.json.gz")]
    return [(f"s{s}", f"/home/user/q555r/sim_{w}{'' if s == 7 else f'_s{s}'}.json.gz") for s in (7, 11, 13)]
def kept(order, L, cap_n=50, cap=.35, mu=3):
    capn = int(np.ceil(cap * cap_n)); used, R, sets = {}, [], []
    for j in order:
        s = set(L[j])
        if any(used.get(i, 0) >= capn for i in L[j]) or any(len(s - t) < mu for t in sets): continue
        R.append(j); sets.append(s)
        for i in L[j]: used[i] = used.get(i, 0) + 1
        if len(R) == cap_n: break
    return R
def capby(order, key, k, n=20, L=None, mu=3):
    c, out, sets = {}, [], []
    for j in order:
        if c.get(key[j], 0) >= k: continue
        if L is not None and any(len(set(L[j]) - t) < mu for t in sets): continue
        out.append(j); c[key[j]] = c.get(key[j], 0) + 1
        if L is not None: sets.append(set(L[j]))
        if len(out) == n: break
    return out
def cover(H, k3, n=20):
    cov = np.zeros(H.shape[0], bool); g = []; tie = 1e-6 * (k3 - k3.min()) / (np.ptp(k3) + 1e-9)
    for _ in range(n):
        sc = (H & ~cov[:, None]).sum(0) + tie; sc[g] = -1; j = int(np.argmax(sc)); g.append(j); cov |= H[:, j]
    return g
def run(arg):
    w, src = arg; pts, pay, top = board(w); n = len(pts); c01 = pts[max(int(.001 * n) - 1, 0)]; c1 = pts[max(int(.01 * n) - 1, 0)]; rows = []
    for mname, mf in mats(w):
        if src == "live":
            s = int(mname[1:]); pf = f"{C}/pool_{w}_{s}.pkl"
            if not os.path.exists(pf): continue
            p = pickle.load(open(pf, "rb")); P = {str(k): v for k, v in pickle.load(open(f"{C}/pool_{w}_7.pkl", "rb"))["players"].items()}; L = [tuple(map(str, c)) for c in p["cands"]]
            A = np.array([sum((P[i].get("act") or 0) for i in c) for c in L])
        else:
            p = json.load(open(f"{WP}/DK-2026-{w:02d}-main.json")); P = p["players"]; Ls = [x for x in p["lineups"] if x.get("pts") is not None]
            L = [tuple(map(str, x["ids"])) for x in Ls]; A = np.array([x["pts"] for x in Ls], float)
        z = json.load(gzip.open(mf)); M = {str(q): np.asarray(sc, np.float32) for q, sc in zip(z["players"], z["scores"])}; nd = len(next(iter(M.values())))
        T = np.stack([sum(M[i] if i in M else np.full(nd, float(P[i].get("proj") or 0), np.float32) for i in c) for c in L], 1)
        mu_, sd = T.mean(0), T.std(0); k3 = mu_ + 3 * sd
        byname = {P[i]["name"]: P[i] for i in P}
        qb = [next((i for i in c if P[i]["pos"] == "QB"), c[0]) for c in L]
        pcs = [frozenset(i for i in c if P[i]["pos"] in ("WR", "TE") and P[i]["team"] == P[q]["team"]) for c, q in zip(L, qb)]
        core = [(q, pc) for q, pc in zip(qb, pcs)]; game = [P[q]["team"] + P[q]["opp"] if P[q]["team"] < P[q]["opp"] else P[q]["opp"] + P[q]["team"] for q in qb]
        # real top-10 cores (names)
        tcores = []
        for names in top:
            q = next((x for x in names if byname.get(x, {}).get("pos") == "QB"), None)
            if not q: continue
            tm = byname[q]["team"]; tcores.append((q, frozenset(x for x in names if byname.get(x, {}).get("pos") in ("WR", "TE") and byname[x]["team"] == tm)))
        def holds(j, tc):
            q, pc = tc
            if P[qb[j]]["name"] != q: return False
            mine = {P[i]["name"] for i in pcs[j]}; need = min(2, len(pc)); return len(mine & pc) >= need
        inpool = sum(any(holds(j, tc) for j in range(len(L))) for tc in tcores)
        ok3 = np.argsort(-k3); omu = np.argsort(-mu_); K50 = kept(ok3, L); K400 = kept(ok3, L, cap_n=400, cap=1.0)
        H = T >= T.max(1).mean(); arms = {"t3x4+8": [K50[i] for i in T38], "k3d20": K50[:20], "q4": capby(K50 + [j for j in K400 if j not in K50], qb, 4), "q2": capby(K400, qb, 2),
                                          "q1": capby(K400, qb, 1), "core1": capby(K400, core, 1), "game2": capby(K400, game, 2), "game3": capby(K400, game, 3), "g1.0": cover(H, k3)}
        for pct in (99.0, 99.5):   # cover the draws where a lineup reaches the pool's per-draw top line
            th = np.percentile(T, pct, axis=1); arms[f"covp{pct:g}"] = cover(T >= th[:, None], k3)
        g11 = cover(H, k3, 11); arms["g3x4+8"] = [g11[i] for i in T38]
        ex = set(K50[:3]); gc = [j for j in cover(H, k3, 14) if j not in ex][:8]; arms["t3x4+g8"] = [K50[i] for i in (0, 1, 2) * 4] + gc
        c11 = cover(T >= np.percentile(T, 99.0, axis=1)[:, None], k3, 11); arms["c99x4+8"] = [c11[i] for i in T38]
        q2o = capby(K400, qb, 2, n=11); arms["q2_3x4+8"] = [q2o[i] for i in T38]
        def corefill(nc, per, du):   # nc cores in cover order, per lineups each, same-core lineups differ in >= du players
            gco = []; 
            for j in cover(H, k3, 60):
                if core[j] not in gco: gco.append(core[j])
                if len(gco) == nc: break
            out = []
            for cc in gco:
                got = []
                for j in ok3:
                    if core[j] != cc: continue
                    if all(len(set(L[j]) - set(L[g])) >= du for g in got): got.append(j)
                    if len(got) == per: break
                out += got
            for j in ok3:   # top up if a core ran short
                if len(out) >= 20: break
                if j not in out: out.append(j)
            return out[:20]
        arms["cf5x4u5"] = corefill(5, 4, 5); arms["cf4x5u5"] = corefill(4, 5, 5); arms["cf10x2u5"] = corefill(10, 2, 5); arms["cf5x4u3"] = corefill(5, 4, 3)
        arms["q1mean"] = capby(omu, qb, 1, L=L); arms["core1mean"] = capby(omu, core, 1, L=L)
        rng = np.random.default_rng(w * 31 + len(mname))
        for N in (200, 400):
            for r in range(30): arms[f"rand{N}_{r}"] = list(rng.choice(omu[:N], 20, replace=False))
        for arm, ix in arms.items():
            ix = list(ix); a = A[ix]; pz = prize(a, pts, pay); held = [any(holds(j, tc) for j in ix) for tc in tcores]
            corebest = max([A[j] for j in ix if any(holds(j, tc) for tc in tcores)], default=np.nan)
            rows.append(dict(w=w, src=src, mat=mname, corebest=float(corebest - pts[9]), anyt01=int((a >= c01).any()), anyt1=int((a >= c1).any()), dist=len(set(ix)), arm=arm.split("_")[0] if arm.startswith("rand") else arm, ntop=len(tcores), inpool=inpool, cores=sum(held), dcores=len({tc for tc, h in zip(tcores, held) if h}),
                             nqb=len({qb[j] for j in ix}), top10=int((a >= pts[9]).sum()), t01=int((a >= c01).sum()), t1=int((a >= c1).sum()), best=int((pts > a.max()).sum() + 1), prize=float(pz.sum()), poolbest=int((pts > A.max()).sum() + 1)))
    return rows
if __name__ == "__main__":
    J = [(w, s) for s in ("live", "watch") for w in (4, 5, 7, 8, 9, 10, 11, 12, 13, 14) if not (s == "live" and w == 14)]
    rows = []
    with Pool(int(os.environ.get("NW", 2))) as p:
        for r in p.imap_unordered(run, J): rows += r; print(len(rows), flush=True)
    os.makedirs("/mnt/project-files/research/sel", exist_ok=True); pd.DataFrame(rows).to_pickle("/mnt/project-files/research/sel/sel3.pkl")
