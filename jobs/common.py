"""Shared helpers for gridiron-sim jobs: Supabase access, name/team normalisation."""
from __future__ import annotations

import os
import re
import sys
import unicodedata

# DK / FD abbreviations -> nflverse abbreviations
TEAM_ALIASES = {
    "LAR": "LA", "JAC": "JAX", "WSH": "WAS", "OAK": "LV", "SD": "LAC", "STL": "LA",
    "GNB": "GB", "KAN": "KC", "NWE": "NE", "NOR": "NO", "SFO": "SF", "TAM": "TB",
}

DST_NAMES = {
    "ARI": "Cardinals", "ATL": "Falcons", "BAL": "Ravens", "BUF": "Bills", "CAR": "Panthers",
    "CHI": "Bears", "CIN": "Bengals", "CLE": "Browns", "DAL": "Cowboys", "DEN": "Broncos",
    "DET": "Lions", "GB": "Packers", "HOU": "Texans", "IND": "Colts", "JAX": "Jaguars",
    "KC": "Chiefs", "LA": "Rams", "LAC": "Chargers", "LV": "Raiders", "MIA": "Dolphins",
    "MIN": "Vikings", "NE": "Patriots", "NO": "Saints", "NYG": "Giants", "NYJ": "Jets",
    "PHI": "Eagles", "PIT": "Steelers", "SEA": "Seahawks", "SF": "49ers", "TB": "Buccaneers",
    "TEN": "Titans", "WAS": "Commanders",
}

_SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "v"}


def norm_team(t: str | None) -> str | None:
    if not t:
        return t
    t = t.strip().upper()
    return TEAM_ALIASES.get(t, t)


def norm_name(name: str) -> str:
    """'Kenneth Walker III' -> 'kenneth walker'; 'D.J. Moore' -> 'dj moore'."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    s = s.lower().replace("'", "").replace(".", "").replace("-", " ")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    parts = [p for p in s.split() if p and p not in _SUFFIXES]
    return " ".join(parts)


def name_key(name: str) -> str:
    """Even looser: first initial + last name ('k walker')."""
    parts = norm_name(name).split()
    if len(parts) < 2:
        return " ".join(parts)
    return parts[0][0] + " " + parts[-1]


TASK_KEY_FILE = "/mnt/project-files/.keys/gs_task_key"


def task_key():
    """Private key for the save RPCs (save_lineups / save_news / log_task_run) when calling with the public key
    (supabase/pending/023_task_gate.sql). From GS_TASK_KEY, else the file GS_TASK_KEY_FILE (default: the project's
    shared key file, which every Claude task session mounts). None if there is none."""
    k = (os.environ.get("GS_TASK_KEY") or "").strip()
    if k:
        return k
    try:
        with open(os.environ.get("GS_TASK_KEY_FILE") or TASK_KEY_FILE) as f:
            return f.read().strip() or None
    except OSError:
        return None


def get_client(need_write: bool = False):
    """Supabase client. Uses the service-role key when present, else the anon key
    (reads only, plus the save RPCs when the task key is available). Exits if a write is needed and no
    service key is set."""
    from supabase import create_client

    url = os.environ.get("SUPABASE_URL")
    service = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    key = service or os.environ.get("SUPABASE_ANON_KEY")
    if not url or not key:
        print("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY (or SUPABASE_ANON_KEY for reads)", file=sys.stderr)
        sys.exit(1)
    if need_write and not service:
        print("SUPABASE_SERVICE_ROLE_KEY is required to write", file=sys.stderr)
        sys.exit(1)
    tk = None if service else task_key()
    if tk:
        from supabase.lib import client_options as _co
        # supabase-py >= 2.9 splits the options class: the sync client needs SyncClientOptions
        opts = getattr(_co, "SyncClientOptions", None) or _co.ClientOptions
        return create_client(url, key, options=opts(headers={"x-task-key": tk}))
    return create_client(url, key)


FETCH_TRIES, FETCH_WAIT = 3, 2.0


def _sleep(sec):
    import time
    time.sleep(sec)


def fetch_all(query, order: str | list[str] = "id", page: int = 1000) -> list[dict]:
    """Page through a PostgREST query (default cap is 1000 rows).
    `order` MUST make row order deterministic (primary key columns) — without it
    PostgREST returns overlapping pages and rows go missing."""
    for col in ([order] if isinstance(order, str) else order):
        query = query.order(col)
    out, start = [], 0
    while True:
        for attempt in range(FETCH_TRIES):
            try:
                res = query.range(start, start + page - 1).execute()
                break
            except Exception as e:       # statement timeout (8 s on the API role), 5xx, dropped connection
                if attempt == FETCH_TRIES - 1:
                    raise
                print(f"  read failed ({str(e)[:120]}), retry {attempt + 1}/{FETCH_TRIES - 1}", file=sys.stderr)
                _sleep(FETCH_WAIT * (attempt + 1))
        rows = res.data or []
        out.extend(rows)
        if len(rows) < page:
            return out
        start += page


def chunked(seq, n=500):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def slate_started(client, slate) -> bool:
    """True once the first not-yet-played game on the slate has kicked off (ET), or all games are final.
    Games earlier than the first unplayed one (a stray TNF in game_ids) are ignored."""
    import datetime as _dt
    from zoneinfo import ZoneInfo
    ids = slate.get("game_ids") or []
    if not ids:
        return False
    games = fetch_all(client.table("games").select("game_id,gameday,gametime,home_score").in_("game_id", ids), order="game_id")
    unplayed = [g for g in games if g["home_score"] is None and g["gameday"]]
    if not unplayed:
        return True
    first = min(g["gameday"] for g in unplayed)
    now = _dt.datetime.now(ZoneInfo("America/New_York"))
    today, hhmm = now.date().isoformat(), now.strftime("%H:%M")
    for g in games:
        if not g["gameday"] or g["gameday"] < first:
            continue
        if g["home_score"] is not None or g["gameday"] < today or (g["gameday"] == today and (g["gametime"] or "13:00") <= hhmm):
            return True
    return False
