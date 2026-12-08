"""Offline copy of the builder's candidate generator (jobs/build_lineups.py build loop) for the roadmap track, since the
lab can't reach the database. Per candidate: score = (0.6*proj + 0.4*sim_p85) * (1 + 0.15*N(0,1)*sim_sd/proj), MILP with
the builder's GPP rules (QB + 2 WR/TE, bring-back 1, no QB+own RB, no DST vs own players, max TE from the week's opts,
<=8 per game), min-uniq from the week's opts vs all prior candidates, and usage block at round(0.35 * n_cand).
Usage: gen.py  -> roadmap/gen/gen_<W>_<seed>_<n>.pkl for the job list in JOBS."""
import os, sys, pickle, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import csr_matrix, vstack
from multiprocessing import Pool
C = paths.cache("weekly"); OUTD = os.path.dirname(os.path.abspath(__file__)) + "/gen"; os.makedirs(OUTD, exist_ok=True)

def gen(arg):
    W, seed, n_cand = arg[:3]; arm = arg[3] if len(arg) > 3 and arg[3] != "none" else ""; var = arg[4] if len(arg) > 4 else ""
    # var (RM38): w<NN> = proj weight NN% (ceiling 100-NN%), p95 = ceiling p95 instead of p85, blk<NN>/blkX = usage block NN% / none, g4 = max 4 per game
    f = f"{OUTD}/gen_{W}_{seed}_{n_cand}{'_news' + arm if arm else ''}{'_' + var if var else ''}.pkl"
    wq = int(var[1:]) / 100 if var.startswith("w") else 0.6; cq = 95 if var == "p95" else 85
    blk = (9.0 if var == "blkX" else int(var[3:]) / 100) if var.startswith("blk") else 0.35; gmax = 4 if var == "g4" else 8
    if os.path.exists(f): return f
    t0 = time.time(); b = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb")); P, M, o = b["players"], b["matrix"], b["opts"]
    ids = [i for i in M if (P[i].get("status") or "").upper() not in ("O", "OUT", "IR", "D") and P[i]["salary"] and (P[i]["proj"] >= 3 or P[i]["pos"] == "DST")]
    if var.startswith("gf"):   # Q120: generate on the game-pace-corrected matrix
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gfmat import corrected; M = corrected(W, int(var[2:]) / 100, P, M)
    X = np.stack([np.asarray(M[i], np.float32) for i in ids], 1).astype(float); n = len(ids)
    pos = np.array([P[i]["pos"] for i in ids]); sal = np.array([float(P[i]["salary"]) for i in ids]); team = np.array([P[i]["team"] for i in ids])
    opp = np.array([P[i]["opp"] for i in ids]); game = np.array([P[i]["game"] for i in ids]); proj = np.array([P[i]["proj"] for i in ids])
    if arm:   # RM30b: the Sunday news overrides (news_2026.txt) applied to proj and the draws; exclude / set <= 1 drop the player
        nw = {}
        for r in open(os.path.dirname(os.path.abspath(__file__)) + "/news_2026.txt").read().strip().split(";"):
            w_, i_, a_, v_ = r.split("|")
            if int(w_) == W: nw[i_] = (a_, float(v_) if v_ else None)
        keep = np.ones(n, bool)
        for k_, i_ in enumerate(ids):
            if i_ not in nw: continue
            a_, v_ = nw[i_]
            if a_ == "exclude" or (a_ == "set" and v_ <= 1): keep[k_] = False; continue
            new = proj[k_] * v_ if a_ == "scale" else v_
            if new > proj[k_] and arm == "cut": continue
            if new > proj[k_] and arm == "half": new = proj[k_] + .5 * (new - proj[k_])
            m_ = X[:, k_].mean(); X[:, k_] *= new / m_ if m_ > 0 else 1; proj[k_] = new
        ids = [i_ for i_, kk in zip(ids, keep) if kk]; X, pos, sal, team, opp, game, proj = X[:, keep], pos[keep], sal[keep], team[keep], opp[keep], game[keep], proj[keep]; n = len(ids)
    p85 = np.percentile(X, cq, 0); sd = X.std(0); base = wq * proj + (1 - wq) * p85
    R = [np.ones(n), sal] + [(pos == p).astype(float) for p in ("QB", "RB", "WR", "TE", "DST")]; rl = [9, 0, 1, 2, 3, 1, 1]; rh = [9, 50000, 1, 3, 4, o.get("max_te", 2), 1]
    for g in set(game): R.append((game == g).astype(float)); rl.append(0); rh.append(gmax)
    for q in np.nonzero(pos == "QB")[0]:
        e = (np.arange(n) == q).astype(float)
        R.append(-2.0 * e + ((team == team[q]) & np.isin(pos, ["WR", "TE"]))); rl.append(0); rh.append(np.inf)
        R.append(-1.0 * e + ((team == opp[q]) & np.isin(pos, ["RB", "WR", "TE"]))); rl.append(0); rh.append(np.inf)
        if o.get("no_qb_rb"): R.append(1.0 * ((team == team[q]) & (pos == "RB")) + 3.0 * e); rl.append(-np.inf); rh.append(3)
    if o.get("no_dst_vs"):
        for d in np.nonzero(pos == "DST")[0]:
            R.append(1.0 * ((team == opp[d]) & (pos != "DST")) + 8.0 * (np.arange(n) == d)); rl.append(-np.inf); rh.append(8)
    A0 = csr_matrix(np.array(R)); rl, rh = np.array(rl, float), np.array(rh, float)
    rng = np.random.default_rng(seed); mu = 9 - int(o.get("min_uniq", 4)); ucap = max(1, round(blk * n_cand))
    prior, usage, ub = [], np.zeros(n), np.ones(n); out = []
    if os.path.exists(f + ".part"):   # resume from the checkpoint (new jitter stream from here on)
        pos = {i: k for k, i in enumerate(ids)}
        for c in pickle.load(open(f + ".part", "rb"))["cands"]:
            x = np.zeros(n); x[[pos[i] for i in c if i in pos]] = 1; prior.append(x); usage += x; out.append(c)
        ub[usage >= ucap] = 0; rng = np.random.default_rng(seed * 7919 + len(out)); print(f"  resume wk{W} seed {seed} n {n_cand} at {len(out)}", flush=True)
    for k in range(len(out), n_cand):
        sc = base * (1 + 0.15 * rng.standard_normal(n) * sd / np.maximum(proj, 1))
        act = []
        while True:   # lazy min-uniq: add only the prior candidates the current solution overlaps too much
            A = vstack([A0] + ([csr_matrix(np.array([prior[j] for j in act]))] if act else [])); lo = np.concatenate([rl, np.full(len(act), -np.inf)]); hi = np.concatenate([rh, np.full(len(act), mu)])
            r = milp(-sc, constraints=LinearConstraint(A, lo, hi), integrality=np.ones(n), bounds=Bounds(0, ub))
            if r.x is None: break
            xx = (r.x > .5).astype(float); bad = [j for j, pv in enumerate(prior) if pv @ xx > mu and j not in act]
            if not bad: break
            act += bad
        if r.x is None: break
        x = (r.x > .5).astype(float); prior.append(x); usage += x; ub[usage >= ucap] = 0
        out.append(tuple(ids[j] for j in np.nonzero(x)[0]))
        if (k + 1) % 250 == 0: print(f"  wk{W} seed {seed} n {n_cand}: {k+1} at {time.time()-t0:.0f}s", flush=True); pickle.dump(dict(week=W, seed=seed, n_cand=n_cand, cands=out, partial=True), open(f + ".part", "wb"))
    pickle.dump(dict(week=W, seed=seed, n_cand=n_cand, cands=out, secs=time.time() - t0), open(f, "wb"))
    print(f"gen wk{W} seed {seed} n {n_cand}: {len(out)} cands in {time.time()-t0:.0f}s", flush=True); return f

WEEKS = (3, 4, 5, 6, 8, 10, 11, 12)
JOBS = [(W, s, 400) for W in WEEKS for s in (7, 11, 13, 17, 19)] + [(W, 7, 2000) for W in WEEKS] + [(W, s, 2000) for W in WEEKS for s in (11, 13)]
if __name__ == "__main__":
    jobs = [tuple(int(x) if x.isdigit() else x for x in a.split(",")) for a in sys.argv[1:]] or JOBS
    with Pool(4) as pool: list(pool.imap_unordered(gen, jobs))
