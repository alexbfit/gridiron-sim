"""NBA late-news watcher + small-slate lobby scanner (info-only: it never changes the lineups file).

    python jobs/sports/nba_news.py watch [--date YYYY-MM-DD] [--group ID]   # re-pull DK statuses, diff, alert, suggest swaps
    python jobs/sports/nba_news.py lobby [--date YYYY-MM-DD]                # list tonight's Classic slates + GPP rooms

watch
  When DK is unreachable (403), it re-reads the morning DKSalaries file and takes statuses from ESPN's injuries feed
  (events marked [ESPN]). Re-downloads the slate's DraftKings salary CSV (its Status / Starting columns carry DK's injury tags: O, OUT, Q, GTD, D)
  and compares it with the last snapshot in data/sports/nba/<date>/news_state.json. Every change is appended to news.md.
  When a player in our lineups (lineups.csv) turns Out, it lists the affected lineups and suggests a late swap for each
  slot that is still unlocked: the best eligible player whose game has not started, within the salary freed up, ranked by
  re-projected points. Re-projection uses the tested minutes model sports.nba_redistribute (Q537) when it is installed
  and projections.csv carries a minutes column; otherwise Out players just drop to 0 (the old positional-share
  placeholder was worse than no change on held-out absences, so it is off by default). The swap rule is not backtested yet: suggestions are for a human to accept, nothing is entered.
lobby
  Lists the date's NBA Classic draft groups with their game counts and GPP rooms (fee, size, max entries, entries so far),
  flags slates of <= 4 games (where the NBA backtests found our edge: ledger-nba N17/N24) and writes lobby.md.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ET = ZoneInfo("America/New_York")
ROOT = Path(__file__).resolve().parents[2]
OUT_TAGS = {"O", "OUT", "INJ", "SUSP"}
WARN_TAGS = {"Q", "GTD", "D", "DTD", "P"}
SLOTS = ["PG", "SG", "SF", "PF", "C", "G", "F", "UTIL"]
SMALL_GAMES = 4
GROUP = {"PG": "G", "SG": "G", "SF": "F", "PF": "F", "C": "C"}


# ---------- parsing ----------
def parse_dk_csv(text: str) -> dict[str, dict]:
    """DK salary CSV -> {id: {name, team, salary, roster, game, lock, status, starting}}."""
    out = {}
    for r in csv.DictReader(io.StringIO(text.lstrip("\ufeff"))):
        pid = (r.get("ID") or "").strip()
        if not pid:
            continue
        info = r.get("Game Info") or ""
        m = re.search(r"(\w+@\w+)\s+(\d\d/\d\d/\d{4})\s+(\d\d:\d\d[AP]M)", info)
        lock = None
        if m:
            lock = dt.datetime.strptime(f"{m.group(2)} {m.group(3)}", "%m/%d/%Y %I:%M%p").replace(tzinfo=ET).isoformat()
        out[pid] = dict(name=(r.get("Name") or "").strip(), team=(r.get("TeamAbbrev") or "").strip(), salary=int(r.get("Salary") or 0),
                        roster=(r.get("Roster Position") or "").split("/"), pos=(r.get("Position") or "").split("/"),
                        game=m.group(1) if m else "", lock=lock, status=(r.get("Status") or "").strip().upper(),
                        starting=(r.get("Starting") or "").strip())
    return out


def diff_status(old: dict[str, dict], new: dict[str, dict]) -> list[dict]:
    """Status / starting changes between two snapshots (players new to the file count as a change from '')."""
    ev = []
    for pid, p in new.items():
        o = old.get(pid, {})
        for k in ("status", "starting"):
            if (o.get(k) or "") != (p.get(k) or ""):
                ev.append(dict(id=pid, name=p["name"], team=p["team"], field=k, old=o.get(k) or "", new=p.get(k) or ""))
    return ev


# ---------- ESPN injuries fallback (Q645: DK 403'd every watcher run on 12/15 evening, so no ruling was seen) ----------
ESPN_INJ = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/injuries"
ESPN_TAG = {"OUT": "OUT", "DOUBTFUL": "D", "QUESTIONABLE": "Q", "DAY-TO-DAY": "GTD", "PROBABLE": "P"}


def _nm(s: str) -> str:
    return re.sub(r"[^a-z ]", "", re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", (s or "").lower())).strip()


def espn_statuses(text: str | None = None) -> dict[str, str]:
    """{normalized name: DK-style tag} from ESPN's NBA injuries feed (reachable from Actions when DK is not)."""
    if text is None:
        import urllib.request
        with urllib.request.urlopen(ESPN_INJ, timeout=30) as r:
            text = r.read().decode("utf-8")
    out = {}
    for team in json.loads(text).get("injuries", []):
        for i in team.get("injuries", []):
            tag = ESPN_TAG.get((i.get("status") or "").strip().upper())
            name = (i.get("athlete") or {}).get("displayName")
            if tag and name:
                out[_nm(name)] = tag
    return out


def _canon(tag: str) -> str:
    t = (tag or "").upper()
    return "OUT" if t in OUT_TAGS else ("Q" if t in ("Q", "GTD", "DTD") else t)


def overlay_espn(base: dict[str, dict], old: dict[str, dict], espn: dict[str, str]) -> dict[str, dict]:
    """The morning DK salary rows with ESPN's current tags. A tag in the same class as the last DK snapshot keeps the
    DK spelling (O vs OUT, GTD vs Q) and 'starting' carries over, so the fallback only logs real changes."""
    out = {}
    for pid, p in base.items():
        q = dict(p); prev = old.get(pid, {})
        tag = espn.get(_nm(p["name"]), "")
        if prev and _canon(prev.get("status")) == _canon(tag):
            tag = prev.get("status") or ""
        q["status"] = tag
        q["starting"] = prev.get("starting") or p.get("starting") or ""
        out[pid] = q
    return out


def is_out(p: dict) -> bool:
    return (p.get("status") or "").upper() in OUT_TAGS


# ---------- chance of playing (Q546: official injury status x hours to tip, 2021-23 reports joined to ESPN box) ----------
# Q629 (12/16): the at-tip Q/D levels are refit on N40 (official reports 2024-26, status = last report before slate lock, joined
# to box scores by name): Questionable at lock played 62.9% / 61.3% (n 526 / 398), Doubtful 2% (n 101). Was Q .78, D .14.
PPLAY = {  # status: (at tip <= 30 min, 9h+ out); linear in between.
    "P": (0.95, 0.92), "Q": (0.62, 0.80), "GTD": (0.62, 0.80), "DTD": (0.62, 0.80), "D": (0.03, 0.40), "O": (0.04, 0.26), "OUT": (0.04, 0.26),
}


def p_play(status: str, hours_to_tip: float | None) -> float | None:
    """P(plays) for a DK status tag, or None for no tag / unknown tag."""
    v = PPLAY.get((status or "").upper())
    if not v:
        return None
    if hours_to_tip is None:
        return v[1]
    w = min(max((hours_to_tip - 0.5) / 8.5, 0.0), 1.0)
    return round(v[0] + w * (v[1] - v[0]), 2)


# ---------- re-projection (placeholder for Q537) ----------
def redistribute(players: dict[str, dict], proj: dict[str, float], out_ids: set[str], share: float = 0.0,
                 minutes: dict[str, float] | None = None) -> dict[str, float]:
    """New projections: Out players -> 0; `share` of each Out player's projection goes to active teammates in proportion to
    their projection, with double weight for the same position group (G / F / C). That placeholder lost to no change on
    held-out absences, so share defaults to 0. With per-player minutes and sports.nba_redistribute available, the tested
    minutes model is used instead."""
    if minutes and any(v > 0 for v in minutes.values()):   # blank minutes column (download failed) -> no model
        try:
            from sports.nba_redistribute import redistribute as model
        except ImportError:
            model = None
        if model:
            rows = [dict(id=pid, team=p["team"], pos="/".join(p["pos"]), minutes=minutes.get(pid, 0.0), proj=proj.get(pid, 0.0))
                    for pid, p in players.items()]
            res = model(rows, set(out_ids))
            return {pid: float(res[pid][1]) if pid in res else proj.get(pid, 0.0) for pid in players}
    new = {pid: (0.0 if pid in out_ids else proj.get(pid, 0.0)) for pid in players}
    for oid in out_ids:
        op = players.get(oid)
        if not op or proj.get(oid, 0.0) <= 0:
            continue
        og = {GROUP.get(x) for x in op["pos"]}
        mates = [pid for pid, p in players.items() if p["team"] == op["team"] and pid not in out_ids and proj.get(pid, 0) > 0]
        w = {pid: proj[pid] * (2.0 if og & {GROUP.get(x) for x in players[pid]["pos"]} else 1.0) for pid in mates}
        tot = sum(w.values())
        for pid, x in w.items():
            new[pid] += share * proj[oid] * x / tot
    return new


# ---------- swaps ----------
def suggest_swaps(lineups: list[list[str]], players: dict[str, dict], proj: dict[str, float], now: dt.datetime,
                  cap: int = 50000) -> list[dict]:
    """For each lineup slot holding an Out player whose game has not locked: best unlocked, eligible, non-Out replacement
    not already in the lineup and within the salary left, by projection."""
    out = []
    def locked(pid):
        lk = players.get(pid, {}).get("lock")
        return bool(lk) and dt.datetime.fromisoformat(lk) <= now
    for li, L in enumerate(lineups):
        for si, pid in enumerate(L):
            p = players.get(pid)
            if not p or not is_out(p):
                continue
            if locked(pid):
                out.append(dict(lineup=li + 1, slot=SLOTS[si], out=p["name"], into=None, note="game already locked"))
                continue
            used = sum(players[x]["salary"] for x in L if x in players)
            room = cap - used + p["salary"]
            cands = [(proj.get(q, 0.0), q) for q, c in players.items()
                     if q not in L and not is_out(c) and not locked(q) and SLOTS[si] in c["roster"] and c["salary"] <= room]
            if not cands:
                out.append(dict(lineup=li + 1, slot=SLOTS[si], out=p["name"], into=None, note="no eligible replacement"))
                continue
            gain, q = max(cands)
            out.append(dict(lineup=li + 1, slot=SLOTS[si], out=p["name"], into=players[q]["name"], into_id=q,
                            proj=round(gain, 1), salary=players[q]["salary"], note=""))
    return out


# ---------- lobby ----------
def summarize_lobby(data: dict, day: dt.date, small: int = SMALL_GAMES) -> list[dict]:
    """NBA Classic draft groups starting on `day` (ET) with their GPP rooms."""
    from fetch_dk_salaries import list_groups
    from sports.fetch_dk import classic_type_id
    classic = classic_type_id("NBA", data)
    groups = [g for g in list_groups("NBA", data) if g["contest_type"] == classic and g["start"] and g["start"].astimezone(ET).date() == day]
    skip = re.compile(r"satellite|qualifier|double up|50/50|head to head|triple up|quintuple|ticket", re.I)
    out = []
    for g in sorted(groups, key=lambda g: (g["games"], g["start"])):
        rooms = []
        for c in data.get("Contests", []):
            a = c.get("attr") or {}
            if c.get("dg") != g["id"] or a.get("IsDoubleUp") or a.get("IsFiftyfifty") or a.get("IsH2h") or skip.search(c.get("n", "")):
                continue
            if (c.get("a") or 0) <= 0 or (c.get("m") or 0) < 20:
                continue
            mec = c.get("mec") or 0
            kind = "SE" if mec == 1 else "small" if mec <= 5 else "20-max" if mec <= 20 else "MME"
            rooms.append(dict(name=c.get("n", "").strip(), fee=c.get("a"), size=c.get("m"), max_entries=mec, entered=c.get("nt"), kind=kind, id=c.get("id")))
        rooms.sort(key=lambda r: (r["fee"], -r["size"]))
        out.append(dict(group=g["id"], games=g["games"], start=g["start"].isoformat(), suffix=g["suffix"], small=g["games"] <= small, rooms=rooms))
    return out


def room_tag(small: bool, kind: str) -> str:
    """Backtest verdict for a room (ledger-nba N24/N32, hold-out 2025-27)."""
    if not small:
        return "-"
    # N45 (12/16, leak-free with noise): SE and 2-5-max rooms carry the edge on small slates; 20-max at or below the field
    return {"MME": "TARGET", "small": "TARGET", "20-max": "weak (at/below field)", "SE": "TARGET"}.get(kind, "-")


def lobby_md(day: dt.date, groups: list[dict]) -> str:
    lines = [f"# NBA lobby {day} (pulled {dt.datetime.now(ET):%I:%M %p ET})", "",
             f"Backtests (ledger-nba N17/N24): our edge is on slates of <= {SMALL_GAMES} games; 8+ game slates lost in every room.",
             f"Top-end odds per $ (N32, hold-out): on <= {SMALL_GAMES}-game slates, MME and small (<= 5 max) rooms give the most $5K+ hits per fee; 6-20-max rooms were a lottery. N45 (leak-free): SE and 2-5-max rooms are the best top-1% rooms (~3x field); see rooms.md.", ""]
    if not any(g["small"] for g in groups):
        lines += [f"**No Classic slate with <= {SMALL_GAMES} games today.**", ""]
    for g in groups:
        tag = "SMALL - play" if g["small"] else ("8+ games - skip" if g["games"] >= 8 else "5-7 games")
        lines += [f"## group {g['group']}: {g['games']} games {g['suffix']} - starts {dt.datetime.fromisoformat(g['start']):%I:%M %p ET} - {tag}", ""]
        if g["rooms"]:
            lines += ["| fee | room | size | max | entered | backtest | name |", "|---|---|---|---|---|---|---|"]
            rooms = sorted(g["rooms"], key=lambda r: room_tag(g["small"], r["kind"]) != "TARGET")
            lines += [f"| ${r['fee']:g} | {r['kind']} | {r['size']:,} | {r['max_entries']} | {r['entered'] or 0:,} | {room_tag(g['small'], r['kind'])} | {r['name']} |" for r in rooms[:25]]
        else:
            lines.append("(no GPP rooms posted)")
        lines.append("")
    return "\n".join(lines)


# ---------- commands ----------
def read_proj(folder: Path, players: dict[str, dict], col: str = "proj") -> dict[str, float]:
    f = folder / "projections.csv"
    if not f.exists():
        return {}
    rows = list(csv.DictReader(open(f, encoding="utf-8")))
    if rows and col not in rows[0]:
        return {}
    by_name = {(r["name"] or "").strip().lower(): float(r.get(col) or 0) for r in rows}
    return {pid: by_name.get(p["name"].lower(), 0.0) for pid, p in players.items()}


def read_lineups(folder: Path) -> list[list[str]]:
    f = folder / "lineups.csv"
    if not f.exists():
        return []
    rows = list(csv.reader(open(f, encoding="utf-8")))
    return [r[:8] for r in rows[1:] if len(r) >= 8]


def cmd_watch(a, now: dt.datetime | None = None, csv_text: str | None = None) -> dict:
    now = now or dt.datetime.now(ET)
    day = dt.date.fromisoformat(a.date) if a.date else now.date()
    folder = Path(a.out_dir) if a.out_dir else ROOT / "data" / "sports" / "nba" / day.isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    state_f = folder / "news_state.json"
    state = json.loads(state_f.read_text()) if state_f.exists() else {}
    source = "dk"
    if csv_text is None:
        try:
            from fetch_dk_salaries import CSV, fetch, lobby, list_groups
            from sports.fetch_dk import classic_type_id, pick_main
            group = a.group or state.get("group")
            classic = state.get("ct") if group else None       # known slate: skip the lobby call (DK 403s it most)
            data = None
            if not classic:
                data = lobby("NBA")
                classic = classic_type_id("NBA", data)
            if not group:
                g = pick_main(list_groups("NBA", data), day, classic, "NBA")
                if not g:
                    print(f"no NBA Classic slate on {day}")
                    return {}
                group = g["id"]
            csv_text = fetch(CSV.format(ct=classic, dg=group)).decode("utf-8-sig")
            state["group"] = group
            state["ct"] = classic
        except Exception as e:  # noqa: BLE001  DK 403 / outage: fall back to the morning salary file + ESPN injuries
            base_f = sorted(folder.glob("DKSalaries_NBA_*.csv"))
            if not base_f:
                raise
            print(f"DK unreachable ({e}); using {base_f[-1].name} + ESPN injuries")
            csv_text = base_f[-1].read_text(encoding="utf-8-sig")
            source = "espn"
    old = state.get("players", {})
    players = parse_dk_csv(csv_text)
    if source == "espn":
        players = overlay_espn(players, old, espn_statuses(a.espn_file.read_text() if getattr(a, "espn_file", None) else None))
    events = diff_status(old, players) if old else []
    proj = read_proj(folder, players)
    outs = {pid for pid, p in players.items() if is_out(p)}
    new_proj = redistribute(players, proj, outs, minutes=read_proj(folder, players, "minutes")) if outs else proj
    lineups = read_lineups(folder)
    swaps = suggest_swaps(lineups, players, new_proj, now) if lineups else []
    log = []
    if not old:
        log.append(f"- {now:%I:%M %p} first snapshot: {len(players)} players, {len(outs)} Out, "
                   f"{sum(1 for p in players.values() if p['status'] in WARN_TAGS)} questionable")
    for e in events:
        mark = " **OUT**" if e["field"] == "status" and e["new"] in OUT_TAGS else ""
        pp = ""
        if e["field"] == "status":
            lk = players[e["id"]].get("lock")
            hrs = (dt.datetime.fromisoformat(lk) - now).total_seconds() / 3600 if lk else None
            v = p_play(e["new"], hrs)
            if v is not None:
                pp = f" (P(play) ~{v:.2f})"
        src = " [ESPN]" if source == "espn" else ""
        log.append(f"- {now:%I:%M %p} {e['name']} ({e['team']}) {e['field']}: '{e['old']}' -> '{e['new']}'{mark}{pp}{src}")
    new_out = {e["id"] for e in events if e["field"] == "status" and e["new"] in OUT_TAGS}
    if new_out:
        for pid in new_out:
            p = players[pid]
            bumps = sorted(((new_proj[q] - proj.get(q, 0), q) for q in players if players[q]["team"] == p["team"] and q != pid), reverse=True)[:4]
            if bumps and bumps[0][0] > 0:
                log.append("  - re-projection: " + ", ".join(f"{players[q]['name']} +{d:.1f}" for d, q in bumps if d > 0))
    if swaps:
        log.append(f"  - lineups holding an Out player: {len({s['lineup'] for s in swaps})} of {len(lineups)}")
        for s in swaps:
            log.append(f"    - lineup {s['lineup']} {s['slot']}: {s['out']} -> " + (f"{s['into']} (${s['salary']}, proj {s['proj']})" if s["into"] else s["note"]))
    new_out_names = {players[pid]["name"] for pid in new_out}
    hit = [x for x in swaps if x["out"] in new_out_names]
    if hit:                                            # phone alert: only on NEW Out news that hits our lineups
        try:
            from notify import send
            send(f"NBA Out: {', '.join(sorted({x['out'] for x in hit}))} in {len({x['lineup'] for x in hit})} of our lineups",
                 "\n".join(f"lineup {x['lineup']} {x['slot']}: {x['out']} -> " + (f"{x['into']} (${x['salary']}, proj {x['proj']})" if x["into"] else x["note"])
                           for x in hit) + "\nSuggested swaps only; swap on DraftKings before lock.", 5, tags="basketball,rotating_light")
        except Exception as e:                         # noqa: BLE001
            print(f"phone alert skipped: {e}", file=sys.stderr)
    md = folder / "news.md"
    head = "" if md.exists() else f"# NBA late news {day}\n\nDK status changes for our slate (info-only; swaps are suggestions, untested).\n\n"
    if log:
        with open(md, "a", encoding="utf-8") as f:
            f.write(head + "\n".join(log) + "\n")
        print("\n".join(log))
    else:
        print(f"{now:%I:%M %p} no changes ({len(outs)} Out)")
    state["players"] = {pid: dict(name=p["name"], team=p["team"], status=p["status"], starting=p["starting"]) for pid, p in players.items()}
    state["checked"] = now.isoformat()
    state["source"] = source
    state_f.write_text(json.dumps(state, indent=0))
    if swaps:
        with open(folder / "swaps.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["lineup", "slot", "out", "into", "into_id", "salary", "proj", "note"], extrasaction="ignore")
            w.writeheader(); w.writerows(swaps)
    return dict(events=events, swaps=swaps, outs=outs, source=source)


def cmd_lobby(a, data: dict | None = None) -> list[dict]:
    day = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(ET).date()
    live = data is None
    if data is None:
        from fetch_dk_salaries import lobby
        data = lobby("NBA")
    groups = summarize_lobby(data, day)
    folder = Path(a.out_dir) if a.out_dir else ROOT / "data" / "sports" / "nba" / day.isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    text = lobby_md(day, groups)
    (folder / "lobby.md").write_text(text, encoding="utf-8")
    print(text)
    try:  # Q649: few-entry rooms (SE / 2-5-max) on small Classic slates + Showdown games -> rooms.md, same lobby pull
        from sports import nba_rooms
        nba_rooms.write(data, day, folder, prizes=live)
    except Exception as e:  # noqa: BLE001 - info only
        print(f"rooms.md skipped: {e}", file=sys.stderr)
    return groups


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["watch", "lobby"])
    ap.add_argument("--date")
    ap.add_argument("--group", type=int)
    ap.add_argument("--out-dir")
    a = ap.parse_args(argv)
    (cmd_watch if a.cmd == "watch" else cmd_lobby)(a)


if __name__ == "__main__":
    main()
