"""Q212: patch a copy of jobs/simulate.py for re-sim arms (run in the workflow only; never committed to jobs/).
Arms: split = game SDs by |spread| (<7: TOTAL 13.1 / MARGIN 12.3; >=7: 11.3 / 13.8, real corr +.06 / -.21, same total variance);
bump = total + 1.1 (real totals beat the closing line by ~1.1-1.5 in 2024-26); splitbump = both."""
import sys, re
src, dst, arm = sys.argv[1:4]; s = open(src).read()
asof = arm.endswith("_asof"); arm = arm[:-5] if asof else arm   # T3-121, see the ASOF block at the end
lk = arm[3:] if arm.startswith("lk_") else None; arm = "base" if lk else arm   # T3-126 (Q355): leak one input at a time
m_old = "margin = np.random.normal(spread, MARGIN_SD, N)"; t_old = "tot = np.maximum(np.random.normal(total, TOTAL_SD, N), 17)"
assert m_old in s and t_old in s
if "split" in arm:
    s = s.replace(m_old, "margin = np.random.normal(spread, 13.8 if abs(spread) >= 7 else 12.3, N)")
    s = s.replace(t_old, "tot = np.maximum(np.random.normal(total + (1.1 if 'bump' in '%s' else 0), 11.3 if abs(spread) >= 7 else 13.1, N), 17)" % arm)
elif arm == "bump":
    s = s.replace(t_old, "tot = np.maximum(np.random.normal(total + 1.1, TOTAL_SD, N), 17)")
# Q330: team-yards model. Real 2024-26 team yards ~ 225 + 5.3 * points (resid sd 62) vs live 140 + 8.5 * pts (sd 45), which
# runs ~11 yds/game short (2026) and is too steep; 2026 live sim team pass yds 214 vs real 234, WR yds/target 7.1-7.9 vs 8.1-8.8.
y_old = "YDS_BASE, YDS_PER_PT, YDS_SD = 140.0, 8.5, 45.0"
if arm in ("yds", "ydsm", "ydsnew"):
    assert y_old in s
    s = s.replace(y_old, {"yds": "YDS_BASE, YDS_PER_PT, YDS_SD = 225.0, 5.3, 62.0", "ydsnew": "YDS_BASE, YDS_PER_PT, YDS_SD = 225.0, 5.3, 62.0",
                          "ydsm": "YDS_BASE, YDS_PER_PT, YDS_SD = 152.0, 8.5, 45.0"}[arm])
# Q330 follow-up: WR targets run 13-17% short while yds/target is right; the 5% floor on the "other" target bucket
# (OTHER_TGT) shrinks every modeled receiver when their shares already sum near 1.
o_old = "OTHER_TGT = (0.05, 0.15)"
if arm.startswith("oth") or arm == "dbgoth":
    assert o_old in s
    s = s.replace(o_old, "OTHER_TGT = (0.01, 0.15)")
if arm == "othyds":
    s = s.replace(y_old, "YDS_BASE, YDS_PER_PT, YDS_SD = 225.0, 5.3, 62.0")
# Q330 share-sum arms (on top of othyds). Modeled receivers' target shares sum to 1.045 on average (86% of teams > .95), so the
# normalization shrinks everyone ~9%. dep: lower depth-chart multipliers for fringe receivers; nrm: trim shares beyond each team's
# top 4 until the modeled sum is .97.
if arm in ("dep", "nrm", "dn"):
    s = s.replace(o_old, "OTHER_TGT = (0.01, 0.15)").replace(y_old, "YDS_BASE, YDS_PER_PT, YDS_SD = 225.0, 5.3, 62.0")
if arm in ("dep", "dn"):
    d_old = """DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 1.0, 3: 0.8, 4: 0.6},
              "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.8, 5: 0.6}, "TE": {1: 1.0, 2: 1.0, 3: 1.0}}"""
    assert d_old in s
    s = s.replace(d_old, """DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 0.9, 3: 0.6, 4: 0.4},
              "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.6, 5: 0.4}, "TE": {1: 1.0, 2: 0.7, 3: 0.4}}""")
if arm in ("nrm", "dn"):
    n_old = """                sd = np.array([pp[s["player_id"]]["tgt_share_sd"] for s in recv])
                mu_t = mu"""
    assert n_old in s
    s = s.replace(n_old, """                sd = np.array([pp[s["player_id"]]["tgt_share_sd"] for s in recv])
                _o = np.argsort(-mu); _x = mu.sum() - 0.97; _fr = mu[_o[4:]].sum()
                if _x > 0 and _fr > 0:
                    _k = max(0.0, 1 - _x / _fr); mu = mu.copy(); sd = sd.copy(); mu[_o[4:]] *= _k; sd[_o[4:]] *= _k
                mu_t = mu""")
# Q330 debug: print per-team mean coupling factor f and the raw yard components (pre-f), one line per team.
f_old = "f = (np.clip(target_yds / np.maximum(raw_total, 80), 0.6, 1.5) ** YDS_COUPLING)[:, None]"
if arm.startswith("dbg"):
    assert f_old in s
    s = s.replace(f_old, f_old + """
            print("Q330DBG", team, round(float(f.mean()), 3), round(float(target_yds.mean()), 1), round(float(raw_total.mean()), 1),
                  round(float(ryds.sum(1).mean()) if P else 0, 1), round(float(other_yds.mean()), 1), round(float(cyds.sum(1).mean()) if R else 0, 1),
                  round(float(qb_cyd.mean()), 1), round(float((other_car * 4.2).mean()), 1), round(float(own.mean()), 2), "MU", round(float(mu_t.sum()) if P else 0, 3),
                  " ".join(f"{s_['position']}:{s_['salary']}:{float(ryds[:, k].mean()):.1f}:{float(recs[:, k].mean()):.2f}:{float(tgts[:, k].mean()):.2f}" for k, s_ in enumerate(recv) if s_['position'] == 'WR'), flush=True)""")
# Q330b: RB debug on top of the dep pack (RB hi runs +2 to +2.7 in the re-sims): per-RB carries, pre-f rush yds, rush TDs, targets, rec yds.
if arm == "dbgrb":
    s = s.replace(o_old, "OTHER_TGT = (0.01, 0.15)").replace(y_old, "YDS_BASE, YDS_PER_PT, YDS_SD = 225.0, 5.3, 62.0")
    _d_old = """DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 1.0, 3: 0.8, 4: 0.6},
              "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.8, 5: 0.6}, "TE": {1: 1.0, 2: 1.0, 3: 1.0}}"""
    assert _d_old in s
    s = s.replace(_d_old, """DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 0.9, 3: 0.6, 4: 0.4},
              "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.6, 5: 0.4}, "TE": {1: 1.0, 2: 0.7, 3: 0.4}}""")
    s = s.replace(f_old, f_old + """
            print("Q330RB", team, round(float(f.mean()), 3), round(float(rushes.mean()), 2), round(float(other_car.mean()), 2),
                  " ".join(f"{s_['salary']}:{float(cars[:, rush.index(s_)].mean()):.2f}:{float(cyds[:, rush.index(s_)].mean()):.1f}:{float(ctds[:, rush.index(s_)].mean()):.3f}:{float(tgts[:, k].mean()):.2f}:{float(ryds[:, k].mean()):.1f}:{float(rtds[:, k].mean()):.3f}" for k, s_ in enumerate(recv) if s_['position'] == 'RB'), flush=True)""")
# Q330b dep2: dep pack, but RB depth mults back to live (dep pushed RB1 targets +0.8), and stronger ypc / rush-TD regression
# (re-sim RB hi ypc 4.57 vs real 4.26, rush TDs .84 vs .74; carries right).
if arm == "dep2":
    s = s.replace(o_old, "OTHER_TGT = (0.01, 0.15)").replace(y_old, "YDS_BASE, YDS_PER_PT, YDS_SD = 225.0, 5.3, 62.0")
    _d_old = """DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 1.0, 3: 0.8, 4: 0.6},
              "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.8, 5: 0.6}, "TE": {1: 1.0, 2: 1.0, 3: 1.0}}"""
    assert _d_old in s
    s = s.replace(_d_old, """DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 1.0, 3: 0.8, 4: 0.6},
              "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.6, 5: 0.4}, "TE": {1: 1.0, 2: 0.7, 3: 0.4}}""")
    k_old = 'K = {"catch_rate": 20, "ypr": 15, "ypc": 40, "rec_td": 60, "rush_td": 80}'
    assert k_old in s
    s = s.replace(k_old, 'K = {"catch_rate": 20, "ypr": 15, "ypc": 150, "rec_td": 60, "rush_td": 160}')
# T3-118: upper-tail arms on the dep pack (dep still has WR p90 exceedance .13-.14 vs .10, p10 fine): deptail = TAIL_STRETCH .15 -> .25;
# depcv = SHARE_CV_MIN .20 -> .28 (more per-sim usage noise).
if arm in ("deptail", "depcv"):
    s = s.replace(o_old, "OTHER_TGT = (0.01, 0.15)").replace(y_old, "YDS_BASE, YDS_PER_PT, YDS_SD = 225.0, 5.3, 62.0")
    _d_old = """DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 1.0, 3: 0.8, 4: 0.6},
              "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.8, 5: 0.6}, "TE": {1: 1.0, 2: 1.0, 3: 1.0}}"""
    s = s.replace(_d_old, """DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 0.9, 3: 0.6, 4: 0.4},
              "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.6, 5: 0.4}, "TE": {1: 1.0, 2: 0.7, 3: 0.4}}""")
    if arm == "deptail":
        assert "TAIL_STRETCH = 0.15" in s; s = s.replace("TAIL_STRETCH = 0.15", "TAIL_STRETCH = 0.25")
    else:
        assert "SHARE_CV_MIN = 0.20" in s; s = s.replace("SHARE_CV_MIN = 0.20", "SHARE_CV_MIN = 0.28")
# T3-119 deptw: dep pack + TAIL_STRETCH .25 for WRs only (deptail fixed WR p90/p97 exceedance but over-shifted RB/TE/QB means).
if arm == "deptw":
    s = s.replace(o_old, "OTHER_TGT = (0.01, 0.15)").replace(y_old, "YDS_BASE, YDS_PER_PT, YDS_SD = 225.0, 5.3, 62.0")
    _d_old = """DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 1.0, 3: 0.8, 4: 0.6},
              "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.8, 5: 0.6}, "TE": {1: 1.0, 2: 1.0, 3: 1.0}}"""
    s = s.replace(_d_old, """DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 0.9, 3: 0.6, 4: 0.4},
              "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.6, 5: 0.4}, "TE": {1: 1.0, 2: 0.7, 3: 0.4}}""")
    t_old = "sc[pid] = np.where(x > m, m + (x - m) * (1.0 + TAIL_STRETCH), x)"
    assert t_old in s
    s = s.replace(t_old, "sc[pid] = np.where(x > m, m + (x - m) * (1.0 + (0.25 if _POS.get(pid) == 'WR' else TAIL_STRETCH)), x)")
    s = s.replace("    if TAIL_STRETCH > 0:                 # widen", "    _POS = {q['site_player_id']: q['position'] for q in salaries}\n    if TAIL_STRETCH > 0:                 # widen")
    assert "_POS = {" in s
# T3-124 tdc: couple team TDs to the simulated score. Live: tds ~ Poisson(own / 8.8), so given the score the TD count has variance
# ~2.7 at 24 pts; real 2022-26 offensive TDs given points: mean -0.49 + 0.127 x pts, variance .21 / .30 / .37 / .50 / 1.0 at
# 0-10 / 10-17 / 17-24 / 24-31 / 31+ pts. Draw tds = max(0, round(m + N(0, sd))) with var(pts) = .15 + .018 x pts (less 1/12 for rounding).
if arm == "tdc":
    td_old = "tds = np.random.poisson(np.maximum(own, 0) / PTS_PER_TD)"
    assert td_old in s
    s = s.replace(td_old, "tds = np.maximum(np.round(np.maximum(-0.49 + 0.127 * np.maximum(own, 0), 0) + np.random.normal(0, 1, N) * np.sqrt(np.maximum(0.15 + 0.018 * np.maximum(own, 0) - 1 / 12, 0.05))), 0).astype(int)")
# T3-127 (Q358) absorb: when a modeled receiver is inactive in a draw, teammates absorb only 20% of his target share (nflverse 2022-26:
# full proportional absorption raises share MAE 8-12%; best fit absorbs .2, same position); the other 80% goes to the "other" bucket
# (replacements). Live: sh / (sum of active shares + other) hands teammates 100%.
if arm == "absorb":
    ab_old = """                sh = lognoise(mu, sd, N) * np.stack([act[s["site_player_id"]] for s in recv], 1)
                other_sh = float(np.clip(1 - mu.sum(), *OTHER_TGT))
                sh = sh / (sh.sum(1, keepdims=True) + other_sh)
                tgts = allocate(targets_total, np.concatenate([sh, np.full((N, 1), other_sh)], 1))[:, :P]"""
    assert ab_old in s
    s = s.replace(ab_old, """                _full = lognoise(mu, sd, N); _a = np.stack([act[s["site_player_id"]] for s in recv], 1); sh = _full * _a
                _miss = (_full * (1 - _a)).sum(1, keepdims=True)
                other_sh = float(np.clip(1 - mu.sum(), *OTHER_TGT))
                sh = sh / (sh.sum(1, keepdims=True) + other_sh + 0.8 * _miss)
                tgts = allocate(targets_total, np.concatenate([sh, 1 - sh.sum(1, keepdims=True)], 1))[:, :P]""")
# T3-121 ASOF (every arm whose name ends in "_asof"): load_context fetches whole seasons of player_game_stats, team_game_stats and
# player_snaps with no week filter, so a re-sim of a past week sees that week's own box scores and every later one (live runs are
# unaffected: the future doesn't exist yet). Keep only rows strictly before the slate's (season, week).
if asof:
    a_old = '    ctx["logs"] = logs\n'
    assert a_old in s
    s = s.replace(a_old, '''    _before = lambda r: (int(r["season"]), int(r["week"])) < (int(season), int(week))
    logs = [r for r in logs if _before(r)]
    ctx["team"] = [r for r in ctx["team"] if _before(r)]
    ctx["logs"] = logs
''')
    sn_old = '                ctx["snaps"][(r["player_id"], r["season"], r["week"])] = (r["offense_snaps"], float(r["offense_pct"] or 0))'
    assert sn_old in s
    s = s.replace(sn_old, '                if (int(r["season"]), int(r["week"])) < (int(season), int(week)): ' + sn_old.strip())
# T3-126 (Q355) partial leaks: lk_logs = player logs leaked (team stats / snaps as-of); lk_snaps = snaps leaked; lk_team = team stats
# leaked; lk_wk = player logs through the slate week itself (its own box score, nothing later), team / snaps as-of.
if arm == "pvol":   # T3-135 (Q365): scale each team's pass rate by props QB pass-yds line / live sim pass yds (clip .75-1.3)
    import json as _j, os as _o
    _pv = _j.load(open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "pvol.json")))
    pr_old = '            pass_rate = np.clip(T["pass_rate"] - WIND_PASS_RATE'
    assert pr_old in s
    s = s.replace(pr_old, '            pass_rate = np.clip(T["pass_rate"] * _PVOL.get("%d-%s" % (int(week), team), 1.0) - WIND_PASS_RATE')
    s = s.replace("def simulate(slate, salaries, ctx, n_sims, seed=None):", "_PVOL = %r\n\ndef simulate(slate, salaries, ctx, n_sims, seed=None):" % _pv)
if arm.startswith("dsto"):   # T3-142 (Q397): DST also loses with the opponent's passing yards (z within the game's draws), K pts per sd
    _K = {"dsto15": 1.5, "dsto3": 3.0}[arm]
    i0 = '    team_pts_sim, team_sacks, team_ints, team_fum = {}, {}, {}, {}   # what the DEFENSE will need'
    i1 = '            team_fum[team] = np.random.binomial(np.round(plays).astype(int), 0.006)\n'
    i2 = '            dk = base + pa_tier(np.round(pa))\n'
    assert i0 in s and i1 in s and i2 in s
    s = s.replace(i0, i0 + "\n    team_pyds = {}")
    s = s.replace(i1, i1 + "            team_pyds[team] = np.asarray(pass_yds, float) * np.ones(N)\n")
    s = s.replace(i2, i2 + "            _py = team_pyds[opp]; dk = dk - %s * (_py - _py.mean()) / max(_py.std(), 1e-6)\n" % _K)
if arm.startswith("peff"):   # T3-143 (Q389): shared per-team passing-efficiency draw z: receivers' yards x exp(S z) before the score coupling
    # (so yards shift from rushing to passing at fixed team yards) and the pass-TD share moves on the logit scale by B z
    _S, _B = {"peff1": (0.15, 0.4), "peff2": (0.25, 0.7)}[arm]
    p_old = '            pass_tds = np.random.binomial(tds, np.clip(T["pass_td_share"], 0.3, 0.8))\n'
    r_old = '                ryds = np.where(recs > 0, clipnorm(recs * ypr, np.sqrt(np.maximum(recs, 1)) * ypr * 1.1), 0)\n'
    assert p_old in s and r_old in s
    s = s.replace(p_old, '            _z = np.random.normal(0, 1, N); _p = np.clip(T["pass_td_share"], 0.3, 0.8); _p = 1 / (1 + np.exp(-(np.log(_p / (1 - _p)) + %s * _z)))\n            pass_tds = np.random.binomial(tds, _p)\n' % _B)
    s = s.replace(r_old, r_old + '                ryds = ryds * np.exp(%s * _z - %s ** 2 / 2)[:, None]\n' % (_S, _S))
if lk:
    a_old = '    ctx["logs"] = logs\n'; sn_old = '                ctx["snaps"][(r["player_id"], r["season"], r["week"])] = (r["offense_snaps"], float(r["offense_pct"] or 0))'
    assert a_old in s and sn_old in s
    keep_logs = {"logs": "True", "wk": '(int(r["season"]), int(r["week"])) <= (int(season), int(week))'}.get(lk, '(int(r["season"]), int(r["week"])) < (int(season), int(week))')
    keep_team = "True" if lk == "team" else '(int(r["season"]), int(r["week"])) < (int(season), int(week))'
    s = s.replace(a_old, f"""    logs = [r for r in logs if {keep_logs}]
    ctx["team"] = [r for r in ctx["team"] if {keep_team}]
    ctx["logs"] = logs
""")
    if lk != "snaps":
        s = s.replace(sn_old, '                if (int(r["season"]), int(r["week"])) < (int(season), int(week)): ' + sn_old.strip())
# Q-fix thread (12/11): qrole = the new play chances (already in jobs/simulate.py) + a Questionable/Doubtful player who plays keeps 93%
# of his usual target / carry share (ROLE_IF_PLAYS, BR fit: tagged regulars who play average ~90-92% of their snap share).
# oldq = the pre-12/11 chances (Q .9, D .5, practice 1.0/.85/.55), for a same-code control.
if arm == "qrole":
    for o in ('                mu = np.array([pp[s["player_id"]]["tgt_share"] for s in recv])\n',
              '                mu = np.array([pp[s["player_id"]]["carry_share"] for s in rushers])\n'):
        assert o in s
        grp = "recv" if "recv" in o else "rushers"
        s = s.replace(o, o + '                mu = mu * np.array([0.93 if PLAY_USED.get(s["site_player_id"], 1.0) < 1 else 1.0 for s in %s])\n' % grp)
if arm == "oldq":
    a1 = 'ACTIVE_PROB = {"OUT": 0.0, "IR": 0.0, "O": 0.0, "D": 0.02, "Q": 0.70}'
    a2 = '_PRACTICE_PREFIX = (("full", 0.91), ("limited", 0.68), ("did not", 0.53))'
    assert a1 in s and a2 in s
    c1 = '                if st == "Q" and cleared(s["status"], inj, g):\n'
    assert c1 in s
    s = s.replace(c1, '                if False:\n')
    s = s.replace(a1, 'ACTIVE_PROB = {"OUT": 0.0, "IR": 0.0, "O": 0.0, "D": 0.5, "Q": 0.9}').replace(a2, '_PRACTICE_PREFIX = (("full", 1.0), ("limited", 0.85), ("did not", 0.55))')
open(dst, "w").write(s)
