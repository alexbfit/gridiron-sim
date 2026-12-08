"""Q176: does the RM43 fitted field model change a lineup decision? Track 3's T3-75 real-Milly lab (32 Sunday mains 2024-25,
SaberSim ladders on a copula, 2,000 draws on SS means, genlab pools 400/slate-seed). Per slate: field samples from RM43's sampler
(fit = 2024 grid best (1.5,0,.5,.98,.03); old = contest_sim-like (1.5,0,.4,.94,0)) and the REAL field lineups (oracle, illegal,
upper bound). Per draw the 1st-place bar = tail-extrapolated (1 - 1/entries) quantile of a 20K sample (exponential tail on the top 50).
P1 = P(lineup beats the bar) / (1 + expected copies), copies from a 100K sample scaled to entries.
Arms (each with the live 35% cap): live k3; rank by P1 under fit / old / real; k3 order with expected copies (fit / old) capped at 1/3/10.
Grade on real points vs the real board: gap to 1st, top-0.1% and top-1% counts, has-1st. Paired vs live; 2024 tune, 2025 hold."""
import os, sys, glob, pickle, numpy as np
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, B + "/sabersim"); sys.path.insert(0, B + "/roadmap")
import ssload; from rm43 import sample  # noqa
def select(cands, score, N, cap=.35):   # = track3 t3lib.select (live 35% usage cap)
    capn = np.ceil(cap * N); used, kept = {}, []
    for j in np.argsort(-np.asarray(score)):
        if len(kept) >= N: break
        if all(used.get(i, 0) < capn for i in cands[j]):
            kept.append(j)
            for i in cands[j]: used[i] = used.get(i, 0) + 1
    return kept
LABS = sys.argv[1] if len(sys.argv) > 1 else "/home/user/t375"; OUT = f"{B}/roadmap/q176.pkl"
PRM = {"fit": (1.5, 0.0, 0.5, 0.98, 0.03), "old": (1.5, 0.0, 0.4, 0.94, 0.0)}
rows = {r["contest_id"]: r for r in ssload.index()}
def bars(S, N, k=50, r=1):
    """S: (F, D) field scores. Per-draw 1st-place bar for a field of N via an exponential tail fitted to the top k."""
    F = S.shape[0]; top = -np.sort(-np.partition(S, F - k, 0)[F - k:], 0)  # (k, D) desc
    u = top[-1]; beta = np.maximum(top[:-1].mean(0) - u, 1e-3)
    return u + beta * np.log(max(k * N / (F * r), 1.0))
def copies(Lf, cands, N):
    key = {tuple(sorted(r)): 0 for r in cands}
    for r in map(tuple, np.sort(Lf, 1)):
        if r in key: key[r] += 1
    return np.array([key[tuple(sorted(c))] * N / len(Lf) for c in cands])
out = pickle.load(open(OUT, "rb")) if os.path.exists(OUT) else {}
for f in sorted(glob.glob(f"{LABS}/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); cid = str(lab["cid"]); P = lab["P"]; keys = list(P); pos_ = {k: j for j, k in enumerate(keys)}; Nf = lab["entries"]
    pools = sorted(glob.glob(f"{LABS}/pools/genlab_{cid}_*_400_avg.pkl"))
    if not pools or all((lab["date"], int(g.split("_")[-3]), 150, "live") in out for g in pools): continue
    X = np.stack([np.asarray(lab["X"][k]["ss"], np.float32) for k in keys])  # (n, D)
    pl = [dict(pos=P[k]["pos"], proj_own_mme=(P[k]["own"] if P[k]["own"] == P[k]["own"] else 0), team=P[k]["team"], opp=P[k]["opp"], sal=P[k]["salary"], proj=P[k]["proj"]) for k in keys]
    rng = np.random.default_rng(int(cid) % 2**31); Fs = {}; Cp = {}
    for m, prm in PRM.items():
        try: Lf = sample(pl, 20000, *prm, rng)
        except ValueError: Lf = None; break
        S_ = sum(X[Lf[:, c]] for c in range(9)); Fs[m] = bars(S_, Nf); Fs[m + "10"] = bars(S_, Nf, r=10)
        Cp[m] = sample(pl, 100000, *prm, rng)
    if Lf is None: print(lab["date"], cid, "skip: a position has no pre-lock ownership", flush=True); continue
    z = ssload.field(rows[cid]); R = z["P"]; R = R[rng.choice(len(R), min(len(R), 20000), replace=False)]
    ok = np.array([all(int(i) in pos_ for i in r) for r in R]); Rj = np.array([[pos_[int(i)] for i in r] for r in R[ok]])
    S_ = sum(X[Rj[:, c]] for c in range(9)); Fs["real"] = bars(S_, Nf); Fs["real10"] = bars(S_, Nf, r=10)
    for g in pools:
        s = int(g.split("_")[-3]); L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
        A = np.array([sum(P[i]["act"] for i in c) for c in L]); T = sum(X[Lj[:, c]] for c in range(9)).T  # (D, 400)
        k3 = T.mean(0) + 3 * T.std(0); cp = {m: copies(Cp[m], [tuple(r) for r in Lj], Nf) for m in PRM}
        p1 = {m: (T > Fs[m][:, None]).mean(0) for m in Fs}
        sc = {"live": k3}
        for m in Fs: sc[f"p1_{m}"] = p1[m] / (1 + cp.get(m.replace("10", ""), cp["fit"])) + 1e-6 * k3 / k3.max()
        for m in PRM:
            for c_ in (1, 3, 10): sc[f"cap{c_}_{m}"] = np.where(cp[m] > c_, -1e9, k3)
        for N in (150, 50):
            for V, key in sc.items():
                kept = select(L, key, N); sets = {N: A[kept]}
                if N == 50: sets[20] = A[kept[0:40:2]]
                for n_, a in sets.items(): out[(lab["date"], s, n_, V)] = (float(a.max() - lab["first"]), int((a >= lab["top01"]).sum()), int((a >= lab["top1"]).sum()))
        out[(lab["date"], s, "diag")] = dict(cp_fit=(cp["fit"] > 0).mean(), cp_old=(cp["old"] > 0).mean(), cpmax=max(cp["fit"].max(), cp["old"].max()),
                                             p1=({m: float(p1[m].max()) for m in p1}), nz={m: float((p1[m] > 0).mean()) for m in p1}, bars={m: float(Fs[m].mean()) for m in Fs}, first=lab["first"])
    pickle.dump(out, open(OUT, "wb")); print(lab["date"], cid, "done", {m: round(float(Fs[m].mean()), 1) for m in Fs}, "real 1st", lab["first"], flush=True)
V = sorted({k[3] for k in out if len(k) == 4} - {"live"})
for N in (150, 50, 20):
    for v in V:
        r = []
        for yr in ("2024", "2025"):
            ks = sorted({(d, s) for k in out if len(k) == 4 and k[2] == N and k[3] == "live" and k[0].startswith(yr) for d, s in [k[:2]]})
            if len(ks) < 2: continue
            dd = np.array([out[(d, s, N, v)][0] - out[(d, s, N, "live")][0] for d, s in ks])
            t01 = sum(out[(d, s, N, v)][1] - out[(d, s, N, "live")][1] for d, s in ks); t1 = sum(out[(d, s, N, v)][2] - out[(d, s, N, "live")][2] for d, s in ks)
            fst = sum((out[(d, s, N, v)][0] >= 0) - (out[(d, s, N, "live")][0] >= 0) for d, s in ks)
            r.append(f"{yr} gap {dd.mean():+.2f} t {dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))+1e-9):+.1f} w{(dd>0).sum()}/l{(dd<0).sum()} top.1% {t01:+d} top1% {t1:+d} 1st {fst:+d}")
        print(f"n {N:3} {v:9} " + " | ".join(r))
