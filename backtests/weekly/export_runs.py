"""Q67/Q78: export every timestamped sim run of a classic week (public 'sims' bucket, runs/DK-2026-<W>-main/*.json.gz) for the
players in that week's cached replay pool (backtests/packed/weekly/pool_<W>_7.pkl.gz), float16 -> backtests/packed/weekly/runs_<W>.npz.
Run by .github/workflows/main-runs-export.yml (cloud containers can't reach Supabase). Usage: export_runs.py 13 <run stamps...>"""
import sys, gzip, json, pickle, urllib.request, os
import numpy as np
W = int(sys.argv[1]); STAMPS = sys.argv[2:]; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
base = "https://hmckvrmsgmdsuyjsuvcq.supabase.co/storage/v1/object/public/sims/"
p = pickle.load(gzip.open(f"{HERE}/packed/weekly/pool_{W}_7.pkl.gz")); M = p["matrix"]
need = sorted({i for c in p["cands"] for i in c} | set(M)); out = {}; meta = {}
for s in STAMPS:
    raw = urllib.request.urlopen(f"{base}runs/DK-2026-{W:02d}-main/{s}.json.gz", timeout=300).read(); d = json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
    ids = [str(x) for x in d["players"]]; pos = {i: k for k, i in enumerate(ids)}
    X = np.full((len(need), len(d["scores"][0])), np.nan, np.float16)
    for r, i in enumerate(need):
        if i in pos: X[r] = d["scores"][pos[i]]
    out[f"X_{s}"] = X; meta[s] = {k: v for k, v in d.items() if k not in ("players", "scores", "means")}
    meta[s]["missing"] = int(sum(i not in pos for i in need)); print(s, "n", d.get("n"), "players", len(ids), "missing", meta[s]["missing"], flush=True)
np.savez_compressed(f"{HERE}/packed/weekly/runs_{W}.npz", ids=np.array(need), meta=json.dumps(meta), **out)
