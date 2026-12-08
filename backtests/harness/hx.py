"""Shared helpers for the 2026 replay tests: Supabase reads, pregame sportsbook props (from history when the live
table was overwritten after the build), standings parsing."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
import collections, datetime as dt, json, re, sys, time, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

import preflight
K = "sb_publishable_45X4VDNlLYDp9yJERH40oA_yeTF4Jcz"; U = "https://hmckvrmsgmdsuyjsuvcq.supabase.co/rest/v1"
ET = ZoneInfo("America/New_York")
REPO = paths.REPO
STANDINGS = {3: f"{REPO}/data/ownership/DK-2026-03-main_playaction_standings.csv", 4: f"{REPO}/data/ownership/DK-2026-04-main_playaction_standings.csv",
             5: f"{REPO}/data/ownership/DK-2026-05-main_playaction_standings.csv", 6: f"{REPO}/data/ownership/DK-2026-06-main_playaction_standings.csv",
             8: f"{REPO}/data/ownership/DK-2026-08-main_playaction_standings.csv", 10: paths.field("DK-2026-10-main_playaction_standings.csv.gz"),
             11: paths.field("DK-2026-11-main_playaction_standings.csv.gz"),
             12: paths.field("DK-2026-12-main_playaction_standings.csv.gz"),
             13: paths.field("DK-2026-13-main_playaction_standings.csv.gz")}
# other week-13 fields, same slate (replays grade on them separately)
EXTRA_FIELDS = {"13-frontfour": (13, paths.field("DK-2026-13-main_frontfour_standings_198394909.csv.gz")),
                "13-firstdown": (13, paths.field("DK-2026-13-main_firstdown_standings_198386146.csv.gz")),
                "13-freeroll": (13, paths.field("DK-2026-13-main_tmobilefreeroll_standings_198390202.csv.gz")),
                "12-pocketcup": (12, paths.field("DK-2026-12-main_pocketcup_standings_198189356.csv.gz"))}


def g(q):
    for i in range(6):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(U + "/" + q, headers={"apikey": K}), timeout=120))
        except Exception as e:
            err = e; time.sleep(2)
    raise err


def allrows(q, page=1000):
    out, off = [], 0
    while True:
        r = g(f"{q}&offset={off}&limit={page}")
        out += r
        if len(r) < page:
            return out
        off += page


def slate_of(key):
    return g(f"slates?select=*&slate_key=eq.{key}")[0]


def kickoff_utc(slate):
    games = g("games?select=gameday,gametime&game_id=in.(" + ",".join(slate["game_ids"]) + ")")
    day = collections.Counter(x["gameday"] for x in games).most_common(1)[0][0]
    first = min((x["gametime"] or "13:00") for x in games if x["gameday"] == day)
    hh, mm = (int(v) for v in first.split(":"))
    return dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hh, mm), ET).astimezone(dt.timezone.utc)


def pregame_props(slate, min_books=100):
    """The last sportsbook pull before kickoff on game day: rows from the live table or, when a later run replaced
    them, from slate_projections_history. Returns (rows, when, source) or ([], None, None)."""
    ko = kickoff_utc(slate)
    lo = (ko - dt.timedelta(hours=9)).strftime("%Y-%m-%dT%H:%M:%SZ"); hi = ko.strftime("%Y-%m-%dT%H:%M:%SZ")
    sel = "select=site_player_id,mean,components,updated_at"
    cond = f"slate_id=eq.{slate['slate_id']}&method=eq.props&updated_at=gte.{lo}&updated_at=lt.{hi}"
    batches = collections.defaultdict(dict)
    for src in ("slate_projections", "slate_projections_history"):
        for r in allrows(f"{src}?{sel}&{cond}&order=updated_at"):
            batches[(r["updated_at"][:16], src)][r["site_player_id"]] = r
    good = [(k, v) for k, v in batches.items() if sum("odds" in ((r.get("components") or {}).get("src") or []) for r in v.values()) >= min_books]
    if not good:
        return [], None, None
    (when, src), rows = max(good, key=lambda kv: kv[0][0])
    return list(rows.values()), when, src


class HistRest(preflight.Rest):
    """ext_projections.choose() reads props through this: the pregame snapshot instead of whatever is stored now."""
    def __init__(self, slate):
        super().__init__(url=U.rsplit("/rest/v1", 1)[0], key=K)
        self.rows, self.when, self.src = pregame_props(slate)

    def get(self, path, params=None, count=False):
        if path == "slate_projections" and (params or {}).get("method") == "eq.props" and self.rows:
            return self.rows
        return super().get(path, params, count)


TOK = re.compile(r'(?:^|\s)(QB|RB|WR|TE|FLEX|DST)\s+')


def lineup_names(s):
    parts = TOK.split(' ' + s.strip())
    return [parts[k + 1].strip() for k in range(1, len(parts) - 1, 2)]
