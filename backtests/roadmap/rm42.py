"""RM42: does our field sampler (jobs/contest_sim.sample_field) reproduce real Millionaire fields? 50 main-slate Millys
2024-26 (SaberSim archive). Per slate: a 20K field sampled from (a) SaberSim pre-lock own (proj_own_mme), (b) the real
post-contest own (upper bound), scored on actual points, vs the real field: score quantiles (top 0.1% / 1% / 10%, max of a
20K subsample), duplicate rate in a 20K subsample (share of entries whose 9 players appear more than once), and stack rates."""
import os, sys, re, numpy as np, pandas as pd
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, B); sys.path.insert(0, os.path.dirname(B) + "/jobs")
from contest_sim import sample_field
SS = f"{B}/fields/sabersim/nfl"; N = 20000
mi = pd.read_csv(f"{SS}/millionaire_index.csv"); mi = mi[mi.slate_name.str.contains("Main")].sort_values("entries").groupby("date").tail(1)
SPLIT = re.compile(r"(?:^| )(DST|FLEX|QB|RB|TE|WR) ")
def parse(s):
    parts = SPLIT.split(" " + str(s).strip()); return tuple(sorted(parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)))
SAL = {}
def stats(lineups, pts, P):
    q = np.quantile(pts, [.999, .99, .9]); c = pd.Series(lineups).value_counts(); dup = float((pd.Series(lineups).map(c) > 1).mean())
    st = []
    for L in lineups[:5000]:
        rs = [P.get(n) for n in L]
        if any(r is None for r in rs): continue
        qb = [r for r in rs if r["pos"] == "QB"]
        if not qb: continue
        st.append((sum(r["team"] == qb[0]["team"] and r["pos"] in ("WR", "TE") for r in rs), sum(r["team"] == qb[0]["opp"] and r["pos"] in ("WR", "TE", "RB") for r in rs)))
    sl = [sum(SAL.get(n, 0) for n in L) for L in lineups[:5000]]
    st = np.array(st); return dict(sal=float(np.mean(sl)), sal98=float(np.mean(np.array(sl) >= 49000)), t01=q[0], t1=q[1], t10=q[2], mx=float(np.max(pts)), dup=dup, stack=float((st[:, 0] >= 1).mean()), stack2=float((st[:, 0] >= 2).mean()), back=float((st[:, 1] >= 1).mean()))
out = []
for r in mi.itertuples():
    pf = f"{SS}/players/{os.path.basename(r.slate_dir)}.csv.gz"; ff = f"{SS}/fields/{r.file}"
    if not (os.path.exists(pf) and os.path.exists(ff)): continue
    p = pd.read_csv(pf); p = p[p.proj.notna() & p.pos.notna()].copy()
    if p.empty: continue
    p["pos"] = p.pos.astype(str).str.split("/").str[0]
    P = {row.name: dict(pos=row.pos, team=row.team, opp=row.opp, act=row.actual if row.actual == row.actual else 0) for row in p.itertuples()}
    fr = pd.read_csv(ff, low_memory=False); f = fr[["Points", "Lineup"]].dropna(); rng = np.random.default_rng(7)
    fp = fr[["Player", "FPTS"]].dropna().drop_duplicates("Player").set_index("Player").FPTS.to_dict()   # actuals from the standings (player files miss many 2024 actuals)
    for n_, v_ in P.items():
        if n_ in fp: v_["act"] = float(fp[n_])
    sal_ = dict(zip(p.name, p.salary))
    SAL.clear(); SAL.update(sal_)
    sub = f.sample(min(N, len(f)), random_state=7); real = stats([parse(x) for x in sub.Lineup], f.Points.values, P)
    real["mx"] = float(sub.Points.max())
    pool = [dict(position=row.pos, site_player_id=row.name, salary=row.salary, team=row.team, opponent=row.opp) for row in p.itertuples() if row.pos in ("QB", "RB", "WR", "TE", "DST")]
    res = dict(date=r.date, entries=r.entries, real=real)
    for lab, col in (("ss", "proj_own_mme"),):
        own = {row.name: float(getattr(row, col)) if getattr(row, col) == getattr(row, col) else 0.0 for row in p.itertuples()}
        F = sample_field(pool, own, 50000, N, rng)
        pts = np.array([sum(P[i]["act"] for i in L) for L in F]); res[lab] = stats([tuple(sorted(L)) for L in F], pts, P)
    out.append(res); rr = res
    print(f"{r.date} n {r.entries:6d} | t0.1% real {rr['real']['t01']:.1f} ss {rr['ss']['t01']:.1f} | max20K {rr['real']['mx']:.1f} {rr['ss']['mx']:.1f} | dup {rr['real']['dup']:.3f} {rr['ss']['dup']:.3f} | sal {rr['real']['sal']:.0f} {rr['ss']['sal']:.0f}", flush=True)
import pickle; pickle.dump(out, open(f"{B}/roadmap/rm42.pkl", "wb"))
print("\nmeans over slates (real / sampled from SS own / sampled from actual own):")
for k in ("t01", "t1", "t10", "mx", "dup", "stack", "stack2", "back", "sal", "sal98"):
    a = [np.mean([o[s][k] for o in out]) for s in ("real", "ss")]
    d = [np.mean([o[s][k] - o["real"][k] for o in out]) for s in ("ss",)]; sd = [np.std([o[s][k] - o["real"][k] for o in out]) for s in ("ss",)]
    big = [o for o in out if o["entries"] >= 150000]; dm = np.median([o["ss"][k] - o["real"][k] for o in big])
    print(f"  {k:6s} real {a[0]:9.3f}  ss {a[1]:9.3f} (d {d[0]:+.3f} sd {sd[0]:.3f}; big-field median d {dm:+.3f})")
