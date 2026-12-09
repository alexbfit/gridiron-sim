"""Track 3 Q331 (copy of main's backtests/showdown/resim_sd.py, Q204) with an optional Q330 calibration pack (--pack dep):
OTHER_TGT floor .01, team yards 225 + 5.3/pt sd 62, fringe depth mults RB2 .9/RB3 .6/RB4 .4, WR4 .6/WR5 .4, TE2 .7/TE3 .4.
Original doc - Q204: re-sim a past Showdown slate with patched game-level SDs, then rebuild the lab X exactly as dump_inputs.py does.

  python backtests/showdown/resim_sd.py <arm> <margin_sd> <total_sd> <sim_seed> --group 157416 --date 2026-12-07 --slate-key DK-2026-13-sddalsea

simulate.py runs in --dry-run (reads Supabase, writes nothing live) at 10k draws; build_lineups.load_board is pointed at that
local full matrix instead of the stored one. Writes backtests/packed/resim/sd/<date>/<arm>/inputs.json + X.npy.gz.
"""
import argparse, datetime as dt, gzip, io, json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "showdown")); import paths  # noqa: E401
import numpy as np
import simulate as S
import showdown as sd
import build_lineups as bl
from common import get_client

ap = argparse.ArgumentParser()
ap.add_argument("arm"); ap.add_argument("msd", type=float); ap.add_argument("tsd", type=float); ap.add_argument("sim_seed")
ap.add_argument("--group", type=int, required=True); ap.add_argument("--date", required=True); ap.add_argument("--slate-key", required=True)
ap.add_argument("--pack", default=""); ap.add_argument("--seed", type=int, default=7); ap.add_argument("--sims", type=int, default=10000)
a = ap.parse_args()
S.MARGIN_SD, S.TOTAL_SD = a.msd, a.tsd
# T3-121: as-of context. load_context fetches whole seasons of box scores, team stats and snaps; drop rows on or after the slate's
# (season, week) so a past slate isn't re-simmed with its own results (live runs are unaffected).
_lc = S.load_context
def _load_context_asof(client, season, week, player_ids):
    ctx = _lc(client, season, week, player_ids); b = lambda r: (int(r["season"]), int(r["week"])) < (int(season), int(week))
    ctx["logs"] = [r for r in ctx["logs"] if b(r)]; ctx["team"] = [r for r in ctx["team"] if b(r)]
    ctx["snaps"] = {k: v for k, v in ctx["snaps"].items() if (int(k[1]), int(k[2])) < (int(season), int(week))}
    return ctx
S.load_context = _load_context_asof
if a.pack == "dep":
    S.OTHER_TGT = (0.01, 0.15); S.YDS_BASE, S.YDS_PER_PT, S.YDS_SD = 225.0, 5.3, 62.0
    S.DEPTH_MULT = {"QB": {1: 1.0, 2: 0.2, 3: 0.1}, "RB": {1: 1.0, 2: 0.9, 3: 0.6, 4: 0.4},
                    "WR": {1: 1.0, 2: 1.0, 3: 1.0, 4: 0.6, 5: 0.4}, "TE": {1: 1.0, 2: 0.7, 3: 0.4}}
argv = sys.argv; sys.argv = ["simulate.py", "--slate-key", a.slate_key, "--dry-run", "--seed", a.sim_seed, "--sims", str(a.sims)]
S.main(); sys.argv = argv
local = f"sim_{a.slate_key}_full.json.gz"
class _R:
    def read(self): return open(local, "rb").read()
_pk = os.path.join(paths.PACKED, "showdown", a.date, "inputs.json")   # DK's draft-group CSV drops CPT rows after the slate: use the stored copy
rows = json.load(open(_pk))["salaries"] if os.path.exists(_pk) else sd.load_salaries(a.group, None)
teams = sorted({r["TeamAbbrev"] for r in rows})
home, spread, total = sd.game_line(teams, dt.date.fromisoformat(a.date))
away = [t for t in teams if t != home][0]
implied = {home: (total + spread) / 2, away: (total - spread) / 2}
_orig = urllib.request.urlopen; urllib.request.urlopen = lambda *x, **k: _R()   # only load_board's matrix fetch reads the local file
try:
    slate, board, _, _, matrix = bl.load_board(get_client(), a.slate_key, full=True)
finally:
    urllib.request.urlopen = _orig
P, names, X = sd.from_pipeline(rows, board, matrix, implied, {}, 0.85, a.sims, np.random.default_rng(a.seed))
out = os.path.join(paths.PACKED, "resim", "sd", a.date, a.arm); os.makedirs(out, exist_ok=True)
json.dump(dict(arm=a.arm, pack=a.pack, margin_sd=a.msd, total_sd=a.tsd, sim_seed=a.sim_seed, names=names, players=P,
               line=dict(home=home, spread=spread, total=total)), open(os.path.join(out, "inputs.json"), "w"), indent=1)
b = io.BytesIO(); np.save(b, X.astype(np.float32))
open(os.path.join(out, "X.npy.gz"), "wb").write(gzip.compress(b.getvalue(), 6, mtime=0))
print(f"{a.arm}: {len(names)} players, X {X.shape} -> {out}")
