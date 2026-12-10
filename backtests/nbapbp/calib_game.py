"""Game-level score calibration on 2024-25 regular season games: sim vs real residuals around closing lines.
Minutes targets = as-of last-10 average for players who played (scaled to 240)."""
import sys, os, time; sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd
import asof as A, slate as SL, engine as E
P = A.load(); G = pd.read_parquet(os.path.expanduser('~/nbapbp/games.parquet'))
kappa = float(sys.argv[1]); tshock = float(sys.argv[2]); shape = float(sys.argv[3]); ng = int(sys.argv[4]) if len(sys.argv) > 4 else 24
season = int(sys.argv[5]) if len(sys.argv) > 5 else 2025
gs = G[(G.season == season) & (G.stype == 2) & (G.date > f'{season-1}-11-15')].sample(ng, random_state=1)
rng = np.random.default_rng(0)
out = []
def game_inputs(gm, R, pri, pace, lg):
    L = SL.lines().get((gm.date, frozenset((SL.dk(gm.home), SL.dk(gm.away)))))
    if not L: return None
    hs = L[2] if L[0] == SL.dk(gm.home) else -L[2]; tot = L[3]
    tp = ((tot - hs) / 2, (tot + hs) / 2)
    b = P[P.gi == gm.gi]
    pl = []
    for r in b.itertuples():
        m = R.min10.get(r.athlete_id, np.nan)
        pl.append(dict(team=0 if r.home else 1, aid=r.athlete_id, pg=r.pg, tmin=m if m == m else 12.0, tdk=r.dk, name=r.name, act=r.dk, amin=r.min))
    for t in (0, 1):
        s = sum(p['tmin'] for p in pl if p['team'] == t)
        for p in pl:
            if p['team'] == t: p['tmin'] *= 240 / s
    pc = pace.get(gm.home, lg) * pace.get(gm.away, lg) / lg
    return pl, tp, pc
for gm in gs.itertuples():
    R, pri = A.asof(gm.date); pace, lg = A.team_pace(gm.date)
    x = game_inputs(gm, R, pri, pace, lg)
    if x is None: continue
    pl, tp, pc = x
    g = SL.build_game(pl, tp, pc, R, pri)
    g['kappa'] = kappa; g['tshock'] = tshock; g['shape'] = shape
    SL.calibrate(g, rng, mode='raw', iters=3, n=800)
    o = E.simulate(g, 3000, rng)
    sc = o['score']
    dkp = E.dk_points(o)
    T = g['team']; rk = g['rank']
    ssc = []
    for t in (0, 1):
        ix = [k for k in range(len(T)) if T[k] == t and rk[k] <= 3]
        C = np.corrcoef(dkp[:, ix].T); ssc += [C[0, 1], C[0, 2], C[1, 2]]
        bx = [k for k in range(len(T)) if T[k] == t and rk[k] >= 7 and rk[k] <= 9]
        ssc_b = np.corrcoef(dkp[:, ix[:1] + bx].T)[0, 1:]
    out.append(dict(sd0=sc[:, 0].std(), sd1=sc[:, 1].std(), corr=np.corrcoef(sc[:, 0], sc[:, 1])[0, 1], msd=(sc[:, 0] - sc[:, 1]).std(),
                    tsd=sc.sum(1).std(), ss=np.mean(ssc), sb=np.mean(ssc_b), poss=o['poss'].std(0).mean(), ot=(o['nper'] > 4).mean(), mean0=sc[:, 0].mean() - tp[0]))
D = pd.DataFrame(out)
print(f'kappa {kappa} tshock {tshock} shape {shape}:', D.mean().round(3).to_dict(), ' real: team 11.2 corr .27 margin 13.7 total 18.0 OT .045')
