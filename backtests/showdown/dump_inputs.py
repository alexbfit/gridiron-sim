"""Save a Showdown build's PRE-LOCK inputs (players, salaries, the full-pipeline sim matrix + kicker draws) for replays.

  python backtests/showdown/dump_inputs.py --group 157416 --date 2026-12-07 --slate-key DK-2026-13-sddalsea --tag 2026-12-07

Runs where Supabase and DraftKings answer (GitHub Actions). Reproduces exactly what jobs/showdown.py built from
(same seed, same from_pipeline), and writes backtests/packed/showdown/<tag>/inputs.json + X.npy.gz.
"""
import argparse, datetime as dt, gzip, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths  # noqa: E401
import numpy as np
import showdown as sd

ap = argparse.ArgumentParser()
ap.add_argument("--group", type=int, required=True); ap.add_argument("--date", required=True)
ap.add_argument("--slate-key", required=True); ap.add_argument("--tag", required=True)
ap.add_argument("--seed", type=int, default=7); ap.add_argument("--sims", type=int, default=10000)
a = ap.parse_args()
rows = sd.load_salaries(a.group, None)
teams = sorted({r["TeamAbbrev"] for r in rows})
home, spread, total = sd.game_line(teams, dt.date.fromisoformat(a.date))
away = [t for t in teams if t != home][0]
implied = {home: (total + spread) / 2, away: (total - spread) / 2}
import build_lineups as bl
from common import get_client
slate, board, _, _, matrix = bl.load_board(get_client(), a.slate_key, full=True)
P, names, X = sd.from_pipeline(rows, board, matrix, implied, {}, 0.85, a.sims, np.random.default_rng(a.seed))
out = os.path.join(paths.PACKED, "showdown", a.tag); os.makedirs(out, exist_ok=True)
json.dump(dict(group=a.group, date=a.date, slate_key=a.slate_key, sim_meta=slate.get("sim_meta"), line=dict(home=home, spread=spread, total=total),
               implied=implied, names=names, players=P, salaries=rows), open(os.path.join(out, "inputs.json"), "w"), indent=1)
b = io.BytesIO(); np.save(b, X.astype(np.float32))
open(os.path.join(out, "X.npy.gz"), "wb").write(gzip.compress(b.getvalue(), 6, mtime=0))
print(f"{len(names)} players, X {X.shape} -> {out}")
for n in names: print(f"  {n:24} {P[n]['pos']:3} {P[n]['team']} ${P[n]['sal']} {P[n]['proj']:.1f}")
