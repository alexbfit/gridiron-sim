"""Q408a (Alex's storyline idea, descriptive): on real main-slate Millys, take the two highest Vegas-total games. Featured game of a lineup = the game holding 4+ of its 9 players. Among lineups featuring one of the two, how often is it the LESS-owned of the pair (field stack share at lock, and SS pre-lock own sum) for the top 1% vs the whole field? Also: did the less-owned game score more? Run from backtests/sabersim; argv nfldata games.csv."""
import sys, os; sys.path.insert(0, os.getcwd())
import numpy as np, pandas as pd, ssload
gm = pd.read_csv(sys.argv[1]); FIX = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}
tot = {}; real = {}
for r in gm.itertuples():
    for t in (r.home_team, r.away_team): tot[(r.gameday, t)] = r.total_line; real[(r.gameday, t)] = (r.home_score or 0) + (r.away_score or 0)
rows = []
for row in ssload.index():
    if "Main" not in row.get("slate_name", "Main"): continue
    try: z = ssload.field(row)
    except Exception: continue
    pl = z["pl"]; P = z["P"]; pts = z["pts"]; date = row["date"]
    if len(P) < 1000: continue
    gkey = np.array([("-".join(sorted([FIX.get(p["team"], p["team"]), FIX.get(p["opp"], p["opp"])])) if p.get("opp") else "x") for p in pl])
    T = {g: tot.get((date, g.split("-")[0])) for g in set(gkey) if g != "x"}; T = {g: v for g, v in T.items() if v == v and v is not None}
    if len(T) < 4: continue
    g1, g2 = sorted(T, key=lambda g: -T[g])[:2]
    G = gkey[P]; c1 = (G == g1).sum(1); c2 = (G == g2).sum(1); f1 = c1 >= 4; f2 = c2 >= 4
    own = np.array([p.get("proj_own_mme") or 0 for p in pl], float); own = np.nan_to_num(own)
    pre1, pre2 = own[gkey == g1].sum(), own[gkey == g2].sum(); fs1, fs2 = f1.mean(), f2.mean()
    lo_field = 1 if fs1 < fs2 else 2; lo_pre = 1 if pre1 < pre2 else 2
    top = pts >= np.quantile(pts, .99); feat = f1 | f2
    def share(mask, lo): m = mask & feat; return ((f1 if lo == 1 else f2)[m]).sum() / max(m.sum(), 1), m.sum()
    sf, nf = share(np.ones(len(P), bool), lo_field); st, nt = share(top, lo_field); sp_f, _ = share(np.ones(len(P), bool), lo_pre); sp_t, _ = share(top, lo_pre)
    r1 = real.get((date, g1.split("-")[0]), np.nan); r2 = real.get((date, g2.split("-")[0]), np.nan)
    rows.append(dict(date=date, yr=date[:4], entries=len(P), g1=g1, g2=g2, tot1=T[g1], tot2=T[g2], fs1=fs1, fs2=fs2, field_lo=sf, top_lo=st, ntop=nt, pre_field_lo=sp_f, pre_top_lo=sp_t,
                     lo_won=float((r1 < r2) if lo_field == 1 else (r2 < r1)) if r1 == r1 and r2 == r2 else np.nan, lo_won_inv=float((r2 > r1) if lo_field == 1 else (r1 > r2))))
df = pd.DataFrame(rows).drop_duplicates("date"); df.to_pickle("/home/user/q182/q408a.pkl")
print(f"slates {len(df)}; field featuring one of top-2 games: share on the less-owned game {df.field_lo.mean():.3f}, top-1% {df.top_lo.mean():.3f} (diff {(df.top_lo-df.field_lo).mean():+.3f}, se {(df.top_lo-df.field_lo).std()/np.sqrt(len(df)):.3f})")
print(f"pre-lock own version: field {df.pre_field_lo.mean():.3f} top-1% {df.pre_top_lo.mean():.3f}")
print(f"less-owned game outscored the chalk game on {df.lo_won_inv.mean():.2f} of slates")
for y, g in df.groupby("yr"): print(y, len(g), f"field {g.field_lo.mean():.3f} top {g.top_lo.mean():.3f} | lo game scored more {g.lo_won_inv.mean():.2f}")
