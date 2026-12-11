"""Timestamped NFL player-news + daily practice-report archive (info only: nothing here changes projections or picks).

Why: beat-writer / practice news can't be backtested against booms because nobody saved it with timestamps. This job
saves it from now on, so next season we can ask "what did we know at lock?" without hindsight.

    python jobs/nfl_news.py collect [--out data/news/nfl] [--only rotoworld,rotowire,...]   # one polling pass
    python jobs/nfl_news.py show [--since 2026-12-11T00:00Z] [--player "Jahmyr Gibbs"]     # read the archive

Sources (all public, no login; reachable from GitHub Actions, checked 2026-12-11):
  rotoworld     NBC Sports / Rotoworld player news (10 newest posts per page; exact timestamps, author)
  rotowire      RotoWire NFL news page (~300 newest updates, date only) + RSS (5 newest, exact time); the blurbs name the
                beat writer and link the X post ("..., Eric Woodyard of ESPN.com reports")
  fantasypros   FantasyPros player news (20 newest; exact time; source link, often the beat writer's X post)
  espn_inj      ESPN league injuries feed: status + short/long comment per player, dated (a row when either changes)
  espn_news     ESPN NFL headlines tagged with the players they mention
  pft           ProFootballTalk RSS (headline-level news, coach quotes)
  sleeper       Sleeper player feed: a row whenever a skill player's injury status, team or depth-chart slot changes
  nflcom        NFL.com official injury report (practice participation + game status). It only shows the latest day,
                so each team's whole table is saved whenever any row of it changes: Wed, Thu, Fri reports each land as
                their own rows (practice/wk<NN>.csv), which nflverse does not archive (it keeps the final report only).
X/Twitter is not scraped: its API needs a paid plan. RotoWire and FantasyPros rows carry the X links they cite.

Output (committed by .github/workflows/nfl-news.yml):
  <out>/<season>/news/<YYYY-MM-DD>.jsonl    one JSON row per new item (ET date of when we first saw it):
        seen_at (UTC, when this job first saw it = the leak-free "known by" time), published_at (source's own time,
        when given), source, id, player, team, pos, gsis_id (nflverse id = player_id in our tables), kind,
        headline, text, reporter, url
  <out>/<season>/practice/wk<NN>.csv        seen_at, season, week, game_day, team, player, pos, gsis_id, injury,
        practice_status, game_status
  <out>/state.json                          last-seen state for the snapshot feeds (Sleeper, ESPN injuries, NFL.com), as
        short hashes; it is only rewritten when something changed. Feed items are deduped against the last 7 days of
        news files, so the committed state stays small.
For backtests, filter on seen_at <= lock: `load_news(out, until=...)`.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import html
import io
import json
import os
import re
import sys
import urllib.request
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DST_NAMES, norm_name, norm_team  # noqa: E402

ET = ZoneInfo("America/New_York")
PT = ZoneInfo("America/Los_Angeles")
UTC = dt.timezone.utc
ROOT = Path(__file__).resolve().parents[1]
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
SKILL = {"QB", "RB", "WR", "TE", "K", "FB"}
NICK2TEAM = {v.lower(): k for k, v in DST_NAMES.items()}
TEXT_MAX = 1200

URLS = {
    "rotoworld": "https://www.nbcsports.com/fantasy/football/player-news",
    "rotowire": "https://www.rotowire.com/football/news.php",
    "rotowire_rss": "https://www.rotowire.com/rss/news.php?sport=NFL",
    "fantasypros": "https://www.fantasypros.com/nfl/news/",
    "espn_inj": "https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries",
    "espn_news": "https://site.api.espn.com/apis/site/v2/sports/football/nfl/news?limit=100",
    "pft": "https://profootballtalk.nbcsports.com/feed/",
    "sleeper": "https://api.sleeper.app/v1/players/nfl",
    "nflcom": "https://www.nfl.com/injuries/",
    "players": "https://github.com/nflverse/nflverse-data/releases/download/players/players.csv",
}
SOURCES = ["rotoworld", "rotowire", "fantasypros", "espn_inj", "espn_news", "pft", "sleeper", "nflcom"]


# ---------- helpers ----------
def fetch(url: str, browser: bool = True, timeout: int = 60) -> str:
    hdr = {"User-Agent": BROWSER_UA, "Accept-Encoding": "gzip"} if browser else {"Accept-Encoding": "gzip"}
    with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=timeout) as r:
        b = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            b = gzip.decompress(b)
    return b.decode("utf-8", "replace")


def clean(s: str | None, n: int = TEXT_MAX) -> str:
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(s).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()[:n]


def iso(t: dt.datetime | None) -> str | None:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if t else None


def season_of(t: dt.datetime) -> int:
    d = t.astimezone(ET)
    return d.year if d.month >= 3 else d.year - 1


def team_from_name(name: str | None) -> str | None:
    """'Kansas City Chiefs' / 'Chiefs' -> 'KC'."""
    if not name:
        return None
    w = name.strip().split()
    return NICK2TEAM.get(w[-1].lower()) if w else None


# ---------- player id map ----------
class IdMap:
    """nflverse gsis ids by ESPN id, then (name, team), then a unique name among recent players."""

    def __init__(self, rows: list[dict] | None = None, season: int = 2026):
        self.by_espn, self.by_name_team, by_name = {}, {}, {}
        for r in rows or []:
            gid = r.get("gsis_id")
            if not gid:
                continue
            try:
                last = int(r.get("last_season") or 0)
            except ValueError:
                last = 0
            if r.get("espn_id"):
                self.by_espn[str(r["espn_id"]).split(".")[0]] = gid
            if last and last < season - 1:
                continue
            nm = norm_name(r.get("display_name") or "")
            if not nm:
                continue
            self.by_name_team[(nm, norm_team(r.get("latest_team")))] = gid
            by_name.setdefault(nm, set()).add(gid)
        self.by_name = {k: next(iter(v)) for k, v in by_name.items() if len(v) == 1}
        self.names = {k for k in by_name if len(k.split()) >= 2}

    @classmethod
    def load(cls, season: int) -> "IdMap":
        try:
            return cls(list(csv.DictReader(io.StringIO(fetch(URLS["players"], browser=False, timeout=120)))), season)
        except Exception as e:  # the archive still has names + teams; ids can be filled later
            print(f"  id map unavailable ({e}); rows saved without gsis_id")
            return cls()

    def match(self, name: str | None, team: str | None = None, espn_id: str | None = None) -> str | None:
        if espn_id and str(espn_id) in self.by_espn:
            return self.by_espn[str(espn_id)]
        if not name:
            return None
        nm = norm_name(name)
        return self.by_name_team.get((nm, norm_team(team))) or self.by_name.get(nm)

    def find_in(self, text: str) -> str | None:
        """First known full player name inside a headline (for feeds that don't tag players)."""
        words = norm_name(text).split()
        for n in (3, 2):
            for i in range(len(words) - n + 1):
                cand = " ".join(words[i:i + n])
                if cand in self.names and cand in self.by_name:
                    return cand
        return None


# ---------- parsers (pure: text in, items out) ----------
def item(source, id_, **kw) -> dict:
    d = dict(source=source, id=str(id_), published_at=None, player=None, team=None, pos=None, espn_id=None, kind=None,
             headline=None, text=None, reporter=None, url=None)
    d.update(kw)
    return d


def parse_rotoworld(h: str) -> list[dict]:
    out = []
    for blk in h.split('class="PlayerNewsPost"')[1:]:
        url = re.search(r'data-share-url="([^"]+)"', blk)
        if not url:
            continue
        first = re.search(r'PlayerNewsPost-firstName">([^<]*)<', blk)
        last = re.search(r'PlayerNewsPost-lastName">([^<]*)<', blk)
        g = lambda pat: (m.group(1) if (m := re.search(pat, blk, re.S)) else None)
        analysis = g(r'PlayerNewsPost-analysis">(.*?)<div class="PlayerNewsPost-author')
        date = g(r'PlayerNewsPost-date"[^>]*data-date="([^"]+)"')
        out.append(item("rotoworld", url.group(1).rsplit("/player-news/", 1)[-1], url=url.group(1),
                        player=clean(f"{first.group(1) if first else ''} {last.group(1) if last else ''}") or None,
                        team=clean(g(r'PlayerNewsPost-team-abbr">([^<]*)<')) or None,
                        pos=clean(g(r'PlayerNewsPost-position">([^<]*)<')) or None,
                        headline=clean(g(r'PlayerNewsPost-headline">(.*?)</h3>')), text=clean(analysis),
                        reporter=clean(g(r'PlayerNewsPost-author">(.*?)</div>')).lstrip("- ").strip() or None,
                        kind=clean(g(r'PlayerNewsPost-type">([^<]*)<')) or None,
                        published_at=re.sub(r"\.\d+Z$", "Z", date) if date else None))
    return out


def parse_rotowire(h: str) -> list[dict]:
    out = []
    for blk in re.split(r'<div class="news-update(?= |")[^"_]*">', h)[1:]:
        hl = re.search(r'class="news-update__headline" href="([^"]+?-(\d+))">([^<]*)<', blk)
        if not hl:
            continue
        g = lambda pat: (m.group(1) if (m := re.search(pat, blk, re.S)) else None)
        news = g(r'news-update__news">(.*?)</div>') or ""
        links = re.findall(r'<a href="(https?://[^"]+)">([^<]+)</a>(\W{0,3}\w*)', news)
        # the reporter is a link like "Eric Woodyard of ESPN.com" followed by "reports"; other links just cite a page
        rep = [(u, t) for u, t, after in links if " of " in t or re.search(r"report|relay|note|tweet|post", after, re.I)]
        pm = re.search(r'news-update__pos">([^<]*)</b>([^<]*)<', blk)
        day = g(r'news-update__timestamp">([^<]*)<')
        try:
            pub_day = dt.datetime.strptime(clean(day), "%B %d, %Y").date().isoformat() if day else None
        except ValueError:
            pub_day = None
        out.append(item("rotowire", hl.group(2), url="https://www.rotowire.com" + hl.group(1),
                        player=clean(g(r'news-update__player-link"[^>]*>([^<]*)<')) or None,
                        team=clean(g(r'news-update__logo"[^>]*alt="([^"]*)"')) or (team_from_name(pm.group(2)) if pm else None),
                        pos=clean(pm.group(1)) if pm else None, headline=clean(hl.group(3)), text=clean(news),
                        kind=clean(g(r'news-update__inj">([^<]*)<')) or None,
                        reporter=clean(rep[-1][1]) if rep else None, source_url=(rep or links or [[None]])[-1][0],
                        published_at=pub_day))
    return out


def parse_rotowire_rss(x: str) -> dict[str, str]:
    """{rotowire item id: exact UTC time} from the RSS (it says 'PST' year-round; it is Pacific local time)."""
    out = {}
    for blk in x.split("<item>")[1:]:
        gid = re.search(r"<guid>\s*nfl(\d+)\s*</guid>", blk)
        pd = re.search(r"<pubDate>([^<]+)</pubDate>", blk)
        if not gid or not pd:
            continue
        try:
            t = dt.datetime.strptime(re.sub(r"\s+[A-Z]{3}$", "", pd.group(1).strip()), "%a, %d %b %Y %I:%M:%S %p").replace(tzinfo=PT)
            out[gid.group(1)] = iso(t)
        except ValueError:
            pass
    return out


def parse_fp_time(s: str) -> str | None:
    """'Fri, Dec 11th 2:44pm EST' -> UTC ISO (year inferred: the most recent such date not in the future)."""
    m = re.search(r"(\w{3}) (\d{1,2})(?:st|nd|rd|th)? (\d{1,2}:\d\d)(am|pm)", s or "")
    if not m:
        return None
    now = dt.datetime.now(ET)
    for y in (now.year, now.year - 1):
        try:
            t = dt.datetime.strptime(f"{m.group(1)} {m.group(2)} {y} {m.group(3)}{m.group(4)}", "%b %d %Y %I:%M%p").replace(tzinfo=ET)
        except ValueError:
            return None
        if t <= now + dt.timedelta(days=2):
            return iso(t)
    return None


def parse_fantasypros(h: str) -> list[dict]:
    out = []
    for blk in h.split('<div class="player-news-item">')[1:]:
        link = re.search(r'<a href="(/nfl/news/(\d+)/[^"]+)"[^>]*>([^<]*)</a>', blk)
        if not link:
            continue
        g = lambda pat: (m.group(1) if (m := re.search(pat, blk, re.S)) else None)
        pt = g(r"text-align: center; font-size:11px; margin-bottom: 0;'>([^<]*)<") or ""
        pos, _, team = [x.strip() for x in pt.partition("-")]
        body = g(r"</div></div><p>(.*?)</p>") or ""
        src = re.search(r'\(Source: <a href="([^"]+)"[^>]*>([^<]+)</a>\)', body)
        impact = g(r"Fantasy Impact:</em></b>(.*?)</p>")
        out.append(item("fantasypros", link.group(2), url="https://www.fantasypros.com" + link.group(1),
                        player=clean(g(r'<img src="[^"]*" alt="([^"]*)"')) or None, team=team or None, pos=pos or None,
                        headline=clean(link.group(3)),
                        text=clean(re.sub(r"\(Source:.*?\)", "", body) + (" | Impact: " + clean(impact) if impact else "")),
                        reporter=clean(src.group(2)) if src else None, source_url=src.group(1) if src else None,
                        kind=clean(g(r'Category: <a[^>]*>([^<]*)<')) or None,
                        published_at=parse_fp_time(g(r"<br /><p>([^<]*)<br>") or "")))
    return out


def parse_espn_injuries(js: str) -> list[dict]:
    d = json.loads(js)
    out = []
    for t in d.get("injuries", []):
        team = team_from_name(t.get("displayName"))
        for r in t.get("injuries", []):
            a = r.get("athlete") or {}
            href = next((l.get("href", "") for l in a.get("links", []) if "playercard" in (l.get("rel") or [])), "")
            eid = (re.search(r"/id/(\d+)", href) or [None, None])[1]
            pos = ((a.get("position") or {}).get("abbreviation"))
            details = r.get("details") or {}
            kind = " ".join(x for x in [r.get("status"), details.get("type"), details.get("returnDate")] if x) or r.get("status")
            out.append(item("espn_inj", f"{eid or a.get('displayName')}|{r.get('date')}|{r.get('status')}", espn_id=eid,
                            player=a.get("displayName"), team=team, pos=pos, kind=kind,
                            headline=clean(r.get("shortComment")), text=clean(r.get("longComment")),
                            published_at=(r.get("date") or "").replace("Z", ":00Z") if re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\dZ$", r.get("date") or "") else r.get("date"),
                            url=href or None))
    return out


def parse_espn_news(js: str) -> list[dict]:
    out = []
    for a in json.loads(js).get("articles", []):
        aths = [c for c in a.get("categories", []) if c.get("type") == "athlete"]
        teams = [((c.get("team") or {}).get("abbreviation")) for c in a.get("categories", []) if c.get("type") == "team"]
        first = aths[0] if aths else {}
        others = [c.get("description") for c in aths[1:]]
        out.append(item("espn_news", a.get("id"), player=first.get("description"), espn_id=str(first.get("athleteId") or "") or None,
                        team=norm_team(teams[0]) if teams else None, kind=a.get("type"), headline=clean(a.get("headline")),
                        text=clean(a.get("description")) + (f" | also: {', '.join(others)}" if others else ""),
                        reporter=clean(a.get("byline")) or None, published_at=a.get("published"),
                        url=(((a.get("links") or {}).get("web") or {}).get("href"))))
    return out


def parse_pft(x: str) -> list[dict]:
    out = []
    for blk in x.split("<item>")[1:]:
        g = lambda pat: (m.group(1) if (m := re.search(pat, blk, re.S)) else None)
        link = clean(g(r"<link>(.*?)</link>"))
        if not link:
            continue
        pd = g(r"<pubDate>(.*?)</pubDate>")
        try:
            pub = iso(parsedate_to_datetime(pd)) if pd else None
        except (TypeError, ValueError):
            pub = None
        out.append(item("pft", link.rsplit("/", 1)[-1], url=link, headline=clean(g(r"<title>(.*?)</title>")),
                        text=clean(g(r"<description>(.*?)</description>")), reporter=clean(g(r"<dc:creator>(.*?)</dc:creator>")) or None,
                        published_at=pub))
    return out


def sleeper_changes(players: dict, prev: dict) -> tuple[list[dict], dict]:
    """Rows for skill players whose injury status / body part / team / depth slot changed since `prev`.
    With an empty prev (first run) it only records the baseline."""
    state, out = {}, []
    for pid, p in players.items():
        if p.get("position") not in SKILL or not p.get("active") or not (p.get("team") or prev.get(pid)):
            continue                                          # free agents are skipped until they sign (then: a team change)
        cur = [p.get("team"), p.get("injury_status"), p.get("injury_body_part"), p.get("depth_chart_position"), p.get("depth_chart_order")]
        state[pid] = [h10(cur)] + cur[:2] if p.get("team") else [h10(cur)]   # hash of all fields (+ team/status, readable)
        old = prev.get(pid)
        if not prev or (old and old[0] == state[pid][0]):
            continue
        names = ["team", "status", "injury", "depth_pos", "depth_order"]
        ch = [f"{n}: {o if o is not None else '-'} -> {c if c is not None else '-'}"
              for n, o, c in zip(names[:2], ((old or [])[1:] + [None, None])[:2], cur[:2]) if o != c]
        ch += [f"{n}: {c if c is not None else '-'}" for n, c in zip(names[2:], cur[2:])]
        nu = p.get("news_updated")
        out.append(item("sleeper", f"{pid}|{'|'.join(str(x) for x in cur)}", player=p.get("full_name"), team=norm_team(p.get("team")),
                        pos=p.get("position"), espn_id=str(p["espn_id"]) if p.get("espn_id") else None, sleeper_id=pid,
                        kind=p.get("injury_status") or "status", headline="; ".join(ch),
                        text=clean(p.get("injury_notes")) or None,
                        published_at=iso(dt.datetime.fromtimestamp(nu / 1000, UTC)) if nu else None))
    return out, state


def parse_nflcom(h: str) -> tuple[int | None, int | None, list[dict]]:
    """(season, week, rows). Rows: game_day, team, player, pos, injury, practice_status, game_status."""
    tm = re.search(r"Week (\d+) of the (\d{4}) Season", h)
    week, season = (int(tm.group(1)), int(tm.group(2))) if tm else (None, None)
    rows, day, team = [], None, None
    for tok in re.finditer(r'd3-o-section-title">([^<]+)<|d3-o-section-sub-title"><span>([^<]+)<|<tbody>(.*?)</tbody>', h, re.S):
        if tok.group(1):
            day = re.sub(r"(\d)(St|Nd|Rd|Th)\b", lambda m: m.group(1) + m.group(2).lower(), clean(tok.group(1)).title())
        elif tok.group(2):
            team = team_from_name(clean(tok.group(2))) or clean(tok.group(2))
        else:
            for tr in re.findall(r"<tr>(.*?)</tr>", tok.group(3), re.S):
                td = [clean(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
                if len(td) >= 5:
                    rows.append(dict(game_day=day, team=team, player=td[0], pos=td[1], injury=td[2], practice_status=td[3], game_status=td[4]))
    return season, week, rows


# ---------- state + writing ----------
def load_state(out: Path) -> dict:
    p = out / "state.json"
    return json.loads(p.read_text()) if p.exists() else {}


def save_state(out: Path, st: dict) -> None:
    p = out / "state.json"
    txt = json.dumps(st, separators=(",", ":"), sort_keys=True)
    if not p.exists() or p.read_text() != txt:                # unchanged state = no file change = no commit
        p.write_text(txt)


def h10(x) -> str:
    return hashlib.sha1(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:10]


def recent_ids(out: Path, now: dt.datetime, days: int = 7) -> set[tuple[str, str]]:
    """(source, id) of items saved in the last `days` ET days (feed dedupe without a growing state file)."""
    d0 = now.astimezone(ET).date()
    seen = set()
    for k in range(days + 1):
        d = d0 - dt.timedelta(days=k)
        p = out / str(season_of(dt.datetime(d.year, d.month, d.day, 12, tzinfo=ET))) / "news" / f"{d}.jsonl"
        if p.exists():
            for line in p.open():
                r = json.loads(line)
                seen.add((r["source"], r["id"]))
    return seen


def finalize(rows: list[dict], ids: IdMap, now: dt.datetime) -> list[dict]:
    cols = ["seen_at", "published_at", "source", "id", "player", "team", "pos", "gsis_id", "kind", "headline", "text", "reporter",
            "url", "source_url", "espn_id", "sleeper_id"]
    out = []
    for r in rows:
        r["team"] = norm_team(r.get("team")) if r.get("team") else None
        if not r.get("player") and r.get("headline"):
            found = ids.find_in(r["headline"])
            if found:
                r["player"] = found.title()
        r["gsis_id"] = ids.match(r.get("player"), r.get("team"), r.get("espn_id"))
        r["seen_at"] = iso(now)
        out.append({k: r.get(k) for k in cols if r.get(k) not in (None, "")})
    return out


def append_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")


PRACTICE_COLS = ["seen_at", "season", "week", "game_day", "team", "player", "pos", "gsis_id", "injury", "practice_status", "game_status"]


def collect(out: Path, only: list[str] | None = None, now: dt.datetime | None = None, fetcher=fetch, ids: IdMap | None = None) -> dict:
    now = now or dt.datetime.now(UTC)
    season = season_of(now)
    out.mkdir(parents=True, exist_ok=True)
    st = load_state(out)
    st.pop("seen", None)
    st.pop("last_run", None)
    seen_ids = recent_ids(out, now)
    ids = ids or IdMap.load(season)
    new, report = [], {}
    for src in only or SOURCES:
        try:
            if src == "sleeper":
                rows, st["sleeper"] = sleeper_changes(json.loads(fetcher(URLS["sleeper"], False)), st.get("sleeper") or {})
            elif src == "nflcom":
                report[src] = practice(out, st, fetcher(URLS["nflcom"]), ids, now)
                continue
            elif src == "rotowire":
                rows = parse_rotowire(fetcher(URLS["rotowire"]))
                try:
                    exact = parse_rotowire_rss(fetcher(URLS["rotowire_rss"]))
                except Exception:
                    exact = {}
                for r in rows:
                    r["published_at"] = exact.get(r["id"], r["published_at"])
            else:
                parse = {"rotoworld": parse_rotoworld, "fantasypros": parse_fantasypros, "espn_inj": parse_espn_injuries,
                         "espn_news": parse_espn_news, "pft": parse_pft}[src]
                rows = parse(fetcher(URLS[src], src not in ("espn_inj", "espn_news")))
        except Exception as e:
            report[src] = f"error: {type(e).__name__}: {str(e)[:120]}"
            continue
        if src == "espn_inj":                                  # a snapshot feed: new row when a player's entry changes
            prev = st.get("espn_inj") or {}
            cur = {(r.get("espn_id") or r.get("player") or ""): h10([r["kind"], r["headline"], r["text"], r["published_at"]]) for r in rows}
            fresh = [r for r in rows if prev.get(r.get("espn_id") or r.get("player") or "") != cur[r.get("espn_id") or r.get("player") or ""]]
            st["espn_inj"] = cur
        else:
            fresh, ids_now = [], set()
            for r in rows:
                if (src, r["id"]) not in seen_ids and r["id"] not in ids_now:
                    fresh.append(r)
                    ids_now.add(r["id"])
        new.extend(fresh)
        report[src] = f"{len(rows)} items, {len(fresh)} new"
    final = finalize(new, ids, now)
    if final:
        append_jsonl(out / str(season) / "news" / f"{now.astimezone(ET).date()}.jsonl", final)
    save_state(out, st)
    matched = sum(1 for r in final if r.get("gsis_id"))
    with_player = sum(1 for r in final if r.get("player"))
    report["saved"] = f"{len(final)} rows ({with_player} name a player, {matched} matched to a gsis id)"
    return report


def practice(out: Path, st: dict, h: str, ids: IdMap, now: dt.datetime) -> str:
    season, week, rows = parse_nflcom(h)
    if not rows or not week:
        return "no report rows"
    prev = st.setdefault("nflcom", {})
    by_team: dict[str, list[dict]] = {}
    for r in rows:
        by_team.setdefault(r["team"], []).append(r)
    changed = []
    for team, rs in by_team.items():
        sig = hashlib.sha1(json.dumps([week, rs], sort_keys=True).encode()).hexdigest()[:16]
        if prev.get(team) == sig:
            continue
        prev[team] = sig
        for r in rs:
            changed.append(dict(r, seen_at=iso(now), season=season, week=week, gsis_id=ids.match(r["player"], team)))
    if changed:
        p = out / str(season) / "practice" / f"wk{week:02d}.csv"
        p.parent.mkdir(parents=True, exist_ok=True)
        new_file = not p.exists()
        with p.open("a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=PRACTICE_COLS, lineterminator="\n")
            if new_file:
                w.writeheader()
            w.writerows({k: r.get(k) for k in PRACTICE_COLS} for r in changed)
    return f"week {week}: {len(rows)} rows, {len({r['team'] for r in changed})} team tables changed"


# ---------- reading (for backtests) ----------
def load_news(out: Path | str = ROOT / "data/news/nfl", since: str | None = None, until: str | None = None,
              player: str | None = None) -> list[dict]:
    """Archive rows with since <= seen_at <= until (UTC ISO strings). Filter on seen_at, not published_at, to stay leak-free."""
    rows = []
    for p in sorted(Path(out).glob("*/news/*.jsonl")):
        for line in p.open():
            r = json.loads(line)
            if since and r["seen_at"] < since or until and r["seen_at"] > until:
                continue
            if player and norm_name(r.get("player") or "") != norm_name(player):
                continue
            rows.append(r)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--out", default=str(ROOT / "data/news/nfl"))
    c.add_argument("--only", default="", help="comma list of sources: " + ",".join(SOURCES))
    s = sub.add_parser("show")
    s.add_argument("--out", default=str(ROOT / "data/news/nfl"))
    s.add_argument("--since")
    s.add_argument("--until")
    s.add_argument("--player")
    a = ap.parse_args(argv)
    if a.cmd == "collect":
        rep = collect(Path(a.out), [x for x in a.only.split(",") if x] or None)
        for k, v in rep.items():
            print(f"  {k:12s} {v}")
        if all(str(v).startswith("error") for k, v in rep.items() if k != "saved"):
            sys.exit(1)
    else:
        for r in load_news(a.out, a.since, a.until, a.player):
            print(f"{r['seen_at']} {r['source']:11s} {r.get('player') or '-':24s} {r.get('team') or '':4s} {r.get('headline') or ''}"[:200])


if __name__ == "__main__":
    main()
