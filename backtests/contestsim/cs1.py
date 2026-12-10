"""CS1: contest simulator vs the field, judged on real Play-Action boards (thread "Build a contest simulator against the field").
New vs Q176 (2k draws, Milly, P(1st)/(1+copies)) and Q516 (10k draws, field-free tail rankers):
  * 10k-draw sets t1-t3 (q516_gen) on props means, 5 genlab seeds, the biggest $3 20-max room per slate (the PA, 100K+ on 24 slates);
  * per draw, the field's score distribution from (a) the RM43 fitted sampler on pre-lock own (live-able) and (b) the real Milly field
    lineups of that slate (oracle); our lineup's rank in an N-entry PA = N * share of field above it (exponential tail past the top 50);
  * outputs per lineup: P(top-10), P(1st), P(top 0.1%), P(top 1%), E[rank pct], E[prize] on the PA's real payout ladder;
  * Q156 calibration knob: extra independent per-player noise a * sd_i (a = 0, .5) applied to us and the field alike.
Arms (live 35% cap, kept 50, t3x4+8): k3; p10 / ev / p01 under field fit|real and noise a. Grade on the real PA board."""
import os, sys, glob, pickle, numpy as np, pandas as pd
from multiprocessing import Pool
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(H)
sys.path.insert(0, B + "/roadmap"); sys.path.insert(0, B + "/sabersim")
from q279 import selc, board, prize, d  # noqa
from q424 import pct  # noqa
from rm43 import sample  # noqa
import ssload  # noqa
FIT = (1.5, 0.0, 0.5, 0.98, 0.03); NF = 20000; K = 50
SEEDS = [int(v) for v in os.environ.get("SEEDS", "7,11,13,17,19").split(",")]; PSFX = os.environ.get("PSFX", "").split(","); QD = os.environ.get("QD", "/home/user/q506"); NOISE = [float(x) for x in os.environ.get("NOISE", "0,0.5").split(",")]
DRAWS = os.environ.get("DRAWS", "t1,t2,t3").split(","); DD = "/home/user/q516/draws"; PD = "/home/user/t375p/pools"
I = np.arange(20); T38 = np.r_[np.tile(I[:3], 4), I[3:11]]
MIL = {r["contest_id"]: r for r in ssload.index()}

def field_eval(Xa, Lf, Lj, N, pay):
    """Xa (n, D) player draws; Lf (F, 9) field; Lj (C, 9) ours. Returns per-candidate stats over draws."""
    n, D = Xa.shape; F = len(Lf); C = len(Lj); kk = K * N / F
    acc = dict(p1=np.zeros(C), p10=np.zeros(C), p01=np.zeros(C), p1pct=np.zeros(C), ev=np.zeros(C), epct=np.zeros(C))
    r01, r1 = .001 * N, .01 * N; payx = np.concatenate([pay, np.zeros(1)]); bars = []
    for s in range(0, D, 1000):
        X = Xa[:, s:s + 1000]; Fs = np.sort(sum(X[Lf[:, c]] for c in range(9)), 0)  # (F, d) ascending
        T = sum(X[Lj[:, c]] for c in range(9))  # (C, d)
        u = Fs[F - K]; beta = np.maximum(Fs[F - K + 1:].mean(0) - u, 1e-3)
        for j in range(X.shape[1]):
            t = T[:, j]; cnt = F - np.searchsorted(Fs[:, j], t, side="right")
            r = np.where(cnt >= K, cnt * N / F, kk * np.exp(-np.maximum(t - u[j], 0) / beta[j]))  # field entries ahead of us
            acc["p1"] += r < 1; acc["p10"] += r < 10; acc["p01"] += r < r01; acc["p1pct"] += r < r1
            acc["ev"] += payx[np.minimum(r.astype(int), len(pay))]; acc["epct"] += 1 - r / N
        bars.append(np.c_[u + beta * np.log(kk / 10), u + beta * np.log(kk / 1)])
    return {k: v / D for k, v in acc.items()}, np.concatenate(bars)

def job(f):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; rows = []
    me = d[d.contest_id == cid]
    if not len(me) or not os.path.exists(f"{DD}/draws_{cid}.npz"): return rows
    rooms = d[(d.slate_id == me.slate_id.iloc[0]) & (d.max_per_user == 20) & (d.entry_fee == 3)]
    bds = sorted([b for b in (board(c) for c in rooms.contest_id) if len(b[0]) >= 100], key=lambda b: -len(b[0]))
    if not bds: return rows
    pts, pay = bds[0]; N = len(pts)
    act = lambda i: (P[i].get("act_fix") if P[i].get("act_fix") is not None else P[i]["act"]) or 0
    pl = [dict(pos=P[k]["pos"], proj_own_mme=(P[k]["own"] if P[k]["own"] == P[k]["own"] else 0), team=P[k]["team"], opp=P[k]["opp"], sal=P[k]["salary"], proj=P[k]["proj"]) for k in keys]
    rng = np.random.default_rng(int(cid) % 2**31)
    try: fields = {"fit": sample(pl, NF, *FIT, rng)}
    except ValueError: return rows
    try:
        z = ssload.field(MIL[cid]); R = z["P"]; R = R[rng.choice(len(R), min(len(R), NF), replace=False)]
        ok = np.array([all(int(i) in pos_ for i in r) for r in R]); fields["real"] = np.array([[pos_[int(i)] for i in r] for r in R[ok]])
    except Exception as e: print(cid, "no real field", e, flush=True)
    pools = {}
    for s in SEEDS:
        for sfx in PSFX:
            g = f"{PD}/genlab_{cid}_{s}_400_avg{sfx}.pkl" if not sfx else f"{QD}/genlab_{cid}_{s}_400_avg{sfx}.pkl"
            if os.path.exists(g): pools[(s, sfx)] = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]
    U = list(dict.fromkeys(c for L in pools.values() for c in L)); ui = {c: j for j, c in enumerate(U)}
    Uj = np.array([[pos_[i] for i in c] for c in U]); A = np.array([sum(act(i) for i in c) for c in U])
    z = np.load(f"{DD}/draws_{cid}.npz"); ppm = np.array([float(np.mean(lab["X"][k]["props"])) for k in keys])
    t01, t1 = pts[max(0, int(np.ceil(.001 * N)) - 1)], pts[max(0, int(np.ceil(.01 * N)) - 1)]
    for dn in DRAWS:
        Xd = z[dn].T.astype(np.float32); X = Xd * (ppm / np.maximum(Xd.mean(1), 1e-6))[:, None]
        T = sum(X[Uj[:, c]] for c in range(9)); k3 = T.mean(1) + 3 * T.std(1); sc = {"k3": k3}; stats = {}
        for a in NOISE:
            Xa = X if a == 0 else X + a * X.std(1, keepdims=True) * np.random.default_rng(int(cid) % 9973 + int(10 * a)).standard_normal(X.shape).astype(np.float32)
            for fm, Lf in fields.items():
                st, bars = field_eval(Xa, Lf, Uj, N, pay); stats[(fm, a)] = st; tb = 1e-6 * k3 / k3.max()
                sc[f"p10_{fm}_{a}"] = st["p10"] + tb; sc[f"ev_{fm}_{a}"] = st["ev"] + tb; sc[f"p01_{fm}_{a}"] = st["p01"] + tb
                if fm == "fit" and a == 0: bar_rows = dict(bar10=float(bars[:, 0].mean()), bar1=float(bars[:, 1].mean()))
        for s, L in pools.items():
            ix_ = np.array([ui[c] for c in L])
            for arm, v in sc.items():
                k50 = selc(L, v[ix_], 50)
                if len(k50) < 20: continue
                ix = ix_[np.array(k50[:20])[T38]]; a_ = A[ix]
                row = dict(yr=str(lab["date"])[:4], date=str(lab["date"]), cid=cid, n=N, seed=s, draw=dn, arm=arm, first=pts[0], tenth=pts[9],
                           gap=float(a_.max() - pts[9]), top01=int((a_ >= t01).sum()), top1=int((a_ >= t1).sum()), top10=int((a_ >= pts[9]).sum()),
                           prize=float(prize(a_, pts, pay).sum()), mp=float(pct(a_, pts).mean()), **bar_rows)
                for (fm, a), st in stats.items():   # predicted odds of the entered 20 (calibration check), per field model / noise
                    for k in ("p10", "p1", "p01", "p1pct", "ev", "epct"): row[f"pr_{k}_{fm}_{a}"] = float(st[k][ix].sum())
                row["seed"], row["pool"] = s[0], (s[1] or "base"); rows.append(row)
    print(lab["date"], cid, "N", N, "rows", len(rows), flush=True)
    return rows

if __name__ == "__main__":
    fs = sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")); out = os.environ.get("OUT", "/home/user/cs/cs1.pkl"); os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.environ.get("ONE"): fs = fs[:1]
    rows = []
    with Pool(int(os.environ.get("NP", 3))) as p:
        for r in p.imap_unordered(job, fs):
            rows += r; pd.DataFrame(rows).to_pickle(out)
    print("rows", len(rows))
