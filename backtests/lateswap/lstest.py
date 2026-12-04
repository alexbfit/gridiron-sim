"""Score-aware late swap, 2026 Play-Action weeks, lineups as played. Usage: lstest.py <week> -> out/ls_<week>.json
Swap point: every early game final. Standing = percentile of (early actual + projected late) against the real field
scored the same way. Open (late-game) slots are re-solved exactly as DraftKings allows."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('lateswap')
import sys, json, shlex, collections
import numpy as np, pandas as pd, pulp

import hx, build_lineups as bl, ext_projections as xp
from contest_sim import payout_fn
W = int(sys.argv[1]); KEY = f"DK-2026-{W:02d}-main"
slate0 = hx.slate_of(KEY)
rest = hx.HistRest(slate0)
flags, info = xp.choose(rest, KEY, out_dir=OUT)
import shutil; pf = f"{OUT}/props_{W}.csv"
if info.get("file"): shutil.copy(info["file"], pf); flags = flags.replace(info["file"], pf)
sys.argv = ['x'] + shlex.split(f"--slate-key {KEY} --contest gpp --n 1 --candidates 2 --stack 2 --bringback --max-exp 1 --min-uniq 4 --fade 0 --seed 7 " + flags)
args = bl.parse_args(); client = bl.get_client()
slate, rows, ext, own_model, matrix = bl.load_board(client, KEY)
_, _, proj, own_map = bl.build(args, slate, rows, ext, own_model, matrix, quiet=True)
site = bl.SITES["DK"]
byid = {str(r['site_player_id']): r for r in rows}
M = {str(k): np.asarray(v, dtype=np.float32) for k, v in matrix.items()}
P = {i: float(proj(r)) if r['mean'] is not None else 0.0 for i, r in byid.items()}
OWN = {str(k): float(v) for k, v in own_map.items()}
G = {x['game_id']: x for x in hx.g("games?select=game_id,gametime,gameday&game_id=in.(" + ",".join(slate['game_ids']) + ")")}
late_games = {gid for gid, x in G.items() if (x['gametime'] or '13:00') >= '15:00'}
LATE = {i: (r['game_id'] in late_games) for i, r in byid.items()}
act = {str(r['site_player_id']): float(r['actual'] or 0) for r in hx.allrows(f"slate_results?select=site_player_id,actual&slate_id=eq.{slate['slate_id']}")}
print(f"wk{W}: setup {info.get('setup')} books {info.get('book_rows')} (pregame batch {rest.when} from {rest.src}) | games {len(G)} late {len(late_games)} | sims {len(next(iter(M.values())))}", flush=True)

byname = {}
for i, r in byid.items(): byname.setdefault(r['player_name'].strip(), i)
d = pd.read_csv(hx.STANDINGS[W], dtype=str, low_memory=False, usecols=['Points', 'Lineup', 'Player', '%Drafted'])
REAL = collections.defaultdict(float)
for p_, o_ in zip(d.Player[d.Player.notna()], d['%Drafted'][d.Player.notna()]):
    if p_.strip() in byname: REAL[byname[p_.strip()]] += float(str(o_).rstrip('%'))
e = d[d.Points.notna() & d.Lineup.notna()]
fpts_all = np.sort(e.Points.astype(float).values); N = len(fpts_all)
samp = e.sample(n=min(20000, len(e)), random_state=7)
F_ids, F_slots = [], []
for ln in samp.Lineup.values:
    parts = hx.TOK.split(' ' + ln.strip()); cnt = collections.Counter(); sl_ = {}
    for k in range(1, len(parts) - 1, 2):
        pos, nm = parts[k], parts[k + 1].strip(); cnt[pos] += 1
        sl_[pos + str(cnt[pos]) if pos in ('RB', 'WR') else pos] = byname.get(nm)
    if len(sl_) == 9 and all(sl_.values()) and set(sl_) == set(["QB", "RB1", "RB2", "WR1", "WR2", "WR3", "TE", "FLEX", "DST"]):
        F_ids.append(list(sl_.values())); F_slots.append(sl_)
rng = np.random.default_rng(7)
S = len(next(iter(M.values()))); sims = np.arange(S) if S <= 2000 else rng.choice(S, 2000, replace=False)
def draws(i): return M[i][sims] if i in M else np.full(len(sims), P.get(i, 0.0), dtype=np.float32)
def split(ids): return [i for i in ids if not LATE[i]], [i for i in ids if LATE[i]]
F_early = np.array([sum(act.get(i, 0) for i in ids if not LATE[i]) for ids in F_ids], dtype=np.float32)
F_projfinal = np.sort(F_early + np.array([sum(P.get(i, 0) for i in ids if LATE[i]) for ids in F_ids], dtype=np.float32))
Fsim = np.tile(F_early[:, None], (1, len(sims))); cache = {}
for k, ids in enumerate(F_ids):
    for i in ids:
        if LATE[i]:
            if i not in cache: cache[i] = draws(i)
            Fsim[k] += cache[i]
Fsim.sort(axis=0)
nf = Fsim.shape[0]; pay = payout_fn('gpp', N, 3.0)
top_prize = float(pay(np.arange(1, int(np.ceil(N / nf)) + 1, dtype=float)).mean())

def sim_value(ids):
    early, late = split(ids)
    tot = np.full(len(sims), sum(act.get(i, 0) for i in early), dtype=np.float32)
    for i in late: tot = tot + draws(i)
    below = np.array([np.searchsorted(Fsim[:, s], tot[s], side='left') for s in range(len(sims))]) / nf
    prize = pay(np.maximum(1.0, (1 - below) * N)); prize[below >= 1 - 0.5 / nf] = top_prize
    return dict(ev=float(prize.mean()), p1=float((below >= .99).mean()), p10=float((below >= .90).mean()), cash=float((prize > 0).mean()),
                spct=float(below.mean()), ssd=float(below.std()))
def real_value(ids):
    pts = sum(act.get(i, 0) for i in ids); below = np.searchsorted(fpts_all, pts, side='left')
    return dict(pts=pts, pct=below / N, rank=int(max(1, N - below)), prize=float(pay(np.array([float(max(1, N - below))]))[0]))

ELIG = {"QB": {"QB"}, "RB1": {"RB"}, "RB2": {"RB"}, "WR1": {"WR"}, "WR2": {"WR"}, "WR3": {"WR"}, "TE": {"TE"}, "FLEX": {"RB", "WR", "TE"}, "DST": {"DST"}}
POOL = [i for i, r in byid.items() if LATE[i] and r['mean'] is not None and P[i] > 0.5 and bl.eff_status(r) not in bl.OUT_STATUSES]
def reswap(slots, lam, own='proj', cap_own=None, floor_own=None):
    """Re-solve the unlocked slots maximising proj - lam*own (lam < 0 = lean to the popular players)."""
    open_slots = [s for s, i in slots.items() if LATE[i]]
    if not open_slots: return list(slots.values())
    locked = [i for s, i in slots.items() if not LATE[i]]
    cap = 50000 - sum(byid[i]['salary'] for i in locked)
    O = OWN if own == 'proj' else REAL
    pool = [i for i in POOL if (cap_own is None or O.get(i, 0) <= cap_own) and i not in locked]
    pr = pulp.LpProblem('ls', pulp.LpMaximize)
    x = {(i, s): pulp.LpVariable(f"x_{i}_{s}", cat='Binary') for i in pool for s in open_slots if byid[i]['position'] in ELIG[s]}
    pr += pulp.lpSum(v * (P[i] - lam * O.get(i, 0)) for (i, s), v in x.items())
    for s in open_slots: pr += pulp.lpSum(v for (i, ss), v in x.items() if ss == s) == 1
    for i in pool: pr += pulp.lpSum(v for (ii, s), v in x.items() if ii == i) <= 1
    pr += pulp.lpSum(v * byid[i]['salary'] for (i, s), v in x.items()) <= cap
    pr.solve(pulp.PULP_CBC_CMD(msg=0))
    if pulp.LpStatus[pr.status] != 'Optimal': return list(slots.values())
    return locked + [i for (i, s), v in x.items() if v.value() and v.value() > .5]

Bh = lambda thr, **kw: dict(behind=(thr, kw)); Ah = lambda thr, **kw: dict(ahead=(thr, kw))
POLICIES = {
    "hold": {},
    "reopt_all": Bh(101, lam=0),
    # behind -> low owned
    "behind90_fade30": Bh(90, lam=.3), "behind90_fade60": Bh(90, lam=.6), "behind90_cap5": Bh(90, lam=0, cap_own=5),
    "behind50_fade60": Bh(50, lam=.6), "behind50_cap5": Bh(50, lam=0, cap_own=5),
    "ORACLE behind90_fade60": Bh(90, lam=.6, own='real'), "ORACLE behind90_cap5": Bh(90, lam=0, own='real', cap_own=5),
    # ahead -> popular players
    "ahead90_chalk15": Ah(90, lam=-.15), "ahead90_chalk40": Ah(90, lam=-.40), "ahead97_chalk15": Ah(97, lam=-.15), "ahead97_chalk40": Ah(97, lam=-.40),
    "ahead90_reopt": Ah(90, lam=0), "behind90_reopt": Bh(90, lam=0),
    "ahead99_chalk40": Ah(99, lam=-.40), "ORACLE ahead90_chalk40": Ah(90, lam=-.40, own='real'), "ORACLE ahead97_chalk40": Ah(97, lam=-.40, own='real'),
    # both, as Alex described it
    "both: behind90 fade60 + ahead97 chalk40": {**Bh(90, lam=.6), **Ah(97, lam=-.40)},
    "both: behind50 fade60 + ahead90 chalk40": {**Bh(50, lam=.6), **Ah(90, lam=-.40)},
    "ORACLE both: behind90 fade60 + ahead97 chalk40": {**Bh(90, lam=.6, own='real'), **Ah(97, lam=-.40, own='real')},
}
L = hx.g(f"slate_lineups?select=idx,player_ids&slate_id=eq.{slate['slate_id']}&source=eq.claude&contest=eq.gpp&order=idx&limit=60")
out = []
for l in L:
    ids = [str(i) for i in l['player_ids']]
    if not all(i in byid for i in ids): continue
    sl = {k: str(p['site_player_id']) for k, p in bl.assign_slots([dict(byid[i], site_player_id=i) for i in ids], site).items()}
    early, late = split(ids)
    pf = sum(act.get(i, 0) for i in early) + sum(P[i] for i in late)
    pct = 100 * np.searchsorted(F_projfinal, pf, side='left') / nf
    rec = dict(idx=l['idx'], n_late=len(late), pct_at_swap=float(pct), pol={}); memo = {}
    for name, spec in POLICIES.items():
        kw = None
        if 'behind' in spec and pct < spec['behind'][0]: kw = spec['behind'][1]
        elif 'ahead' in spec and pct >= spec['ahead'][0]: kw = spec['ahead'][1]
        if kw is None or not late: new = ids
        else:
            mk = json.dumps(kw, sort_keys=True)
            if mk not in memo: memo[mk] = reswap(sl, **kw)
            new = memo[mk]
        key = tuple(sorted(new))
        if key not in memo: memo[key] = dict(sim_value(new), **real_value(new))
        rec['pol'][name] = dict(memo[key], changed=len(set(new) - set(ids)), own_late=sum(OWN.get(i, 0) for i in new if LATE[i]),
                                real_late=sum(REAL.get(i, 0) for i in new if LATE[i]))
    out.append(rec)
# ---- the same rules applied to real field entries, sampled by standing at the swap point (a far bigger sample of
# "ahead" and "behind" lineups than our own 50)
F_pf = F_early + np.array([sum(P.get(i, 0) for i in ids if LATE[i]) for ids in F_ids], dtype=np.float32)
F_pct = 100 * np.searchsorted(F_projfinal, F_pf, side='left') / nf
FPOL = {k: POLICIES[k] for k in ("hold", "behind90_reopt", "behind90_fade30", "behind90_fade60", "behind90_cap5", "ORACLE behind90_fade60",
                                 "ahead90_reopt", "ahead90_chalk15", "ahead90_chalk40", "ORACLE ahead90_chalk40")}
STRATA = {"ahead99": (99, 101), "ahead97": (97, 99), "ahead90": (90, 97), "mid50": (50, 90), "behind": (0, 50)}
fout = []
for sname, (lo, hi) in STRATA.items():
    cand = [k for k in range(nf) if lo <= F_pct[k] < hi and any(LATE[i] for i in F_ids[k])]
    pick = rng.choice(cand, size=min(250, len(cand)), replace=False) if cand else []
    for k in pick:
        ids, sl, pct = F_ids[k], F_slots[k], float(F_pct[k]); memo = {}
        rec = dict(stratum=sname, pct_at_swap=pct, n_late=sum(LATE[i] for i in ids), pol={})
        for name, spec in FPOL.items():
            kw = None
            if 'behind' in spec and pct < spec['behind'][0]: kw = spec['behind'][1]
            elif 'ahead' in spec and pct >= spec['ahead'][0]: kw = spec['ahead'][1]
            if kw is None: new = ids
            else:
                mk = json.dumps(kw, sort_keys=True)
                if mk not in memo: memo[mk] = reswap(sl, **kw)
                new = memo[mk]
            key = tuple(sorted(new))
            if key not in memo: memo[key] = dict(sim_value(new), **real_value(new))
            rec['pol'][name] = dict(memo[key], changed=len(set(new) - set(ids)), real_late=sum(REAL.get(i, 0) for i in new if LATE[i]))
        fout.append(rec)
json.dump(dict(week=W, N=N, n=len(out), lineups=out, field=fout), open(f'{OUT}/ls_{W}.json', 'w'))
print(f"   field sample: {collections.Counter(r['stratum'] for r in fout)}", flush=True)
pc = [r['pct_at_swap'] for r in out]
print(f"   lineups {len(out)} | late players/lineup {np.mean([r['n_late'] for r in out]):.1f} | behind<90: {sum(p<90 for p in pc)}  behind<50: {sum(p<50 for p in pc)}  ahead>=90: {sum(p>=90 for p in pc)}  >=97: {sum(p>=97 for p in pc)}  >=99: {sum(p>=99 for p in pc)}", flush=True)
