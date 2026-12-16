"""YD1 (Q695): does the live sim cross DK's yardage bonus lines (100 rush, 100 receiving, 300 pass yds) at the real rate?
Sim side: as-of dry-run re-sims of 2026 main wk 3-13 (seeds 7/11/13, 5k draws, main's jobs/ of 12/16) with crossing
probabilities dumped per player (packed/ydump). Real side: nflverse 2026 weekly stats (cache/ps2026w.csv); a sim player with no
nflverse row that week counts as no crossing (inactive). Calibration: predicted vs observed crossings by position and by
predicted-probability band, plus by sim mean-yards band."""
import os, sys, gzip, json, glob, re, unicodedata, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def nk(s): s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower(); s = re.sub(r"\b(jr|sr|ii|iii|iv)\b|[^a-z ]", "", s); return " ".join(s.split())
st = pd.read_csv(B + "/cache/ps2026w.csv", low_memory=False); st = st[st.season_type == "REG"] if "season_type" in st else st
st["k"] = st.player_display_name.map(nk); A = st.groupby(["week", "k"])[["passing_yards", "rushing_yards", "receiving_yards"]].sum()
rows = []
for f in sorted(glob.glob(B + "/packed/ydump/s*/sim_DK-2026-*-main.json.gz")):
    sd = f.split("/")[-2]; W = int(re.search(r"2026-(\d+)-main", f).group(1))
    if W > 13: continue
    for r in json.loads(gzip.decompress(open(f, "rb").read())):
        s = (r.get("components") or {}).get("stats") or r.get("stats") or {}
        if not any(k.startswith("p100") or k.startswith("p300") for k in s): continue
        k = (W, nk(r["player_name"])); a = A.loc[k] if k in A.index else None
        base = dict(sd=sd, W=W, name=r["player_name"], pos=r["position"], mean=r["mean"], played=a is not None)
        for key, col, thr in (("p100_rush", "rushing_yards", 100), ("p100_rec", "receiving_yards", 100), ("p300_pass", "passing_yards", 300), ("p100_qbrush", "rushing_yards", 100)):
            if key in s:
                ym = {"p100_rush": "rushing_yards", "p100_rec": "receiving_yards", "p300_pass": "passing_yards", "p100_qbrush": "rushing_yards"}[key]
                rows.append(dict(base, kind=key, p=float(s[key]) / 100, ymean=float(s.get(ym, np.nan)), hit=bool(a is not None and float(a[col]) >= thr), act=float(a[col]) if a is not None else 0.0))
D = pd.DataFrame(rows); D.to_pickle("/home/user/dd/yd1.pkl")
print("rows", len(D), "seeds", D.sd.nunique(), "played share", round(D.drop_duplicates(["W", "name"]).played.mean(), 3))
G = D.groupby(["kind", "pos"]).agg(n=("p", "size"), pred=("p", "sum"), obs=("hit", "sum")); G["pred"] /= D.sd.nunique(); G["obs"] /= D.sd.nunique(); G["ratio"] = G.obs / G.pred
print(G.round(2).to_string())
for kind in ("p100_rush", "p100_rec", "p300_pass"):
    d = D[(D.kind == kind) & (D.p > 0)]
    if not len(d): continue
    d = d.assign(b=pd.cut(d.p, [0, .02, .05, .1, .2, .35, .5, 1.0]))
    t = d.groupby("b", observed=True).agg(n=("p", "size"), pred=("p", "mean"), obs=("hit", "mean")); print("---", kind, "by predicted P"); print(t.round(3).to_string())
    d = d.assign(yb=pd.qcut(d.ymean, 6, duplicates="drop")); t = d.groupby("yb", observed=True).agg(n=("p", "size"), ymean=("ymean", "mean"), act_y=("act", "mean"), pred=("p", "mean"), obs=("hit", "mean"))
    print("---", kind, "by sim mean yards"); print(t.round(3).to_string())
