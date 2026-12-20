"""Grade a projected-ownership file (build_lineups --own-out) against real ownership from a DK contest-standings export.

    python jobs/own_grade.py --proj research/live/wk15/main_own.csv --standings contest-standings-123.zip [--log own_grades.csv]

Real ownership = %Drafted summed over roster slots per player (the export's right-hand columns). Reports MAE, bias and
correlation for own_used (what the build used), own_h2 (jobs/ownership.py) and the per-room columns (own_se, own_3max,
own_20max, own_150max: grade a room's standings against the column for its kind), overall and by position, on the players
the standings list. With --log, appends one row per model to a CSV so the weekly trend is kept (roadmap Q534)."""
import argparse
import csv
import io
import os
import sys
import zipfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import norm_name  # noqa: E402


def real_own(path):
    """{normalized name: %drafted summed over slots} from a DK standings CSV or the zip DK serves it in."""
    if path.endswith(".zip"):
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            text = z.read(name).decode("utf-8-sig")
    else:
        text = open(path, encoding="utf-8-sig").read()
    rows = list(csv.reader(io.StringIO(text)))
    hdr = [h.strip().lower() for h in rows[0]]
    pi = hdr.index("player"); oi = next(i for i, h in enumerate(hdr) if h in ("%drafted", "% drafted"))
    out = {}
    for r in rows[1:]:
        if len(r) <= max(pi, oi) or not r[pi].strip() or not r[oi].strip():
            continue
        try:
            v = float(r[oi].replace("%", ""))
        except ValueError:
            continue
        k = norm_name(r[pi]); out[k] = out.get(k, 0.0) + v
    return out


def own_cols(proj_rows):
    """own_used, own_h2 and any per-room columns (own_se, own_3max, ...) the file carries."""
    return [c for c in (proj_rows[0] if proj_rows else {}) if c.startswith("own_")]


def grade(proj_rows, real):
    m = [(r, real[norm_name(r["player_name"])]) for r in proj_rows if norm_name(r["player_name"]) in real]
    res = {}
    for col in own_cols(proj_rows):
        for pos in ("ALL", "QB", "RB", "WR", "TE", "DST"):
            sel = [(float(r[col]), a) for r, a in m if pos == "ALL" or r["position"] == pos]
            if len(sel) < 3:
                continue
            p, a = np.array(sel).T
            res[(col, pos)] = dict(n=len(sel), mae=float(np.abs(p - a).mean()), bias=float((p - a).mean()),
                                   corr=float(np.corrcoef(p, a)[0, 1]) if p.std() > 0 and a.std() > 0 else float("nan"))
    return res, len(m)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--proj", required=True, help="CSV written by build_lineups --own-out")
    ap.add_argument("--standings", required=True, help="DK contest-standings export (.zip or .csv)")
    ap.add_argument("--log", help="append the overall result per model to this CSV")
    args = ap.parse_args()
    proj_rows = list(csv.DictReader(open(args.proj)))
    res, n = grade(proj_rows, real_own(args.standings))
    slate = proj_rows[0]["slate_key"] if proj_rows else "?"
    print(f"{slate}: {n} players matched to the standings")
    for (col, pos), v in sorted(res.items()):
        print(f"  {col:8} {pos:4} n {v['n']:4}  mae {v['mae']:5.2f}  bias {v['bias']:+5.2f}  corr {v['corr']:.3f}")
    if args.log:
        new = not os.path.exists(args.log)
        with open(args.log, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["slate_key", "standings", "model", "n", "mae", "bias", "corr"])
            for col in own_cols(proj_rows):
                v = res.get((col, "ALL"))
                if v:
                    w.writerow([slate, os.path.basename(args.standings), col, v["n"], round(v["mae"], 3), round(v["bias"], 3), round(v["corr"], 3)])


if __name__ == "__main__":
    main()
