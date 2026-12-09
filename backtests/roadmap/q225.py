"""Q225 (roadmap): Showdown usage-trend shift. props_synthk2 games (2024 fit, 2025 hold if present). Per player-week: target share and
carry share (team-level) in the last 3 games vs season-to-date before this week (nflverse stats_player_week). Residual act - proj vs
delta share by position; proj' = proj + b_pos x delta (b fit on 2024); within-game Spearman of proj vs proj' on each year."""
import os, sys, re, pickle, numpy as np, pandas as pd
from scipy.stats import spearmanr
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
def feats(yr):
    d = pd.read_csv(f"/home/user/ext/spw{yr}.csv.gz"); d = d[d.season_type == "REG"].copy()
    tt = d.groupby(["team", "week"])[["targets", "carries"]].transform("sum"); d["ts"] = d.targets / tt.targets.clip(lower=1); d["cs"] = d.carries / tt.carries.clip(lower=1)
    d = d.sort_values("week"); d["k"] = d.player_display_name.map(nm); out = {}
    for (k, tm), g in d.groupby(["k", "team"]):
        g = g.set_index("week")
        for w in range(4, 19):
            prev = g[g.index < w]
            if len(prev) < 4: continue
            l3 = prev.tail(3); out[(k, tm, w)] = (l3.ts.mean() - prev.ts.mean(), l3.cs.mean() - prev.cs.mean())
    return out
FIX = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}
def rows(yr):
    f = os.path.join(paths.cache("showdown"), f"props_synthk2_{yr}.pkl")
    if not os.path.exists(f) or not os.path.exists(f"/home/user/ext/spw{yr}.csv.gz"): return None
    G = pickle.load(open(f, "rb")); F = feats(yr); R = []
    for g, v in G.items():
        w = int(g.split("_")[1])
        for p in v["pl"]:
            if p["pos"] in ("K", "DST", "QB") or p["proj"] < 2: continue
            x = F.get((nm(p["name"]), FIX.get(p["team"], p["team"]), w), (0.0, 0.0))
            R.append(dict(g=g, pos=p["pos"], proj=p["proj"], act=p["act"], dts=x[0], dcs=x[1]))
    return pd.DataFrame(R)
D = {yr: rows(yr) for yr in (2024, 2025)}; D = {k: v for k, v in D.items() if v is not None}
tr = D[2024]; tr["res"] = tr.act - tr.proj; B = {}
for pos, g in tr.groupby("pos"):
    A = np.column_stack([g.dts, g.dcs]); B[pos] = np.linalg.lstsq(A, g.res, rcond=None)[0]; print(pos, "n", len(g), "b (target-share delta, carry-share delta):", B[pos].round(1), " corr res~dts", round(np.corrcoef(g.res, g.dts)[0, 1], 3), "res~dcs", round(np.corrcoef(g.res, g.dcs)[0, 1], 3))
for yr, d in D.items():
    d["p2"] = d.proj + np.array([B.get(p, np.zeros(2)) @ np.array([a, b]) for p, a, b in zip(d.pos, d.dts, d.dcs)])
    for sh in (1.0, 0.5):
        d["p3"] = d.proj + sh * (d.p2 - d.proj)
        s0 = np.mean([spearmanr(g.proj, g.act)[0] for _, g in d.groupby("g") if len(g) > 5]); s1 = np.mean([spearmanr(g.p3, g.act)[0] for _, g in d.groupby("g") if len(g) > 5])
        print(f"{yr} shrink {sh}: games {d.g.nunique()}  within-game Spearman proj {s0:.4f} -> trend-shifted {s1:.4f} ({s1 - s0:+.4f}); nonzero-feature share {(d.dts != 0).mean():.2f}")
# split-half hold-out within 2024 (weeks <= 9 fit, >= 10 hold)
d = D[2024]; d["wk"] = d.g.str.split("_").str[1].astype(int); a, b = d[d.wk <= 9], d[d.wk >= 10]; B2 = {}
for pos, g in a.groupby("pos"): B2[pos] = np.linalg.lstsq(np.column_stack([g.dts, g.dcs]), g.act - g.proj, rcond=None)[0]
b = b.copy(); b["p4"] = b.proj + np.array([B2[p] @ np.array([x, y]) for p, x, y in zip(b.pos, b.dts, b.dcs)])
s0 = np.mean([spearmanr(g.proj, g.act)[0] for _, g in b.groupby("g") if len(g) > 5]); s1 = np.mean([spearmanr(g.p4, g.act)[0] for _, g in b.groupby("g") if len(g) > 5])
print(f"hold wk 10-18 (fit wk 4-9): Spearman {s0:.4f} -> {s1:.4f} ({s1 - s0:+.4f}); fit b:", {k: v.round(1).tolist() for k, v in B2.items()})
for keep in (("RB",), ("WR",), ("TE",)):
    bb = b.copy(); bb["p5"] = [pr + (B2[p] @ np.array([x, y]) if p in keep else 0) for pr, p, x, y in zip(bb.proj, bb.pos, bb.dts, bb.dcs)]
    s1 = np.mean([spearmanr(g.p5, g.act)[0] for _, g in bb.groupby("g") if len(g) > 5]); print(f"  hold, shift only {keep}: {s1 - s0:+.4f}")
# reverse direction: fit wk 10-18, hold wk 4-9
B3 = {pos: np.linalg.lstsq(np.column_stack([g.dts, g.dcs]), g.act - g.proj, rcond=None)[0] for pos, g in b.groupby("pos")}
aa = a.copy(); aa["p6"] = aa.proj + np.array([B3[p] @ np.array([x, y]) for p, x, y in zip(aa.pos, aa.dts, aa.dcs)])
s0a = np.mean([spearmanr(g.proj, g.act)[0] for _, g in aa.groupby("g") if len(g) > 5]); s1a = np.mean([spearmanr(g.p6, g.act)[0] for _, g in aa.groupby("g") if len(g) > 5])
print(f"reverse: fit wk 10-18, hold wk 4-9: {s0a:.4f} -> {s1a:.4f} ({s1a - s0a:+.4f}); b:", {k: v.round(1).tolist() for k, v in B3.items()})
