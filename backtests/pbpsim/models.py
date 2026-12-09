"""League-level play models fit on nflverse pbp, as-of a season (uses only seasons < S, plus weeks < W of S where noted).
Every decision and outcome is a probability or an empirical pool from past plays, weighted toward recent seasons."""
import numpy as np, pandas as pd, pickle, os
from scipy.optimize import minimize
from scipy.sparse import csr_matrix
REC = 0.8            # season weight decay: season S-1 = 1, S-2 = .8, ...
DIST = np.array([1, 2, 3, 5, 8, 11, 16, 100])            # ydstogo bucket upper bounds (<)
def dist_b(x): return np.searchsorted(DIST, np.asarray(x), side='right').clip(0, 7) - 0  # 0..7
YL = np.array([3, 6, 11, 21, 41, 61, 81, 101])             # yardline_100 buckets
def yl_b(x): return np.searchsorted(YL, np.asarray(x), side='right').clip(0, 7)
SD = np.array([-16, -8, -3, 0, 1, 4, 9, 17])               # score diff buckets
def sd_b(x): return np.searchsorted(SD, np.asarray(x), side='right')      # 0..8
def tm_b(qtr, gsr, hsr):
    """0 Q1, 1 Q2 >2min, 2 Q2 2min, 3 Q3, 4 Q4 >8min, 5 Q4 4-8, 6 Q4 2-4, 7 Q4 <2 / OT"""
    qtr, gsr, hsr = map(np.asarray, (qtr, gsr, hsr))
    out = np.where(qtr == 1, 0, np.where(qtr == 2, np.where(hsr > 120, 1, 2), np.where(qtr == 3, 3,
          np.where(gsr > 480, 4, np.where(gsr > 240, 5, np.where(gsr > 120, 6, 7))))))
    return np.where(qtr >= 5, 7, out)
ZONE = np.array([3, 6, 11, 21, 41, 101])                    # outcome-pool zones: 1-2, 3-5, 6-10, 11-20, 21-40, 41+
def zone_b(x): return np.searchsorted(ZONE, np.asarray(x), side='right').clip(0, 5)
def dcls(d, dist): # down/distance class for outcome pools: 0 short (<=3), 1 normal, 2 long (>=8 on 2nd-4th)
    d, dist = np.asarray(d), np.asarray(dist)
    return np.where(dist <= 3, 0, np.where((dist >= 8) & (d >= 2), 2, 1))

def logit_fit(X, y, w, l2=1.0, off=None):
    off = np.zeros(len(y)) if off is None else off
    def f(b):
        z = X @ b + off; p = 1 / (1 + np.exp(-z))
        ll = -(w * (y * np.log(p + 1e-12) + (1 - y) * np.log(1 - p + 1e-12))).sum() + l2 * (b[1:] ** 2).sum()
        g = X.T @ (w * (p - y)) + 2 * l2 * np.r_[0, b[1:]]
        return ll, g
    return minimize(f, np.zeros(X.shape[1]), jac=True, method='L-BFGS-B').x

def softmax_fit(X, Y, w, l2=1.0):
    K = Y.shape[1]; nf = X.shape[1]
    def f(b):
        B = b.reshape(nf, K); Z = X @ B; Z -= Z.max(1, keepdims=True); E = np.exp(Z); P = E / E.sum(1, keepdims=True)
        ll = -(w[:, None] * Y * np.log(P + 1e-12)).sum() + l2 * (B[1:] ** 2).sum()
        G = X.T @ (w[:, None] * (P - Y)); G[1:] += 2 * l2 * B[1:]
        return ll, G.ravel()
    return minimize(f, np.zeros(nf * K), jac=True, method='L-BFGS-B').x.reshape(nf, K)

def design_pass(down, dist, yl, sdiff, tmb, gtg):
    """one-hot design: intercept, down x dist (32), yardline (8), scorediff x time (72), goal-to-go (1)."""
    n = len(down); cols = []
    dd = (np.clip(down, 1, 4) - 1) * 8 + dist_b(dist); cols.append(1 + dd)
    cols.append(33 + yl_b(yl)); cols.append(41 + sd_b(sdiff) * 8 + tmb)
    rows = np.repeat(np.arange(n), 3); c = np.stack(cols, 1).ravel()
    X = csr_matrix((np.ones(3 * n), (rows, c)), shape=(n, 114)).tolil()
    X[:, 0] = 1; X[:, 113] = np.asarray(gtg, float)[:, None]
    return X.tocsr()

def design_4th(dist, yl, sdiff, tmb):
    n = len(dist); ylb = np.clip(np.asarray(yl) // 5, 0, 19).astype(int); db = np.clip(np.searchsorted([2, 3, 4, 6, 9], dist, side='right'), 0, 5)
    rows = np.repeat(np.arange(n), 3); c = np.stack([1 + ylb, 21 + db, 27 + sd_b(sdiff) * 8 + tmb], 1).ravel()
    X = csr_matrix((np.ones(3 * n), (rows, c)), shape=(n, 99)).tolil(); X[:, 0] = 1
    # interaction yardline x short (<=2) so 4th-and-1 at midfield differs from 4th-and-6
    return X.tocsr()

def load_plays():
    return pd.read_parquet('/root/nfl/plays.parquet')

def scrimmage(d):
    s = d[d.play_type.isin(['pass', 'run']) & d.down.notna() & (d.qb_kneel != 1) & (d.qb_spike != 1) & (d.two_point_attempt != 1)].copy()
    s['tmb'] = tm_b(s.qtr, s.game_seconds_remaining, s.half_seconds_remaining)
    return s

def fit_league(d, S):
    """Fit everything from seasons < S (recency weighted). Returns a dict of tables."""
    h = d[(d.season < S) & (d.season_type == 'REG')]
    wt = lambda s: REC ** (S - 1 - s.values)
    M = {'S': S}
    s = scrimmage(h)
    # ---- dropback vs designed run on downs 1-3 (and 4th-down go plays)
    X = design_pass(s.down.values, s.ydstogo.values, s.yardline_100.values, s.score_differential.values, s.tmb.values, (s.ydstogo >= s.yardline_100).values)
    y = (s['pass'] == 1).values.astype(float); w = wt(s.season)
    M['pass_b'] = logit_fit(X, y, w, l2=2.0)
    s['p_pass'] = 1 / (1 + np.exp(-(X @ M['pass_b'])))
    # ---- 4th down: go / FG / punt
    f4 = h[(h.down == 4) & h.play_type.isin(['pass', 'run', 'field_goal', 'punt']) & (h.qb_kneel != 1)].copy()
    f4['tmb'] = tm_b(f4.qtr, f4.game_seconds_remaining, f4.half_seconds_remaining)
    X4 = design_4th(f4.ydstogo.values, f4.yardline_100.values, f4.score_differential.values, f4.tmb.values)
    Y4 = np.stack([f4.play_type.isin(['pass', 'run']), f4.play_type == 'field_goal', f4.play_type == 'punt'], 1).astype(float)
    M['fourth_B'] = softmax_fit(X4, Y4, wt(f4.season), l2=2.0)
    Z = X4 @ M['fourth_B']; P4 = np.exp(Z - Z.max(1, keepdims=True)); P4 /= P4.sum(1, keepdims=True)
    f4['p_go'] = P4[:, 0]
    # ---- field goals: make prob by distance (recent kickers are better: weight recency strongly)
    fg = h[h.play_type == 'field_goal']; x = fg.kick_distance.values; yv = (fg.field_goal_result == 'made').values.astype(float)
    Xf = np.stack([np.ones(len(x)), (x - 40) / 10, ((x - 40) / 10) ** 2], 1); M['fg_b'] = logit_fit(Xf, yv, wt(fg.season) ** 2, l2=0.01)
    xp = h[h.play_type == 'extra_point']; M['xp'] = float(np.average(xp.extra_point_result == 'good', weights=wt(xp.season) ** 2))
    # ---- outcome pools (recent 4 seasons, weights kept for sampling)
    r = s[s.season >= S - 4].copy(); r['w'] = wt(r.season); r['z'] = zone_b(r.yardline_100); r['dc'] = dcls(r.down, r.ydstogo)
    db = r[r['pass'] == 1]
    tb = db.groupby(['z', 'dc']).apply(lambda g: pd.Series({'sack': np.average(g.sack == 1, weights=g.w),
            'scr': np.average((g.qb_scramble == 1)[g.sack != 1], weights=g.w[g.sack != 1])}), include_groups=False)
    M['sack_rate'] = tb['sack'].to_dict(); M['scr_rate'] = tb['scr'].to_dict()
    def pool(g, cols):
        return {k: (v[cols].to_numpy(float), v.w.to_numpy(float) / v.w.sum()) for k, v in g}
    att = db[(db.sack != 1) & (db.qb_scramble != 1) & (db.pass_attempt == 1) & db.receiver_player_id.notna()].copy()
    pos = player_pos(d); att['tpos'] = att.receiver_player_id.map(pos).map(lambda p: p if p in ('RB', 'WR', 'TE') else 'WR')
    att['ydsx'] = np.where(att.touchdown == 1, att.yardline_100, att.yards_gained)
    cr = att.groupby(['tpos', 'z', 'dc']).apply(lambda g: pd.Series({'cr': np.average(g.complete_pass == 1, weights=g.w), 'int': np.average(g.interception == 1, weights=g.w)}), include_groups=False)
    M['cr'] = cr['cr'].to_dict(); M['int'] = cr['int'].to_dict()
    M['comp_pool'] = pool(att[att.complete_pass == 1].groupby(['tpos', 'z', 'dc']), ['ydsx', 'fumble_lost', 'touchdown'])
    M['incomp_ay'] = None
    sk = db[db.sack == 1]; M['sack_pool'] = pool(sk.groupby('z'), ['yards_gained', 'fumble_lost'])
    sc = db[(db.qb_scramble == 1)].copy(); sc['ydsx'] = np.where(sc.touchdown == 1, sc.yardline_100, sc.yards_gained); M['scr_pool'] = pool(sc.groupby('z'), ['ydsx', 'fumble_lost', 'touchdown'])
    ru = r[(r.rush == 1) & (r.qb_scramble != 1) & r.rusher_player_id.notna()].copy(); ru['rpos'] = ru.rusher_player_id.map(pos).map(lambda p: p if p in ('RB', 'QB') else 'WR')
    ru['ydsx'] = np.where(ru.touchdown == 1, ru.yardline_100, ru.yards_gained)
    M['run_pool'] = pool(ru.groupby(['rpos', 'z', 'dc']), ['ydsx', 'fumble_lost', 'touchdown'])
    M['pos_ypr'] = att[att.complete_pass == 1].groupby('tpos').apply(lambda g: np.average(g.yards_gained, weights=g.w), include_groups=False).to_dict()
    M['pos_ypc'] = ru.groupby('rpos').apply(lambda g: np.average(g.yards_gained, weights=g.w), include_groups=False).to_dict()
    # INT / fumble return TDs (for DST)
    M['int_td'] = float(np.average(db[db.interception == 1].return_touchdown == 1, weights=db[db.interception == 1].w))
    fl = r[r.fumble_lost == 1]; M['fum_td'] = float(np.average(fl.return_touchdown == 1, weights=fl.w))
    # ---- special teams pools (last 2 seasons: kickoff rules changed 2024)
    k = h[(h.play_type == 'kickoff') & (h.season >= S - 2)].copy()
    nxt = h.groupby('game_id').yardline_100.shift(-1).loc[k.index]
    k['start'] = nxt; k = k[k.start.notna() & (k.return_touchdown != 1)]; kw = wt(k.season) ** 3
    M['ko_pool'] = (k.start.to_numpy(float), kw / kw.sum()); M['ko_td'] = float((h[(h.play_type == 'kickoff') & (h.season >= S - 2)].return_touchdown == 1).mean())
    p = h[(h.play_type == 'punt') & (h.season >= S - 4)].copy(); nxt = h.groupby('game_id').yardline_100.shift(-1).loc[p.index]
    p['new'] = nxt; p = p[p.new.notna()]; p['pb'] = np.clip(p.yardline_100 // 10, 0, 9)
    p['w'] = wt(p.season); M['punt_pool'] = pool(p.groupby('pb'), ['new', 'return_touchdown', 'punt_blocked'])
    # ---- clock: seconds from this snap to the next, by class and situation
    g = h[h.season >= S - 3].copy(); g['nxt'] = g.groupby(['game_id', 'qtr']).game_seconds_remaining.shift(-1)
    g['el'] = g.game_seconds_remaining - g.nxt; g = g[g.play_type.isin(['pass', 'run']) & g.el.between(0, 60)]
    g['cls'] = np.where((g.touchdown == 1) | (g.interception == 1) | (g.fumble_lost == 1), -1,
                np.where((g['pass'] == 1) & (g.complete_pass != 1) & (g.sack != 1) & (g.qb_scramble != 1), 0, np.where(g.out_of_bounds == 1, 0, 1)))
    g = g[g.cls >= 0]; trail = g.score_differential < 0
    g['sit'] = np.where(((g.qtr == 4) & (g.game_seconds_remaining < 300) & trail) | ((g.qtr == 2) & (g.half_seconds_remaining < 120)), 1,
               np.where((g.qtr == 4) & (g.game_seconds_remaining < 300) & (g.score_differential > 0), 2, 0))
    g['w'] = wt(g.season)
    M['clock_pool'] = pool(g.groupby(['cls', 'sit']), ['el'])
    # ---- team / coach tendencies need the residuals: keep compact per-play residual tables
    M['_pass_res'] = s[['season', 'week', 'game_id', 'posteam', 'coach', 'pass', 'p_pass']].assign(neutral=((s.tmb <= 5) & s.score_differential.between(-10, 10)))
    M['_go_res'] = f4[['season', 'week', 'game_id', 'posteam', 'coach', 'play_type', 'p_go']]
    return M

_POS = None
def player_pos(d=None):
    global _POS
    if _POS is None:
        P = {}
        for y in (2024, 2025, 2026):
            st = pd.read_csv(f'/root/nfl/stats_{y}.csv.gz', usecols=['player_id', 'position'], low_memory=False)
            P.update(dict(zip(st.player_id, st.position)))
        fp = '/root/nfl/players.csv'
        if os.path.exists(fp):
            pl = pd.read_csv(fp, usecols=['gsis_id', 'position'], low_memory=False).dropna()
            for a, b in zip(pl.gsis_id, pl.position):
                P.setdefault(a, b)
        _POS = P
    return _POS

# ------------------------------------------------------------------ penalties, two-point tries, weather (added 12/9)
PRE = {'False Start', 'Delay of Game', 'Illegal Shift', 'Illegal Motion', 'Defensive Offside', 'Neutral Zone Infraction', 'Encroachment',
       'Defensive Too Many Men on Field', 'Offensive Too Many Men on Field', 'Defensive Delay of Game', 'Illegal Formation', 'Illegal Substitution'}
def snaps(h):
    """every scrimmage snap incl. accepted-penalty no-plays (downs 1-4, no kneels / spikes / 2pt / kicks)."""
    x = h[h.down.notna() & (h.qb_kneel != 1) & (h.qb_spike != 1) & (h.two_point_attempt != 1) &
          (h.play_type.isin(['pass', 'run']) | ((h.play_type == 'no_play') & (h.penalty == 1)))].copy()
    x['side'] = np.where(x.penalty_team == x.posteam, 'off', 'def')
    nop = x.play_type == 'no_play'; desc = x.desc.fillna('').str.lower()
    x['pcls'] = np.where(~(x.penalty == 1), 'none', np.where(nop & x.penalty_type.isin(PRE), 'pre', np.where(nop, 'live', 'with')))
    passy = desc.str.contains(' pass |sacked|scrambles|pass interference|illegal contact|roughing the passer|ineligible downfield', regex=True)
    x['kind'] = np.where(nop, np.where(passy, 'pass', 'run'), np.where(x['pass'] == 1, 'pass', 'run'))
    return x

def fit_extras(d, S, M):
    h = d[(d.season < S) & (d.season_type == 'REG') & (d.season >= S - 4)]
    wt = lambda s: REC ** (S - 1 - s.values)
    x = snaps(h); x['w'] = wt(x.season); W = x.w.sum()
    pre = x[x.pcls == 'pre']
    M['pen_pre_rate'] = {sd: float(pre[pre.side == sd].w.sum() / W) for sd in ('off', 'def')}
    sgn = lambda r: np.where(r.side == 'off', -1, 1) * r.penalty_yards.fillna(0)
    def pl(r): return (np.stack([sgn(r), r.first_down_penalty.fillna(0)], 1).astype(float), r.w.to_numpy(float) / r.w.sum())
    M['pen_pre_pool'] = {sd: pl(pre[pre.side == sd]) for sd in ('off', 'def')}
    for c in ('live', 'with'):
        r = x[x.pcls == c]; M[f'pen_{c}_rate'] = {}; M[f'pen_{c}_pool'] = {}
        for k in ('pass', 'run'):
            Wk = x[(x.kind == k) & (x.pcls != 'pre')].w.sum()
            for sd in ('off', 'def'):
                rr = r[(r.kind == k) & (r.side == sd)]
                M[f'pen_{c}_rate'][(k, sd)] = float(rr.w.sum() / Wk); M[f'pen_{c}_pool'][(k, sd)] = pl(rr)
    # two-point decision: by score difference after the TD (offense view) and Q4 flag; success rate; pass share
    t = h[(h.extra_point_attempt == 1) | (h.two_point_attempt == 1)].copy()
    t['diff'] = np.clip(t.score_differential, -16, 16).astype(int); t['late'] = (t.qtr >= 4).astype(int); t['two'] = (t.two_point_attempt == 1).astype(float)
    t['w'] = wt(t.season) ** 2
    g = t.groupby(['diff', 'late']).apply(lambda r: ((r.two * r.w).sum() + 2 * np.average(t.two, weights=t.w)) / (r.w.sum() + 2), include_groups=False)
    M['two_rate'] = g.to_dict()
    tp = t[t.two == 1]; M['two_succ'] = float(np.average(tp.two_point_conv_result == 'success', weights=tp.w)); M['two_pass'] = float(np.average(tp['pass'] == 1, weights=tp.w))
    # weather: wind above 10 mph (outdoor games) on completion logit, dropback logit, FG make logit (per mph); from all seasons < S since 2016
    hh = d[(d.season < S) & (d.season_type == 'REG')]
    out = hh[hh.roof.isin(['outdoors', 'open']) & hh.wind.notna()]
    wx = lambda r: np.clip(r.wind - 10, 0, 25)
    a = scrimmage(out); a = a[(a['pass'] == 1) & (a.pass_attempt == 1) & (a.sack != 1) & (a.qb_scramble != 1)]
    base = a.complete_pass.mean(); X = np.stack([np.ones(len(a)), wx(a)], 1)
    M['wind_cr'] = float(logit_fit(X, (a.complete_pass == 1).values.astype(float), np.ones(len(a)), l2=0.0)[1])
    a = scrimmage(out); X = design_pass(a.down.values, a.ydstogo.values, a.yardline_100.values, a.score_differential.values, a.tmb.values, (a.ydstogo >= a.yardline_100).values)
    off = X @ M['pass_b']; M['wind_pass'] = float(logit_fit(np.stack([np.ones(len(a)), wx(a)], 1), (a['pass'] == 1).values.astype(float), np.ones(len(a)), l2=0.0, off=off)[1])
    fg = out[out.play_type == 'field_goal']; z = (fg.kick_distance.values - 40) / 10
    off = M['fg_b'][0] + M['fg_b'][1] * z + M['fg_b'][2] * z * z
    M['wind_fg'] = float(logit_fit(np.stack([np.ones(len(fg)), wx(fg)], 1), (fg.field_goal_result == 'made').values.astype(float), np.ones(len(fg)), l2=0.0, off=off)[1])
    return M

def rates_asof(d, S, W):
    """team offense / defense penalty-rate multipliers and referee (crew) multipliers, as of (S, W), shrunk."""
    h = d[(d.season_type == 'REG') & (d.season >= S - 2) & ((d.season < S) | ((d.season == S) & (d.week < W)))]
    x = snaps(h); x['w'] = np.where(x.season == S, 1.0, np.where(x.season == S - 1, .6, .3))
    ref = GAMES_REF.get
    x['ref'] = x.game_id.map(GAMES_REF)
    pen = x.pcls != 'none'; W_ = x.w.sum()
    lo = float((x.w * (pen & (x.side == 'off'))).sum() / W_); ld = float((x.w * (pen & (x.side == 'def'))).sum() / W_)
    o = x.groupby('posteam').apply(lambda r: ((r.w * ((r.pcls != 'none') & (r.side == 'off'))).sum() + 400 * lo) / ((r.w.sum() + 400) * lo), include_groups=False).to_dict()
    df = x.groupby('defteam').apply(lambda r: ((r.w * ((r.pcls != 'none') & (r.side == 'def'))).sum() + 400 * ld) / ((r.w.sum() + 400) * ld), include_groups=False).to_dict()
    la = lo + ld
    cr = x.groupby('ref').apply(lambda r: ((r.w * (r.pcls != 'none')).sum() + 800 * la) / ((r.w.sum() + 800) * la), include_groups=False).to_dict()
    return o, df, cr

_g = pd.read_csv('/root/nfl/games.csv', usecols=['game_id', 'referee'])
GAMES_REF = dict(zip(_g.game_id, _g.referee))

if __name__ == '__main__':
    import sys, time
    d = load_plays()
    for S in [int(a) for a in sys.argv[1:]] or [2024, 2025]:
        t = time.time(); M = fit_league(d, S); M = fit_extras(d, S, M); pickle.dump(M, open(f'/root/nfl/league_{S}.pkl', 'wb')); print(S, 'fit', round(time.time() - t), 's')

