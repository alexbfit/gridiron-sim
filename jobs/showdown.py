"""
DraftKings NFL Showdown (Captain Mode) builder for any single game.

  python jobs/showdown.py --group 157416 --n 5 --field 1111 --slate-key DK-2026-13-sddalsea   # full pipeline (the workflow)
  python jobs/showdown.py --group 157416 --n 5 --field 1111 --books                           # quick: market lines only

With --slate-key (what .github/workflows/showdown.yml runs), projections and draws come from the full pipeline for the
imported FLEX rows: slate_board means + simulate.py's player x sim matrix, pulled toward props (0.85) with the
market-missing discount, exactly as the Sunday build does; kickers are added (the engine has none). Steps 3-4 below are
the quick build, used only without --slate-key (the workflow's fallback if the pipeline fails).

Steps
 1. Salaries: DraftKings' public CSV for the draft group (contestTypeId 96 = Showdown). Or --sal-file.
 2. Line: the `games` row for the two teams on --date (spread_line is + when the home team is favoured).
    Override with --spread/--total (home spread, + = home favoured).
 3. Projections: Kalshi player ladders (with --books, averaged with sportsbook props from The Odds API) -> props.raw_points -> props.calibrated (same as the 12/3 build).
    Kickers 0.33 x team implied + 0.7, DST from the opponent's implied total. Players with no Kalshi market
    get 0.7 x their DK season average (a fallback, flagged in players.csv). --set "Name=12.5" overrides.
 4. Sim: correlated draws (Gaussian copula, gamma marginals by rank re-ordering, same-game correlation rules).
 5. Every legal lineup ($50K cap, both teams, CPT 1.5x salary and points) scored on its mean; the best
    --pool by mean are scored in every sim.
 6. Field: --field - 1 rival lineups drawn from the legal lineups, weighted by exp((mean - best) / T) with a
    penalty for unspent salary (--field-model softmax), or by default the trained field model (jobs/field_model.py),
    fitted to real Showdown fields. The field only drives Win %, Cash %, Est. copies and the optional copies cap.
 7. Portfolio: greedy, each pick adds the most sims where the set wins outright; --cpt-cap per captain;
    --max-copies drops lineups the field model expects to be duplicated.
 8. Each lineup's win rate (beats every rival; ties split) and cash rate (at or above the field's
    --cash-pct line) in the sim. Default ranking (12/11): --rank near (near97), min-uniq 1, no captain or copies cap, props 1.0.
    Output: DK upload CSV, lineups.md, players.csv, build.json.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import itertools
import json
import os
import sys
import urllib.request
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import norm_name  # noqa: E402

CAP = 50000
CSV_URL = "https://www.draftkings.com/lineup/getavailableplayerscsv?contestTypeId=96&draftGroupId={dg}"
CV = {"QB": 0.38, "RB": 0.62, "WR": 0.72, "TE": 0.78, "K": 0.55, "DST": 0.85}
NFLVERSE = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}   # DK abbrev -> games table abbrev


# ------------------------------------------------------------------ inputs
def load_salaries(group: int | None, path: str | None) -> list[dict]:
    if path:
        text = open(path, encoding="utf-8-sig").read()
    else:
        from fetch_dk_salaries import fetch   # 403 retry with the plain UA (12/15 DK block)
        text = fetch(CSV_URL.format(dg=group)).decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows or "Roster Position" not in rows[0]:
        raise SystemExit(f"unexpected salary file: {text[:200]!r}")
    if not any(r["Roster Position"] == "CPT" for r in rows):
        raise SystemExit("no CPT rows: this is not a Showdown draft group")
    return rows


def home_abbrev(teams: list[str], home: str) -> str:
    """The games-table home team spelled the way THIS salary file spells it. Mapping it back through a fixed table gave
    "JAC" when DraftKings had switched to "JAX" (12/14 PIT@JAX: KeyError on the opponent, every JAX Showdown died)."""
    return next((x for x in teams if NFLVERSE.get(x, x) == home), home)


def game_line(teams: list[str], date: dt.date) -> tuple[str, float, float] | None:
    """(home team DK abbrev, home spread (+ = home favoured), total) from Supabase `games`, or None."""
    U, K = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not (U and K):
        return None
    t = [NFLVERSE.get(x, x) for x in teams]
    q = (f"{U}/rest/v1/games?select=home_team,away_team,spread_line,total_line&gameday=eq.{date.isoformat()}"
         f"&home_team=in.({','.join(t)})&away_team=in.({','.join(t)})")
    req = urllib.request.Request(q, headers={"apikey": K, "Authorization": f"Bearer {K}"})
    rows = json.load(urllib.request.urlopen(req, timeout=30))
    if not rows or rows[0]["spread_line"] is None or rows[0]["total_line"] is None:
        return None
    r = rows[0]
    return home_abbrev(teams, r["home_team"]), float(r["spread_line"]), float(r["total_line"])


def merge_books(kal: dict, home: str, away: str) -> dict:
    """Add sportsbook player props (The Odds API, ~6 credits for one game). Per market: mean of the book median and
    the Kalshi median where both exist (same rule as props.merge_kalshi), else whichever exists."""
    key = os.environ.get("ODDS_API_KEY")
    if not key:
        print("  sportsbook props: no ODDS_API_KEY - Kalshi only")
        return kal
    import props as pr
    try:
        books, _ = pr.from_api(key, [{"home_team": NFLVERSE.get(home, home), "away_team": NFLVERSE.get(away, away)}])
    except (Exception, SystemExit) as e:
        print(f"  sportsbook props failed ({e}) - Kalshi only")
        return kal
    out = {n: dict(lines=dict(r.get("lines") or {}), td=r.get("td"), src="kalshi", team=r.get("team")) for n, r in kal.items()}
    for n, (lines, td) in books.items():
        rec = out.setdefault(n, dict(lines={}, td=None, src="books"))
        for m, v in lines.items():
            rec["lines"][m] = (rec["lines"][m] + v) / 2 if m in rec["lines"] else v
        if td:
            rec["td"] = (rec["td"] + td) / 2 if rec["td"] is not None else td
        if rec["src"] == "kalshi":
            rec["src"] = "books+kalshi"
    print(f"  sportsbook props: {len(books)} players ({sum(1 for n in books if n in kal)} also on Kalshi)")
    return out


def load_kalshi(date: dt.date, path: str | None) -> dict:
    if path:
        return json.load(open(path))
    import kalshi
    return kalshi.kalshi_lines(date, verbose=True)


# ------------------------------------------------------------------ projections
def _same_team(a, b):
    """None when either side is unknown, else whether two NFL abbreviations (DK / nflverse / Kalshi) are one team."""
    from kalshi import norm_team_nfl
    if not a or not b:
        return None
    return norm_team_nfl(a) == norm_team_nfl(b)


def project(rows, kal, implied, overrides):
    import props as pr
    flex = [r for r in rows if r["Roster Position"] == "FLEX"]
    cpt = {r["Name"]: r for r in rows if r["Roster Position"] == "CPT"}
    teams = sorted({r["TeamAbbrev"] for r in flex})
    opp = {teams[0]: teams[1], teams[1]: teams[0]}
    P = {}
    for r in flex:
        name, pos, team = r["Name"], r["Position"], r["TeamAbbrev"]
        if (r.get("Status") or "").upper() in ("IR", "O", "OUT", "SUSP", "PUP"):
            continue
        src, proj = None, None
        k = kal.get(norm_name(name))
        if k and k.get("team") and _same_team(k["team"], team) is False:
            k = None        # a same-named player in another game that day (Kalshi lists every game): not his line
        if name in overrides:
            proj, src = overrides[name], "set"
        elif pos in ("QB", "RB", "WR", "TE") and k and (k.get("lines") or k.get("td")):
            lines = dict(k.get("lines") or {})
            if "player_receptions" in lines and "player_reception_yds" not in lines:
                lines["player_reception_yds"] = lines["player_receptions"] * {"RB": 7.0, "WR": 11.5, "TE": 10.0}.get(pos, 9.0)
            proj = pr.calibrated(pos, pr.raw_points(lines, k.get("td") or 0.0))
            if not k.get("lines"):
                proj = min(proj, 2.0)
            src = k.get("src", "kalshi")
        elif pos == "K":
            proj, src = 0.33 * implied[team] + 0.7, "implied"
        elif pos == "DST":
            proj, src = max(1.5, 11 - 0.3 * implied[opp[team]]) + 1.5, "implied"
        else:
            avg = float(r.get("AvgPointsPerGame") or 0)
            if avg >= 2.0:
                proj, src = 0.7 * avg, "dk-avg"
        if proj is None or proj < 1.0 or name not in cpt:
            continue
        P[name] = dict(pos=pos, team=team, sal=int(r["Salary"]), csal=int(cpt[name]["Salary"]), proj=float(proj),
                       src=src, id=r["Name + ID"], cid=cpt[name]["Name + ID"])
    return P


def rho(A, B):
    same = A["team"] == B["team"]; pa, pb = A["pos"], B["pos"]; pair = {pa, pb}; rec = {"WR", "TE"}
    if same:
        if "QB" in pair and pair & rec: return 0.38
        if pair == {"QB", "RB"}: return 0.10
        if pa in rec and pb in rec: return -0.08
        if pair == {"RB"}: return -0.30
        if "RB" in pair and pair & rec: return -0.05
        if pair == {"K", "QB"}: return 0.15
        if "K" in pair: return 0.03
        if pair == {"DST", "RB"}: return 0.18
        if "DST" in pair: return 0.02
    else:
        if pair == {"QB"}: return 0.18
        if pair == {"DST", "QB"}: return -0.38
        if "DST" in pair and pair & rec: return -0.22
        if pair == {"DST", "RB"}: return -0.18
        if pair == {"DST", "K"}: return -0.20
        if pair == {"DST"}: return 0.10
        if "QB" in pair and pair & rec: return 0.10
        if pa in rec and pb in rec: return 0.06
    return 0.0


def simulate(P, names, S, rng):
    n = len(names)
    C = np.eye(n)
    for i, j in itertools.combinations(range(n), 2):
        C[i, j] = C[j, i] = rho(P[names[i]], P[names[j]])
    w, V = np.linalg.eigh(C)
    C = (V * np.clip(w, 1e-3, None)) @ V.T
    d = np.sqrt(np.diag(C)); C = C / d[:, None] / d[None, :]
    Z = rng.multivariate_normal(np.zeros(n), C, size=S)
    X = np.zeros((S, n), dtype=np.float32)
    for j, nm in enumerate(names):
        mu = P[nm]["proj"]; cv = CV[P[nm]["pos"]] * (1.0 if mu >= 8 else 1.0 + (8 - mu) * 0.08); k = 1 / cv ** 2
        g = np.sort(rng.gamma(k, mu / k, size=S))
        X[np.argsort(Z[:, j]), j] = g          # gamma marginal, copula ranks
        if P[nm]["pos"] == "DST":
            X[:, j] -= 1.0
    return X


# ------------------------------------------------------------------ full pipeline
def kicker_draws(mu, ref, S, rng, rho_=0.35):
    """Gamma kicker points whose ranks follow his team's QB draws with correlation ~rho_ (the engine has no kickers)."""
    cv = CV["K"]; k = 1 / cv ** 2
    g = np.sort(rng.gamma(k, mu / k, size=S)).astype(np.float32)
    if ref is None:
        return rng.permutation(g)
    r = (np.argsort(np.argsort(ref)) + 0.5) / len(ref)
    zr = np.sqrt(2) * _erfinv(2 * r - 1)
    z = rho_ * zr + np.sqrt(1 - rho_ ** 2) * rng.standard_normal(S)
    out = np.empty(S, np.float32); out[np.argsort(z)] = g
    return out


def _erfinv(y):
    # Giles' single-precision approximation; enough for ranks
    w = -np.log((1.0 - y) * (1.0 + y))
    w1 = w - 2.5; w2 = np.sqrt(np.maximum(w, 5.0)) - 3.0
    p1 = 2.81022636e-08
    for c in (3.43273939e-07, -3.5233877e-06, -4.39150654e-06, 0.00021858087, -0.00125372503, -0.00417768164, 0.246640727, 1.50140941):
        p1 = c + p1 * w1
    p2 = -0.000200214257
    for c in (0.000100950558, 0.00134934322, -0.00367342844, 0.00573950773, -0.0076224613, 0.00943887047, 1.00167406, 2.83297682):
        p2 = c + p2 * w2
    return np.where(w < 5.0, p1, p2) * y


def from_pipeline(rows, board, matrix, implied, overrides, props_w, S, rng):
    """The main pipeline's numbers for a Showdown: slate_board means + the simulate.py player x sim matrix (same game
    draws, so correlations come from the game engine), pulled toward props like the Sunday build (apply_props,
    apply_missing). Kickers are added from the implied team total, correlated with the team's QB."""
    import build_lineups as bl
    if matrix is None:
        raise SystemExit("the slate has no sim matrix: run simulate.py first")
    have_props = {r["site_player_id"] for r in board if r.get("props") is not None}
    n_p = bl.apply_props(board, matrix, props_w, ())
    books = {r["site_player_id"] for r in board if r.get("props") is not None and "odds" in (r.get("props_src") or [])}
    n_m = bl.apply_missing(board, matrix, books, bl.MISSING_DEFAULT, ()) if len(books) >= 10 else 0
    print(f"  pipeline: {len(board)} board rows, props on {len(have_props)} (pulled {n_p}), {len(books)} with sportsbook lines,"
          f" market-missing discount on {n_m}")
    byid = {str(r["site_player_id"]): r for r in board}
    flex = [r for r in rows if r["Roster Position"] == "FLEX"]
    cpt = {r["Name"]: r for r in rows if r["Roster Position"] == "CPT"}
    P, cols = {}, []
    lens = {len(v) for v in matrix.values()}
    S = min(S, min(lens)) if lens else S
    qb_draw = {}
    for r in flex:
        b = byid.get(str(r["ID"]))
        if not b or r["Name"] not in cpt or r["Position"] == "K":
            continue
        if bl.eff_status(b) in bl.OUT_STATUSES or (r.get("Status") or "").upper() in ("O", "OUT", "IR"):
            continue
        m = matrix.get(b["site_player_id"])
        if m is None or b["mean"] is None:
            continue
        x = np.asarray(m[:S], dtype=np.float32)
        mu = float(b["mean"])
        if r["Name"] in overrides:
            f = overrides[r["Name"]] / mu if mu > 0.5 else 1.0
            x, mu = x * np.float32(f), overrides[r["Name"]]
        if mu < 1.0:
            continue
        P[r["Name"]] = dict(pos=r["Position"], team=r["TeamAbbrev"], sal=int(r["Salary"]), csal=int(cpt[r["Name"]]["Salary"]),
                            proj=mu, src="pipeline" + ("+props" if b.get("props") is not None else ""),
                            id=r["Name + ID"], cid=cpt[r["Name"]]["Name + ID"])
        cols.append(x)
        if r["Position"] == "QB" and (r["TeamAbbrev"] not in qb_draw or mu > qb_draw[r["TeamAbbrev"]][0]):
            qb_draw[r["TeamAbbrev"]] = (mu, x)
    for r in flex:
        if r["Position"] != "K" or r["Name"] not in cpt or (r.get("Status") or "").upper() in ("O", "OUT", "IR"):
            continue
        mu = overrides.get(r["Name"], 0.33 * implied[r["TeamAbbrev"]] + 0.7)
        P[r["Name"]] = dict(pos="K", team=r["TeamAbbrev"], sal=int(r["Salary"]), csal=int(cpt[r["Name"]]["Salary"]),
                            proj=float(mu), src="implied", id=r["Name + ID"], cid=cpt[r["Name"]]["Name + ID"])
        cols.append(kicker_draws(mu, qb_draw.get(r["TeamAbbrev"], (0, None))[1], S, rng))
    names = list(P)
    X = np.stack(cols, axis=1)
    order = sorted(range(len(names)), key=lambda j: -P[names[j]]["proj"])
    return P, [names[j] for j in order], X[:, order]


# ------------------------------------------------------------------ lineups
def enumerate_lineups(P, names, min_sal):
    idx = {nm: i for i, nm in enumerate(names)}
    team = np.array([P[n]["team"] for n in names]); sal = np.array([P[n]["sal"] for n in names])
    csal = np.array([P[n]["csal"] for n in names]); mu = np.array([P[n]["proj"] for n in names])
    t0 = team[0]
    combos = np.array(list(itertools.combinations(range(len(names)), 5)), dtype=np.int16)
    fs = sal[combos].sum(1); fm = mu[combos].sum(1); fa = (team[combos] == t0).sum(1)
    out = []
    for c in range(len(names)):
        ok = ~(combos == c).any(1)
        tot = fs + csal[c]
        n_t0 = fa + (team[c] == t0)
        ok &= (tot <= CAP) & (tot >= min_sal) & (n_t0 >= 1) & (n_t0 <= 5)
        for k in np.nonzero(ok)[0]:
            out.append((c, k))
    L = np.array([(c,) + tuple(combos[k]) for c, k in out], dtype=np.int16)
    means = 1.5 * mu[L[:, 0]] + mu[L[:, 1:]].sum(1)
    sals = csal[L[:, 0]] + sal[L[:, 1:]].sum(1)
    return L, means, sals


def near_counts(X, L, frac=0.97, chunk=4000):
    """Per legal lineup: the number of sims in which it scores at least `frac` of that sim's best legal lineup."""
    best = np.full(X.shape[0], -1e9, np.float32)
    for a in range(0, len(L), chunk):
        best = np.maximum(best, scores(X, L[a:a + chunk]).max(1))
    out = np.zeros(len(L), np.int32)
    for a in range(0, len(L), chunk):
        out[a:a + chunk] = (scores(X, L[a:a + chunk]) >= frac * best[:, None]).sum(0)
    return out


def scores(X, L):
    return 1.5 * X[:, L[:, 0]] + X[:, L[:, 1]] + X[:, L[:, 2]] + X[:, L[:, 3]] + X[:, L[:, 4]] + X[:, L[:, 5]]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", type=int, default=int(os.environ["GROUP"]) if os.environ.get("GROUP", "").isdigit() else None)
    ap.add_argument("--sal-file")
    ap.add_argument("--kalshi-file")
    ap.add_argument("--date", default="", help="game date (ET), default (or empty) today")
    ap.add_argument("--spread", type=float, help="home spread, + = home favoured")
    ap.add_argument("--total", type=float)
    ap.add_argument("--set", action="append", default=[], help='"Name=points" projection override')
    ap.add_argument("--slate-key", help="use the full pipeline's board + sim matrix for this imported slate")
    ap.add_argument("--props", type=float, default=1.0, help="with --slate-key: props pull weight for propped players (PR 41: 1.0, same as the Sunday build)")
    ap.add_argument("--books", action="store_true", help="also use sportsbook props (Odds API, ~6 credits)")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--field", type=int, default=1111, help="contest size (entries)")
    ap.add_argument("--cash-pct", type=float, default=0.22, help="share of the field that cashes")
    ap.add_argument("--rank", choices=["cover", "ceiling", "near"], default="near",
                    help="cover = each pick adds the most simulated wins; ceiling = highest --ceil-q score first, copies break ties; "
                         "near = most sims in which the lineup scores within --near of that sim's best legal lineup (all legal "
                         "lineups are candidates, not only the --pool best by mean)")
    ap.add_argument("--near", type=float, default=0.97, help="--rank near: share of the sim's best legal score that counts")
    ap.add_argument("--ceil-q", type=float, default=0.99, help="ceiling percentile for --rank ceiling")
    ap.add_argument("--min-uniq", type=int, default=1, help="--rank ceiling: players that must differ from every earlier pick")
    ap.add_argument("--cpt-cap", type=int, default=1000, help="most lineups per captain (default: no limit)")
    ap.add_argument("--one-cpt-per-set", action="store_true",
                    help="--rank ceiling/near: at most one captain choice per set of six players (backtest R66-R69: more top-10s on "
                         "synthetic tune and hold, 12/7 median best finish 309th -> 81st, 12/3 unchanged)")
    ap.add_argument("--max-copies", type=float, default=1e9, help="skip lineups the field model expects more copies of (default: no cap; it underrates real dupes ~5-20x, TNF 12/10)")
    ap.add_argument("--temp", type=float, default=4.0, help="field softness (points)")
    ap.add_argument("--field-model", choices=["softmax", "trained"], default="trained",
                    help="the simulated field behind Win %%, Cash %%, Est. copies, the copies cap and copies tie-breaks. trained "
                         "(default) = jobs/field_model.py, LightGBM fitted to real Showdown fields; softmax = the old --temp field, "
                         "which puts 2-7x too few copies on popular lineups. With --rank near and no copies cap (the defaults) "
                         "the lineups picked are the same either way. Falls back to softmax if the model can't load.")
    ap.add_argument("--max-entries", type=int, default=150, help="the contest's max entries per user (a trained-field-model input)")
    ap.add_argument("--sims", type=int, default=10000)
    ap.add_argument("--pool", type=int, default=20000)
    ap.add_argument("--min-sal", type=int, default=44000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--script", choices=["", "fav", "dog", "close"], default="",
                    help="lean into one game script: keep only the sim draws where the favourite's offense outscores the "
                         "underdog's by the most (fav), the least (dog) or the middle (close), by offensive fantasy points. "
                         "Picks rank on those draws; the field keeps the full projection. Untested in backtests (12/11 rejected a script picker).")
    ap.add_argument("--script-q", type=float, default=0.4, help="--script: share of draws kept")
    ap.add_argument("--out", default="out/showdown")
    ap.add_argument("--actual", default="", help='diag: "Name=pts;Name=pts" real DK points, prints where they fell in the sim')
    ap.add_argument("--extra", default="", help="more flags as one string (the workflow's free-text input)")
    a = ap.parse_args(argv)
    if a.extra.strip():
        import shlex
        a = ap.parse_args((argv if argv is not None else sys.argv[1:]) + shlex.split(a.extra))
    if not (a.group or a.sal_file):
        ap.error("--group or --sal-file")
    date = dt.date.fromisoformat(a.date) if a.date else (dt.datetime.utcnow() - dt.timedelta(hours=5)).date()
    os.makedirs(a.out, exist_ok=True)
    rng = np.random.default_rng(a.seed)

    rows = load_salaries(a.group, a.sal_file)
    with open(os.path.join(a.out, "salaries.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    teams = sorted({r["TeamAbbrev"] for r in rows})
    gi = next((r.get("Game Info", "") for r in rows if "@" in (r.get("Game Info") or "")), "")   # post-lock: status text
    home = gi.split("@")[1].split()[0] if "@" in gi else teams[1]
    if a.spread is not None and a.total is not None:
        line = (home, a.spread, a.total)
    else:
        line = game_line(teams, date)
        if not line:
            raise SystemExit("no line in the games table: pass --spread and --total")
    home, spread, total = line
    away = [t for t in teams if t != home][0]
    implied = {home: (total + spread) / 2, away: (total - spread) / 2}
    print(f"{away} @ {home}  {home} {-spread:+g}, total {total:g}  implied {home} {implied[home]:.2f}, {away} {implied[away]:.2f}")

    overrides = {s.split("=")[0].strip(): float(s.split("=")[1]) for s in a.set}
    if a.slate_key:
        import build_lineups as bl
        from common import get_client
        _, board, _, _, matrix = bl.load_board(get_client(), a.slate_key, full=True)
        P, names, X = from_pipeline(rows, board, matrix, implied, overrides, a.props, a.sims, rng)
        mode = f"full pipeline (slate {a.slate_key}: odds, weather, props, project.py, simulate.py)"
    else:
        kal = load_kalshi(date, a.kalshi_file)
        with open(os.path.join(a.out, "kalshi.json"), "w") as f:
            json.dump(kal, f, indent=1)
        if a.books:
            kal = merge_books(kal, home, away)
        P = project(rows, kal, implied, overrides)
        n_k = sum(p["src"] in ("kalshi", "books", "books+kalshi") for p in P.values())
        if n_k < 6:
            raise SystemExit(f"only {n_k} players matched Kalshi/sportsbook markets for {date}: check --date or pass --kalshi-file")
        names = sorted(P, key=lambda n: -P[n]["proj"])
        X = simulate(P, names, a.sims, rng)
        mode = "quick (market lines + stand-alone copula; NOT the full pipeline)"
    print(f"mode: {mode}")
    for nm in names:
        p = P[nm]; print(f"  {nm:24} {p['pos']:3} {p['team']:3} ${p['sal']:>6} {p['proj']:5.1f}  {p['src']}")
    if a.script:
        tm = np.array([P[n]["team"] for n in names]); off = np.array([P[n]["pos"] not in ("DST",) for n in names])
        fav = home if spread > 0 else away; dog = away if fav == home else home
        d = X[:, (tm == fav) & off].sum(1) - X[:, (tm == dog) & off].sum(1)
        q = a.script_q
        lo, hi = {"fav": (1 - q, 1.0), "dog": (0.0, q), "close": (0.5 - q / 2, 0.5 + q / 2)}[a.script]
        cl, ch = np.quantile(d, [lo, hi])
        keep = (d >= cl) & (d <= ch)
        print(f"SCRIPT {a.script}: kept {keep.sum():,} of {len(d):,} draws ({fav} minus {dog} offensive pts {cl:.1f} to {ch:.1f})")
        X = X[keep]
    a.sims = X.shape[0]
    L, means, sals = enumerate_lineups(P, names, a.min_sal)
    print(f"{len(L):,} legal lineups")

    # field: softmax over every legal lineup, with an unspent-salary penalty
    logit = (means - means.max()) / a.temp - (CAP - sals) / 1000 * 0.25
    pf = np.exp(logit - logit.max()); pf /= pf.sum()
    rivals = a.field - 1
    copies_t = None
    try:
        import field_model
        pl = [dict(pos=P[n]["pos"], team=P[n]["team"], sal=P[n]["sal"], proj=P[n]["proj"]) for n in names]
        pf_t = field_model.lineup_pf(pl, L, means, sals, a.field, a.max_entries)
        copies_t = pf_t * rivals
        if a.field_model == "trained":
            pf = pf_t
    except Exception as e:  # lightgbm missing or a model file problem: the softmax field still works
        print(f"trained field model unavailable ({e}); using the softmax field")
        a.field_model = "softmax"
    copies = pf * rivals
    try:   # info only: each player's field ownership implied by the field model (captain and flex)
        cpo = np.bincount(L[:, 0], weights=pf, minlength=len(names))
        flo = np.zeros(len(names))
        for k in range(1, L.shape[1]):
            flo += np.bincount(L[:, k], weights=pf, minlength=len(names))
        with open(os.path.join(a.out, "ownership.csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(["name", "pos", "team", "salary", "proj", "cpt_own", "flex_own", "total_own"])
            for i in np.argsort(-(cpo + flo)):
                nm = names[i]; p = P[nm]
                w.writerow([nm, p["pos"], p["team"], p["sal"], round(p["proj"], 1), round(100 * cpo[i], 1), round(100 * flo[i], 1), round(100 * (cpo[i] + flo[i]), 1)])
                print(f"OWN {nm:24} {p['pos']:3} {p['team']:3} ${p['sal']:>6} proj {p['proj']:5.1f}  CPT {100 * cpo[i]:5.1f}%  FLEX {100 * flo[i]:5.1f}%  total {100 * (cpo[i] + flo[i]):5.1f}%")
    except Exception as e:  # noqa: BLE001
        print(f"ownership table skipped: {e}")
    fidx = rng.choice(len(L), size=rivals, p=pf)
    FS = scores(X, L[fidx])                                  # sims x rivals
    fmax = FS.max(1)
    cash_rank = max(1, int(round(a.cash_pct * a.field)))
    cash_line = np.partition(FS, rivals - cash_rank, axis=1)[:, rivals - cash_rank]   # rival at that rank

    if a.rank == "near":
        near = near_counts(X, L, a.near)
        order = np.lexsort((-means, -near))[: a.pool]
    else:
        order = np.argsort(-means)[: a.pool]
    CS = scores(X, L[order])                                 # sims x pool
    n_top = (FS == fmax[:, None]).sum(1)                     # rivals sharing the top score (duplicates)
    win = (CS > fmax[:, None]).astype(np.float32) + (CS == fmax[:, None]) / (n_top[:, None] + 1.0)   # tie = split
    cash = CS >= cash_line[:, None]
    ceil = np.quantile(CS, a.ceil_q, axis=0)

    if os.environ.get("SD_DIAG"):
        # captain diagnostics: who captains the sim-optimal lineup, field captain share, near97 mass and cap filtering by captain
        best = np.full(X.shape[0], -1e9, np.float32); arg = np.zeros(X.shape[0], int)
        for s0 in range(0, len(L), 4000):
            T = scores(X, L[s0:s0 + 4000]); m = T.max(1); u = m > best; best[u] = m[u]; arg[u] = s0 + T.argmax(1)[u]
        optc = Counter(L[arg, 0].tolist())
        nr = near if a.rank == "near" else np.zeros(len(L))
        for i, nm in enumerate(names):
            m = L[:, 0] == i
            if not m.any():
                continue
            top = order[:300]; tc = (L[top, 0] == i).sum()
            capped = ((L[order, 0] == i) & (copies[order] > a.max_copies)).sum()
            xs = X[:, i]
            print(f"DIAG {nm:22} mean {xs.mean():5.1f} p90 {np.quantile(xs,.9):5.1f} p99 {np.quantile(xs,.99):5.1f} | optimal-CPT {optc[i]/X.shape[0]:6.1%} "
                  f"| near97 mass as CPT {nr[m].sum()/max(1,nr.sum()):6.1%} | field CPT {pf[m].sum():6.1%} | in top300 {tc:3d} | pool cpt-lineups over cap {capped}/{(L[order,0]==i).sum()}")
    if os.environ.get("SD_DIAG"):
        # game-script diagnostics: team fantasy totals as a score proxy, conditional means by script
        tm = np.array([P[n]["team"] for n in names]); ps = np.array([P[n]["pos"] for n in names])
        off = ps != "DST"
        teams2 = sorted(set(tm))
        T = {t: X[:, (tm == t) & off].sum(1) for t in teams2}
        hm = home; aw = [t for t in teams2 if t != hm][0]
        d = T[aw] - T[hm]
        qs = np.quantile(d, [0.2, 0.4, 0.6, 0.8])
        bins = np.digitize(d, qs)
        print(f"SCRIPT bins by {aw} minus {hm} offensive fantasy pts, quintile cuts {np.round(qs,1)}")
        for nm in names[:17]:
            i = names.index(nm)
            ms = [X[bins == b, i].mean() for b in range(5)]
            c = {o: np.corrcoef(X[:, i], X[:, names.index(o)])[0, 1] for o in names[:6] if o != nm}
            print(f"SCRIPT {nm:22} " + " ".join(f"{m:5.1f}" for m in ms) + " | corr " + ", ".join(f"{k.split()[-1]} {v:+.2f}" for k, v in c.items()))
    if a.actual:
        act = {k.strip(): float(v) for k, v in (x.split("=") for x in a.actual.split(";") if "=" in x)}
        idx = [names.index(n) for n in act if n in names]
        av = np.array([act[names[i]] for i in idx])
        for i in idx:
            xs = X[:, i]; v = act[names[i]]
            print(f"ACT {names[i]:22} real {v:5.1f} sim mean {xs.mean():5.1f} p10 {np.quantile(xs,.1):5.1f} p90 {np.quantile(xs,.9):5.1f} pctile {(xs < v).mean() + .5 * (xs == v).mean():.2f}")
        tm = np.array([P[names[i]]["team"] for i in idx]); ps = np.array([P[names[i]]["pos"] for i in idx])
        for t in sorted(set(tm)):
            sel = (tm == t) & (ps != "DST") & (ps != "K")
            S = X[:, np.array(idx)[sel]].sum(1); A = av[sel].sum()
            print(f"ACT team {t} skill+QB real {A:.1f} sim mean {S.mean():.1f} pctile {(S < A).mean():.2f}")
        Xa = X[:, idx]
        close = np.zeros(X.shape[0], bool); rough = np.ones(X.shape[0], bool); ok = np.ones(X.shape[0], bool)
        for t in sorted(set(tm)):
            sel = (tm == t) & (ps != "DST") & (ps != "K")
            S = Xa[:, sel].sum(1); A = av[sel].sum(); e = np.abs(S - A) / max(A, 1)
            ok &= e <= .15; rough &= e <= .30
        print(f"ACT runs with both teams' skill totals within 15%: {ok.mean():.1%}, within 30%: {rough.mean():.1%}")
        key = np.argsort(-Xa.mean(0))[:8]
        w = (np.abs(Xa[:, key] - av[key]) <= np.maximum(5, .25 * av[key])).sum(1)
        print(f"ACT top-8 players within 25%/5pts: >=6 of 8 {(w >= 6).mean():.1%}, >=7 {(w >= 7).mean():.1%}, all 8 {(w == 8).mean():.1%}")
        # real optimal lineup and where it ranked in our pool / near counts
        real = 1.5 * av[:, None]
        print("ACT done")
    picks, cpt_n = [], Counter()
    if a.rank in ("ceiling", "near"):
        # ceiling: highest potential outcome first (the lineup's --ceil-q score in the sim); field copies only break ties.
        # near: order already sorted by near-optimal count (mean breaks ties)
        sets, six = [], set()
        seq = np.lexsort((copies[order], -np.round(ceil, 1))) if a.rank == "ceiling" else range(len(order))
        for j in seq:
            if len(picks) >= a.n:
                break
            c = L[order[j], 0]
            if cpt_n[c] >= a.cpt_cap or copies[order[j]] > a.max_copies:
                continue
            sj = set(L[order[j], 1:].tolist()) | {(-1, int(c))}
            if any(len(sj - sk) < a.min_uniq for sk in sets):
                continue
            s6 = frozenset(int(x) for x in L[order[j]])
            if a.one_cpt_per_set and s6 in six:
                continue
            picks.append(int(j)); sets.append(sj); six.add(s6); cpt_n[c] += 1
    else:
        covered = np.zeros(a.sims, bool)
        for _ in range(a.n):
            gain = ((win > 0) & ~covered[:, None]).sum(0).astype(float) + 1e-3 * win.mean(0)
            for j in range(len(order)):
                c = L[order[j], 0]
                if j in picks or cpt_n[c] >= a.cpt_cap or copies[order[j]] > a.max_copies:
                    gain[j] = -1
            j = int(np.argmax(gain))
            if gain[j] < 0:
                break
            picks.append(j); covered |= win[:, j] > 0; cpt_n[L[order[j], 0]] += 1

    out, md = [], []
    md.append(f"# Showdown {away} @ {home} ({date}), field {a.field:,}, cash line top {a.cash_pct:.0%}\n")
    md.append(f"Line: {home} {-spread:+g}, total {total:g}. Sims {a.sims:,}. Projections: {mode}. Lineups in pick order.\n")
    tcol = copies_t is not None and a.field_model == "softmax"
    md.append(f"| # | CPT | FLEX | Salary | Mean | p{round(a.ceil_q * 100)} | Win % | Cash % | Est. copies |" + (" Copies (trained) |" if tcol else ""))
    md.append("|---|---|---|---|---|---|---|---|---|" + ("---|" if tcol else ""))
    for r, j in enumerate(picks, 1):
        li = L[order[j]]; nm = [names[i] for i in li]
        wr, cr = float(win[:, j].mean()), float(cash[:, j].mean())
        out.append(dict(rank=r, cpt=nm[0], flex=nm[1:], salary=int(sals[order[j]]), mean=round(float(means[order[j]]), 1),
                        win=wr, cash=cr, copies=round(float(copies[order[j]]), 2), ceiling=round(float(ceil[j]), 1),
                        copies_trained=None if copies_t is None else round(float(copies_t[order[j]]), 1),
                        ids=[P[nm[0]]["cid"]] + [P[x]["id"] for x in nm[1:]]))
        md.append(f"| {r} | {nm[0]} | {', '.join(nm[1:])} | ${int(sals[order[j]]):,} | {means[order[j]]:.1f} | {ceil[j]:.1f} | "
                  f"{wr:.2%} | {cr:.1%} | {copies[order[j]]:.1f} |" + (f" {copies_t[order[j]]:.0f} |" if tcol else ""))
    set_win = float(win[:, picks].max(1).mean()) if picks else 0.0
    md.append(f"\nChance one of these {len(picks)} wins (ties split): {set_win:.2%} (one random entry: {1 / a.field:.2%}).")
    md.append(f"Field model: {a.field_model}. Field and correlations are models, not fitted to this contest; treat rates as rough.")
    if tcol:
        md.append("Copies (trained): jobs/field_model.py, fitted to real Showdown fields. On TNF 12/10 it put our 32 lineups at 3,372 copies"
                  " vs 5,934 real (the softmax column said 509), so read it as a floor. Win % still uses the softmax field.")
    elif a.field_model == "trained":
        md.append("Win %, Cash % and Est. copies use the trained field (jobs/field_model.py, fitted to real Showdown fields). On 22 real "
                  "2026 fields of 20K+ its expected copies were within about 10% of real from 1 to 300 copies; the old softmax field "
                  "was 2-7x too low there.")
    with open(os.path.join(a.out, "lineups.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    with open(os.path.join(a.out, "dk_upload.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["CPT", "FLEX", "FLEX", "FLEX", "FLEX", "FLEX"])
        for o in out:
            w.writerow(o["ids"])
    with open(os.path.join(a.out, "players.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["name", "pos", "team", "salary", "cpt_salary", "proj", "source"])
        for nm in names:
            p = P[nm]; w.writerow([nm, p["pos"], p["team"], p["sal"], p["csal"], round(p["proj"], 2), p["src"]])
    with open(os.path.join(a.out, "build.json"), "w") as f:
        json.dump(dict(date=str(date), group=a.group, mode=mode, line=dict(home=home, spread=spread, total=total), field=a.field,
                       args=vars(a), lineups=out, set_win=set_win), f, indent=1)
    try:   # info only: the sim draws behind this build, so backtests/showdown/shadow_salary.py can re-rank it after the game
        import gzip
        with gzip.open(os.path.join(a.out, "X.npy.gz"), "wb") as f:
            np.save(f, np.asarray(X, np.float32))
    except Exception as e:
        print(f"sim draws not saved: {e}")
    print("\n".join(md))
    return out


if __name__ == "__main__":
    main()
