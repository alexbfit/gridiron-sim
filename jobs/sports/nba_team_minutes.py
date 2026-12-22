"""Shadow grade of team-aware bench projections for NBA players without props (info only: no lineup or projection reads it).

A player's past minutes are weighted by how recent the game was and by how closely the teammates available that night match
tonight's (a game with the same men out counts most). Those estimates, recent minutes and the team's total go into two small
LightGBM models (minutes if he plays, chance he plays); points = minutes x chance x his own DK points per minute.

On held-out slates (3 PM news, 8th man or deeper) this missed by less than the live no-props model (DK MAE 6.73 -> 5.71 in
2025-26), but lineups built on it were not clearly better, so it is logged and graded here before anyone uses it
(research ledger N78-N81, project files research/nba/minutes/).

  log     after the 3 PM projections: one row per no-props player with the live number, the team-aware number and their
          average -> data/sports/nba/<date>/bench_shadow.csv
  grade   every slate folder that has bench_shadow.csv and actuals.csv -> data/sports/nba/bench_shadow_grade.csv

    python jobs/sports/nba_team_minutes.py log --date 2026-12-22
    python jobs/sports/nba_team_minutes.py grade
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import sys
from pathlib import Path

import numpy as np

JOBS = Path(__file__).resolve().parents[1]
if str(JOBS) not in sys.path:
    sys.path.insert(0, str(JOBS))
from common import norm_name  # noqa: E402

BASE = JOBS.parent / "data" / "sports" / "nba"
MODELS = {"minutes": JOBS / "models" / "nba_team_minutes.txt", "plays": JOBS / "models" / "nba_team_plays.txt"}
FEATS = ["m10", "m5", "m3", "m1", "mall", "m10sd", "st5", "cnt", "ago", "mprev", "posg", "k0", "k2", "k5", "k7", "rk",
         "vac", "back", "norm", "tsum"]
KERNELS = {"k0": (.93, 30.0), "k2": (.93, 60.0), "k5": (.90, 30.0), "k7": (.85, 1e9)}    # recency per game, minutes of roster mismatch
MIN_TEAM_GAMES, MIN_GAMES, MAX_AGO, GONE = 6, 3, 10, 25
OUT = {"O", "OUT", "INJ", "SUSP", "D"}
SHADOW_HEADER = ["name", "team", "salary", "live", "team_aware", "average", "minutes_if_plays", "p_play"]
GRADE_HEADER = ["date", "version", "n", "played", "mae", "bias", "spearman", "top5_proj", "top5_actual"]
VERSIONS = ("live", "team_aware", "average")


def team_features(M: np.ndarray, D: np.ndarray, S: np.ndarray, posg: np.ndarray, avail: np.ndarray) -> list[dict]:
    """Model inputs for one team's next game. M, D, S: minutes, DK points and starts, past games (oldest first) x players;
    0 minutes = did not play. posg: 0 guard, 1 forward, 2 center. avail: who can play tonight. [] with too little history."""
    k = len(M)
    if k < MIN_TEAM_GAMES:
        return []
    P = M > 0
    cnt = P.sum(0)
    ago = np.where(cnt > 0, 1 + np.argmax(P[::-1], 0), 99)
    m10 = np.array([M[P[:, j], j][-10:].mean() if cnt[j] else 0.0 for j in range(M.shape[1])])
    rot = (cnt >= MIN_GAMES) & (m10 >= 12)
    avail = avail & (ago <= GONE)
    use = (cnt >= MIN_GAMES) & (ago <= MAX_AGO) & avail
    if use.sum() < 6:
        return []
    mismatch = ((P != avail[None]) * (rot * m10)[None]).sum(1)
    back = np.arange(k, 0, -1)
    est = {}
    for name, (decay, tau) in KERNELS.items():
        base = decay ** back
        w = (base * np.exp(-mismatch / tau))[:, None] * P
        lam = .08 * (base[:, None] * P).sum(0)                       # a little weight on the plain last-10 average
        est[name] = ((w * M).sum(0) + lam * m10) / np.maximum(w.sum(0) + lam, 1e-9)
    vac = float((rot * m10 * ~avail * (ago == 1)).sum())
    ret = float((rot * m10 * avail * (ago >= 2)).sum())
    likely = np.where(ago == 1, .95, np.where(ago <= 3, .6, .35))
    tsum = float((est["k0"] * likely)[use].sum())
    order = np.argsort(-np.where(use, est["k0"], -1.0), kind="stable")
    rank = np.empty(len(order)); rank[order] = np.arange(1, len(order) + 1)
    out = []
    for j in np.where(use)[0]:
        mm, dd = M[P[:, j], j], D[P[:, j], j]
        out.append(dict(j=int(j), m10=m10[j], m5=mm[-5:].mean(), m3=mm[-3:].mean(), m1=mm[-1], mall=mm.mean(), m10sd=mm[-10:].std(),
                        st5=S[P[:, j], j][-5:].mean(), cnt=int(cnt[j]), ago=int(ago[j]), mprev=M[-1, j], posg=posg[j], rk=rank[j],
                        vac=vac, back=ret, norm=240 / tsum, tsum=tsum, dkpm=.5 * dd[-10:].mean() / max(m10[j], 1.0) + .5 * dd.sum() / mm.sum(),
                        **{n: float(e[j]) for n, e in est.items()}))
    return out


def predict(rows: list[dict]) -> list[tuple[float, float, float]]:
    """(minutes if he plays, chance he plays, DK points) per feature row."""
    import lightgbm as lgb
    X = np.array([[r[f] for f in FEATS] for r in rows], dtype=float)
    m, p = (np.clip(lgb.Booster(model_file=str(MODELS[k])).predict(X), 0, hi) for k, hi in (("minutes", 48), ("plays", 1)))
    return [(float(a), float(b), float(a * b * r["dkpm"])) for a, b, r in zip(m, p, rows)]


def _games(day: dt.date, log=print) -> dict:
    """{ESPN team: [box rows of this season before `day`]}; {} if the box scores can't be read."""
    import io
    import urllib.request
    import polars as pl
    from sports.nba_minutes import URL, dk_points, season_of
    cols = ["game_id", "athlete_id", "athlete_display_name", "athlete_position_abbreviation", "team_abbreviation", "game_date",
            "season_type", "minutes", "points", "rebounds", "assists", "three_point_field_goals_made", "steals", "blocks",
            "turnovers", "starter"]
    try:
        df = pl.read_parquet(io.BytesIO(urllib.request.urlopen(URL.format(season=season_of(day)), timeout=90).read()), columns=cols)
    except Exception as e:  # noqa: BLE001
        log(f"  box scores unavailable: {e}")
        return {}
    df = df.with_columns(pl.col("game_date").cast(pl.Utf8).str.slice(0, 10).alias("d"))
    df = df.filter((pl.col("d") < day.isoformat()) & pl.col("season_type").is_in([2, 3, 5])).sort("d")
    out = collections.defaultdict(list)
    for r in df.iter_rows(named=True):
        out[r["team_abbreviation"]].append(dict(gid=r["game_id"], id=r["athlete_id"], nm=norm_name(r["athlete_display_name"] or ""),
                                                pos=r["athlete_position_abbreviation"] or "", minutes=float(r["minutes"] or 0),
                                                starter=float(bool(r["starter"])), dk=dk_points(r)))
    return dict(out)


def matrices(rows: list[dict]) -> tuple[list[dict], np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Box rows of one team (oldest first) -> players, minutes, DK, starts (games x players) and position groups."""
    gids = {g: i for i, g in enumerate(dict.fromkeys(r["gid"] for r in rows))}
    players = {r["id"]: r for r in rows}
    ix = {p: j for j, p in enumerate(players)}
    M, D, S = (np.zeros((len(gids), len(ix))) for _ in range(3))
    for r in rows:
        i, j = gids[r["gid"]], ix[r["id"]]
        M[i, j], D[i, j], S[i, j] = r["minutes"], r["dk"], r["starter"]
    posg = np.array([{"G": 0, "F": 1, "C": 2}.get(p["pos"][-1:], 1) for p in players.values()], dtype=float)
    return list(players.values()), M, D, S, posg


def project(day: dt.date, available: set[str], log=print) -> dict[str, tuple[float, float, float]]:
    """{norm_name: (minutes if he plays, chance, DK points)} for teams with players in `available` (names on the slate, not out)."""
    names, rows = [], []
    for box in _games(day, log).values():
        players, M, D, S, posg = matrices(box)
        av = np.array([p["nm"] in available for p in players])
        if av.sum() < 6:           # team not on the slate
            continue
        for r in team_features(M, D, S, posg, av):
            rows.append(r); names.append(players[r["j"]]["nm"])
    return dict(zip(names, predict(rows))) if rows else {}


def log_shadow(folder: Path, day: dt.date, dk_csv: Path, proj_csv: Path | None = None, log=print) -> int:
    """Write <folder>/bench_shadow.csv for the no-props players of this projections file. Returns rows written."""
    dk = list(csv.DictReader(open(dk_csv, encoding="utf-8-sig")))
    ok = {norm_name(r["Name"]) for r in dk if (r.get("Status") or "").strip().upper() not in OUT}
    bench = [r for r in csv.DictReader(open(proj_csv or folder / "projections.csv", encoding="utf-8")) if r.get("source") == "fallback" and r.get("proj")]
    new = project(day, ok, log) if bench else {}
    rows = []
    for r in bench:
        v = new.get(norm_name(r["name"]))
        if v is None:
            continue
        live = float(r["proj"])
        rows.append(dict(name=r["name"], team=r["team"], salary=r["salary"], live=live, team_aware=round(v[2], 2),
                         average=round((live + v[2]) / 2, 2), minutes_if_plays=round(v[0], 1), p_play=round(v[1], 2)))
    if rows:
        _write(folder / "bench_shadow.csv", SHADOW_HEADER, rows)
    return len(rows)


def grade_one(folder: Path) -> list[dict]:
    from sports.nba_minutes_grade import _spearman
    act = {norm_name(r["name"]): (float(r["dk"] or 0), float(r["minutes"] or 0)) for r in csv.DictReader(open(folder / "actuals.csv", encoding="utf-8"))}
    rows = list(csv.DictReader(open(folder / "bench_shadow.csv", encoding="utf-8")))
    a = np.array([act.get(norm_name(r["name"]), (0.0, 0.0)) for r in rows])
    out = []
    for v in VERSIONS if rows else ():
        p = np.array([float(r[v]) for r in rows])
        top = np.argsort(-p, kind="stable")[:5]
        out.append(dict(date=folder.name, version=v, n=len(rows), played=int((a[:, 1] > 0).sum()), mae=round(float(np.abs(p - a[:, 0]).mean()), 2),
                        bias=round(float((p - a[:, 0]).mean()), 2), spearman=round(_spearman(p, a[:, 0]), 3),
                        top5_proj=round(float(p[top].mean()), 1), top5_actual=round(float(a[top, 0].mean()), 1)))
    return out


def grade(base: Path = BASE, log=print) -> list[dict]:
    """Regrade every slate that has both files. One row per slate and version, then an ALL row per version (slate average)."""
    rows = []
    for f in sorted(base.glob("20??-??-??/bench_shadow.csv")):
        if (f.parent / "actuals.csv").exists():
            rows += grade_one(f.parent)
    if not rows:
        return rows
    total = []
    for v in VERSIONS:
        x = [r for r in rows if r["version"] == v]
        total.append(dict(date="ALL", version=v, n=sum(r["n"] for r in x), played=sum(r["played"] for r in x),
                          **{c: _avg([r[c] for r in x]) for c in GRADE_HEADER[4:]}))
    _write(base / "bench_shadow_grade.csv", GRADE_HEADER, rows + total)
    log(f"  bench shadow: {len(rows) // len(VERSIONS)} slates, average miss " + ", ".join(f"{r['version']} {r['mae']}" for r in total))
    return rows + total


def _avg(v: list[float]) -> float:
    v = [x for x in v if x == x]
    return round(float(np.mean(v)), 3) if v else float("nan")


def _write(path: Path, header: list[str], rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader(); w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["log", "grade"])
    ap.add_argument("--date")
    a = ap.parse_args(argv)
    if a.cmd == "grade":
        grade()
        return
    if not a.date:
        raise SystemExit("--date is required for log")
    folder = BASE / a.date
    print(f"{log_shadow(folder, dt.date.fromisoformat(a.date), next(folder.glob('DKSalaries*.csv')))} rows logged")


if __name__ == "__main__":
    main()
