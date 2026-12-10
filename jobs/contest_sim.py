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
    # DK "$700K Play-Action [20 Entry Max]" ($3, 259,115 entries, 1st $50K), the real 2026-10-11 board. Alex's main room.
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
# Backtest CS1 (backtests/contestsim, 12/10): 31 real Sundays 2024-25, the biggest $3 20-max room each (23 Play-Action
# boards of 100K+), 10k draws x 3 sets, 5 pool seeds. Ranking BY these odds lost to k3 (top-1% t -3), so they are shown,
# not used. The raw sim odds of the entered 20 ran high against the real finishes; CAL_SHRINK is real / predicted there:
#   top 1%: 262 real vs 384 predicted (all rooms), 122 vs 281 in 100K+ rooms -> .45 for a big room
#   top 0.1%: 25 vs 55 -> .45;  E[prize]: about half the predicted dollars -> .5;  finish percentile: ~.03-.07 high.
# Top-10 / 1st had too few real hits to measure; they get the top-0.1% factor.
CAL_SHRINK = {"p_top1pct": 0.45, "p_top01": 0.45, "p_top10": 0.45, "p_first": 0.45, "e_prize": 0.5}
FIELD_FIT = dict(beta=1.5, beta2=0.0, gamma=0.5, floor=0.98, chalk=0.03)   # roadmap RM43, fit on real 2024 Millys


def fitted_field(pool, own, salary_cap, n_field, rng, proj=None, **kw):
    """Opponent lineups from projected ownership, fitted to real Millionaire fields (roadmap RM43; held out on 2025-26):
    QB and DST drawn by own; RB x2, WR x3, TE, FLEX by Gumbel top-k on log own, with a log-boost for the QB's WR/TE
    (beta) and the opponents' RB/WR/TE (gamma); salary floor 98% of the cap; ~3% of entries copied from a small pool of
    chalk lineups (real fields carry duplicates). Matches real top-0.1%/1% score bars within ~1-3 points out of sample.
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


def field_odds(cand_ids, field_ids, matrix, proj, entries, fee=None, payout="pa", tail_k=50, calibrate=True):
    """Each candidate lineup vs the field in every sim draw: our rank in an `entries`-entry contest = entries x share of
    the sampled field above us (exponential tail fitted to the field's top `tail_k` when we beat nearly all of it).
    Returns per candidate: finish_pct (mean share of the field beaten), p_top1pct, p_top01, p_top10, p_first, e_prize
    ($ per entry on the payout ladder), raw (uncalibrated) and, with calibrate, shrunk by CAL_SHRINK."""
    n_sims = len(next(iter(matrix.values())))
    F = lineup_totals([tuple(r) for r in field_ids], matrix, proj, n_sims); C = lineup_totals(cand_ids, matrix, proj, n_sims)
    nf = F.shape[0]; k = min(tail_k, max(2, nf // 20)); kk = k * entries / nf
    pay = payout_fn(payout, entries, fee); r01, r1 = .001 * entries, .01 * entries
    acc = {x: np.zeros(len(C)) for x in ("finish_pct", "p_top1pct", "p_top01", "p_top10", "p_first", "e_prize")}
    for s0 in range(0, n_sims, 1000):
        Fs = np.sort(F[:, s0:s0 + 1000], 0); u = Fs[nf - k]; beta = np.maximum(Fs[nf - k + 1:].mean(0) - u, 1e-3)
        for j in range(Fs.shape[1]):
            t = C[:, s0 + j]; cnt = nf - np.searchsorted(Fs[:, j], t, side="right")
            r = np.where(cnt >= k, cnt * entries / nf, kk * np.exp(-np.maximum(t - u[j], 0) / beta[j]))   # entries ahead of us
            acc["finish_pct"] += 1 - r / entries; acc["p_top1pct"] += r < r1; acc["p_top01"] += r < r01
            acc["p_top10"] += r < 10; acc["p_first"] += r < 1; acc["e_prize"] += pay(np.floor(r) + 1)
    res = []
    for c in range(len(C)):
        d = {x: float(v[c] / n_sims) for x, v in acc.items()}
        if calibrate:
            d = {**{x: d[x] * CAL_SHRINK.get(x, 1.0) for x in d}, "raw": d}
        res.append(d)
    return res
