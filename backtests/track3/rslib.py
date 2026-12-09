"""Q203 helper: load the export-only re-sim matrices (backtests/packed/resim/<arm>/sim_DK-2026-<WW>-main.json.gz) as {id: draws}."""
import os, gzip, json, numpy as np
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "packed", "resim")
def resim(W, arm):
    d = json.loads(gzip.decompress(open(f"{R}/{arm}/sim_DK-2026-{W:02d}-main.json.gz", "rb").read()))
    return {str(i): np.asarray(s, np.float32) for i, s in zip(d["players"], d["scores"])}
