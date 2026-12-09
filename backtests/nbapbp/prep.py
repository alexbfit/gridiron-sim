"""ESPN (sportsdataverse) NBA pbp + box -> per player-game box/rates, on-court seconds per game-minute slot, fouls-by-slot,
per-game margin path. Seasons 2024 (=2023-24) .. 2027 (=2026-27).
Outputs ~/nbapbp/: games.parquet, pg.parquet, occ.npy [pg, S] seconds on court per slot, pf.npy [pg, S] fouls at slot start,
margin.npy [game, S] home-away margin at slot start (S = 48 + 3*5 = 63 slots, OT slots 5 min each)."""
import sys, os
import numpy as np, pandas as pd
from multiprocessing import Pool
R = os.path.expanduser('~/nbapbp/raw'); O = os.path.expanduser('~/nbapbp')
S = 63
COLS = ['game_id', 'game_play_number', 'sequence_number', 'type_text', 'text', 'away_score', 'home_score', 'period_number',
        'clock_minutes', 'clock_seconds', 'clock_display_value', 'scoring_play', 'score_value', 'team_id', 'athlete_id_1', 'athlete_id_2',
        'shooting_play', 'points_attempted', 'home_team_id', 'away_team_id']

def secs(period, clock):
    if period <= 4:
        return (period - 1) * 720 + (720 - clock)
    return 2880 + (period - 5) * 300 + (300 - clock)

def pstart(p):
    return (p - 1) * 720 if p <= 4 else 2880 + (p - 5) * 300

def plen(p):
    return 720 if p <= 4 else 300

def slot_edges():
    e = [i * 60 for i in range(49)]
    for k in range(1, 4):
        e.append(2880 + k * 300)
    return np.array(e, float)
EDGES = slot_edges()

def add_interval(acc, a, b):
    """add seconds of [a,b) into slot accumulator acc[S]"""
    if b <= a: return
    i = np.searchsorted(EDGES, a, side='right') - 1
    while a < b and i < S:
        hi = min(b, EDGES[i + 1]); acc[i] += hi - a; a = hi; i += 1

def clock_of(r):
    cd = str(r.clock_display_value)
    try:
        if ':' in cd:
            m, s = cd.split(':'); return int(m) * 60 + float(s)
        return float(cd)
    except Exception:
        return float(r.clock_minutes or 0) * 60 + float(r.clock_seconds or 0)

def one_game(args):
    gid, ev, roster, starters = args       # roster: {athlete: team}, starters: {team: set}
    ev = ev.sort_values('game_play_number')
    players = list(roster)
    pix = {a: i for i, a in enumerate(players)}
    occ = np.zeros((len(players), S), np.float32)
    pfs = np.zeros((len(players), S), np.int8)
    fouls = np.zeros(len(players), int)
    st = {k: dict(fga2=0, fgm2=0, fga3=0, fgm3=0, ast2=0, ast3=0, blkd=0, and1=0, sh2=0, sh3=0, bon=0, fta=0, ftm=0,
                  pf_sh=0, pf_nsh=0, pf_off=0) for k in players}
    tm = {}
    margin = np.full(S, np.nan, np.float32)
    teams = sorted(set(roster.values()))
    rows = ev.itertuples(index=False)
    ev = list(rows)
    nper = max(int(r.period_number) for r in ev)
    nper = min(nper, 7)
    # period starters
    oncourt = {}
    prev_end = {t: set(starters.get(t, set())) for t in teams}
    last_t = {}
    lines_by_period = {}
    for p in range(1, nper + 1):
        pe = [r for r in ev if int(r.period_number) == p]
        first = {}
        for r in pe:
            tt = str(r.type_text)
            if tt == 'Substitution':
                a_in, a_out = r.athlete_id_1, r.athlete_id_2
                if a_in in roster and a_in not in first: first[a_in] = 'in'
                if a_out in roster and a_out not in first: first[a_out] = 'play'
            else:
                for a in (r.athlete_id_1, r.athlete_id_2):
                    if a in roster and a not in first:
                        if 'Technical' in tt or 'Ejection' in tt: continue
                        first[a] = 'play'
        lin = {}
        for t in teams:
            s5 = [a for a, k in first.items() if k == 'play' and roster[a] == t]
            if p == 1 and starters.get(t) and len(starters[t]) == 5:
                s5 = list(starters[t])
            if len(s5) < 5:
                for a in prev_end[t]:
                    if a not in s5 and first.get(a) != 'in': s5.append(a)
                    if len(s5) == 5: break
            lin[t] = list(s5)[:7]
        # walk the period
        t0 = pstart(p)
        start = {a: t0 for t in teams for a in lin[t]}
        cur = {t: set(lin[t]) for t in teams}
        for r in pe:
            tt = str(r.type_text)
            ts = secs(p, clock_of(r))
            ts = min(max(ts, t0), t0 + plen(p))
            if tt == 'Substitution':
                a_in, a_out = r.athlete_id_1, r.athlete_id_2
                if a_out in roster:
                    t = roster[a_out]
                    if a_out in cur[t]:
                        add_interval(occ[pix[a_out]], start.pop(a_out, t0), ts); cur[t].discard(a_out)
                if a_in in roster:
                    t = roster[a_in]
                    if a_in not in cur[t]:
                        cur[t].add(a_in); start[a_in] = ts
            elif 'Foul' in tt and 'Technical' not in tt and 'Turnover' not in tt and r.athlete_id_1 in roster:
                a = r.athlete_id_1; k = pix[a]
                fouls[k] += 1
                si = int(np.searchsorted(EDGES, ts, side='right'))
                if si < S: pfs[k, si:] = np.minimum(fouls[k], 6)
                if 'Shooting' in tt: st[a]['pf_sh'] += 1
                elif 'Offensive' in tt: st[a]['pf_off'] += 1
                else: st[a]['pf_nsh'] += 1
        for t in teams:
            for a in cur[t]:
                add_interval(occ[pix[a]], start.get(a, t0), t0 + plen(p))
            prev_end[t] = set(cur[t])
    # shots, FT trips, margin
    last_made = {}       # (team, clock) -> shooter of made FG at that clock
    last_foul = {}       # clock -> type of last foul
    for r in ev:
        tt = str(r.type_text); p = int(r.period_number)
        ts = secs(p, clock_of(r))
        si = min(int(np.searchsorted(EDGES, ts, side='right')) - 1, S - 1)
        try: margin[si + 1 if si + 1 < S else si] = float(r.home_score) - float(r.away_score)
        except Exception: pass
        a1 = r.athlete_id_1
        if tt.startswith('Free Throw'):
            if a1 in roster:
                s = st[a1]; s['fta'] += 1; s['ftm'] += int(bool(r.scoring_play))
                if ' 1 of ' in tt and 'Technical' not in tt and 'Flagrant' not in tt and 'Clear' not in tt:
                    n = tt.split(' of ')[-1].strip()
                    key = (p, ts)
                    if n == '1':
                        if last_made.get((roster[a1], key)) == a1: s['and1'] += 1
                    elif n == '2':
                        if 'Shooting' in last_foul.get(key, ''): s['sh2'] += 1
                        else: s['bon'] += 1
                    elif n == '3':
                        s['sh3'] += 1
            continue
        if 'Foul' in tt:
            last_foul[(p, ts)] = tt
        if bool(r.shooting_play) and a1 in roster:
            three = (r.points_attempted == 3) if r.points_attempted == r.points_attempted else ('three point' in str(r.text))
            s = st[a1]
            made = bool(r.scoring_play)
            if three:
                s['fga3'] += 1; s['fgm3'] += made
                if made and r.athlete_id_2 == r.athlete_id_2 and r.athlete_id_2 in roster: s['ast3'] += 1
            else:
                s['fga2'] += 1; s['fgm2'] += made
                if made and r.athlete_id_2 == r.athlete_id_2 and r.athlete_id_2 in roster: s['ast2'] += 1
            if not made and r.athlete_id_2 in roster and roster.get(r.athlete_id_2) != roster[a1]: s['blkd'] += 1
            if made: last_made[(roster[a1], (p, ts))] = a1
    # forward fill margin
    m = 0.0
    for i in range(S):
        if np.isnan(margin[i]): margin[i] = m
        else: m = margin[i]
    margin[0] = 0
    return gid, players, occ, pfs, st, margin, nper

def main():
    games = []; pgs = []; occs = []; pfss = []; margins = []
    for season in (2024, 2025, 2026, 2027):
        pbp = pd.read_parquet(f'{R}/play_by_play_{season}.parquet', columns=COLS)
        box = pd.read_parquet(f'{R}/player_box_{season}.parquet')
        box = box[box.season_type.isin([2, 3])]
        pbp = pbp[pbp.game_id.isin(box.game_id.unique())]
        box['athlete_id'] = box.athlete_id.astype(float)
        played = box[(~box.did_not_play.astype(bool)) & (box.minutes.fillna(0) > 0)]
        jobs = []
        bg = dict(tuple(played.groupby('game_id')))
        for gid, ev in pbp.groupby('game_id'):
            b = bg.get(gid)
            if b is None or b.team_id.nunique() != 2: continue
            roster = dict(zip(b.athlete_id, b.team_id.astype(int)))
            starters = {}
            for t, x in b[b.starter.astype(bool)].groupby('team_id'):
                starters[int(t)] = set(x.athlete_id)
            ev = ev.copy(); ev['team_id'] = ev.team_id.astype(float)
            jobs.append((gid, ev, roster, starters))
        with Pool(4) as pool:
            res = pool.map(one_game, jobs, chunksize=8)
        for gid, players, occ, pfs, st, margin, nper in res:
            b = bg[gid].set_index('athlete_id')
            gi = len(games)
            r0 = b.iloc[0]
            home = b[b.home_away == 'home']; away = b[b.home_away == 'away']
            if not len(home) or not len(away): continue
            games.append(dict(gi=gi, game_id=gid, season=season, stype=int(r0.season_type), date=str(r0.game_date)[:10],
                              home_id=int(home.team_id.iloc[0]), away_id=int(away.team_id.iloc[0]),
                              home=home.team_abbreviation.iloc[0], away=away.team_abbreviation.iloc[0],
                              hs=int(home.team_score.iloc[0]), as_=int(away.team_score.iloc[0]), nper=nper))
            for k, a in enumerate(players):
                x = b.loc[a]
                if isinstance(x, pd.DataFrame): x = x.iloc[0]
                d = dict(gi=gi, game_id=gid, season=season, date=games[-1]['date'], athlete_id=int(a), name=x.athlete_display_name,
                         team_id=int(x.team_id), team=x.team_abbreviation, home=x.home_away == 'home', starter=bool(x.starter),
                         pos=x.athlete_position_abbreviation, min=float(x.minutes or 0),
                         pts=x.points, fgm=x.field_goals_made, fga=x.field_goals_attempted, tpm=x.three_point_field_goals_made,
                         tpa=x.three_point_field_goals_attempted, ftm_b=x.free_throws_made, fta_b=x.free_throws_attempted,
                         orb=x.offensive_rebounds, drb=x.defensive_rebounds, ast=x.assists, stl=x.steals, blk=x.blocks,
                         tov=x.turnovers, pf=x.fouls, occ_min=float(occ[k].sum() / 60))
                d.update(st[a])
                pgs.append(d); occs.append(occ[k]); pfss.append(pfs[k])
            margins.append(margin)
        print(season, len(games), len(pgs), flush=True)
    G = pd.DataFrame(games); P = pd.DataFrame(pgs)
    for c in ['pts', 'fgm', 'fga', 'tpm', 'tpa', 'ftm_b', 'fta_b', 'orb', 'drb', 'ast', 'stl', 'blk', 'tov', 'pf']:
        P[c] = P[c].fillna(0).astype(float)
    reb = P.orb + P.drb
    dd = ((P.pts >= 10).astype(int) + (reb >= 10) + (P.ast >= 10) + (P.stl >= 10) + (P.blk >= 10))
    P['dk'] = P.pts + 0.5 * P.tpm + 1.25 * reb + 1.5 * P.ast + 2 * P.stl + 2 * P.blk - 0.5 * P.tov + 1.5 * (dd >= 2) + 3 * (dd >= 3)
    G.to_parquet(f'{O}/games.parquet'); P.to_parquet(f'{O}/pg.parquet')
    np.save(f'{O}/occ.npy', np.array(occs, np.float32)); np.save(f'{O}/pf.npy', np.array(pfss, np.int8))
    np.save(f'{O}/margin.npy', np.array(margins, np.float32))
    print('occ_min vs min: mean abs', (P.occ_min - P['min']).abs().mean(), 'corr', np.corrcoef(P.occ_min, P['min'])[0, 1])

if __name__ == '__main__':
    main()
