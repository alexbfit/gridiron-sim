"""Snap-by-snap NFL game engine, vectorised over N simulations of one game.
Every decision (dropback vs run, 4th-down go/FG/punt, target, ball carrier) is a probability fit on past plays, adjusted by
team / coach / player tendencies; every outcome (yards, completion, sack, scramble, INT, fumble, punt, kickoff, clock) is
drawn from the empirical distribution of past plays in the same situation. Players' stat lines -> DK points."""
import numpy as np
import models as m

RPOS = {'RB': 0, 'WR': 1, 'TE': 2}
RUNPOS = {'RB': 0, 'QB': 1, 'WR': 2}

class Pool:
    """flattened empirical pools: key -> rows; sample(keys) draws one weighted row per key in one searchsorted call."""
    def __init__(self, d, keyf, ncols):
        self.code = {}; vals, cum = [], []
        for j, (k, (v, w)) in enumerate(sorted(d.items(), key=lambda kv: str(kv[0]))):
            self.code[k] = j; vals.append(v[:, :ncols]); cum.append(j + np.cumsum(w) / w.sum())
        self.vals = np.concatenate(vals); self.cum = np.concatenate(cum); self.cum[np.r_[np.cumsum([len(c) for c in cum]) - 1]] = np.arange(1, len(cum) + 1) - 1e-9
        self.keyf = keyf
    def sample(self, codes, rng):
        i = np.searchsorted(self.cum, codes + rng.random(len(codes)) * 0.999999)
        return self.vals[np.minimum(i, len(self.vals) - 1)]

def _code_table(pool, keys, default):
    """vectorised key lookup: build an int array indexed by the key tuple components (falls back to `default`)."""
    return {k: pool.code.get(k, pool.code.get(default(k))) for k in keys}

class League:
    def __init__(self, M):
        self.M = M; B = M['pass_b']
        self.pb0 = B[0]; self.pb_dd = B[1:33].reshape(4, 8); self.pb_yl = B[33:41]; self.pb_st = B[41:113].reshape(9, 8); self.pb_gtg = B[113]
        F = M['fourth_B']; self.f0 = F[0]; self.f_yl = F[1:21]; self.f_d = F[21:27]; self.f_st = F[27:99].reshape(9, 8, 3)
        self.fg_b = M['fg_b']; self.xp = M['xp']
        self.sack = np.zeros((6, 3)); self.scr = np.zeros((6, 3)); self.cr = np.zeros((3, 6, 3)); self.int = np.zeros((3, 6, 3))
        for (z, dc), v in M['sack_rate'].items(): self.sack[z, dc] = v
        for (z, dc), v in M['scr_rate'].items(): self.scr[z, dc] = v
        for (p, z, dc), v in M['cr'].items(): self.cr[RPOS[p], z, dc] = v
        for (p, z, dc), v in M['int'].items(): self.int[RPOS[p], z, dc] = v
        for arr, dflt in ((self.cr, .65), (self.int, .02)):
            for p in range(3):
                for z in range(6):
                    ok = arr[p, z][arr[p, z] > 0]
                    arr[p, z][arr[p, z] <= 0] = ok.mean() if len(ok) else dflt
        self.cr = np.clip(self.cr, .05, .95)
        self.comp = Pool(M['comp_pool'], None, 3); self.run = Pool(M['run_pool'], None, 3)
        self.sackp = Pool(M['sack_pool'], None, 2); self.scrp = Pool(M['scr_pool'], None, 3)
        self.punt = Pool(M['punt_pool'], None, 3); self.clock = Pool(M['clock_pool'], None, 1)
        self.ko_v, self.ko_c = M['ko_pool'][0], np.cumsum(M['ko_pool'][1]) / M['ko_pool'][1].sum()
        # dense code arrays
        self.comp_code = np.full((3, 6, 3), -1); self.run_code = np.full((3, 6, 3), -1)
        for (p, z, dc), j in self.comp.code.items(): self.comp_code[RPOS[p], z, dc] = j
        for (p, z, dc), j in self.run.code.items(): self.run_code[RUNPOS[p], z, dc] = j
        for arr in (self.comp_code, self.run_code):     # fill holes from the nearest dc, then zone
            for p in range(3):
                for z in range(6):
                    for dc in range(3):
                        if arr[p, z, dc] < 0:
                            alt = [arr[p, z, c] for c in range(3) if arr[p, z, c] >= 0] or [arr[p, zz, 1] for zz in range(6) if arr[p, zz, 1] >= 0]
                            arr[p, z, dc] = alt[0]
        self.sack_code = np.array([self.sackp.code.get(z, 0) for z in range(6)]); self.scr_code = np.array([self.scrp.code.get(z, self.scrp.code[max(self.scrp.code)]) for z in range(6)])
        self.punt_code = np.array([self.punt.code.get(float(b), self.punt.code.get(b, None)) if (float(b) in self.punt.code or b in self.punt.code) else self.punt.code[min(self.punt.code, key=lambda k: abs(k - b))] for b in range(10)])
        self.clock_code = np.zeros((2, 3), int)
        for (c, s), j in self.clock.code.items(): self.clock_code[int(c), int(s)] = j
        self.int_td, self.fum_td, self.ko_td = M['int_td'], M['fum_td'], M['ko_td']
        self.pre_rate = M['pen_pre_rate']; self.pre_pool = {k: Pool({0: v}, None, 2) for k, v in M['pen_pre_pool'].items()}
        self.live_rate = M['pen_live_rate']; self.live_pool = {k: Pool({0: v}, None, 2) for k, v in M['pen_live_pool'].items()}
        self.with_rate = M['pen_with_rate']; self.with_pool = {k: Pool({0: v}, None, 2) for k, v in M['pen_with_pool'].items()}
        self.two = np.zeros((33, 2))
        for (df, lt), v in M['two_rate'].items(): self.two[df + 16, lt] = v
        self.two_succ, self.two_pass = M['two_succ'], M['two_pass']
        self.wind_cr, self.wind_pass, self.wind_fg = M['wind_cr'], M['wind_pass'], M['wind_fg']

def sig(x): return 1 / (1 + np.exp(-x))

def scale_gain(row, mult, y, rng):
    """row: (yards, fumble_lost, td) from the pool; mult: player x QB x team efficiency. A pooled TD keeps its TD with
    probability min(1, mult) (else stops at the 1); other gains are scaled and score if they reach the goal line."""
    g = row[:, 0]; wastd = row[:, 2] > 0
    g = np.where(g > 0, g * mult, g)
    keep = rng.random(len(g)) < np.minimum(1.0, mult)
    g = np.where(wastd, np.where(keep, np.maximum(g, y), np.minimum(g, y - 1)), g)
    return g

def tm_vec(clock, ot):
    """time bucket from game seconds remaining (regulation) / OT flag."""
    qtr = np.where(ot, 5, 1 + np.clip((3600 - clock) // 900, 0, 3)); hsr = np.where(clock > 1800, clock - 1800, clock)
    return m.tm_b(qtr, clock, hsr)

INJ = {'QB': .025, 'RB': .05, 'WR': .035, 'TE': .035}     # in-game exit probability per player per game (exit time uniform)

def simulate_game(L, H, A, N, rng, shocks=(0.0, 0.0, 0.0), share_cv=0.25, wind=0.0, crew=1.0, inj=True):
    """H, A: team dicts {theta, pace, pass_off, go_off, pen_off, pen_def, qb, qb2, players}. Each player dict: id, pos, tgt / car weight,
    rzm / glm, cr_d, ypr, ypc. One step = one snap (or kick) for every unfinished simulation."""
    T = [H, A]; sig_team, sig_game, sig_pace = shocks
    zg = rng.standard_normal(N)
    theta = np.stack([np.full(N, T[i]['theta']) + sig_team * rng.standard_normal(N) + sig_game * zg for i in range(2)], 1)
    pace = np.exp(sig_pace * rng.standard_normal(N))
    wx = max(0.0, min(25.0, wind - 10.0))
    ids, gpos = [], []
    for t in range(2):
        for p in T[t]['players']:
            p['gi'] = len(ids); ids.append(p['id']); gpos.append(p['pos'])
    NP = len(ids)
    st = {k: np.zeros((N, NP)) for k in ('tgt', 'rec', 'ryd', 'rtd', 'car', 'cyd', 'ctd', 'fum', 'att', 'cmp', 'pyd', 'ptd', 'int', 'two')}
    # in-game injuries: each real player may leave at a uniform time (clock value at which he exits; -1 = never)
    exitc = np.full((N, NP), -1.0)
    if inj:
        for t in range(2):
            for p in T[t]['players']:
                if p.get('other'): continue
                pr = INJ.get(p['pos'], .03); hit = rng.random(N) < pr
                exitc[hit, p['gi']] = rng.random(hit.sum()) * 3600
                pa = p.get('p_active', 1.0)
                if pa < 1:                                    # inactive before kickoff (injury report)
                    out_ = rng.random(N) >= pa; exitc[out_, p['gi']] = 3601
    R = []
    for t in range(2):
        tm = T[t]; rec = [p for p in tm['players'] if p.get('tgt', 0) > 0]; ru = [p for p in tm['players'] if p.get('car', 0) > 0]
        def noisy(w):
            w = np.asarray(w, float); cv = share_cv
            return w[None, :] * np.exp(cv * rng.standard_normal((N, len(w))) - cv * cv / 2)
        R.append({'rec': rec, 'rw': noisy([p['tgt'] for p in rec]), 'rzm': np.array([p.get('rzm', 1) for p in rec]),
                  'rpos': np.array([RPOS.get(p['pos'], 1) for p in rec]), 'rcr': np.array([p.get('cr_d', 0) for p in rec]),
                  'rypr': np.array([p.get('ypr', 1) for p in rec]), 'rgi': np.array([p['gi'] for p in rec]),
                  'ru': ru, 'cw': noisy([p['car'] for p in ru]), 'glm': np.array([p.get('glm', 1) for p in ru]),
                  'cpos': np.array([RUNPOS.get(p['pos'], 2) if p['pos'] != 'TE' else 2 for p in ru]), 'cypc': np.array([p.get('ypc', 1) for p in ru]),
                  'cgi': np.array([p['gi'] for p in ru]), 'qb': tm['qb'], 'qb2': tm.get('qb2') or tm['qb']})
    # per-sim passer: QB1 until he exits, then QB2 (QB2 takes QB1's rushing role too via the same weight slot)
    q1 = np.array([T[t]['qb']['gi'] for t in range(2)]); q2 = np.array([(T[t].get('qb2') or T[t]['qb'])['gi'] for t in range(2)])
    def passer(ai, k, ck):
        e = exitc[ai, q1[k]]; return np.where((e >= 0) & (ck < e), q2[k], q1[k])
    sacks = np.zeros((N, 2)); ints = np.zeros((N, 2)); fuml = np.zeros((N, 2)); dtd = np.zeros((N, 2)); sttd = np.zeros((N, 2)); safe = np.zeros((N, 2)); blk = np.zeros((N, 2))
    fg = np.zeros((N, 2, 3)); xpm = np.zeros((N, 2)); score = np.zeros((N, 2)); plays = np.zeros((N, 2)); pens = np.zeros((N, 2)); tos = np.full((N, 2), 3)
    recv0 = (rng.random(N) < 0.5).astype(int)
    off = recv0.copy(); yl = np.zeros(N); down = np.ones(N, int); togo = np.full(N, 10.0); clock = np.full(N, 3600.0)
    ot = np.zeros(N, bool); half2 = np.zeros(N, bool); done = np.zeros(N, bool)
    pen_o = np.array([T[t].get('pen_off', 1.0) for t in range(2)]) * crew; pen_d = np.array([T[t].get('pen_def', 1.0) for t in range(2)]) * crew
    def kickoff(idx, recv):
        u = rng.random(len(idx)); yl[idx] = L.ko_v[np.minimum(np.searchsorted(L.ko_c, u), len(L.ko_v) - 1)]
        off[idx] = recv; down[idx] = 1; togo[idx] = 10
        td = rng.random(len(idx)) < L.ko_td
        if td.any():
            j = idx[td]; r = recv[td]; score[j, r] += 7; sttd[j, r] += 1; xpm  # (return TD: PAT assumed good)
            yl[j] = 70; off[j] = 1 - r
    def possession_change(idx, new_yl):
        off[idx] = 1 - off[idx]; yl[idx] = np.clip(new_yl, 1, 99); down[idx] = 1; togo[idx] = np.minimum(10, yl[idx])
    def touchdown(idx, team, scorer_kind=None):
        """6 points, then PAT or a two-point try (decided from the score and time, like real coaches)."""
        score[idx, team] += 6
        diff = np.clip(score[idx, team] - score[idx, 1 - team], -16, 16).astype(int); late = (clock[idx] <= 900) | ot[idx]
        go2 = rng.random(len(idx)) < L.two[diff + 16, late.astype(int)]
        xp = ~go2 & (rng.random(len(idx)) < L.xp); score[idx[xp], team[xp]] += 1; xpm[idx[xp], team[xp]] += 1
        if go2.any() and scorer_kind is not None:
            j = idx[go2]; tj = team[go2]; ok = rng.random(len(j)) < L.two_succ; score[j[ok], tj[ok]] += 2
            ps = rng.random(len(j)) < L.two_pass
            for k in (0, 1):
                sel = ok & (tj == k)
                if not sel.any(): continue
                jj = j[sel]; Rk = R[k]; pss = ps[sel]
                if pss.any():
                    w = Rk['rw'][jj[pss]]; c = np.cumsum(w, 1); r = np.minimum((c < (rng.random(pss.sum()) * c[:, -1])[:, None]).sum(1), len(Rk['rec']) - 1)
                    st['two'][jj[pss], Rk['rgi'][r]] += 1; st['two'][jj[pss], passer(jj[pss], k, clock[jj[pss]])] += 1
                if (~pss).any():
                    w = Rk['cw'][jj[~pss]]; c = np.cumsum(w, 1); r = np.minimum((c < (rng.random((~pss).sum()) * c[:, -1])[:, None]).sum(1), len(Rk['ru']) - 1)
                    st['two'][jj[~pss], Rk['cgi'][r]] += 1
        elif go2.any():
            j = idx[go2]; ok = rng.random(len(j)) < L.two_succ; score[j[ok], team[go2][ok]] += 2
        done[idx[ot[idx]]] = True
        live = idx[~done[idx]]; kickoff(live, 1 - team[~done[idx]])
    kickoff(np.arange(N), recv0)
    for step in range(500):
        h = np.nonzero(~done & ~half2 & (clock <= 1800))[0]
        if len(h): half2[h] = True; clock[h] = 1800; kickoff(h, 1 - recv0[h]); tos[h] = 3
        e = np.nonzero(~done & (clock <= 0))[0]
        if len(e):
            tied = score[e, 0] == score[e, 1]; done[e[~tied | ot[e]]] = True
            o = e[tied & ~ot[e]]
            if len(o): ot[o] = True; clock[o] = 600; tos[o] = 2; kickoff(o, (rng.random(len(o)) < .5).astype(int))
        a = np.nonzero(~done)[0]
        if not len(a): break
        t = off[a]; y = yl[a]; dn = down[a]; tg = togo[a]; ck = clock[a]
        sd = score[a, t] - score[a, 1 - t]; tmb = tm_vec(ck, ot[a]); th0 = theta[a, t]
        thp = th0 + np.array([T[1].get('def_pass', 0.0), T[0].get('def_pass', 0.0)])[t]; thr = th0 + np.array([T[1].get('def_run', 0.0), T[0].get('def_run', 0.0)])[t]
        th = thp
        hsr = np.where(ot[a], ck, np.where(ck > 1800, ck - 1800, ck))
        opp_to = tos[a, 1 - t]
        kneel = ((sd > 0) & ~ot[a] & (ck <= 1800) & (ck < 40 * (5 - dn) - 38 * opp_to)) | ((hsr < 30) & (sd >= 0) & (y > 50) & (ck > 1800) & ~ot[a])
        kneel &= dn <= 4
        fgrange = (y + 17) <= 58
        lastfg = fgrange & (hsr < 6 + 3 * (dn < 4)) & ~kneel & ((ck > 1800) | (sd >= -3) & (sd <= 0))
        is4 = (dn == 4) & ~kneel & ~lastfg
        go = np.zeros(len(a), bool); fga = lastfg.copy(); punt = np.zeros(len(a), bool)
        if is4.any():
            i4 = np.nonzero(is4)[0]
            ylb = np.clip(y[i4] // 5, 0, 19).astype(int); dbk = np.clip(np.searchsorted([2, 3, 4, 6, 9], tg[i4], side='right'), 0, 5)
            Z = L.f0 + L.f_yl[ylb] + L.f_d[dbk] + L.f_st[m.sd_b(sd[i4]), tmb[i4]]
            Z[:, 0] += np.array([T[k]['go_off'] for k in t[i4]])
            Z[:, 1] = np.where(y[i4] + 17 > 64, -30, Z[:, 1] + L.wind_fg * wx * 0)
            P = np.exp(Z - Z.max(1, keepdims=True)); P /= P.sum(1, keepdims=True); u = rng.random(len(i4))
            ch = (u > P[:, 0]).astype(int) + (u > P[:, 0] + P[:, 1])
            go[i4] = ch == 0; fga[i4] = ch == 1; punt[i4] = ch == 2
        scrim = ~kneel & ~fga & ~punt
        # ---- pre-snap penalties (false start, offside, ...): no play, yards and down only
        pre_o = scrim & (rng.random(len(a)) < L.pre_rate['off'] * pen_o[t]); pre_d = scrim & ~pre_o & (rng.random(len(a)) < L.pre_rate['def'] * pen_d[1 - t])
        gtg = tg >= y
        z = L.pb0 + L.pb_dd[np.clip(dn, 1, 4) - 1, m.dist_b(tg)] + L.pb_yl[m.yl_b(y)] + L.pb_st[m.sd_b(sd), tmb] + L.pb_gtg * gtg
        z = z + np.array([T[0]['pass_off'], T[1]['pass_off']])[t] + L.wind_pass * wx
        call = scrim & ~pre_o & ~pre_d; isp = call & (rng.random(len(a)) < sig(z)); isr = call & ~isp
        # ---- live-ball penalties that wipe out the play (holding, DPI, ...): the play is not run; rates per kind
        u = rng.random(len(a))
        lo = call & (u < np.where(isp, L.live_rate[('pass', 'off')], L.live_rate[('run', 'off')]) * pen_o[t])
        ld = call & ~lo & (u > 1 - np.where(isp, L.live_rate[('pass', 'def')], L.live_rate[('run', 'def')]) * pen_d[1 - t])
        nullp = pre_o | pre_d | lo | ld
        isp &= ~nullp; isr &= ~nullp
        gain = np.zeros(len(a)); td = np.zeros(len(a), bool); turn = np.zeros(len(a), bool); clk_cls = np.ones(len(a), int); isint = np.zeros(len(a), bool)
        pfd = np.zeros(len(a), bool)
        for msk, pool in ((pre_o, L.pre_pool['off']), (pre_d, L.pre_pool['def'])):
            if msk.any():
                j = np.nonzero(msk)[0]; row = pool.sample(np.zeros(len(j)), rng); gain[j] = np.where(row[:, 0] < 0, -np.minimum(-row[:, 0], (100 - y[j]) / 2), np.minimum(row[:, 0], (y[j] - 1) / 2 if True else row[:, 0])); pfd[j] = row[:, 1] > 0
                pens[a[j], np.where(msk is pre_o, t[j], 1 - t[j]) if False else t[j]] += 1; clk_cls[j] = 0
        for msk, side in ((lo, 'off'), (ld, 'def')):
            if msk.any():
                j = np.nonzero(msk)[0]
                for kind, km in (('pass', isp | (call & (sig(z) > .5))), ('run', None)):
                    pass
                kp = rng.random(len(j)) < sig(z[j])
                for kind, sel in (('pass', kp), ('run', ~kp)):
                    if not sel.any(): continue
                    jj = j[sel]; row = L.live_pool[(kind, side)].sample(np.zeros(len(jj)), rng); g = row[:, 0]
                    gain[jj] = np.where(g < 0, -np.minimum(-g, (100 - y[jj]) / 2), np.minimum(g, y[jj] - 1)); pfd[jj] = row[:, 1] > 0
                clk_cls[j] = 0
        zb = m.zone_b(np.maximum(y, 1)); dc = m.dcls(dn, tg)
        if isp.any():
            ip = np.nonzero(isp)[0]; tp = t[ip]
            qsk = np.array([R[k]['qb']['sack_m'] for k in tp]); qsc = np.array([R[k]['qb']['scr_m'] for k in tp])
            sk = rng.random(len(ip)) < L.sack[zb[ip], dc[ip]] * qsk * np.exp(-0.5 * th[ip])
            sc = ~sk & (rng.random(len(ip)) < L.scr[zb[ip], dc[ip]] * qsc)
            at = ~sk & ~sc
            if sk.any():
                j = ip[sk]; row = L.sackp.sample(L.sack_code[zb[j]], rng); gain[j] = np.minimum(row[:, 0], 0); fl = row[:, 1] > 0
                turn[j[fl]] = True; ai = a[j]; sacks[ai, t[j]] += 1; fuml[ai[fl], t[j][fl]] += 1
                for k in (0, 1):
                    sel = fl & (t[j] == k)
                    if sel.any(): st['fum'][ai[sel], passer(ai[sel], k, ck[j][sel])] += 1
            if sc.any():
                j = ip[sc]; row = L.scrp.sample(L.scr_code[zb[j]], rng); g = scale_gain(row, np.exp(th[j]), y[j], rng); gain[j] = g; td[j] = g >= y[j]; fl = (row[:, 1] > 0) & ~td[j]; turn[j[fl]] = True
                ai = a[j]
                for k in (0, 1):
                    sel = t[j] == k
                    if not sel.any(): continue
                    q = passer(ai[sel], k, ck[j][sel]); aa = ai[sel]
                    st['car'][aa, q] += 1; st['cyd'][aa, q] += np.minimum(g[sel], y[j][sel]); st['ctd'][aa, q] += td[j][sel]; st['fum'][aa[fl[sel]], q[fl[sel]]] += 1
                fuml[ai[fl], t[j][fl]] += 1
            if at.any():
                j = ip[at]
                for k in (0, 1):
                    jj = j[t[j] == k]
                    if not len(jj): continue
                    Rk = R[k]; ai = a[jj]; alive = ~((exitc[ai][:, Rk['rgi']] >= 0) & (ck[jj, None] < exitc[ai][:, Rk['rgi']]))
                    w = Rk['rw'][ai] * np.where(y[jj, None] <= 10, Rk['rzm'][None, :], 1.0) * alive
                    c = np.cumsum(w, 1); u = rng.random(len(jj)) * c[:, -1]; r = (c < u[:, None]).sum(1); r = np.minimum(r, len(Rk['rec']) - 1)
                    pz = Rk['rpos'][r]; q = passer(ai, k, ck[jj]); isq2 = q != q1[k]
                    qb = Rk['qb']; qb2 = Rk['qb2']
                    q_int = np.where(isq2, qb2['int_m'], qb['int_m']); q_cr = np.where(isq2, qb2['cr_d'], qb['cr_d']); q_ypr = np.where(isq2, qb2['ypr'], qb['ypr'])
                    pint = L.int[pz, zb[jj], dc[jj]] * q_int * np.exp(-0.5 * th[jj])
                    it = rng.random(len(jj)) < pint
                    pc = sig(np.log(L.cr[pz, zb[jj], dc[jj]] / (1 - L.cr[pz, zb[jj], dc[jj]])) + Rk['rcr'][r] + q_cr + 0.5 * th[jj] + L.wind_cr * wx) / (1 - pint)
                    cm = ~it & (rng.random(len(jj)) < pc)
                    gi = Rk['rgi'][r]
                    st['tgt'][ai, gi] += 1; st['att'][ai, q] += 1
                    if cm.any():
                        cj = jj[cm]; row = L.comp.sample(L.comp_code[pz[cm], zb[cj], dc[cj]], rng)
                        mult = Rk['rypr'][r[cm]] * q_ypr[cm] * np.exp(th[cj]); g = scale_gain(row, mult, y[cj], rng)
                        gain[cj] = g; td[cj] = g >= y[cj]; fl = (row[:, 1] > 0) & ~td[cj]; turn[cj[fl]] = True
                        ac, gc, qc = a[cj], gi[cm], q[cm]; yy = np.minimum(g, y[cj])
                        st['rec'][ac, gc] += 1; st['ryd'][ac, gc] += yy; st['rtd'][ac, gc] += td[cj]; st['fum'][ac[fl], gc[fl]] += 1
                        st['cmp'][ac, qc] += 1; st['pyd'][ac, qc] += yy; st['ptd'][ac, qc] += td[cj]; fuml[ac[fl], k] += 1
                        clk_cls[cj] = 1
                    inc = ~cm & ~it; clk_cls[jj[inc]] = 0; gain[jj[inc]] = 0
                    if it.any():
                        ij = jj[it]; turn[ij] = True; isint[ij] = True; gain[ij] = np.minimum(10, y[ij] - 1); st['int'][a[ij], q[it]] += 1; ints[a[ij], k] += 1
        if isr.any():
            ir = np.nonzero(isr)[0]
            for k in (0, 1):
                jj = ir[t[ir] == k]
                if not len(jj): continue
                Rk = R[k]; ai = a[jj]
                cg = Rk['cgi'].copy(); 
                ex = exitc[ai][:, cg]; alive = ~((ex >= 0) & (ck[jj, None] < ex))
                isq = cg == q1[k]
                alive[:, isq] = True                              # the QB slot stays: QB2 takes the snaps after QB1 exits
                w = Rk['cw'][ai] * np.where(y[jj, None] <= 5, Rk['glm'][None, :], 1.0) * alive
                c = np.cumsum(w, 1); u = rng.random(len(jj)) * c[:, -1]; r = np.minimum((c < u[:, None]).sum(1), len(Rk['ru']) - 1)
                pz = Rk['cpos'][r]; row = L.run.sample(L.run_code[pz, zb[jj], dc[jj]], rng); g = scale_gain(row, Rk['cypc'][r] * np.exp(thr[jj]), y[jj], rng); gain[jj] = g; td[jj] = g >= y[jj]
                fl = (row[:, 1] > 0) & ~td[jj]; turn[jj[fl]] = True; gi = Rk['cgi'][r]
                gi = np.where(gi == q1[k], passer(ai, k, ck[jj]), gi); yy = np.minimum(g, y[jj])
                st['car'][ai, gi] += 1; st['cyd'][ai, gi] += yy; st['ctd'][ai, gi] += td[jj]; st['fum'][ai[fl], gi[fl]] += 1; fuml[ai[fl], k] += 1
        # ---- penalties enforced on top of a play that stands (facemask after a run, roughing after a completion, ...)
        ran = isp | isr
        if ran.any():
            u = rng.random(len(a)); kp = isp
            wo = ran & ~td & ~turn & (u < np.where(kp, L.with_rate[('pass', 'off')], L.with_rate[('run', 'off')]) * pen_o[t])
            wd = ran & ~td & ~turn & ~wo & (u > 1 - np.where(kp, L.with_rate[('pass', 'def')], L.with_rate[('run', 'def')]) * pen_d[1 - t])
            for msk, side in ((wo, 'off'), (wd, 'def')):
                if not msk.any(): continue
                j = np.nonzero(msk)[0]
                for kind, sel in (('pass', isp[j]), ('run', ~isp[j])):
                    if not sel.any(): continue
                    jj = j[sel]; row = L.with_pool[(kind, side)].sample(np.zeros(len(jj)), rng); yl_after = y[jj] - gain[jj]
                    pg = np.where(row[:, 0] < 0, -np.minimum(-row[:, 0], (100 - yl_after) / 2), np.minimum(row[:, 0], yl_after - 1))
                    gain[jj] = gain[jj] + pg; pfd[jj] |= row[:, 1] > 0
        plays[a[scrim], t[scrim]] += 1; pens[a[nullp], t[nullp]] += 1
        # ---- clock: empirical seconds to the next snap by result and situation; timeouts and the two-minute warning stop it
        late = ((ck <= 1800) & (ck < 300)) | ((ck > 1800) & (ck < 1920))
        sit = np.where(late & (sd < 0), 1, np.where((ck < 300) & (ck <= 1800) & (sd > 0), 2, 0))
        el = L.clock.sample(L.clock_code[clk_cls, sit], rng)[:, 0]
        el = np.where(sit == 0, el * np.array([T[0]['pace'], T[1]['pace']])[t] * pace[a], el)
        el = np.where(td | turn, 6.0, el); el = np.where(kneel, 40.0, el); el = np.where(fga | punt, 6.0, el)
        # trailing team (either side) burns a timeout late in a half after a clock-running play
        trail_side = np.where(sd < 0, t, 1 - t)
        tlate = ((ck <= 1800) & (ck < 240)) | ((ck > 1800) & (ck < 1920))
        use_to = (clk_cls == 1) & tlate & (sd != 0) & (tos[a, trail_side] > 0) & ~td & ~turn & ~fga & ~punt & (el > 8)
        if use_to.any():
            j = np.nonzero(use_to)[0]; tos[a[j], trail_side[j]] -= 1; el[j] = 6.0
        newck = ck - el
        for b in (1920.0, 120.0):                        # two-minute warning
            newck = np.where((ck > b) & (newck < b) & ~ot[a], b, newck)
        newck = np.where((ck > 1800) & (newck < 1800) & ~ot[a], 1800, newck)
        clock[a] = np.maximum(newck, 0)
        y2 = y - gain
        sf = scrim & (y2 >= 100) & ~td
        if sf.any():
            j = np.nonzero(sf)[0]; score[a[j], 1 - t[j]] += 2; safe[a[j], 1 - t[j]] += 1; turn[j] = False
            possession_change(a[j], np.full(len(j), 60.0))
        tdx = scrim & td
        if tdx.any():
            j = np.nonzero(tdx)[0]; touchdown(a[j], t[j], 'off')
        tv = scrim & turn & ~td & ~sf
        if tv.any():
            j = np.nonzero(tv)[0]; ret = rng.random(len(j)) < np.where(isint[j], L.int_td, L.fum_td)
            possession_change(a[j], 100 - np.maximum(y2[j], 1))
            if ret.any():
                jr = j[ret]; dtd[a[jr], 1 - t[jr]] += 1
                touchdown(a[jr], 1 - t[jr])
        norm = scrim & ~td & ~turn & ~sf
        if norm.any():
            j = np.nonzero(norm)[0]; ai = a[j]; g = gain[j]
            pen_play = nullp[j]                           # no-play penalty: replay the down unless it gives a first down
            fd = (g >= tg[j]) | pfd[j]
            yl[ai] = np.clip(y2[j], 1, 99)
            down[ai] = np.where(fd, 1, np.where(pen_play, dn[j], dn[j] + 1))
            togo[ai] = np.where(fd, np.minimum(10, yl[ai]), np.maximum(tg[j] - g, 1))
            tod = ~fd & ~pen_play & (dn[j] == 4)
            if tod.any(): possession_change(ai[tod], 100 - y2[j][tod])
        if kneel.any():
            j = np.nonzero(kneel)[0]; ai = a[j]; yl[ai] = np.minimum(y[j] + 1, 99); down[ai] = dn[j] + 1; togo[ai] = tg[j] + 1
            tod = dn[j] == 4
            if tod.any(): possession_change(ai[tod], 100 - y[j][tod] - 1)
            plays[ai, t[j]] += 1
        if fga.any():
            j = np.nonzero(fga)[0]; dist = y[j] + 17; zf = (dist - 40) / 10
            mk = rng.random(len(j)) < sig(L.fg_b[0] + L.fg_b[1] * zf + L.fg_b[2] * zf * zf + L.wind_fg * wx)
            if mk.any():
                jm = j[mk]; score[a[jm], t[jm]] += 3; b = np.where(dist[mk] >= 50, 2, np.where(dist[mk] >= 40, 1, 0)); fg[a[jm], t[jm], b] += 1
                done[a[jm][ot[a[jm]]]] = True; live = jm[~done[a[jm]]]; kickoff(a[live], 1 - t[live])
            ms = j[~mk]
            if len(ms): possession_change(a[ms], np.minimum(80, 100 - (y[ms] + 7)))
        if punt.any():
            j = np.nonzero(punt)[0]; b = np.clip(y[j] // 10, 0, 9).astype(int); row = L.punt.sample(L.punt_code[b], rng)
            ai = a[j]; possession_change(ai, row[:, 0]); yl[ai] = np.clip(row[:, 0], 1, 99)
            rt = row[:, 1] > 0
            if rt.any(): sttd[ai[rt], 1 - t[j][rt]] += 1; touchdown(ai[rt], 1 - t[j][rt])
            bk = row[:, 2] > 0
            if bk.any(): blk[ai[bk], 1 - t[j][bk]] += 1
    return dict(ids=ids, pos=gpos, st=st, score=score, sacks=sacks, ints=ints, fuml=fuml, dtd=dtd, sttd=sttd, safe=safe, blk=blk, fg=fg, xpm=xpm, plays=plays, pens=pens)

PA = [(0, 10), (6, 7), (13, 4), (20, 1), (27, 0), (34, -1), (10 ** 9, -4)]
def dk_points(out):
    s = out['st']
    pts = (s['pyd'] * .04 + s['ptd'] * 4 - s['int'] + 3 * (s['pyd'] >= 300) + s['cyd'] * .1 + s['ctd'] * 6 + 3 * (s['cyd'] >= 100)
           + s['rec'] + s['ryd'] * .1 + s['rtd'] * 6 + 3 * (s['ryd'] >= 100) - s['fum'] + 2 * s['two'])
    # QB fumbles on sacks are in fuml but not per player: charge them to the QB
    dst = []
    for t in range(2):
        o = 1 - t; pa = out['score'][:, o]
        tier = np.select([pa <= 0, pa <= 6, pa <= 13, pa <= 20, pa <= 27, pa <= 34], [10, 7, 4, 1, 0, -1], -4)
        dst.append(out['sacks'][:, o] + 2 * out['ints'][:, o] + 2 * out['fuml'][:, o] + 6 * (out['dtd'][:, t] + out['sttd'][:, t]) + 2 * out['safe'][:, t] + 2 * out['blk'][:, t] + tier)
    k = [3 * out['fg'][:, t, 0] + 4 * out['fg'][:, t, 1] + 5 * out['fg'][:, t, 2] + out['xpm'][:, t] for t in range(2)]
    return pts, np.stack(dst, 1), np.stack(k, 1)
