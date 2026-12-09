"""As-of team / coach / player tendencies for a slate week (season S, week W): uses only REG plays before (S, W)."""
import numpy as np, pandas as pd, re, unicodedata
import models as m
import os
DECAY, PRIOR_W, MAXG = float(os.environ.get('DECAY', 0.90)), 0.5, 20
ALPHA_AY = float(os.environ.get('ALPHA_AY', 0.0))
DEF = bool(os.environ.get('DEF'))

def nk(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b|[^a-z ]", "", s); return " ".join(s.split())

def before(d, S, W):
    return d[(d.season_type == 'REG') & ((d.season < S) | ((d.season == S) & (d.week < W))) & (d.season >= S - 2)]

def game_w(keys, S):
    """keys: list of (season, week) sorted newest first -> decay weights (prior season x PRIOR_W)."""
    return np.array([DECAY ** i * (PRIOR_W if s < S else 1.0) for i, (s, w) in enumerate(keys)])

def coach_offsets(M, S, W, coaches):
    """logit offsets for pass rate (neutral plays) and 4th-down go rate, per head coach, recency weighted, shrunk."""
    pr = M['_pass_res']; go = M['_go_res']
    # the league tables were fit on seasons < S; add this season's earlier weeks for the residuals
    out = {}
    for c in coaches:
        o = {}
        x = pr[(pr.coach == c) & pr.neutral]
        if len(x):
            gk = x.groupby(['season', 'week']).apply(lambda g: pd.Series({'r': (g['pass'] - g.p_pass).sum(), 'n': len(g), 'v': (g.p_pass * (1 - g.p_pass)).sum()}), include_groups=False)
            gk = gk.sort_index(ascending=False).iloc[:40]; w = np.array([DECAY ** (i / 2) for i in range(len(gk))])
            r, v = (w * gk.r).sum(), (w * gk.v).sum(); o['pass'] = float(r / (v + 60))   # ~ logit shift, shrunk (60 ~ 250 plays)
        x = go[go.coach == c]
        if len(x):
            x = x.sort_values(['season', 'week'], ascending=False); w = DECAY ** (np.arange(len(x)) / 8)
            isgo = x.play_type.isin(['pass', 'run']).values; v = (w * x.p_go * (1 - x.p_go)).sum()
            o['go'] = float((w * (isgo - x.p_go)).sum() / (v + 6))
        out[c] = o
    return out

class AsOf:
    def __init__(self, d, M, S, W):
        self.S, self.W, self.M = S, W, M
        h = before(d, S, W); self.h = h
        s = m.scrimmage(h); s = s.copy(); s['z'] = m.zone_b(s.yardline_100); s['dc'] = m.dcls(s.down, s.ydstogo); self.s = s
        # residual tables for this season's earlier weeks (M only has seasons < S)
        if (s.season == S).any():
            cur = s[s.season == S]
            X = m.design_pass(cur.down.values, cur.ydstogo.values, cur.yardline_100.values, cur.score_differential.values, cur.tmb.values, (cur.ydstogo >= cur.yardline_100).values)
            add = cur[['season', 'week', 'game_id', 'posteam', 'coach', 'pass']].assign(p_pass=1 / (1 + np.exp(-(X @ M['pass_b']))), neutral=((cur.tmb <= 5) & cur.score_differential.between(-10, 10)).values)
            M = dict(M); M['_pass_res'] = pd.concat([M['_pass_res'], add], ignore_index=True)
            f4 = h[(h.season == S) & (h.down == 4) & h.play_type.isin(['pass', 'run', 'field_goal', 'punt']) & (h.qb_kneel != 1)].copy()
            f4['tmb'] = m.tm_b(f4.qtr, f4.game_seconds_remaining, f4.half_seconds_remaining)
            X4 = m.design_4th(f4.ydstogo.values, f4.yardline_100.values, f4.score_differential.values, f4.tmb.values)
            Z = X4 @ M['fourth_B']; P4 = np.exp(Z - Z.max(1, keepdims=True)); P4 /= P4.sum(1, keepdims=True)
            M['_go_res'] = pd.concat([M['_go_res'], f4[['season', 'week', 'game_id', 'posteam', 'coach', 'play_type']].assign(p_go=P4[:, 0])], ignore_index=True)
            self.M = M

    def defense(self, team):
        """as-of pass / run defense: log ratio of yards allowed per dropback / designed run to the league average in the same
        zone and down class, recency weighted and shrunk; halved (part of it is the offenses faced)."""
        s = self.s; x = s[s.defteam == team]
        if not len(x): return 0.0, 0.0
        keys = sorted({(a, b) for a, b in zip(x.season, x.week)}, reverse=True)[:MAXG]; wk = dict(zip(keys, game_w(keys, self.S)))
        x = x[[k in wk for k in zip(x.season, x.week)]]; w = np.array([wk[k] for k in zip(x.season, x.week)])
        if not hasattr(self, '_lg'):
            self._lg = s.groupby(['pass', 'z', 'dc']).yards_gained.mean().to_dict()
        e = np.array([self._lg.get((p, z, d), 5.0) for p, z, d in zip(x['pass'], x.z, x.dc)]); yv = x.yards_gained.fillna(0).values
        out = []
        for flag, k in ((1, 300.0), (0, 250.0)):
            m_ = (x['pass'].values == flag); W_ = w[m_].sum()
            r = ((w[m_] * yv[m_]).sum() + k * 1.0 * (w[m_] * e[m_]).sum() / max(W_, 1e-9)) / ((w[m_] * e[m_]).sum() + k * (w[m_] * e[m_]).sum() / max(W_, 1e-9)) if W_ > 0 else 1.0
            out.append(0.5 * float(np.log(max(r, .5))))
        return tuple(out)

    def team(self, team, coach):
        """pace multiplier on seconds per inbounds play (neutral), from the team's last games."""
        g = self.h[(self.h.posteam == team)].copy()
        g['nxt'] = g.groupby(['game_id', 'qtr']).game_seconds_remaining.shift(-1); g['el'] = g.game_seconds_remaining - g.nxt
        g = g[g.play_type.isin(['pass', 'run']) & g.el.between(10, 55) & (g.complete_pass.fillna(1) == 1) & (g.out_of_bounds != 1) & g.score_differential.between(-10, 10) & (g.qtr <= 3)]
        keys = sorted({(a, b) for a, b in zip(g.season, g.week)}, reverse=True)[:MAXG]; wk = dict(zip(keys, game_w(keys, self.S)))
        w = np.array([wk.get((a, b), 0) for a, b in zip(g.season, g.week)])
        lg = 36.0
        pace = (float((w * g.el).sum()) + 150 * lg) / (w.sum() + 150) / lg if len(g) else 1.0
        co = coach_offsets(self.M, self.S, self.W, [coach]).get(coach, {})
        dp, dr = self.defense(team) if DEF else (0.0, 0.0)
        return {'pace': pace, 'pass_off': co.get('pass', 0.0), 'go_off': co.get('go', 0.0), 'def_pass': dp, 'def_run': dr}

    def players(self, team):
        """usage and efficiency for every player who touched the ball for `team` (current team only for usage)."""
        s = self.s; M = self.M; S = self.S
        t = s[s.posteam == team]
        keys = sorted({(a, b) for a, b in zip(t.season, t.week)}, reverse=True)[:MAXG]
        if not keys: return {}, {}
        wk = dict(zip(keys, game_w(keys, S)))
        t = t[[k in wk for k in zip(t.season, t.week)]].copy(); t['gw'] = [wk[k] for k in zip(t.season, t.week)]
        drop = (t['pass'] == 1); att = t[drop & (t.sack != 1) & (t.qb_scramble != 1) & t.receiver_player_id.notna()]
        des = t[(t.rush == 1) & (t.qb_scramble != 1) & t.rusher_player_id.notna()]
        team_tg = att.groupby(['season', 'week']).size(); team_ca = des.groupby(['season', 'week']).size()
        team_ay = att.assign(a=att.air_yards.clip(lower=0).fillna(0)).groupby(['season', 'week']).a.sum()
        team_rz = att[att.yardline_100 <= 10].groupby(['season', 'week']).size(); team_gl = des[des.yardline_100 <= 5].groupby(['season', 'week']).size()
        pos = m.player_pos(); out = {}
        def share(rows, tot, pid_col, pid):
            g = rows[rows[pid_col] == pid].groupby(['season', 'week']).size()
            # games where the player appeared at all for this team
            return g
        ids = set(att.receiver_player_id) | set(des.rusher_player_id)
        app = {}
        for col, df in (('receiver_player_id', att), ('rusher_player_id', des)):
            for (pid, se, we), n in df.groupby([col, 'season', 'week']).size().items(): app.setdefault(pid, set()).add((se, we))
        for pid in ids:
            gms = sorted(app.get(pid, ()), reverse=True)
            w = np.array([wk[g] for g in gms]); tg = att[att.receiver_player_id == pid]; ca = des[des.rusher_player_id == pid]
            ntg = tg.groupby(['season', 'week']).size(); nca = ca.groupby(['season', 'week']).size()
            nrz = tg[tg.yardline_100 <= 10].groupby(['season', 'week']).size(); ngl = ca[ca.yardline_100 <= 5].groupby(['season', 'week']).size()
            f = lambda ser, g: float(ser.get(g, 0))
            T = sum(wi * f(team_tg, g) for wi, g in zip(w, gms)) or 1; Cc = sum(wi * f(team_ca, g) for wi, g in zip(w, gms)) or 1
            TR = sum(wi * f(team_rz, g) for wi, g in zip(w, gms)); GL = sum(wi * f(team_gl, g) for wi, g in zip(w, gms))
            ts = sum(wi * f(ntg, g) for wi, g in zip(w, gms)) / T; cs = sum(wi * f(nca, g) for wi, g in zip(w, gms)) / Cc
            if ALPHA_AY > 0:      # air-yards share (WOPR idea): a steadier read of a receiver's role than raw targets
                ay = tg.assign(a=tg.air_yards.clip(lower=0).fillna(0)).groupby(['season', 'week']).a.sum()
                TA = sum(wi * f(team_ay, g) for wi, g in zip(w, gms)) or 1
                ays = sum(wi * f(ay, g) for wi, g in zip(w, gms)) / TA
                if ts > 0: ts = (1 - ALPHA_AY) * ts + ALPHA_AY * ays
            rz = sum(wi * f(nrz, g) for wi, g in zip(w, gms)); gl = sum(wi * f(ngl, g) for wi, g in zip(w, gms))
            # red-zone multiplier: share of team RZ targets vs overall share, shrunk (k = 8 team RZ targets)
            rzm = ((rz + 8 * ts) / (TR + 8)) / max(ts, 1e-4) if ts > 0 else 1.0
            glm = ((gl + 6 * cs) / (GL + 6)) / max(cs, 1e-4) if cs > 0 else 1.0
            # bench haircut (as live): absent from the team's latest game -> half
            last = keys[0]
            if gms and gms[0] != last: ts, cs = ts * .5, cs * .5
            out[pid] = {'pos': pos.get(pid, 'WR'), 'tgt': ts, 'car': cs, 'rzm': float(np.clip(rzm, .4, 2.5)), 'glm': float(np.clip(glm, .4, 2.5)), 'games': len(gms)}
        # efficiency over all teams (S-1, S before W)
        a_all = s[(s['pass'] == 1) & (s.sack != 1) & (s.qb_scramble != 1) & s.receiver_player_id.isin(list(ids))]
        d_all = s[(s.rush == 1) & (s.qb_scramble != 1) & s.rusher_player_id.isin(list(ids))]
        for pid, o in out.items():
            p = o['pos'] if o['pos'] in ('RB', 'WR', 'TE') else ('QB' if o['pos'] == 'QB' else 'WR')
            tg = a_all[a_all.receiver_player_id == pid]
            if len(tg) and p != 'QB':
                e = np.array([M['cr'].get((p, z, dc), .65) for z, dc in zip(tg.z, tg.dc)])
                n, c, E = len(tg), float((tg.complete_pass == 1).sum()), float(e.sum())
                k = 40; rate = (c + k * E / n) / (n + k); o['cr_d'] = float(np.log(rate / (1 - rate)) - np.log((E / n) / (1 - E / n)))
                rc = tg[tg.complete_pass == 1]; py = M['pos_ypr'].get(p, 11)
                o['ypr'] = float((rc.yards_gained.sum() + 25 * py) / ((len(rc) + 25) * py))
            else: o['cr_d'], o['ypr'] = 0.0, 1.0
            ca = d_all[d_all.rusher_player_id == pid]; rp = 'RB' if p == 'RB' else ('QB' if p == 'QB' else 'WR'); pc = M['pos_ypc'].get(rp, 4.2)
            o['ypc'] = float((ca.yards_gained.sum() + 60 * pc) / ((len(ca) + 60) * pc))
        # QBs (passers) for this team: dropback share, sack / scramble / int / accuracy
        qbs = {}
        dbk = t[drop]
        for pid in set(dbk.passer_player_id.dropna()) | set(t[t.qb_scramble == 1].rusher_player_id.dropna()):
            mine = s[((s.passer_player_id == pid) | ((s.qb_scramble == 1) & (s.rusher_player_id == pid))) & (s['pass'] == 1)]
            n = len(mine)
            if n == 0: continue
            esk = np.array([M['sack_rate'].get((z, dc), .06) for z, dc in zip(mine.z, mine.dc)])
            esc = np.array([M['scr_rate'].get((z, dc), .05) for z, dc in zip(mine.z, mine.dc)])
            at = mine[(mine.sack != 1) & (mine.qb_scramble != 1) & mine.receiver_player_id.notna()]
            ints = float((mine.interception == 1).sum()); natt = float((mine.pass_attempt == 1).sum() - (mine.sack == 1).sum())
            q = {'sack_m': float(((mine.sack == 1).sum() + 80 * esk.mean()) / (esk.sum() + 80 * esk.mean())),
                 'scr_m': float(((mine.qb_scramble == 1).sum() + 60 * esc.mean()) / (esc.sum() + 60 * esc.mean())),
                 'int_m': float((ints + 150 * .022) / (max(natt, 0) * .022 + 150 * .022))}
            if len(at):
                pz = [(m.player_pos().get(r, 'WR') if m.player_pos().get(r, 'WR') in ('RB', 'WR', 'TE') else 'WR') for r in at.receiver_player_id]
                e = np.array([M['cr'].get((pp, z, dc), .65) for pp, z, dc in zip(pz, at.z, at.dc)]); n2, c = len(at), float((at.complete_pass == 1).sum()); E = e.sum()
                k = 120; rate = (c + k * E / n2) / (n2 + k); q['cr_d'] = float(np.log(rate / (1 - rate)) - np.log((E / n2) / (1 - E / n2)))
                comp = at[at.complete_pass == 1]; ey = np.array([M['pos_ypr'].get(pp, 11) for pp, cc in zip(pz, at.complete_pass) if cc == 1])
                q['ypr'] = float((comp.yards_gained.sum() + 80 * 11.2) / (ey.sum() + 80 * 11.2))
            else: q['cr_d'], q['ypr'] = 0.0, 1.0
            # designed-run share of team carries (current team)
            q['car'] = out.get(pid, {}).get('car', 0.0); q['ypc'] = out.get(pid, {}).get('ypc', 1.0); q['glm'] = out.get(pid, {}).get('glm', 1.0)
            q['db'] = len(dbk[dbk.passer_player_id == pid])
            qbs[pid] = q
        return out, qbs
