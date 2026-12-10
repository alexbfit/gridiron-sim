"""Q204: re-sim a past Showdown slate with patched game-level SDs, then rebuild the lab X exactly as dump_inputs.py does.

  python backtests/showdown/resim_sd.py <arm> <margin_sd> <total_sd> <sim_seed> --group 157416 --date 2026-12-07 --slate-key DK-2026-13-sddalsea

simulate.py runs in --dry-run (reads Supabase, writes nothing live) at 10k draws; build_lineups.load_board is pointed at that
local full matrix instead of the stored one. Writes backtests/packed/resim/sd/<date>/<arm>/inputs.json + X.npy.gz.
"""
import argparse, datetime as dt, gzip, io, json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa: E401
import numpy as np
import simulate as S
import showdown as sd
import build_lineups as bl
from common import get_client

ap = argparse.ArgumentParser()
ap.add_argument("arm"); ap.add_argument("msd", type=float); ap.add_argument("tsd", type=float); ap.add_argument("sim_seed")
ap.add_argument("--group", type=int, required=True); ap.add_argument("--date", required=True); ap.add_argument("--slate-key", required=True)
ap.add_argument("--seed", type=int, default=7); ap.add_argument("--sims", type=int, default=10000)
a = ap.parse_args()
S.MARGIN_SD, S.TOTAL_SD = a.msd, a.tsd

_orig_lc = S.load_context
def _asof_context(client, season, week, player_ids):
    """T3-120/121: load_context fetches whole seasons with no week filter, so a past-week re-sim would see that week's own box
    scores and later ones. Keep only rows strictly before the slate's (season, week)."""
    ctx = _orig_lc(client, season, week, player_ids); key = (int(season), int(week))
    b = lambda r: (int(r["season"]), int(r["week"])) < key
    ctx["logs"] = [r for r in ctx["logs"] if b(r)]; ctx["team"] = [r for r in ctx["team"] if b(r)]
    ctx["snaps"] = {k: v for k, v in ctx["snaps"].items() if (int(k[1]), int(k[2])) < key}
    return ctx
S.load_context = _asof_context
argv = sys.argv; sys.argv = ["simulate.py", "--slate-key", a.slate_key, "--dry-run", "--seed", a.sim_seed, "--sims", str(a.sims)]
S.main(); sys.argv = argv
local = f"sim_{a.slate_key}_full.json.gz"
class _R:
    def read(self): return open(local, "rb").read()
_saved = os.path.join(paths.PACKED, "showdown", a.date, "inputs.json")   # DK drops old draft groups: reuse the frozen lab's salary rows
rows = json.load(open(_saved))["salaries"] if os.path.exists(_saved) else sd.load_salaries(a.group, None)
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
json.dump(dict(arm=a.arm, margin_sd=a.msd, total_sd=a.tsd, sim_seed=a.sim_seed, names=names, players=P,
               line=dict(home=home, spread=spread, total=total)), open(os.path.join(out, "inputs.json"), "w"), indent=1)
b = io.BytesIO(); np.save(b, X.astype(np.float32))
open(os.path.join(out, "X.npy.gz"), "wb").write(gzip.compress(b.getvalue(), 6, mtime=0))
print(f"{a.arm}: {len(names)} players, X {X.shape} -> {out}")
