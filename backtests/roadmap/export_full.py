"""Export the full 10k-draw sim matrix of a classic week (public 'sims' bucket, <slate>_full.json.gz) for the players in that
week's cached replay pool (backtests/packed/weekly/pool_<W>_7.pkl.gz), as float16 -> backtests/packed/weekly/full_<W>.npz.
Run by .github/workflows/roadmap-full-matrix.yml (the cloud containers can't reach Supabase). Usage: export_full.py 13"""
import sys, gzip, json, pickle, urllib.request, os
import numpy as np
W = int(sys.argv[1]); HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
base = "https://hmckvrmsgmdsuyjsuvcq.supabase.co/storage/v1/object/public/sims/"
p = pickle.load(gzip.open(f"{HERE}/packed/weekly/pool_{W}_7.pkl.gz")); M = p["matrix"]
need = sorted({i for c in p["cands"] for i in c} | set(M))
for name in (f"DK-2026-{W:02d}-main_full.json.gz", f"DK-2026-{W:02d}-main.json.gz"):
    raw = urllib.request.urlopen(base + name, timeout=300).read(); d = json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
    ids = [str(x) for x in d["players"]]; pos = {i: k for k, i in enumerate(ids)}; keep = [i for i in need if i in pos]
    X = np.array([d["scores"][pos[i]] for i in keep], np.float16)
    print(name, "n", d.get("n"), "players", len(ids), "kept", len(keep), "generated", d.get("generated_at"), "seed", d.get("seed"), "run_at", d.get("run_at"))
    tag = "full" if "_full" in name else "stored"
    np.savez_compressed(f"{HERE}/packed/weekly/{tag}_{W}.npz", ids=np.array(keep), X=X, meta=json.dumps({k: v for k, v in d.items() if k not in ("players", "scores", "means")}))
