"""Q238: news_notes adjustments as a signed signal with a fitted scale. Signal = news proj - base proj (cuts/excludes included).
Fit lam in act - base = lam * signal on wk 3-8, hold 9-13; within-game Spearman with base + lam * signal vs base (games with any note)."""
import os, sys, pickle, numpy as np
from scipy.stats import spearmanr
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
C = paths.cache("weekly"); D = os.path.dirname(os.path.abspath(__file__)); NEWS = {}
for r in open(f"{D}/news_2026.txt").read().strip().split(";"):
    w, i, a, v = r.split("|"); NEWS.setdefault(int(w), {})[i] = (a, float(v) if v else None)
rows = {}
for W in range(3, 14):
    try: P = pickle.load(open(f"{C}/pool_{W}_7.pkl", "rb"))["players"]
    except FileNotFoundError: continue
    for i, p in P.items():
        if p["act"] is None or not p["proj"]: continue
        s = 0.0
        if i in NEWS.get(W, {}):
            a, v = NEWS[W][i]; new = 0.0 if a == "exclude" else (p["proj"] * v if a == "scale" else v); s = new - p["proj"]
        g = p.get("game") or tuple(sorted((p.get("team"), p.get("opp"))))
        rows.setdefault(W, []).append((g, p["proj"], s, p["act"]))
def fit(ws, kind):
    x = np.array([r[2] for W in ws for r in rows.get(W, []) if r[2] != 0 and (kind == "all" or (kind == "boost") == (r[2] > 0))])
    y = np.array([r[3] - r[1] for W in ws for r in rows.get(W, []) if r[2] != 0 and (kind == "all" or (kind == "boost") == (r[2] > 0))])
    lam = (x * y).sum() / (x * x).sum(); se = np.sqrt(((y - lam * x) ** 2).sum() / (len(x) - 1) / (x * x).sum()); return lam, se, len(x)
for kind in ("all", "boost", "cut"):
    a = fit(range(3, 9), kind); b = fit(range(9, 14), kind); print(f"{kind:5} lam fit wk3-8 {a[0]:.2f} (se {a[1]:.2f}, n {a[2]}) | hold wk9-13 {b[0]:.2f} (se {b[1]:.2f}, n {b[2]})")
lb = fit(range(3, 9), "boost")[0]; lc = fit(range(3, 9), "cut")[0]
for nm, (kb, kc) in {"base": (0, 0), "news as is": (1, 1), "fitted": (lb, lc), "cuts only": (0, 1)}.items():
    out = []
    for W in range(9, 14):
        gs = {}
        for g, b, s, a in rows.get(W, []): gs.setdefault(g, []).append((b + (kb if s > 0 else kc) * s, a, s))
        for g, v in gs.items():
            if len(v) >= 6 and any(x[2] != 0 for x in v): out.append(spearmanr([x[0] for x in v], [x[1] for x in v])[0])
    print(f"hold wk 9-13 within-game Spearman ({len(out)} games with a note) {nm:10} {np.nanmean(out):.4f}")
