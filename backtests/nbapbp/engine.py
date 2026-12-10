"""Vectorised possession-by-possession NBA game engine (one game, n sims at once).

Each possession: lineups for both teams are drawn from the rotation model (rank occupancy by game minute x minutes
scale x per-sim minutes noise x garbage-time factor by |margin| x foul-trouble factor; fouled-out players sit; small
in-game injury exits), then chances are played until the ball changes hands:
  bonus/non-shooting defensive foul -> FTs in the bonus, else a team foul
  actor ~ usage among the 5 on court -> turnover (steal / offensive foul) | 3PA | 2PA
  shot: fouled on the miss -> 2/3 FTs ; make (player %, x team theta) -> and-one, assist ; miss -> block, rebound
  rebound: team or player, offence vs defence by summed ORB%/DRB% of the ten on court; OREB -> new chance
  end game: trailing team fouls when down 1-8 in the last 60 s; trailing team shoots more 3s; OT when tied.
Returns per player stats (pts, tpm, reb, ast, stl, blk, tov, min) and final scores."""
import numpy as np

FG_MISS_REB = dict(op=0.2287, ot=0.0734, dp=0.6507, dt=0.0472)     # 2024-25 pbp: player/team O and D rebounds after FG miss
FT_MISS_REB = dict(op=0.1072, ot=0.0298, dp=0.8331, dt=0.0284)
P_STEAL = 0.573; P_OFFOUL = 0.099
P_BLK2 = 0.135; P_BLK3 = 0.0142


def _choose(W, u):
    """row-wise weighted choice; W [m, P] >= 0, u [m] uniform. Returns index [m] (0 if all zero)."""
    C = np.cumsum(W, axis=1)
    tot = C[:, -1:]
    return np.minimum((C < u[:, None] * tot).sum(1), W.shape[1] - 1)


def simulate(g, n, rng, return_detail=False):
    T = g['team']; P = len(T)
    rank = g['rank']; base = g['base']; Gf = g['G']; F = g['F']; MB = g['MB']
    pidx = np.arange(P)
    tm0 = T == 0; tm1 = T == 1
    # per-sim minutes noise (lognormal) and in-game injury exit time
    msd = np.asarray(g['msd'])
    mnoise = np.exp(rng.normal(0, 1, (n, P)) * msd - 0.5 * msd ** 2).astype(np.float32)
    if 'p_out' in g:
        mnoise = mnoise * (rng.random((n, P)) >= g['p_out'][None, :])
    inj_t = np.where(rng.random((n, P)) < g['p_inj'], rng.uniform(0, 2880, (n, P)), 1e9).astype(np.float32)
    clock = np.zeros(n, np.float32)          # elapsed seconds
    period = np.ones(n, np.int16)
    score = np.zeros((n, 2), np.float32)
    tfoul = np.zeros((n, 2), np.int16)       # team fouls this period
    pf = np.zeros((n, P), np.int16)
    off = rng.integers(0, 2, n).astype(np.int8)
    q1_first = off.copy()
    after = np.zeros(n, np.int8)              # 0 made/FT/start, 1 DREB, 2 steal
    U = rng.random((n, 2))
    stats = np.zeros((7, n, P), np.float32)   # pts, tpm, reb, ast, stl, blk, tov
    secs = np.zeros((n, P), np.float32)
    done = np.zeros(n, bool)
    poss_count = np.zeros((n, 2), np.int16)
    mu = g['mu']                              # mean seconds per possession
    theta = g['theta']; nsf = g['nsf']
    u_w = g['u']; ptov = g['ptov']; p3 = g['p3']; qsh2 = g['qsh2']; qsh3 = g['qsh3']; fg2 = g['fg2']; fg3 = g['fg3']
    ft = g['ft']; and1 = g['and1']; as2 = g['as2']; as3 = g['as3']
    w_ast = g['w_ast']; w_stl = g['w_stl']; w_blk = g['w_blk']; w_orb = g['w_orb']; w_drb = g['w_drb']
    w_pfsh = g['w_pfsh']; w_pfnsh = g['w_pfnsh']; w_bon = g['w_bon']; mscale = g['mscale']
    stl_ref = g['stl_ref']; blk_ref = g['blk_ref']
    kappa = g.get('kappa', 0.0)
    gsh = np.exp(rng.normal(0, g.get('gshock', 0.0), n)).astype(np.float32)   # shared shooting environment
    tsh = np.exp(rng.normal(0, g.get('tshock', 0.0), (n, 2))).astype(np.float32)   # team shooting night
    order = np.argsort(T * 100 + rank, kind='stable')     # systematic-sampling order: by team then rank
    rk = np.minimum(rank, 13) - 1
    ordl = []
    for mt in (tm0, tm1):
        idx = order[np.isin(order, np.where(mt)[0])]
        ordl.append((idx, np.searchsorted(np.where(mt)[0], idx)))
    baseP = base[rk]                      # [P, 48]
    GP = Gf[rk]                           # [P, 24, nb]
    steps = 0
    while not done.all():
        steps += 1
        a = np.where(~done)[0]
        m = len(a)
        ck = clock[a]; per = period[a]
        reg = per <= 4
        pstart = np.where(reg, (per - 1) * 720, 2880 + (per - 5) * 300).astype(np.float32)
        pend = pstart + np.where(reg, 720, 300)
        slot = np.where(reg, np.minimum((ck // 60).astype(int), 47), 47)
        margin = score[a, 0] - score[a, 1]
        am = np.abs(margin)
        # ---- lineups
        W = baseP[:, slot].T * mscale[None, :] * mnoise[a]
        late = slot >= 24
        mb = np.clip(np.searchsorted(MB, am, side='right') - 1, 0, Gf.shape[2] - 1)
        gfac = np.where(late[:, None] & reg[:, None], GP[:, np.clip(slot - 24, 0, 23), mb].T, 1.0)
        W = W * gfac
        pi = np.clip(per - 1, 0, 3); half = ((ck - pstart) >= (pend - pstart) / 2).astype(int)
        ff = F[pi[:, None], half[:, None], np.minimum(pf[a], 6)]
        ff = np.where(pf[a] >= 6, 0.0, ff)
        W = W * ff * (inj_t[a] > ck[:, None])
        on = np.zeros((m, P), bool)
        for t, mt in ((0, tm0), (1, tm1)):
            Wt = W[:, mt]
            nav = (Wt > 0).sum(1)
            Wt = np.where(nav[:, None] < 5, np.where(Wt > 0, Wt, 1e-3) * (pf[a][:, mt] < 6), Wt)   # emergency: anyone not fouled out
            p = np.zeros_like(Wt)
            over = np.zeros(Wt.shape, bool)
            for _ in range(6):
                rest = np.where(over, 0, Wt).sum(1)
                c = (5 - over.sum(1)) / np.maximum(rest, 1e-9)
                p = np.where(over, 1.0, Wt * c[:, None])
                newover = p >= 1
                if (newover == over).all():
                    break
                over = newover
            p = np.minimum(p, 1.0)
            idx, loc = ordl[t]
            ps = p[:, loc]
            Ct = np.cumsum(ps, 1); Cp = Ct - ps
            Ut = U[a, t]
            sel = (np.floor(Ct - Ut[:, None] + 1e-9) - np.floor(Cp - Ut[:, None] + 1e-9)) > 0.5
            on[:, idx] = sel
        U[a] = (U[a] + rng.normal(0, g.get('udrift', 0.03), (m, 2))) % 1.0
        # ---- possession duration
        o = off[a].astype(int); d = 1 - o
        fac = np.select([after[a] == 2, after[a] == 1], [0.55, 0.95], 1.12)
        shp = g.get('shape', 6.0)
        dur = rng.gamma(shp, 1.0, m).astype(np.float32) * (mu * fac / shp)
        endgame = (~reg | (per == 4)) & ((pend - ck) < 60)
        lead_off = np.where(o == 0, margin, -margin)        # offence's lead
        ifoul = endgame & (lead_off >= 1) & (lead_off <= 8)
        trail = endgame & (lead_off < 0)
        dur = np.where(ifoul, rng.uniform(2, 6, m), np.where(trail, np.minimum(dur, rng.uniform(4, 12, m)), dur)).astype(np.float32)
        rem = pend - ck
        cut = dur >= rem
        play = ~cut | (rng.random(m) < rem / np.maximum(dur, 1e-3) * 0.6)
        dur = np.minimum(dur, rem)
        secs[a] += on * dur[:, None]
        offm = (T[None, :] == o[:, None]); defm = ~offm
        oon = on & offm; don = on & defm
        rows = a
        # ---- chances
        live = play.copy()
        chance = 0
        nxt_after = np.zeros(m, np.int8)
        while live.any() and chance < 5:
            chance += 1
            L = np.where(live)[0]; r = rows[L]; k = len(L)
            ol = o[L]; dl = d[L]
            oonL = oon[L]; donL = don[L]
            # intentional fouls
            fo = ifoul[L] & (chance == 1)
            # non-shooting defensive foul before the action
            ns = (rng.random(k) < nsf[dl]) & ~fo
            bonus = (tfoul[r, dl] >= 4) | ((pend[L] - (ck[L] + dur[L])) < 120) & (tfoul[r, dl] >= 1)
            fouler = _choose(donL * w_pfnsh[None, :], rng.random(k))
            hit = ns | fo
            pf[r[hit], fouler[hit]] += 1
            tfoul[r[hit], dl[hit]] += 1
            trip_bon = (ns & bonus) | fo
            # FT trips for bonus / intentional fouls
            wb = oonL * (w_bon[None, :] * np.where(fo[:, None], ft[None, :] ** 3, 1.0))
            shooter_b = _choose(wb, rng.random(k))
            # main action (skipped where a bonus trip ends the chance)
            act = ~trip_bon
            uu = oonL * u_w[None, :]
            actor = _choose(uu, rng.random(k))
            x = rng.random(k)
            pt = ptov[actor]
            p3a = p3[actor] * np.where(trail[L] & (lead_off[L] <= -3), 1.8, 1.0)
            is_to = act & (x < pt)
            is3 = act & ~is_to & (x < pt + (1 - pt) * np.minimum(p3a, 0.95))
            is2 = act & ~is_to & ~is3
            # turnovers
            if is_to.any():
                tl = np.where(is_to)[0]
                stats[6, r[tl], actor[tl]] += 1
                sst = (donL[tl] * w_stl[None, :]).sum(1)
                psl = np.clip(P_STEAL * sst / stl_ref, 0.1, 0.95)
                st = rng.random(len(tl)) < psl
                stealer = _choose(donL[tl] * w_stl[None, :], rng.random(len(tl)))
                stats[4, r[tl[st]], stealer[st]] += 1
                ofl = ~st & (rng.random(len(tl)) < P_OFFOUL / (1 - P_STEAL))
                pf[r[tl[ofl]], actor[tl[ofl]]] += 1
                nxt_after[L[tl]] = np.where(st, 2, 0)
            shot = is2 | is3
            # FT accounting helper
            def ft_trip(ix, who, nft):
                """ix: local indices into L; who: shooter; nft: [len] number of FTs. Returns missed-last mask."""
                made_last = np.ones(len(ix), bool)
                for j in range(int(nft.max()) if len(ix) else 0):
                    sh = nft > j
                    mk = rng.random(len(ix)) < ft[who]
                    pts = (sh & mk).astype(np.float32)
                    stats[0, r[ix], who] += pts
                    score[r[ix], ol[ix]] += pts
                    lastj = nft == j + 1
                    made_last = np.where(lastj, mk, made_last)
                return ~made_last
            reb_needed = np.zeros(k, bool); reb_ft = np.zeros(k, bool)
            if trip_bon.any():
                tb = np.where(trip_bon)[0]
                ml = ft_trip(tb, shooter_b[tb], np.full(len(tb), 2))
                reb_needed[tb] = ml; reb_ft[tb] = ml
            if shot.any():
                sl = np.where(shot)[0]; ac = actor[sl]; s3 = is3[sl]
                qf = np.where(s3, qsh3[ac], qsh2[ac])
                fouled = rng.random(len(sl)) < qf
                fb = np.exp(-kappa * np.clip(lead_off[L[sl]], -30, 30))
                pmk = np.clip(np.where(s3, fg3[ac], fg2[ac]) * theta[ol[sl]] * gsh[r[sl]] * tsh[r[sl], ol[sl]] * fb, 0.01, 0.97)
                mk = ~fouled & (rng.random(len(sl)) < pmk)
                defd = donL[sl]
                # shooting fouls on misses
                if fouled.any():
                    fl = sl[fouled]
                    fouler2 = _choose(defd[fouled] * w_pfsh[None, :], rng.random(len(fl)))
                    pf[r[fl], fouler2] += 1; tfoul[r[fl], dl[fl]] += 1
                    ml = ft_trip(fl, ac[fouled], np.where(s3[fouled], 3, 2))
                    reb_needed[fl] = ml; reb_ft[fl] = ml
                if mk.any():
                    ml_ = sl[mk]; a_ = ac[mk]; t3 = s3[mk]
                    pts = np.where(t3, 3.0, 2.0).astype(np.float32)
                    stats[0, r[ml_], a_] += pts; stats[1, r[ml_], a_] += t3
                    score[r[ml_], ol[ml_]] += pts
                    pa = np.where(t3, as3[a_], as2[a_])
                    ast = rng.random(len(ml_)) < pa
                    wa = oonL[ml_] * w_ast[None, :]
                    wa[np.arange(len(ml_)), a_] = 0
                    assister = _choose(wa, rng.random(len(ml_)))
                    ok = ast & (wa.sum(1) > 0)
                    stats[3, r[ml_[ok]], assister[ok]] += 1
                    a1 = rng.random(len(ml_)) < and1[a_]
                    if a1.any():
                        la = ml_[a1]
                        fouler3 = _choose(donL[la] * w_pfsh[None, :], rng.random(len(la)))
                        pf[r[la], fouler3] += 1; tfoul[r[la], dl[la]] += 1
                        mlast = ft_trip(la, a_[a1], np.ones(len(la), int))
                        reb_needed[la] = mlast; reb_ft[la] = mlast
                miss = ~fouled & ~mk
                if miss.any():
                    mi = sl[miss]
                    sb = (donL[mi] * w_blk[None, :]).sum(1)
                    pb = np.where(s3[miss], P_BLK3, P_BLK2) * sb / blk_ref
                    bl = rng.random(len(mi)) < np.clip(pb, 0, 0.5)
                    blocker = _choose(donL[mi] * w_blk[None, :], rng.random(len(mi)))
                    stats[5, r[mi[bl]], blocker[bl]] += 1
                    reb_needed[mi] = True
            # rebounds
            new_live = np.zeros(k, bool)
            if reb_needed.any():
                rl = np.where(reb_needed)[0]
                isft = reb_ft[rl]
                cfg = np.where(isft[:, None], np.array(list(FT_MISS_REB.values()))[None, :], np.array(list(FG_MISS_REB.values()))[None, :])
                so = (oonL[rl] * w_orb[None, :]).sum(1); sd = (donL[rl] * w_drb[None, :]).sum(1)
                # tilt player-rebound split by the ten players' rebounding strength vs league (ref .25 / .75 sums)
                po = cfg[:, 0] / (cfg[:, 0] + cfg[:, 2]); oddsr = (so / 0.25) / np.maximum(sd / 0.75, 1e-6)
                po = po * oddsr / (po * oddsr + 1 - po)
                tot_p = cfg[:, 0] + cfg[:, 2]
                y = rng.random(len(rl))
                team_o = y < cfg[:, 1]; team_d = (y >= cfg[:, 1]) & (y < cfg[:, 1] + cfg[:, 3])
                pl = ~team_o & ~team_d
                y2 = rng.random(len(rl))
                p_o = pl & (y2 < po)
                p_d = pl & ~p_o
                ro = _choose(oonL[rl] * w_orb[None, :], rng.random(len(rl)))
                rd = _choose(donL[rl] * w_drb[None, :], rng.random(len(rl)))
                stats[2, r[rl[p_o]], ro[p_o]] += 1
                stats[2, r[rl[p_d]], rd[p_d]] += 1
                orb = team_o | p_o
                new_live[rl[orb]] = True
                nxt_after[L[rl[~orb]]] = 1
            live[:] = False
            live[L[new_live]] = True
        # ---- end possession
        poss_count[a, o] += 1
        clock[a] = ck + dur
        off[a] = d
        after[a] = nxt_after
        # period ends
        pe = clock[a] >= pend - 1e-3
        if pe.any():
            e = a[pe]
            perE = period[e]
            fin = (perE >= 4) & (score[e, 0] != score[e, 1])
            done[e[fin]] = True
            cont = e[~fin]
            period[cont] += 1
            clock[cont] = np.where(period[cont] <= 4, (period[cont] - 1) * 720, 2880 + (period[cont] - 5) * 300)
            tfoul[cont] = 0
            pn = period[cont]
            off[cont] = np.where((pn == 2) | (pn == 3), 1 - q1_first[cont], np.where(pn == 4, q1_first[cont], rng.integers(0, 2, len(cont))))
            after[cont] = 0
            done[cont[period[cont] > 8]] = True
    reb = stats[2]
    out = dict(pts=stats[0], tpm=stats[1], reb=reb, ast=stats[3], stl=stats[4], blk=stats[5], tov=stats[6], min=secs / 60.0,
               score=score, poss=poss_count, nper=period, steps=steps)
    return out


def dk_points(o):
    pts, tpm, reb, ast, stl, blk, tov = o['pts'], o['tpm'], o['reb'], o['ast'], o['stl'], o['blk'], o['tov']
    cats = (pts >= 10).astype(np.int8) + (reb >= 10) + (ast >= 10) + (stl >= 10) + (blk >= 10)
    return pts + 0.5 * tpm + 1.25 * reb + 1.5 * ast + 2 * stl + 2 * blk - 0.5 * tov + 1.5 * (cats >= 2) + 3 * (cats >= 3)
