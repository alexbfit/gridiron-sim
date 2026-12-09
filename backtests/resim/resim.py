"""Export-only re-sim of past main slates with patched game-level SDs (track 3 Q203).

Runs jobs/simulate.py in --dry-run mode (no table or storage writes; the dry-run branch returns before any write)
with MARGIN_SD / TOTAL_SD patched, a fixed seed so both arms share random numbers, and moves the 2k-draw matrix
to backtests/packed/resim/<tag>/sim_<slate>.json.gz (same format as the public 'sims' bucket files).

usage: python backtests/resim/resim.py <tag> <margin_sd> <total_sd> <seed> <slate_key> [<slate_key> ...]
"""
import os, sys, shutil, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "jobs"))
import simulate as S  # noqa: E402

tag, msd, tsd, seed, keys = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], sys.argv[5:]
S.MARGIN_SD, S.TOTAL_SD = msd, tsd
out = ROOT / "backtests" / "packed" / "resim" / tag
out.mkdir(parents=True, exist_ok=True)
for k in keys:
    sys.argv = ["simulate.py", "--slate-key", k, "--dry-run", "--seed", seed]
    print(f"== {tag} {k} margin_sd {S.MARGIN_SD} total_sd {S.TOTAL_SD} seed {seed}", flush=True)
    S.main()
    shutil.move(f"sim_{k}.json.gz", out / f"sim_{k}.json.gz")
    shutil.move(f"sim_{k}.json", out / f"rows_{k}.json")
    if os.path.exists(f"diag_{k}.json"):
        os.remove(f"diag_{k}.json")
