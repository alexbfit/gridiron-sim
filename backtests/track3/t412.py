"""T3-133: judge sim arms on the matrix the builder actually ranks on: re-sim draws -> blend means injected (multiplicative) ->
build_lineups.apply_corr (CORR_DELTA role-pair nudges, which were fitted against the OLD sim's links). Writes derived matrices as
re-sim arms (packed/resim/<name>/) so t406 / t409 can grade them: base_c, new_c (full CORR_DELTA), new_h (half), new_0 (none)."""
import os, sys, gzip, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from t3lib import *  # noqa
from rslib import resim, R as RS
J = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "jobs"); sys.path.insert(0, J)
import build_lineups as bl
inj = lambda MM, M: {i: (x * np.float32(np.mean(M[i]) / max(float(np.mean(x)), 1e-6)) if i in M and np.mean(x) > 0 else np.asarray(x, np.float32)) for i, x in MM.items()}
ARMS = {"base_c": ("base_asof", 1.0), "new_c": ("new_asof", 1.0), "new_h": ("new_asof", 0.5), "new_0": ("new_asof", 0.0)}
if len(sys.argv) > 1: ARMS = {a + "_c": (a, 1.0) for a in sys.argv[1].split(",")}   # e.g. pvol_asof -> pvol_asof_c
for W in range(3, 14):
    b, P, M = week(W)
    rows = [dict(site_player_id=i, game_id=p["game"], team=p["team"], position=p["pos"], salary=p["salary"], mean=p.get("proj") or 0, status=p.get("status") or "") for i, p in P.items()]
    for name, (src, k) in ARMS.items():
        X = inj(resim(W, src), M); X = {i: np.asarray(x, np.float64) for i, x in X.items()}
        if k > 0: bl.apply_corr([r for r in rows if r["site_player_id"] in X], X, {c: k * d for c, d in bl.CORR_DELTA.items()})
        os.makedirs(f"{RS}/{name}", exist_ok=True); ids = list(X)
        open(f"{RS}/{name}/sim_DK-2026-{W:02d}-main.json.gz", "wb").write(gzip.compress(json.dumps({"players": ids, "scores": [np.round(X[i], 2).tolist() for i in ids]}).encode(), 6, mtime=0))
    print(W, flush=True)
