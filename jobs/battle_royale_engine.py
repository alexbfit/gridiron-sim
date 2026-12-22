"""
Battle Royale pick engine: on the clock, which player gives the best chance of a first, second or third place?

For every candidate it plays the rest of the draft out several times (the other seats draft from DraftKings'
default rank plus noise and fill their own open slots; our later picks follow a simple board), scores each
finished seven in every sim (best legal six, bench dropped), and measures how often the roster clears the
line it needs: the score of the last podium place in a simulated field, sim by sim. The candidate with the
highest average wins. Which line, how far ahead of the default rank it may reach, and how far the sims lean
toward the market are settings: on real results the engine did best aiming at the top 1% (2,000 sims cannot see
the top three of 11,800 directly), staying within half a round of the default rank, with sims half way to the
market (BOARD below; jobs/battle_royale_lab.py --engine re-runs the comparison). It also tries "someone else now, this player at our next turn" for its favourites, so a
player the room will leave alone is not taken early. When several picks are as good as each other it takes the one the room would take soonest,
since the others will still be there. On the final pick nothing is left to play out, so every remaining player is scored
exactly, and a seven that also shows up in the simulated field is marked down for the prize it would split.

The same steps run in the live draft board (web, private): keep the two in step when either changes.

Used by jobs/battle_royale_lab.py (--engine), which benchmarks it against the fixed strategies.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import battle_royale as br

POS = ("QB", "RB", "WR", "TE")
ADP_SD = 0.12                 # field noise grows down the board: sd = noise * (1 + ADP_SD * ADP), as in draft_rooms


def lines(sorted_field, entries, places):
    """Per sim, the score of the `places`-th best of `entries` rosters, read off a simulated field of any size."""
    M = sorted_field.shape[0]
    m = min(M, max(1, int(round(places * M / entries))))
    return sorted_field[M - m].astype(np.float32)


class Engine:
    def __init__(self, pool, fmt, adp, line, *, value="p90", rolls=6, cands=10, h=5.0, pull=4.0, noise=1.0,
                 tie=0.97, plans=3, reach=None, keys=None, entries=None, seed=0):
        self.fmt, self.T, self.rounds = fmt, fmt.teams, fmt.rounds
        self.X = np.asarray(pool["X"], dtype=np.float32)
        self.pos = np.array([POS.index(p) for p in pool["pos"]])
        self.team = np.asarray(pool["team_code"])
        code_of = dict(zip(pool["team"].tolist(), pool["team_code"].tolist()))
        self.opp = np.array([code_of.get(o, -1) for o in pool["opp"]])
        self.adp = np.asarray(adp, dtype=np.float64)
        self.rank = br.vorp_board(pool, fmt, value)                 # our own order, used for candidates and later picks
        self.line = np.asarray(line, dtype=np.float32)
        self.h, self.rolls, self.cands, self.pull, self.noise = float(h), int(rolls), int(cands), float(pull), float(noise)
        self.base = np.array([fmt.req.get(p, 0) for p in POS])
        self.flexable = np.array([p in fmt.flex_pos for p in POS])
        self.n_flex, self.n_bench = fmt.n_flex, fmt.n_bench
        self.keys, self.entries, self.tie, self.plans = keys, entries, float(tie), int(plans)
        self.reach = None if reach is None else float(reach)       # never more than this many picks ahead of the default rank
        self.rng = np.random.default_rng(seed)
        deep = 3 * self.T * self.rounds                              # nobody outside this set is ever worth a look
        self.deep = (np.argsort(np.argsort(self.adp, kind="stable")) < deep) | (np.argsort(np.argsort(self.rank, kind="stable")) < deep)
        self._base, self._flexable = self.base.tolist(), self.flexable.tolist()

    # ---- roster rules
    def fits(self, counts, p):
        """Can a player at position p join a roster with these position counts?"""
        rigid = total = 0
        for q, base in enumerate(self._base):
            over = counts[q] - base + (1 if q == p else 0)
            if over > 0:
                total += over
                if not self._flexable[q]:
                    rigid += over                                    # extras that can only sit on the bench
        return rigid <= self.n_bench and total <= self.n_flex + self.n_bench

    def scores(self, rosters):
        """Best legal lineup of each finished roster in every sim: (rosters, sims)."""
        ro = np.asarray(rosters, dtype=np.int64)
        x = self.X[ro]                                              # (B, n, S)
        if not self.n_bench:
            return x.sum(1)
        legal = np.zeros(ro.shape, dtype=bool)
        for b in range(ro.shape[0]):
            cnt = np.bincount(self.pos[ro[b]], minlength=len(POS))
            for j in range(ro.shape[1]):
                c = cnt.copy()
                c[self.pos[ro[b, j]]] -= 1
                over = np.maximum(c - self.base, 0)
                legal[b, j] = (c >= self.base).all() and over[~self.flexable].sum() == 0 and over.sum() <= self.n_flex
            if not legal[b].any():
                legal[b] = True
        return x.sum(1) - np.where(legal[:, :, None], x, np.inf).min(1)

    def utility(self, rosters):
        """Smoothed share of sims in which each roster clears the line."""
        z = (self.scores(rosters) - self.line[None, :]) / self.h
        return (1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))).mean(1)

    # ---- one decision
    def seat_at(self, k):
        rnd, j = divmod(k, self.T)
        return j if rnd % 2 == 0 else self.T - 1 - j

    def choose(self, avail, taken_by_seat, k, seat, explain=False):
        """avail: boolean over the pool. taken_by_seat: list of lists of pool indices. k: 0-based pick number."""
        T, n_picks = self.T, self.T * self.rounds
        pos, adp, rank = self.pos, self.adp, self.rank
        mine = list(taken_by_seat[seat])
        counts = [[0] * len(POS) for _ in range(T)]
        for s in range(T):
            for i in taken_by_seat[s]:
                counts[s][pos[i]] += 1
        avail = np.asarray(avail, dtype=bool) & self.deep
        last = len(mine) == self.rounds - 1
        ok = [bool(self.fits(counts[seat], p)) for p in range(len(POS))]
        el = np.flatnonzero(avail & np.array(ok)[pos])
        if self.reach is not None:
            near = el[adp[el] <= k + 1 + self.reach]
            el = near if len(near) else el
        if not len(el):
            return (int(np.flatnonzero(avail)[0]), []) if explain else int(np.flatnonzero(avail)[0])

        def pulled(cnt_me, picks):                                   # our board with stacking pulled up
            sc = rank.copy()
            qb = [i for i in picks if pos[i] == 0]
            if qb:
                sc -= self.pull * ((self.team == self.team[qb[0]]) & (pos != 0))
            else:
                held = {self.team[i] for i in picks if pos[i] in (2, 3)}
                if held:
                    sc -= self.pull * (np.isin(self.team, list(held)) & (pos == 0))
            for p in (0, 3):                                         # a second quarterback or tight end waits for the last pick
                if cnt_me[p] >= self.base[p] and len(picks) < self.rounds - 1:
                    sc = sc + br.TE_FLEX_PENALTY * (pos == p)
            return sc

        if last:                                                     # nothing left to play out: score every finisher
            sc = pulled(counts[seat], mine)
            cand = el[np.argsort(sc[el], kind="stable")[:60]]
            ro = np.array([mine + [int(c)] for c in cand])
            u = self.utility(ro)
            if self.keys is not None:                                # an identical seven splits the prize
                cnt, m = self.keys
                twins = np.array([cnt.get(key, 0) for key in br.roster_keys(ro)]) * (self.entries / max(1, m))
                u = u / (1.0 + twins)
            best = int(cand[int(np.argmax(u))])
            return (best, sorted(zip(u.tolist(), cand.tolist()), reverse=True)[:8]) if explain else best

        sc = pulled(counts[seat], mine)
        cand = [int(i) for i in el[np.argsort(sc[el], kind="stable")[:self.cands]]]
        for i in el[np.argsort(adp[el], kind="stable")[:3]]:         # and whoever the room would take next
            if int(i) not in cand:
                cand.append(int(i))
        live = np.flatnonzero(avail)
        sd = self.noise * (1.0 + ADP_SD * adp[live])
        orders = [live[np.argsort(adp[live] + sd * self.rng.standard_normal(len(live)), kind="stable")].tolist() for _ in range(self.rolls)]
        posl, basel, final_rnd = pos.tolist(), self._base, self.rounds - 1
        def play(c, order, then=None):
            """Finish the draft after taking c now. `then`: the player to take at our next turn if he is still there."""
            gone = {c}
            cnt = [row[:] for row in counts]
            cnt[seat][posl[c]] += 1
            me = mine + [c]
            for kk in range(k + 1, n_picks):
                s = self.seat_at(kk)
                if s == seat:
                    okp = [self.fits(cnt[seat], p) for p in range(len(POS))]
                    if then is not None and then not in gone and okp[posl[then]]:
                        best = then
                    else:
                        scm = pulled(cnt[seat], me).tolist()
                        best, bv = -1, 1e18
                        for i in order:
                            if i not in gone and okp[posl[i]] and scm[i] < bv:
                                best, bv = i, scm[i]
                    then = None
                    me.append(best)
                    pick = best
                else:
                    cs = cnt[s]
                    okp = [self.fits(cs, p) for p in range(len(POS))]
                    if kk // T != final_rnd:                         # the field rarely doubles up at QB or TE before the end
                        okp[0] = okp[0] and cs[0] < basel[0]
                        okp[3] = okp[3] and cs[3] < basel[3]
                    pick = -1
                    for i in order:
                        if i not in gone and okp[posl[i]]:
                            pick = i
                            break
                    if pick < 0:
                        pick = next(i for i in order if i not in gone)
                gone.add(pick)
                cnt[s][posl[pick]] += 1
            return me

        u = self.utility(np.array([play(c, o) for c in cand for o in orders])).reshape(len(cand), len(orders)).mean(1)
        # A player we like who will still be there next turn: taking someone else now and him then can beat taking him now.
        top = [cand[j] for j in np.argsort(-u)[:self.plans + 1]]
        pairs = [(c, b) for b in top[:self.plans] for c in top if c != b and adp[c] < adp[b]]
        if pairs:
            v = self.utility(np.array([play(c, o, b) for c, b in pairs for o in orders])).reshape(len(pairs), len(orders)).mean(1)
            for (c, _b), val in zip(pairs, v):
                j = cand.index(c)
                u[j] = max(u[j], val)
        close = [c for c, val in zip(cand, u) if val >= self.tie * u.max()]   # as good as the best: take the one who will not last
        best = int(min(close, key=lambda c: adp[c]))
        return (best, sorted(zip(u.tolist(), cand), reverse=True)[:8]) if explain else best

    # ---- the hook draft_rooms calls
    def pick_fn(self, ctx, avail, ok, my_picks):
        D, T, k = ctx["D"], ctx["teams"], ctx["k"]
        mask = np.zeros(len(self.pos), dtype=bool)
        mask[D[avail]] = True
        by_seat = [[] for _ in range(T)]
        for kk in range(k):
            s = self.seat_at(kk)
            by_seat[s].append(int(D[ctx["room"][s, kk // T]]))
        best = self.choose(mask, by_seat, k, ctx["seat"])
        loc = int(np.searchsorted(D, best))
        return loc if ok[loc] else int(np.flatnonzero(ok)[0])


def market_points(pool, adp):
    """What the market's order implies each player scores: our projections, re-sorted so that within a position
    they never rise as the default rank falls (a decreasing fit of our projection on the rank)."""
    out = np.asarray(pool["proj"], dtype=np.float64).copy()
    for p in set(pool["pos"].tolist()):
        idx = np.flatnonzero(pool["pos"] == p)
        idx = idx[np.argsort(adp[idx], kind="stable")]
        vals, wts = [], []
        for v in pool["proj"][idx]:                                  # pool adjacent violators, decreasing
            vals.append(float(v)); wts.append(1)
            while len(vals) > 1 and vals[-2] < vals[-1]:
                w = wts[-2] + wts[-1]
                vals[-2:] = [(vals[-2] * wts[-2] + vals[-1] * wts[-1]) / w]
                wts[-2:] = [w]
        out[idx] = np.repeat(vals, wts)
    return out


def shrink_pool(pool, adp, lam):
    """A copy of the pool whose sims lean toward the market: each player's sims are scaled so that his average is
    (1 - lam) of ours plus lam of what his default rank implies. Takes the edge off sleepers only we believe in."""
    if not lam:
        return pool
    ours = np.maximum(np.asarray(pool["proj"], dtype=np.float64), 0.1)
    f = np.clip(((1 - lam) * ours + lam * market_points(pool, adp)) / ours, 0.5, 2.0)
    out = dict(pool)
    out["X"] = (np.asarray(pool["X"], dtype=np.float32) * f[:, None]).astype(np.float32)
    out["proj"], out["p90"] = pool["proj"] * f, pool["p90"] * f
    return out


VARIANTS = (                                   # name, places (None = top 3), lean toward the market, reach in rounds
    ("Pick engine, aims at the top 3", None, 0.0, None),
    ("Pick engine, aims at the top 0.1%", 0.001, 0.0, None),
    ("Pick engine, aims at the top 1%", 0.01, 0.0, None),
    ("Pick engine, top 3, at most one round ahead", None, 0.0, 1),
    ("Pick engine, top 1%, at most one round ahead", 0.01, 0.0, 1),
    ("Pick engine, top 1%, one round ahead, sims half way to the market", 0.01, 0.5, 1),
    ("Pick engine, top 3, sims half way to the market", None, 0.5, None),
    ("Pick engine, top 1%, half a round ahead, sims half way to the market", 0.01, 0.5, 0.5),
)


# What the live draft board runs, and how the field drafts. jobs/battle_royale_weekly.py rewrites the settings file
# each week from the graded results (engine variant) and from real DraftKings standings (field model); these are the
# defaults when it is missing: the variant that held up best on real results over weeks 4-12 of 2026, 6-person rooms.
SETTINGS = Path(__file__).resolve().parents[1] / "data" / "battle_royale" / "settings.json"
DEFAULTS = {"engine": {"variant": VARIANTS[7][0], "share": 0.01, "lean": 0.5, "reach_rounds": 0.5},
            "field": {"noise": 1.0, "stack_pull": 3.0, "pod": 6},
            "plan": {"on": True}}                                   # 6-person rooms draft from the room plan (PLAN); false = the engine


def load_settings(path=None):
    """Settings with defaults filled in. A missing or unreadable file gives the defaults."""
    out = {k: dict(v) for k, v in DEFAULTS.items()}
    try:
        got = json.loads(Path(path or SETTINGS).read_text())
        for k in out:
            out[k].update({kk: vv for kk, vv in (got.get(k) or {}).items() if vv is not None})
        out.update({k: v for k, v in got.items() if k not in out})
    except (OSError, ValueError):
        pass
    return out


def variant_params(name):
    """(share, lean, reach_rounds) of a named variant."""
    for n, share, lean, rounds in VARIANTS:
        if n == name:
            return share, lean, rounds
    raise KeyError(name)


_S = load_settings()
BOARD = _S["engine"]
FIELD = _S["field"]


def board_engine(pool, fmt, adp, field, contest, **kw):
    """The engine as the live board runs it."""
    share = BOARD["share"] if BOARD["share"] is not None else br.PODIUM / contest["entries"]
    return Engine(shrink_pool(pool, adp, BOARD["lean"]), fmt, adp, lines(field["sorted"], contest["entries"], contest["entries"] * share),
                  keys=field["keys"], entries=contest["entries"], noise=FIELD["noise"],
                  reach=None if BOARD["reach_rounds"] is None else BOARD["reach_rounds"] * fmt.teams, **kw)


# ----------------------------------------------------------------------------- the room plan
# How real rooms draft and the fixed board that beat them. Fitted 12/22/2026 on the four Battle Royale fields we have
# (weeks 13 and 14, about 35,000 rosters): drafters sit half way between DraftKings' rank and projected value, take
# tight ends earlier than either, and quarterbacks and backs later. The plan was tested on 48 Sunday main slates
# (2024-26) against rooms like that: +9.9 real points over the field a week, the pick engine +3.3.
PLAN = {"value_weight": 0.5, "room_pos": {"QB": 1.5, "RB": 1.22, "TE": 0.77}, "room_noise": 2.1, "room_pull": 8.3,
        "room_weight": 0.5, "pull": 6.0, "bring": 4.0, "cap": {"RB": 2}, "te_flex": br.TE_FLEX_PENALTY, "pods": (6,)}


def _ranked(v):
    out = np.empty(len(v))
    out[np.argsort(v, kind="stable")] = np.arange(1, len(v) + 1)
    return out


def room_order(pool, adp, fmt):
    """The order a real room takes players in (1 = first), before each drafter's own noise."""
    w = PLAN["value_weight"]
    late = np.array([PLAN["room_pos"].get(p, 1.0) for p in pool["pos"]])
    return _ranked(np.asarray(adp, dtype=np.float64) ** (1 - w) * br.vorp_board(pool, fmt, "proj") ** w * late)


def plan_boards(pool, adp, fmt):
    """(board for the first picks, board for the last pick, the room's order). Our value order blended half way with
    the room's; the last pick is the highest ceiling (95th percentile) left, never a second quarterback."""
    w, room = PLAN["room_weight"], room_order(pool, adp, fmt)
    board = br.vorp_board(pool, fmt, "proj") ** (1 - w) * room ** w
    top = np.percentile(np.asarray(pool["X"], dtype=np.float32), 95, axis=1) * (pool["pos"] != "QB")
    out = np.asarray(pool.get("play", np.ones(len(board)))) <= 0            # ruled out: behind everyone
    return _ranked(board + 1e6 * out), _ranked(-top + 1e6 * out), _ranked(room + 1e6 * out)


def plan_hero(pool, adp, fmt):
    """The plan as draft_rooms settings (the strategy lab grades it every week next to the engine)."""
    first, last, _room = plan_boards(pool, adp, fmt)
    return {"board": first, "last_board": last, "hold_bench": True, "stack_pull": PLAN["pull"], "bring_pull": PLAN["bring"],
            "te_flex": PLAN["te_flex"], "cap": PLAN["cap"]}


def lab_rows(pool, fmt, adp, field, contest, rooms, which=None, noise=None):
    """Engine rows for the strategy lab. `which`: positions in VARIANTS to run (default: all). `noise`: how far the
    engine assumes drafters stray from the default rank (default: the field model in the settings)."""
    ours = br.vorp_board(pool, fmt, "proj")
    out = []
    for j, (name, share, lam, rounds) in enumerate(VARIANTS):
        if which is not None and j not in which:
            continue
        places = br.PODIUM if share is None else contest["entries"] * share
        e = Engine(shrink_pool(pool, adp, lam), fmt, adp, lines(field["sorted"], contest["entries"], places), keys=field["keys"],
                   entries=contest["entries"], reach=None if rounds is None else rounds * fmt.teams,
                   noise=FIELD["noise"] if noise is None else noise)
        out.append(("Pick engine", name, {"board": ours, "stack_pull": 0.0, "fn": e.pick_fn, "rooms": rooms}))
    return out
