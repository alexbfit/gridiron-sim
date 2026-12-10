"""Q520: late-swap replacement key. PA main slates (t375 labs, biggest $3 20-max room), genlab seeds 7/11, entries = t3x4+8 of the
cvar995-ranked 20 (live build key 12/10). Force one random inactive (QB/RB/WR/TE) in each of the 11 distinct lineups (3 inactive seeds),
refill from every valid player (DK positions, cap): key proj (live quick swap: max mean), p90 / cvar995 / k3 of the new lineup total.
Keys use draw set d0, d1 or d2 (3 independent sets: re-draw control). Grade on real actuals: top-0.1% hits among the 11, best gap to
real 10th, prize, mean field pct."""
import os, sys, glob, pickle, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
import q427
from q427 import prep, selc, prize, T38, valid
def cvar(T, q=.005):
    k = max(1, int(round(T.shape[-1] * q))); return np.sort(T, axis=-1)[..., -k:].mean(-1)
def job(args):
    f, seed = args; s = prep(f)
    if s is None: return []
    g = f"{q427.T375}/pools/genlab_{s['cid']}_{seed}_400_avg.pkl"
    if not os.path.exists(g): return []
    pos_ = {k: j for j, k in enumerate(s["keys"])}; L = [tuple(c) for c in pickle.load(open(g, "rb"))["cands"]]; Lj = np.array([[pos_[i] for i in c] for c in L])
    pts, pay = s["pts"], s["pay"]; n = len(pts); t01 = pts[max(0, int(.001 * n) - 1)]; tenth = pts[9]; act = s["act"]; pos = s["pos"]; sal = s["sal"]
    T0 = s["D"][0][Lj].sum(1); k50 = selc(L, cvar(T0), 50); top11 = [list(Lj[j]) for j in k50[:11]]
    mu = s["D"][0].mean(1); rows = []
    for iseed in range(3):
        rng = np.random.default_rng(1000 * iseed + int(s["cid"]) % 997 + seed)
        outs = [int(rng.choice([i for i in e if pos[i] in ("QB", "RB", "WR", "TE")])) for e in top11]
        for dn in range(3):
            X = s["D"][dn]
            for key in ("proj", "p90", "cvar995", "k3"):
                if key == "proj" and dn > 0: continue
                new = []
                for e, o in zip(top11, outs):
                    rest = [i for i in e if i != o]; rp = [pos[i] for i in rest]; room = 50000 - sal[rest].sum()
                    C = np.array([c for c in range(len(pos)) if c not in e and sal[c] <= room and mu[c] > 0 and valid(rp + [pos[c]])])
                    if not len(C): new.append(e); continue
                    if key == "proj": b = C[np.argmax(mu[C])]
                    else:
                        T = X[rest].sum(0)[None, :] + X[C]
                        sc = np.quantile(T, .9, axis=1) if key == "p90" else cvar(T) if key == "cvar995" else T.mean(1) + 3 * T.std(1)
                        b = C[np.argmax(sc)]
                    new.append(rest + [int(b)])
                A11 = np.array([act[e].sum() for e in new]); a = A11[np.r_[np.tile(np.arange(3), 4), np.arange(3, 11)]]
                rk = np.searchsorted(-pts, -a - .005, side="right")
                rows.append(dict(yr=s["yr"], cid=s["cid"], seed=seed, iseed=iseed, draw=dn, key=key, t01=int((A11 >= t01).sum()), gap10=float(A11.max() - tenth),
                                 prize=float(prize(a, pts, pay).sum()), mp=float(1 - rk.mean() / n), ract=float(np.mean([act[e].sum() for e in new]))))
    print(s["cid"], seed, flush=True); return rows
if __name__ == "__main__":
    jobs = [(f, sd) for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")) for sd in (7, 11)]; rows = []
    with Pool(4) as p:
        for r in p.imap_unordered(job, jobs): rows += r
    df = pd.DataFrame(rows); df.to_pickle("/home/user/q520.pkl"); pd.set_option("display.width", 250)
    print(df.groupby(["yr", "key"])[["t01", "gap10", "prize", "mp", "ract"]].mean().round(3))
    b = df[df.key == "proj"].set_index(["cid", "seed", "iseed"])
    for k in ("p90", "cvar995", "k3"):
        for yr in ("2024", "2025", "all"):
            x = df[(df.key == k) & ((df.yr == yr) if yr != "all" else True)]; bb = b.loc[x.set_index(["cid", "seed", "iseed"]).index]
            o = []
            for c in ("t01", "gap10", "prize", "mp", "ract"):
                d = x[c].values - bb[c].values; o.append(f"{c} {d.mean():+.3f} (t {d.mean() / (d.std(ddof=1) / np.sqrt(len(d)) + 1e-12):+.1f})")
            print(k, "vs proj", yr, len(x), " | ".join(o))
    # re-draw control: same key, d1/d2 vs d0
    for k in ("p90", "cvar995", "k3"):
        a0 = df[(df.key == k) & (df.draw == 0)].set_index(["cid", "seed", "iseed"])
        for dn in (1, 2):
            a1 = df[(df.key == k) & (df.draw == dn)].set_index(["cid", "seed", "iseed"]).loc[a0.index]
            d = a1.mp.values - a0.mp.values; g = a1.gap10.values - a0.gap10.values
            print("redraw", k, f"d{dn}-d0 mp {d.mean():+.4f} (t {d.mean() / (d.std(ddof=1) / np.sqrt(len(d))):+.1f}) gap10 {g.mean():+.2f} (t {g.mean() / (g.std(ddof=1) / np.sqrt(len(g))):+.1f})")
