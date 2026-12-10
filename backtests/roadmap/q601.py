"""Q601 (researcher, after main's Q600): do random 20s from the pool's top by mean catch real top-0.1% / big prizes that k3-style picks miss?
q592 frame (props means, 10k t1-t3, 24 PA slates x 5 seeds). Arms: t3x4+8, q4, g1.0, k3d20 (deterministic, per-entry prizes kept), rnd200 / rnd400
(uniform 20 from the top 200 / 400 by sim mean, 200 draws per set, metrics averaged), qbs400 (QB-stratified random from the top 400: slots per QB by
largest remainder of its pool share, 200 draws), mu5 (min-uniq-5 spread of the top 400 by mean, deterministic). Metrics per set: top10c, c01, s500
(summed $500+ prizes), p1k / p5k (any entry >= $1K / $5K), prize, maxprize. MODE=live: 2026 wk 4-13 on the $500K PA ladder (backtests/cache/weekly/
payouts.json play_action; wk 6's 1,189-entry room gets no ladder). Out: /mnt/project-files/research/q601/q601_{lab,2026}.pkl."""
import os, glob, pickle, gzip, json, numpy as np, pandas as pd
from multiprocessing import Pool
from q279 import board, prize, d
from q592 import arms as base_arms, SEEDS
OUT = "/mnt/project-files/research/q601"; NR = 200
def mu5(L, order, k=20, u=5):
    S = [set(c) for c in L]; kept = []
    for j in order:
        if all(len(S[j] - S[i]) >= u for i in kept): kept.append(j)
        if len(kept) == k: break
    return np.array(kept)
def qbs(L, order, P, rng, k=20):
    qb = np.array([next(i for i in L[j] if P[i]["pos"] == "QB") for j in order]); u, c = np.unique(qb, return_counts=True)
    q = c * k / c.sum(); n = np.floor(q).astype(int); n[np.argsort(-(q - n))[:k - n.sum()]] += 1
    return np.concatenate([rng.choice(order[qb == x], m, replace=False) for x, m in zip(u, n) if m])
def mets(a, pts, pay):
    n = len(pts); r = dict(top10c=int((a >= pts[9]).sum()), c01=int((a >= pts[max(int(.001 * n) - 1, 0)]).sum()), g10=float(a.max() - pts[9]))
    if pay is not None:
        pz = prize(a, pts, pay); r.update(s500=float(pz[pz >= 500].sum()), p1k=float((pz >= 1000).any()), p5k=float((pz >= 5000).any()), prize=float(pz.sum()), maxprize=float(pz.max()), pz=np.round(pz, 2))
    return r
def all_arms(L, T, P, A, pts, pay, rng, meta):
    out = []
    for arm, ix in base_arms(L, T, P).items(): out.append(dict(meta, arm=arm, **mets(A[ix], pts, pay)))
    order = np.argsort(-T.mean(0)); out.append(dict(meta, arm="mu5", **mets(A[mu5(L, order)], pts, pay)))
    for arm, fn in (("rnd200", lambda: rng.choice(order[:200], 20, replace=False)), ("rnd400", lambda: rng.choice(order[:400], 20, replace=False)), ("qbs400", lambda: qbs(L, order[:400], P, rng))):
        R = [mets(A[fn()], pts, pay) for _ in range(NR)]; m = {k: float(np.mean([r[k] for r in R])) for k in R[0] if k != "pz"}
        out.append(dict(meta, arm=arm, nrand=NR, **m))
    return out
def job(f):
    pf = f"/home/user/q182/q601parts/{os.path.basename(f)}"
    if os.path.exists(pf): return pickle.load(open(pf, "rb"))
    rows = job_(f); os.makedirs(os.path.dirname(pf), exist_ok=True); pickle.dump(rows, open(pf + ".part", "wb")); os.replace(pf + ".part", pf); return rows
def job_(f):
    lab = pickle.load(open(f, "rb")); rows = []; dd, pdir = "/home/user/q516/draws_b", "/home/user/t375p/pools"
    cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{dd}/draws_{cid}.npz"): return rows
    z = np.load(f"{dd}/draws_{cid}.npz")
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; rng = np.random.default_rng(int(cid) % 2**31)
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    mu = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    for s in SEEDS:
        g = f"{pdir}/genlab_{cid}_{s}_400_avg.pkl"
        if not os.path.exists(g): continue
        L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L]); A = np.array([sum(act(i) for i in c) for c in L])
        for dn in ("t1", "t2", "t3"):
            Xd = z[dn].T.astype(np.float32); X = Xd * (mu / np.maximum(Xd.mean(1), 1e-6))[:, None]; T = X[Lj].sum(1).T
            rows += all_arms(L, T, P, A, pts, pay, rng, dict(yr=str(lab["date"])[:4], date=str(lab["date"])[:10], cid=cid, seed=s, draw=dn))
    return rows
def ladder(n):
    lad = json.load(open("/home/user/gridiron-sim/backtests/cache/weekly/payouts.json"))["play_action"]; pay = np.zeros(n)
    for a, b, v in lad: pay[a - 1:min(b, n)] = v
    return pay
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if os.environ.get("MODE") == "live":
        import q563e_boards as qb
        C = "/home/user/gridiron-sim/backtests/cache/weekly"; rows = []; rng = np.random.default_rng(601)
        for w in range(4, 14):
            pts = qb.board(w); pay = None if w == 6 else ladder(len(pts)); Pl = pickle.load(open(f"{C}/pool_{w}_7.pkl", "rb"))["players"]
            for rs in ("", "_s11", "_s13"):
                zz = json.load(gzip.open(f"/home/user/q555r/sim_{w}{rs}.json.gz")); M = {str(p): np.asarray(s, np.float32) for p, s in zip(zz["players"], zz["scores"])}; nd = len(next(iter(M.values())))
                for s in (7, 11, 13):
                    if not os.path.exists(f"{C}/pool_{w}_{s}.pkl"): continue
                    L = [tuple(c) for c in pickle.load(open(f"{C}/pool_{w}_{s}.pkl", "rb"))["cands"]]
                    T = np.stack([sum(M[i] if i in M else np.full(nd, Pl[i]["proj"], np.float32) for i in c) for c in L], 1); A = np.array([sum(Pl[i]["act"] or 0 for i in c) for c in L])
                    rows += all_arms(L, T, Pl, A, pts, pay, rng, dict(yr="2026", date=f"wk{w}", cid=f"DK-2026-{w}-main", seed=s, draw=rs or "_s7", room_note="$3K PA stand-in, no ladder" if w == 6 else "ladder: $500K PA payouts.json"))
        pd.DataFrame(rows).to_pickle(f"{OUT}/q601_2026.pkl"); print("rows", len(rows))
    else:
        rows = []
        with Pool(int(os.environ.get("NW", 2))) as p:
            for r in p.imap_unordered(job, sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl"))): rows += r
        pd.DataFrame(rows).to_pickle(f"{OUT}/q601_lab.pkl"); print("rows", len(rows))
