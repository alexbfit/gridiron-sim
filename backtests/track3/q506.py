"""Q506 grader: top-end generation arms (genlab_x) vs live avg pools on the 24 PA slates (T3-156 setup).
Per arm x seed: pool coverage of the PA room's 10th / 100th score, pool-best gap to the 10th, and the k3 entered-20 (t3x4+8, props means,
draw sets d1/ss2/ss3) mean field pct in the PA room. Control: live seed 7 vs live seed 11 (seed swap)."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import tot, act, select  # noqa
LD, DD = "/home/user/t375labs", "/home/user/draws/t375"
H = pd.read_pickle("/home/user/q517.pkl").groupby("cid").H.first().to_dict()
GL, GX = "/home/user/gridiron-sim/backtests/track3/gen/lab", "/home/user/t375pa/gen/lab"
ARMS = os.environ.get("ARMS", "live,z30,z50,low2,off5,off10").split(",") + [a for a in os.environ.get("XARMS", "").split(",") if a]
d = pd.read_csv("/home/user/lb/contests_index.csv", dtype={"contest_id": str})
pa = d[(d.game_type == "Classic") & d.slate_name.str.contains("Main") & d.name.str.contains("Play-Action")].sort_values("entries").groupby("date").tail(1).set_index("date")
def greedy(Hm, base, n=20):   # roadmap q550: g1.0 cover selection (the PA 20 rule on Alex's card)
    cov = np.zeros(Hm.shape[0], bool); out = []
    for _ in range(n):
        g = (Hm & ~cov[:, None]).sum(0).astype(float) + 1e-6 * base; g[out] = -1
        j = int(np.argmax(g)); out.append(j); cov |= Hm[:, j]
    return np.array(out)
def q4(L, sc, Pl, N=4, n=20):   # roadmap Q563: k3 kept-50 order then the rest of the k3 order, at most N entries per QB
    order = list(select(L, sc, 50)); seen = set(order); order += [j for j in np.argsort(-sc) if j not in seen]; cnt, out = {}, []
    for j in order:
        q = next((i for i in L[j] if Pl[i]["pos"] == "QB"), None)
        if cnt.get(q, 0) >= N: continue
        cnt[q] = cnt.get(q, 0) + 1; out.append(j)
        if len(out) == n: break
    return np.array(out)
rows = []
for c in sorted(os.path.basename(f)[4:-4] for f in glob.glob("/home/user/t375pa/lab_*.pkl")):
    l = pickle.load(open(f"{LD}/lab_{c}.pkl", "rb")); cid = int(l["cid"]); dt = str(l["date"])[:10]
    pf = f"/home/user/lb/pa/contest_{pa.loc[dt, 'contest_id']}.npz" if dt in pa.index else ""
    pay = np.load(pf)["pay"] if os.path.exists(pf) else None
    pts = np.sort(np.load(pf)["pts"])[::-1] if os.path.exists(pf) else np.sort(np.asarray(l["pts"]))[::-1]; p10, p100 = (pts[9], pts[99]) if os.path.exists(pf) else (np.nan, np.nan)
    Hm = H.get(cid, np.nan); m01 = l["top01"]
    pct = lambda x: 100 * (1 - np.searchsorted(-pts, -np.asarray(x), side="left") / len(pts))
    ids = list(l["P"]); dz = np.load(f"{DD}/draws_{cid}.npz"); col = {i: k for k, i in enumerate(dz["ids"])}
    pm = {i: float(np.mean(l["X"][i]["props"])) for i in ids}
    Ms = {"d1": {i: np.asarray(l["X"][i]["props"], float) for i in ids}}
    for t in ("ss2", "ss3"): Ms[t] = {i: dz[t][:, col[i]] * (pm[i] / max(float(dz[t][:, col[i]].mean()), .1)) for i in ids}
    Pl = {i: dict(l["P"][i], act=l["P"][i].get("act_fix", l["P"][i]["act"])) for i in ids}
    for a in ARMS:
        for s in (7, 11, 13, 17):
            g = f"{GL}/genlab_{cid}_{s}_400_avg.pkl" if a == "live" else f"{GX}/genlab_{cid}_{s}_400_avg_{a}.pkl"
            if not os.path.exists(g): continue
            L = [tuple(x) for x in pickle.load(open(g, "rb"))["cands"] if all(i in Pl for i in x)]; A = act(L, Pl)
            r = dict(cid=cid, yr=dt[:4], arm=a, seed=s, n=len(L), best=A.max(), p10=p10, gapH=A.max() - Hm, cov01m=int(A.max() >= m01), cov10=float((A >= p10).any()) if p10 == p10 else np.nan, cov100=float((A >= p100).any()) if p100 == p100 else np.nan, n100=int((A >= p100).sum()))
            for t, MM in Ms.items():
                T = tot(L, MM); k3s = T.mean(0) + 3 * T.std(0); r[f"g10_{t}"] = float(A[greedy(T >= T.max(1).mean(), k3s)].max() - p10); r[f"q4_{t}"] = float(A[q4(L, k3s, Pl)].max() - p10)
                mp_ = np.sort(np.asarray(l["pts"]))[::-1]; kk_ = select(L, k3s, 50)
                for sn, ix in (("q4", q4(L, k3s, Pl)), ("t3", np.r_[np.repeat(np.asarray(kk_[:3]), 4), np.asarray(kk_[3:11])])):   # same counts on the Milly board (all 32 labs)
                    rk = np.searchsorted(-mp_, -A[ix], side="left"); r[f"{sn}m01_{t}"] = int((rk < max(int(.001 * len(mp_)), 1)).sum()); r[f"{sn}m100_{t}"] = int((rk < 100).sum())
                if pay is not None:   # Q592 primary: real-board top-end counts / top-0.1% $ for the q4 20 and the t3x4+8 20 (copies count)
                    kk = select(L, k3s, 50); n01 = max(int(.001 * len(pts)), 1)
                    for sn, ix in (("q4", q4(L, k3s, Pl)), ("t3", np.r_[np.repeat(np.asarray(kk[:3]), 4), np.asarray(kk[3:11])])):
                        rk = np.searchsorted(-pts, -A[ix], side="left")
                        for nm, cut in (("c10", 10), ("c100", 100), ("c01", n01)): r[f"{sn}{nm}_{t}"] = int((rk < cut).sum())
                        r[f"{sn}pay01_{t}"] = float(pay[rk[rk < n01]].sum())
                for rk, sc in (("", T.mean(0) + 3 * T.std(0)), ("q", np.quantile(T, .999, axis=0))):
                    kept = select(L, sc, 50); ka = A[kept]
                    e = np.r_[np.repeat(ka[:3], 4), ka[3:11]]; r[f"{rk}pct_{t}"] = float(pct(e).mean()); r[f"{rk}e100_{t}"] = int((e >= p100).any())
            rows.append(r)
R = pd.DataFrame(rows); R["gap"] = R.best - R.p10; R["pct"] = R[[c for c in R if c.startswith("pct_")]].mean(1); R["e100"] = R[[c for c in R if c.startswith("e100_")]].mean(1); R["qpct"] = R[[c for c in R if c.startswith("qpct_")]].mean(1); R["qe100"] = R[[c for c in R if c.startswith("qe100_")]].mean(1); R["g10"] = R[[c for c in R if c.startswith("g10_")]].mean(1); R["q4"] = R[[c for c in R if c.startswith("q4_")]].mean(1)
for sn in ("q4", "t3"):
    for nm in ("c10", "c100", "c01", "pay01", "m01", "m100"):
        cs = [c for c in R if c.startswith(f"{sn}{nm}_")]
        if cs: R[f"{sn}{nm}"] = R[cs].mean(1)
R.to_pickle(os.environ.get("OUT", "/home/user/q506.pkl"))
for yr in ("2024", "2025", "all"):
    r = R if yr == "all" else R[R.yr == yr]
    print(f"--- {yr}")
    for a in ARMS:
        x = r[r.arm == a]
        if len(x): print(f"  {a:6s} n {len(x):3d}: top10 cov {x.cov10.mean():.3f}  top100 cov {x.cov100.mean():.3f} (#{x.n100.mean():.2f}/pool)  best-10th median {x.gap.median():+.1f} mean {x.gap.mean():+.1f}  | e20 pct k3 {x.pct.mean():.2f} / p999 {x.qpct.mean():.2f}, e20 top100 k3 {x.e100.mean():.3f} / p999 {x.qe100.mean():.3f}")
# paired vs live (same cid, seed) + seed-swap control (live 7 vs live 11)
lv = R[R.arm == "live"].set_index(["cid", "seed"])
for a in ARMS[1:]:
    x = R[R.arm == a].set_index(["cid", "seed"]); j = x.join(lv, rsuffix="_l", how="inner")
    if len(j) < 3: continue
    dg = j.gap - j.gap_l; dp = j.pct - j.pct_l
    dH = j.gapH - j.gapH_l; print(f"{a:6s} vs live (n {len(j)}): gapH {dH.mean():+.2f} (se {dH.std(ddof=1)/np.sqrt(len(j)):.2f}), Milly top-0.1% cov {j.cov01m.mean()-j.cov01m_l.mean():+.3f} | PA gap {dg.mean():+.2f} (se {dg.std(ddof=1)/np.sqrt(len(j)):.2f}), top100 cov {j.cov100.mean()-j.cov100_l.mean():+.3f}, pct {dp.mean():+.2f} (se {dp.std(ddof=1)/np.sqrt(len(j)):.2f}), p999 pct {(j.qpct-j.qpct_l).mean():+.2f} | g1.0 entered best-10th {(j.g10-j.g10_l).mean():+.2f} (se {(j.g10-j.g10_l).std(ddof=1)/np.sqrt(len(j)):.2f}), q4 {(j.q4-j.q4_l).mean():+.2f} (se {(j.q4-j.q4_l).std(ddof=1)/np.sqrt(len(j)):.2f})")
l7, l11 = lv.xs(7, level="seed"), lv.xs(11, level="seed"); j = l7.join(l11, rsuffix="_b", how="inner")
print(f"control live7 - live11 (n {len(j)}): gap {np.mean(j.gap - j.gap_b):+.2f} sd {np.std(j.gap - j.gap_b, ddof=1):.2f}, pct {np.mean(j.pct - j.pct_b):+.2f} sd {np.std(j.pct - j.pct_b, ddof=1):.2f}, g1.0 {np.mean(j.g10 - j.g10_b):+.2f} sd {np.std(j.g10 - j.g10_b, ddof=1):.2f}, q4 {np.mean(j.q4 - j.q4_b):+.2f} sd {np.std(j.q4 - j.q4_b, ddof=1):.2f}")
