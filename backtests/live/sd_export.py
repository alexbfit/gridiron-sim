"""Export the pre-lock Showdown player x draw matrix exactly as jobs/showdown.py --slate-key builds it (board means + simulate.py
_full matrix + props pull 1.0 + kickers from the implied total), for lab grading on real DK standings (Q631).
argv: slate_key home_implied:away_implied home away "K name:team:sal" ... Prints @@FILE <key> base64(gzip(npz)) @@END."""
import os, sys, io, gzip, base64, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "jobs"))
import numpy as np
import build_lineups as bl, showdown
from common import get_client
key, imp, home, away = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
ih, ia = (float(x) for x in imp.split(":")); implied = {home: ih, away: ia}
_, board, _, _, matrix = bl.load_board(get_client(), key, full=True)
rows = []
for r in board:
    if r.get("salary") is None: continue
    nm = r["player_name"]; pid = str(r["site_player_id"]); sal = int(r["salary"]); pos = r["position"]
    base = dict(Name=nm, Position=pos, TeamAbbrev=r["team"], Status="")
    rows.append(dict(base, **{"Roster Position": "FLEX", "ID": pid, "Salary": sal, "Name + ID": f"{nm} ({pid})"}))
    rows.append(dict(base, **{"Roster Position": "CPT", "ID": "c" + pid, "Salary": int(1.5 * sal), "Name + ID": f"{nm} (c{pid})"}))
for k in sys.argv[5:]:
    nm, tm, sal = k.split(":")
    base = dict(Name=nm, Position="K", TeamAbbrev=tm, Status="")
    rows.append(dict(base, **{"Roster Position": "FLEX", "ID": "k" + nm, "Salary": int(sal), "Name + ID": nm}))
    rows.append(dict(base, **{"Roster Position": "CPT", "ID": "ck" + nm, "Salary": int(1.5 * int(sal)), "Name + ID": nm}))
P, names, X = showdown.from_pipeline(rows, board, matrix, implied, {}, 1.0, 10000, np.random.default_rng(7))
for n in names: print(f"  {n:24} {P[n]['pos']:3} {P[n]['team']:3} {P[n]['sal']:6} {P[n]['proj']:6.2f} mean_draw {X[:, names.index(n)].mean():6.2f}")
buf = io.BytesIO(); np.savez(buf, X=X.astype(np.float32), meta=np.array(json.dumps([dict(name=n, **{k: P[n][k] for k in ("pos", "team", "sal", "csal", "proj")}) for n in names])))
print(f"@@FILE {key}"); print(base64.b64encode(gzip.compress(buf.getvalue())).decode()); print("@@END")
