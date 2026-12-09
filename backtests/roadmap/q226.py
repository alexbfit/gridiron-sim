"""Q226 (roadmap): Showdown TD-role signal. nflverse pbp 2024: per player, red-zone (yardline_100 <= 20) share of team targets + carries
over the previous 4 games, minus the player's overall (all-field) opportunity share over the same games = "TD-role excess". Residual
(actual - our props_synthk2 mean) regressed on it by position, fit weeks 4-9 / hold 10-18 and reverse; within-game Spearman, alone and
combined with Q225's usage-trend shift."""
import os, sys, re, pickle, numpy as np, pandas as pd
from scipy.stats import spearmanr
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa
nm = lambda s: re.sub(r"[^a-z]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", str(s).lower()))
p = pd.read_csv("/home/user/ext/pbp/pbp2024.csv.gz", usecols=["week", "season_type", "posteam", "yardline_100", "play_type", "receiver_player_name", "rusher_player_name", "receiver_player_id", "rusher_player_id"], low_memory=False)
p = p[(p.season_type == "REG") & p.play_type.isin(["pass", "run"])]
p["pid"] = p.receiver_player_id.fillna(p.rusher_player_id); p = p[p.pid.notna()]; p["rz"] = p.yardline_100 <= 20
s = pd.read_csv("/home/user/ext/spw2024.csv.gz"); idn = s.drop_duplicates("player_id").set_index("player_id").player_display_name.map(nm)
p["k"] = p.pid.map(idn)
opp = p.groupby(["posteam", "week", "k"]).agg(all=("rz", "size"), rz=("rz", "sum")).reset_index()
tm = p.groupby(["posteam", "week"]).agg(T=("rz", "size"), TR=("rz", "sum")).reset_index(); opp = opp.merge(tm, on=["posteam", "week"])
F = {}
for (k, t), g in opp.groupby(["k", "posteam"]):
    g = g.set_index("week")
    for w in range(5, 19):
        prev = g[(g.index < w)].tail(4)
        if len(prev) < 3 or prev.TR.sum() < 8: continue
        F[(k, t, w)] = prev.rz.sum() / prev.TR.sum() - prev["all"].sum() / prev["T"].sum()
FIX = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}
G = pickle.load(open(os.path.join(paths.cache("showdown"), "props_synthk2_2024.pkl"), "rb")); R = []
for gk, v in G.items():
    w = int(gk.split("_")[1])
    for q in v["pl"]:
        if q["pos"] not in ("RB", "WR", "TE") or q["proj"] < 2: continue
        R.append(dict(g=gk, wk=w, pos=q["pos"], proj=q["proj"], act=q["act"], x=F.get((nm(q["name"]), FIX.get(q["team"], q["team"]), w), 0.0)))
d = pd.DataFrame(R); d = d[d.wk >= 5]; print("rows", len(d), "nonzero", (d.x != 0).mean().round(2), "corr(res, x) by pos:", {pos: round(np.corrcoef(g.act - g.proj, g.x)[0, 1], 3) for pos, g in d.groupby("pos")})
sp = lambda df, c: np.mean([spearmanr(g[c], g.act)[0] for _, g in df.groupby("g") if len(g) > 5])
for fit, hold in ((d.wk <= 9, d.wk >= 10), (d.wk >= 10, d.wk <= 9)):
    a, b = d[fit], d[hold].copy(); B = {pos: np.polyfit(g.x, g.act - g.proj, 1)[0] for pos, g in a.groupby("pos")}
    b["p2"] = b.proj + b.pos.map(B) * b.x
    print(f"fit {'4-9' if fit.iloc[0] or True else ''}: slopes {({k: round(v, 1) for k, v in B.items()})}  hold Spearman {sp(b, 'proj'):.4f} -> {sp(b, 'p2'):.4f} ({sp(b, 'p2') - sp(b, 'proj'):+.4f})")
