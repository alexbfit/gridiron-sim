"""Q623: realistic projection improvement (no actual-direction leak beyond a noisy second source). Per slate: f2 = actual + eps, eps ~ N(0, s_pos) with
s_pos = the within-position sd of (actual - props mean) over the 24 PA slates; mu(w) = (1-w) props + w f2; w is set per slate so that Spearman(mu, actual)
over players with props >= 3 hits the target (.65 / .67 / .70; props alone is ~.62). The same mu drives pool generation (genlab_orc meth rn<rho>, u3t1)
and selection (10k t1-t3 rescaled to mu). Arms t3x4+8 / q4 / g1.0 / k3d20 vs the orc0 control pools with props selection.
MODE=prep writes /home/user/q623/mu_<cid>_rn<rho>.pkl; MODE=gen runs the pools (SEED env); default scores -> research/q623/q623_lab_s<seed>.pkl."""
import os, glob, pickle, sys, numpy as np, pandas as pd
from scipy.stats import spearmanr
RHOS = (0.65, 0.67, 0.70); SEED = int(os.environ.get("SEED", 7)); D = "/home/user/q623"
LABS = sorted(f for f in glob.glob("/home/user/t375b/labs/lab_*.pkl") if os.path.exists(f"/home/user/q516/draws_b/draws_{os.path.basename(f)[4:-4]}.npz"))
def base(lab):
    P = lab["P"]; keys = list(P)
    act = np.array([(P[k].get("act_fix") if P[k].get("act_fix") is not None else P[k]["act"]) or 0 for k in keys], float)
    pm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys]); pos = np.array([P[k]["pos"] for k in keys]); return keys, act, pm, pos
def prep():
    os.makedirs(D, exist_ok=True); res = {}
    for f in LABS:
        keys, act, pm, pos = base(pickle.load(open(f, "rb")))
        for p in set(pos): res.setdefault(p, []).extend((act - pm)[(pos == p) & (pm >= 3)])
    sd = {p: float(np.std(v)) for p, v in res.items()}; print("resid sd", {p: round(v, 2) for p, v in sd.items()})
    for f in LABS:
        lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); keys, act, pm, pos = base(lab); rel = pm >= 3
        eps = np.random.default_rng(int(cid) % 2**31).normal(0, 1, len(keys)) * np.array([sd.get(p, 5.0) for p in pos]); f2 = act + eps
        r0 = spearmanr(pm[rel], act[rel]).correlation
        for rho in RHOS:
            ws = np.linspace(0, 1, 201); rs = np.array([spearmanr(((1 - w) * pm + w * f2)[rel], act[rel]).correlation for w in ws])
            w = ws[np.argmin(np.abs(rs - rho))] if rs.max() >= rho else ws[np.argmax(rs)]
            mu = np.maximum((1 - w) * pm + w * f2, 0.1); pickle.dump(dict(zip(keys, mu.tolist())), open(f"{D}/mu_{cid}_rn{rho}.pkl", "wb"))
            print(cid, f"props rho {r0:.3f} -> {rho}: w {w:.3f} got {rs[np.abs(ws - w).argmin()]:.3f}")
def gen():
    os.environ.setdefault("MINU", "3"); os.environ.setdefault("MAXTE", "1")
    import genlab_orc as g
    from multiprocessing import Pool
    jobs = [(int(os.path.basename(f)[4:-4]), SEED, 400, m) for m in os.environ.get("ARMS", "rnusage,rn0.7,rn0.65,rn0.67").split(",") for f in LABS] + [(int(os.path.basename(f)[4:-4]), SEED, 400, "orc0") for f in LABS]
    with Pool(4) as p: list(p.imap_unordered(g.gen, jobs))
def job(f):
    from q279 import selc, board, prize, d
    from q550 import greedy
    from q563 import capped
    I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]; PD = "/home/user/t375p/pools"
    lab = pickle.load(open(f, "rb")); rows = []; cid = str(lab["cid"]); P = lab["P"]; keys, act, pm, pos = base(lab); pos_ = {k: j for j, k in enumerate(keys)}
    me = d[d.contest_id == cid]; rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; n = len(pts); c01 = pts[max(int(.001 * n) - 1, 0)]; z = np.load(f"/home/user/q516/draws_b/draws_{cid}.npz")
    for arm_set in ["ctl"] + [f"rn{r}" for r in RHOS] + ["rnusage", "rnutd", "rnuypo", "rnuscr"]:
        pf = f"{PD}/genlab_{cid}_{SEED}_400_{'orc0' if arm_set == 'ctl' else arm_set}_u3t1.pkl"
        if not os.path.exists(pf): continue
        if arm_set == "ctl": mu = pm
        else: M = pickle.load(open(f"{D}/mu_{cid}_{arm_set}.pkl", "rb")); mu = np.array([M[k] for k in keys])
        L = [tuple(c) for c in pickle.load(open(pf, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = act[Lj].sum(1)
        rho = spearmanr(mu[pm >= 3], act[pm >= 3]).correlation
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32); X = Xd * (np.maximum(mu, 0.1) / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = X[Lj].sum(1).T
            k3 = T.mean(0) + 3 * T.std(0); k50 = np.array(selc(L, k3, 50))
            for arm, ix in (("t3x4+8", k50[T38]), ("q4", capped(L, k3, P, "q", 4)), ("g1.0", greedy(T >= T.max(1).mean(), k3)), ("k3d20", k50[:20])):
                s = A[ix]; pz = prize(s, pts, pay)
                rows.append(dict(yr=str(lab["date"])[:4], date=str(lab["date"])[:10], cid=cid, seed=SEED, set=arm_set, rho=rho, draw=dn, arm=arm, top10=int((s >= pts[9]).sum()),
                                 c01=int((s >= c01).sum()), prize=float(pz.sum()), s500=float(pz[pz >= 500].sum()), g10=float(s.max() - pts[9]), poolbest=float(A.max() - pts[9])))
    return rows
if __name__ == "__main__":
    m = os.environ.get("MODE", "score")
    if m == "prep": prep()
    elif m == "gen": gen()
    else:
        from multiprocessing import Pool
        rows = []
        with Pool(4) as p:
            for r in p.imap_unordered(job, LABS): rows += r
        os.makedirs("/mnt/project-files/research/q623", exist_ok=True); df = pd.DataFrame(rows); df.to_pickle(f"/mnt/project-files/research/q623/q623_lab_s{SEED}.pkl"); print("rows", len(df), df.cid.nunique())
