"""
Contest simulation for GPP lineup selection (what SaberSim-style builders do).

Instead of ranking candidate lineups by their own p90, rank them by how they finish against a
simulated FIELD of opponents in each stored sim. The field is sampled from projected ownership
(chalk appears often, gets duplicated, and dies together when it busts); the candidate's rank in
each sim maps to a prize through a top-heavy payout curve. The result naturally favours:
  * correlated ceilings (stacks) over raw projection
  * low-ownership players with real ceilings (leverage) over popular ones
  * lineups that are unique when they hit

Usage from build_lineups.py:  --objective ev [--entries 200000 --field 4000 --payout milly --fee 20]

Payout tables are ranks -> prize (inclusive upper rank). They are scaled to --entries, so the
same table works for any contest size: a rank r in an N-entry contest is treated like rank
r * (table_entries / N) in the table's contest.
"""
from __future__ import annotations

import numpy as np

# DK "Fantasy Football Millionaire" style curve (~200k entries, $20, 1st = $1M). Approximate.
PAYOUTS = {
    "milly": {"entries": 206000, "table": [
        (1, 1_000_000), (2, 100_000), (3, 40_000), (4, 25_000), (5, 20_000), (7, 12_500), (10, 7_500),
        (15, 5_000), (20, 3_000), (30, 2_000), (50, 1_000), (100, 500), (200, 300), (500, 200),
        (1000, 100), (2500, 60), (5000, 50), (10000, 40), (25000, 30), (48000, 25)]},
    # flatter large GPP (~20% cash, 1st ~ 5% of pool)
    "gpp": {"entries": 100000, "table": [
        (1, 50_000), (2, 20_000), (3, 10_000), (5, 5_000), (10, 2_500), (25, 1_000), (50, 500), (100, 250),
        (250, 100), (1000, 50), (5000, 25), (20000, 10)]},
    # DK $3 20-max "Play-Action" (real ladder of the 259,115-entry room, 2025); lower tiers scale with the field
    "pa": {"entries": 259115, "table": [
        (1, 50_000), (2, 30_000), (3, 20_000), (4, 15_000), (5, 12_500), (6, 10_000), (8, 7_500), (10, 5_000), (15, 4_000),
        (20, 3_000), (25, 2_500), (30, 2_000), (35, 1_500), (40, 1_000), (45, 750), (50, 600), (60, 500), (70, 400), (85, 300),
        (100, 250), (120, 200), (145, 150), (185, 100), (235, 75), (300, 60), (375, 50), (470, 40), (595, 30), (745, 25),
        (1215, 20), (2220, 15), (5220, 10), (12245, 8), (27245, 6), (68930, 5)]},
    # single-entry / small field, ~25% cash
    "se": {"entries": 1000, "table": [
        (1, 1000), (2, 500), (3, 300), (5, 200), (10, 100), (25, 60), (50, 40), (100, 30), (250, 20)]},
}

SLOT_NEEDS = {"QB": 1, "RB": 2, "WR": 3, "TE": 1, "DST": 1}   # + 1 FLEX from RB/WR/TE
DUP_K = 0.2                                                    # duplication scale (see evaluate)


RAKE = 0.15          # DK keeps ~15% of a large GPP's entry fees; the rest is the prize pool


def payout_fn(kind: str, entries: int, fee: float | None = None):
    """Returns f(rank_array) -> prize_array for a contest of `entries` entries.

    The tables above give the SHAPE of a payout curve. The top 20 ranks keep their table ranks (1st is always 1st —
    the old rank * scale mapping pushed rank 1 into the 2nd tier for contests smaller than the table); lower tiers
    scale with the field (upper rank = share of table field * N). With `fee` the curve is made to pay out exactly
    (1 - RAKE) * fee * N: a big contest keeps the headline prizes and rescales the middle, a small one (where the
    headline prizes alone would exceed the pool) shrinks the whole curve. Without `fee` the table's dollars are used."""
    spec = PAYOUTS[kind]
    tab_upper = np.array([u for u, _ in spec["table"]], dtype=np.float64)
    prizes = np.array([p for _, p in spec["table"]], dtype=np.float64)
    uppers = np.zeros(len(tab_upper))
    prev = 0.0
    for i, u in enumerate(tab_upper):
        # the top of the curve is fixed ranks (1st, 2nd, ... top 20); below that, tiers scale with the field
        uppers[i] = u if u <= 20 else max(prev + 1.0, np.floor(u / spec["entries"] * entries + 0.5))
        prev = uppers[i]
    if fee:
        lo = np.concatenate([[0.0], uppers[:-1]])
        counts = np.maximum(0.0, np.minimum(uppers, entries) - np.minimum(lo, entries))    # entries per tier
        target = (1 - RAKE) * fee * entries
        top_n = int((tab_upper <= 20).sum())
        top, rest = counts[:top_n] @ prizes[:top_n], counts[top_n:] @ prizes[top_n:]
        prizes = prizes.copy()
        if top <= 0.6 * target and rest > 0:
            prizes[top_n:] *= (target - top) / rest        # big contest: keep the headline prizes, fill the middle
        elif top + rest > 0:
            prizes *= target / (top + rest)                # small contest: the whole curve shrinks
    def f(rank):
        r = np.asarray(rank, dtype=np.float64)
        idx = np.searchsorted(uppers, np.maximum(r, 1.0), side="left")
        return np.where(idx < len(prizes), prizes[np.minimum(idx, len(prizes) - 1)], 0.0)
    return f


def sample_field(pool, own, salary_cap, n_field, rng, stack_prob=0.85, bringback_prob=0.40, min_salary_frac=0.94, max_team=8):
    """Sample n_field opponent lineups from projected ownership.

    own: {site_player_id: ownership %}. Players are drawn per position with probability
    proportional to ownership (a 60%-owned RB shows up in ~60% of field lineups). Most of the
    field stacks the QB with a same-team WR/TE and a share of those add a bring-back from the
    opponent — rates measured from real DK standings (jobs/field_stats.py): 14 weeks of 2020
    Milly Maker fields 81% QB-stacked (top 100: 89%), 38% with a bring-back (top 100: 56%);
    2026 wk2 Milly 87% / ~40%; 2019 Flea Flicker 89% / 60%. See data/contests/field_stats_2020.txt. Lineups that bust the cap, leave too much salary, or violate
    roster rules are rejected and redrawn.
    Returns a list of id-tuples.
    """
    by_pos = {pos: [p for p in pool if p["position"] == pos] for pos in SLOT_NEEDS}
    weights = {pos: np.array([max(own.get(p["site_player_id"], 0.0), 0.05) for p in ps]) for pos, ps in by_pos.items()}
    for pos in weights:
        weights[pos] = weights[pos] / weights[pos].sum()
    flex_pool = by_pos["RB"] + by_pos["WR"] + by_pos["TE"]
    flex_w = np.concatenate([weights["RB"] * 2.4, weights["WR"] * 3.4, weights["TE"] * 1.2]); flex_w /= flex_w.sum()
    sal = {p["site_player_id"]: p["salary"] for p in pool}
    team = {p["site_player_id"]: p["team"] for p in pool}
    out, tries = [], 0
    while len(out) < n_field and tries < n_field * 60:
        tries += 1
        ids = []
        qb = by_pos["QB"][rng.choice(len(by_pos["QB"]), p=weights["QB"])]
        ids.append(qb["site_player_id"])
        for pos in ("RB", "WR", "TE", "DST"):
            k = SLOT_NEEDS[pos]
            picks = rng.choice(len(by_pos[pos]), size=k, replace=False, p=weights[pos])
            ids += [by_pos[pos][i]["site_player_id"] for i in picks]
        if rng.random() < stack_prob:      # swap one WR/TE for a same-team receiver
            mates = [p for p in by_pos["WR"] + by_pos["TE"] if p["team"] == qb["team"] and p["site_player_id"] not in ids]
            if mates:
                mw = np.array([max(own.get(p["site_player_id"], 0.0), 0.05) for p in mates]); mw /= mw.sum()
                mate = mates[rng.choice(len(mates), p=mw)]
                # replace the lowest-owned WR (or TE if mate is TE)
                repl_pos = mate["position"]
                cands = [i for i in ids if i in sal and any(p["site_player_id"] == i and p["position"] == repl_pos for p in by_pos[repl_pos])]
                if cands:
                    ids.remove(min(cands, key=lambda i: own.get(i, 0.0)))
                    ids.append(mate["site_player_id"])
                    if rng.random() < bringback_prob:   # opponent WR/TE against the stack
                        opp = qb.get("opponent")
                        backs = [p for p in by_pos["WR"] + by_pos["TE"] if p["team"] == opp and p["site_player_id"] not in ids]
                        cands = [i for i in ids if i != mate["site_player_id"] and any(p["site_player_id"] == i and p["position"] == "WR" for p in by_pos["WR"])]
                        if backs and cands:
                            bw = np.array([max(own.get(p["site_player_id"], 0.0), 0.05) for p in backs]); bw /= bw.sum()
                            back = backs[rng.choice(len(backs), p=bw)]
                            if back["position"] == "TE":
                                cands = [i for i in ids if i != mate["site_player_id"] and any(p["site_player_id"] == i for p in by_pos["TE"])]
                            if cands:
                                ids.remove(min(cands, key=lambda i: own.get(i, 0.0)))
                                ids.append(back["site_player_id"])
        fl = flex_pool[rng.choice(len(flex_pool), p=flex_w)]["site_player_id"]
        if fl in ids:
            continue
        ids.append(fl)
        s = sum(sal[i] for i in ids)
        if s > salary_cap or s < min_salary_frac * salary_cap:
            continue
        teams = [team[i] for i in ids]
        if max(teams.count(t) for t in set(teams)) > max_team:
            continue
        out.append(tuple(ids))
    return out


def lineup_totals(id_lists, matrix, proj, n_sims):
    """(len(id_lists), n_sims) array of simulated lineup totals."""
    tot = np.zeros((len(id_lists), n_sims), dtype=np.float32)
    for k, ids in enumerate(id_lists):
        for i in ids:
            a = matrix.get(i)
            tot[k] += a[:n_sims] if a is not None else np.float32(proj(i))
    return tot


def evaluate(cand_ids, field_ids, matrix, proj, entries, fee, payout="milly", dup_penalty=True, own=None):
    """Score candidate lineups against the field in every sim.

    Returns per-candidate dict: ev (expected profit per entry), p_cash, p_top1 (top 1% of field),
    p_top01 (top 0.1%), mean field-percentile, est. duplicates.
    """
    n_sims = len(next(iter(matrix.values())))
    F = lineup_totals(field_ids, matrix, proj, n_sims)          # (nf, S)
    C = lineup_totals(cand_ids, matrix, proj, n_sims)           # (nc, S)
    nf = F.shape[0]
    Fs = np.sort(F, axis=0)                                     # ascending per sim
    pay = payout_fn(payout, entries, fee)
    # number of field lineups strictly below each candidate in each sim: (nc, S)
    below = np.empty(C.shape, dtype=np.int32)
    for s in range(n_sims):
        below[:, s] = np.searchsorted(Fs[:, s], C[:, s], side="left")
    res = []
    for k in range(C.shape[0]):
        beaten_frac = below[k] / nf
        # rank in the real contest (1 = first). Within the top bucket we can't resolve finer
        # than entries/nf, so assume uniform inside it (expected prize over that bucket).
        rank = np.maximum(1.0, (1.0 - beaten_frac) * entries)
        top_bucket = beaten_frac >= 1.0 - 0.5 / nf                  # beat every sampled opponent
        prize = pay(rank)
        if top_bucket.any():
            bucket = entries / nf
            ranks = np.arange(1, int(np.ceil(bucket)) + 1)
            prize[top_bucket] = pay(ranks).mean()
        dups = 1.0
        if dup_penalty and own is not None:
            # expected extra copies of this exact lineup in the field. Independence overstates it
            # (ownership is correlated), so scale by DUP_K: nine 55%-owned players in 200k entries
            # -> ~180 copies, nine 20% players -> ~0. Only bites on all-chalk builds; splits the prize.
            p = np.prod([max(own.get(i, 0.0), 0.1) / 100.0 for i in cand_ids[k]])
            dups = 1.0 + entries * p * DUP_K
        ev = float((prize / dups).mean() - fee)
        res.append({"ev": round(ev, 2), "p_cash": round(float((prize > 0).mean()), 3),
                    "p_top1": round(float((beaten_frac >= 0.99).mean()), 4),
                    "p_top01": round(float((beaten_frac >= 0.999).mean()), 4),
                    "field_pct": round(float(beaten_frac.mean()), 3), "dups": round(dups, 1)})
    return res


# ---------------------------------------------------------------------------------------------------------------------
# Field odds report (info only; never changes which lineups are built or entered).
#
# What it answers: against a modeled field, how often does each entered lineup finish top 1% / top 0.1% / top 10 / 1st,
# and what is its expected prize. Ranking BY these odds loses to k3 on real boards (CS1, Q176, Q708), so they are shown,
# not used.
#
# Calibration (backtests/contestsim/README.md, 12/18): 2026 weeks 3-13, the 11 real Millionaire fields (118-162K real
# lineups each) scored in every as-of sim draw, 3 sim seeds, the entered 20 (k3, top 3 x4 + next 8). "Truth" = the same
# lineups' odds against the REAL field in the same draws. Modeled-field odds / real-field odds:
#
#   field model                                         top 1%  top 0.1%  top 10   1st   E[prize]
#   heuristic ownership + RM43 (the first --odds draft)   1.95     1.92     1.56   1.03    1.33
#   trained ownership fed our props projection            0.65     0.37     0.14   0.05    0.12
#   trained ownership fed the public-view projection      1.18     1.11     0.91   0.71    0.83   <- this module
#     same, ownership model trained on 2024-25 only       1.29     1.23     1.09   0.88    1.00   (never saw 2026)
#   REAL ownership + RM43 (ceiling for any own model)     1.11     1.16     1.19   1.11    1.17
#
# Those are sums over the 33 week-seeds. One week alone is rougher: the typical week reads 1.25-1.45x high on top 1% /
# top 0.1% and the week-to-week spread is about +-30% (top 1%) and a factor of 1.8 (top 0.1%), because in some weeks
# the real field disagrees with our projection more than any pre-lock model can know. Against real results the entered
# 20 had 20 top-1% and 6.3 top-0.1% finishes per seed vs 13 and 3.1 predicted here (three weeks carry all of them).
#
# Two findings drive the design:
#   1. The field does not share our projection. Feeding the trained ownership model our own 100%-props projection puts
#      the modeled field on the same players our lineups were built on, so the field looks far stronger than the real
#      one in our sim. Feeding it a projection only part-way to props (PUBLIC_PROPS_W, the blend the ownership model was
#      trained with and close to what the public plays) removes that.
#   2. The top of a field is thinner than an exponential tail. Past the sampled field's top TAIL_K the count of entries
#      ahead follows exp(-((t-u)/b)^TAIL_SHAPE); 1.10 reproduces the real fields' 1st / 10th-place lines within ~1 point
#      from a 20K sample (the exponential ran 5.5 / 2 points high). Top-10 / 1st / prize use a Poisson count ahead.
# There is no blanket shrink any more (the draft multiplied everything by .45-.5).
FIELD_FIT = dict(beta=1.5, beta2=0.0, gamma=0.5, floor=0.98, chalk=0.03)   # roadmap RM43, fit on real 2024 Millys
PUBLIC_PROPS_W = 0.55          # props weight of the public-view projection the field's ownership is predicted from
TAIL_K, TAIL_SHAPE = 50, 1.10


def fitted_field(pool, own, salary_cap, n_field, rng, proj=None, **kw):
    """Opponent lineups from projected ownership, fitted to real Millionaire fields (roadmap RM43; held out on 2025-26):
    QB and DST drawn by own; RB x2, WR x3, TE, FLEX by Gumbel top-k on log own, with a log-boost for the QB's WR/TE
    (beta) and the opponents' RB/WR/TE (gamma); salary floor 98% of the cap; ~3% of entries copied from a small pool of
    chalk lineups (real fields carry duplicates).
    Returns an (n_field, 9) array of site_player_ids, slot order QB RB RB WR WR WR TE FLEX DST."""
    prm = {**FIELD_FIT, **kw}
    ids = np.array([p["site_player_id"] for p in pool]); pos = np.array([p["position"] for p in pool])
    o = np.array([max(float(own.get(i, 0.0) or 0.0), 0.05) for i in ids]); team = np.array([p["team"] for p in pool])
    opp = np.array([p.get("opponent") or "" for p in pool]); sal = np.array([float(p["salary"]) for p in pool])
    pj = np.array([float(proj(p)) if proj else float(p.get("mean") or 0) for p in pool])
    idx = {k: np.nonzero(pos == k)[0] for k in ("QB", "RB", "WR", "TE", "DST")}
    flex = np.concatenate([idx["RB"], idx["WR"], idx["TE"]]); fp = pos[flex]; lw = np.log(o[flex])
    out, M, tries = [], max(1000, int(n_field * 1.6)), 0
    while sum(len(x) for x in out) < n_field and tries < 40:
        tries += 1
        def pick(k):
            w = o[idx[k]]; return idx[k][rng.choice(len(w), M, p=w / w.sum())]
        qb, dst = pick("QB"), pick("DST")
        same = (team[flex][None, :] == team[qb][:, None]) & np.isin(fp, ["WR", "TE"])[None, :]
        oppm = (team[flex][None, :] == opp[qb][:, None]) & np.isin(fp, ["RB", "WR", "TE"])[None, :]
        sc = lw[None, :] + rng.gumbel(size=(M, len(flex))) + prm["beta"] * same + prm["gamma"] * oppm
        L = np.zeros((M, 9), int); L[:, 0], L[:, 8] = qb, dst; used = np.zeros(sc.shape, bool); mates = np.zeros(M)
        for k, c in (("RB", 1), ("RB", 2), ("WR", 3), ("WR", 4), ("WR", 5), ("TE", 6)):
            v = np.where((fp[None, :] == k) & ~used, sc + prm["beta2"] * (same & (mates[:, None] >= 1)), -np.inf); j = v.argmax(1)
            L[:, c] = flex[j]; used[np.arange(M), j] = True; mates += same[np.arange(M), j]
        v = np.where(~used, sc - np.log(np.where(fp == "TE", 3.0, 1.0))[None, :], -np.inf); j = v.argmax(1); L[:, 7] = flex[j]
        S = sal[L].sum(1); out.append(L[(S <= salary_cap) & (S >= prm["floor"] * salary_cap)])
    L = np.concatenate(out)[:n_field]
    if prm["chalk"] > 0 and len(L):
        k = max(1, int(len(L) * prm["chalk"] / 4)); cand = L[np.argsort(-pj[L].sum(1))[:k * 3]]; ch = cand[rng.choice(len(cand), k, replace=False)]
        m = int(len(L) * prm["chalk"]); L[rng.choice(len(L), m, replace=False)] = ch[rng.integers(0, k, m)]
    return ids[L]


def _prize_table(pay, rmax=80, step=0.25):
    """E[prize | r expected entries ahead], the count ahead being Poisson(r), on a grid of r."""
    grid = np.arange(0, rmax + step, step); ks = np.arange(0, 3 * rmax)
    logf = np.cumsum(np.r_[0.0, np.log(np.arange(1, len(ks)))])
    with np.errstate(divide="ignore"):
        pm = np.exp(ks[None, :] * np.log(np.maximum(grid[:, None], 1e-300)) - grid[:, None] - logf[None, :])
    pm[0] = 0.0; pm[0, 0] = 1.0
    return grid, pm @ pay(ks + 1.0)


def odds_core(C, field_totals, entries, pay, chunk=250):
    """C: (cands, draws) lineup totals. field_totals(draw_index_array) -> (field lineups, len(draws)) totals.
    Per draw, r = expected field entries ahead of each candidate in an `entries`-entry contest: entries x the share of
    the sampled field above it, and past the sample's top TAIL_K the fitted tail (see the header).
    Returns (per-candidate dict of arrays, dict for 'any of the candidates')."""
    from math import gamma, lgamma
    nc, D = C.shape; keys = ("finish_pct", "p_top1pct", "p_top01", "p_top10", "p_first", "e_prize")
    acc = {x: np.zeros(nc) for x in keys}; anyv = {x: 0.0 for x in ("p_top1pct", "p_top01", "p_top10", "p_first")}
    grid, ptab = _prize_table(pay); gk = gamma(1 + 1 / TAIL_SHAPE); k9 = np.arange(10); lf9 = np.array([lgamma(k + 1.0) for k in k9])
    p10 = lambda r: np.where(r < 60, np.exp(k9[None, :] * np.log(np.maximum(r, 1e-12))[:, None] - r[:, None] - lf9[None, :]).sum(1), 0.0)
    for a0 in range(0, D, chunk):
        dr = np.arange(a0, min(a0 + chunk, D)); F = np.sort(field_totals(dr), axis=0); m = F.shape[0]; k = min(TAIL_K, max(2, m // 20))
        u = F[m - k - 1]; beta = np.maximum(F[m - k:].mean(0) - u, 1e-3) / gk
        for j, dj in enumerate(dr):
            t = C[:, dj]; cnt = m - np.searchsorted(F[:, j], t, side="right")
            r = np.where(cnt >= k, cnt * entries / m, k * (entries / m) * np.exp(-(np.maximum(t - u[j], 0) / beta[j]) ** TAIL_SHAPE))
            acc["finish_pct"] += 1 - np.minimum(r, entries) / entries
            acc["p_top1pct"] += r < 0.01 * entries; acc["p_top01"] += r < 0.001 * entries
            acc["p_top10"] += p10(r); acc["p_first"] += np.exp(-r)
            acc["e_prize"] += np.where(r < grid[-1], np.interp(r, grid, ptab), pay(np.floor(r) + 1))
            rb = r.min(keepdims=True)                      # the best of the candidates in this draw
            anyv["p_top1pct"] += float(rb[0] < 0.01 * entries); anyv["p_top01"] += float(rb[0] < 0.001 * entries)
            anyv["p_top10"] += float(p10(rb)[0]); anyv["p_first"] += float(np.exp(-rb[0]))
    return {x: v / D for x, v in acc.items()}, {x: v / D for x, v in anyv.items()}


def field_odds(cand_ids, field_ids, matrix, proj, entries, fee=None, payout="pa"):
    """Each candidate lineup vs a sampled field (fitted_field) in every sim draw.
    Returns (list of per-candidate dicts, dict for 'any of them'): finish_pct (mean share of the field beaten),
    p_top1pct, p_top01, p_top10, p_first, e_prize ($ per entry on the payout ladder). See the header for calibration."""
    n_sims = len(next(iter(matrix.values())))
    field_ids = np.asarray(field_ids); ids = sorted({i for row in field_ids for i in row} | {i for c in cand_ids for i in c})
    pos = {i: j for j, i in enumerate(ids)}
    X = np.stack([matrix[i][:n_sims].astype(np.float32) if matrix.get(i) is not None else np.full(n_sims, np.float32(proj(i))) for i in ids])
    P = np.vectorize(pos.get)(field_ids); Pc = np.array([[pos[i] for i in c] for c in cand_ids])
    C = X[Pc].sum(1)
    per, anyv = odds_core(C, lambda dr: X[:, dr][P].sum(1), entries, payout_fn(payout, entries, fee))
    return [{x: float(v[c]) for x, v in per.items()} for c in range(len(cand_ids))], anyv
