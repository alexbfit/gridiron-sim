"""Q227 (roadmap): does our classic ROI vary predictably by pre-lock slate features? q145 live 20 in real $3 20-max rooms, per Sunday
ROI (seeds pooled). Features from the t375 lab: games, top pre-lock own, ownership HHI (top 20 players), max game total and sd of totals
(nfldata closing lines), sd of our k3 scores (spread of the pool). Spearman per feature on 2024 and 2025; a 2-way room-count rule
(2 rooms below the 2024 median feature, 5 above) vs fixed 3 in Q220 log-growth units (B 50) on 2025."""
import glob, pickle, numpy as np, pandas as pd
from scipy.stats import spearmanr
q = pd.read_pickle("q145.pkl"); q = q[(q.arm == "live20") & (q.cap == 20) & (q.fee == 3)]
roi = q.groupby("date").apply(lambda g: g.prize.sum() / g.cost.sum()); mult = q.groupby(["date", "cid"]).prize.mean() / 60
gm = pd.read_csv("/home/user/ext/games.csv"); F = {}
for f in sorted(glob.glob("/home/user/t375b/labs/lab_*.pkl")):
    lab = pickle.load(open(f, "rb")); P = lab["P"]; own = np.array([p["own"] for p in P.values() if p["own"] == p["own"]])
    tot = gm[gm.gameday == lab["date"]].total_line.dropna(); games = len({p["game"] for p in P.values()}); top = np.sort(own)[::-1] if len(own) else np.array([np.nan])
    F[lab["date"]] = dict(games=games, top_own=top[0], hhi=(top[:20] ** 2).sum() / 1e4, max_total=tot.max(), sd_total=tot.std())
F = pd.DataFrame(F).T; F["roi"] = roi; F = F.dropna(); F["yr"] = F.index.str[:4]
for c in ("games", "top_own", "hhi", "max_total", "sd_total"):
    print(f"{c:10} Spearman with ROI: 2024 {spearmanr(F[F.yr == '2024'][c], F[F.yr == '2024'].roi)[0]:+.2f}  2025 {spearmanr(F[F.yr == '2025'][c], F[F.yr == '2025'].roi)[0]:+.2f}  (n {sum(F.yr == '2024')}/{sum(F.yr == '2025')})")
rng = np.random.default_rng(5); S = {}
for dt, g in mult.groupby(level=0): S[dt] = g.values
for feat in ("top_own", "hhi"):
    thr = F[F.yr == "2024"][feat].median(); te = F[F.yr == "2025"]
    print(f"\n{feat}: 2024 median {thr:.3f}; 2025 ROI above {te[te[feat] > thr].roi.mean() - 1:+.3f} (n {sum(te[feat] > thr)}) vs below {te[te[feat] <= thr].roi.mean() - 1:+.3f}")
    for Bu in (25, 50):
        res = {}
        for name, rule in (("fixed 3", lambda x: 3), ("2 / 5 by feature", lambda x: 5 if x > thr else 2), ("1 / 5", lambda x: 5 if x > thr else 1)):
            gr = []
            for _ in range(3000):
                w = 1.0
                for dt in rng.choice(list(te.index), 16):
                    k = rule(te.loc[dt, feat]); v = S[dt]; m = rng.choice(v, k).mean(); w += k * (m - 1) / Bu
                    if w <= 0: break
                gr.append(np.log(max(w, 1e-6)) / 16)
            res[name] = np.mean(gr)
        print(f"  B {Bu}: " + "  ".join(f"{k} {v * 100:+.2f}%/Sunday" for k, v in res.items()))
