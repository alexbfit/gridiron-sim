"""Archive Fantasy Alarm's free DFS ownership articles (info only; nothing reads them for picks). Roadmap Q621, 12/16.

Fantasy Alarm publishes a weekly "NFL DFS Ownership & Leverage Week N" article with DraftKings/FanDuel projected-ownership tables
from its own model (own-vs-pros memo: on 2026 wk 3-13 its MAE was ~5.1 vs our H2 5.2 and SaberSim 4.1). It is the only free,
login-free pre-lock ownership source we found whose terms allow personal non-commercial copying and that answers a plain request
(Stokastic and FantasyTeamAdvice forbid automated access; RotoWire/FantasyLabs/ETR are paywalled).

Each run reads the daily-articles sitemap (robots.txt allows it), and for every ownership article not yet archived saves its tables
to data/news/fa_own/<article id>.csv with the article URL and fetch time. Throttled to one sitemap read per hour (UTC minute < 15),
and only articles from the last 10 days are fetched. Stdlib only."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "news" / "fa_own"
SITEMAP = "https://www.fantasyalarm.com/sitemap-daily-articles.xml"
PAT = re.compile(r"/articles/(nfl|nba)/[^<\s]*ownership[^<\s]*/(\d+)$")
UA = {"User-Agent": "Python-urllib/3.11"}


def get(url: str, timeout: int = 30) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as f:
        return f.read().decode("utf-8", "replace")


def find_articles(xml: str, now: dt.datetime, days: int = 10) -> list[tuple[str, str, str]]:
    out = []
    for block in re.findall(r"<url>(.*?)</url>", xml, flags=re.S):
        loc = re.search(r"<loc>\s*(.*?)\s*</loc>", block); lm = re.search(r"<lastmod>\s*(.*?)\s*</lastmod>", block)
        if not loc:
            continue
        m = PAT.search(loc.group(1).strip())
        if not m:
            continue
        if lm:
            try:
                t = dt.datetime.fromisoformat(lm.group(1).strip())
                if (now - t).days > days:
                    continue
            except ValueError:
                pass
        out.append((loc.group(1).strip(), m.group(1), m.group(2)))
    return out


def parse_tables(page: str) -> list[list[list[str]]]:
    tables = []
    for t in re.findall(r"<table.*?</table>", page, flags=re.S):
        rows = []
        for tr in re.findall(r"<tr.*?</tr>", t, flags=re.S):
            cells = [html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c))).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, flags=re.S)]
            if cells:
                rows.append(cells)
        if len(rows) > 1:
            tables.append(rows)
    return tables


def published(page: str) -> str:
    m = re.search(r"Published\s+([A-Z][a-z]{2} \d{1,2}, \d{4})", re.sub(r"<[^>]+>", " ", page))
    return m.group(1) if m else ""


def run(now: dt.datetime | None = None, fetch=get, out: Path = OUT, force: bool = False, log=print) -> int:
    now = now or dt.datetime.now(dt.timezone.utc)
    if not force and now.minute >= 15:
        return 0
    try:
        arts = find_articles(fetch(SITEMAP), now)
    except Exception as e:  # noqa: BLE001
        log(f"fa_ownership: sitemap unavailable ({e})"); return 0
    n = 0
    for url, sport, aid in arts:
        f = out / f"{sport}_{aid}.csv"
        if f.exists():
            continue
        try:
            page = fetch(url)
        except Exception as e:  # noqa: BLE001
            log(f"fa_ownership: {url} unavailable ({e})"); continue
        tabs = parse_tables(page)
        if not tabs:
            continue
        out.mkdir(parents=True, exist_ok=True)
        with open(f, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["url", url]); w.writerow(["fetched_utc", now.strftime("%Y-%m-%dT%H:%MZ")]); w.writerow(["published", published(page)])
            for k, t in enumerate(tabs):
                w.writerow([]); w.writerow([f"table {k + 1}"]); w.writerows(t)
        n += 1; log(f"fa_ownership: saved {f.name} ({len(tabs)} tables)")
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    run(force=a.force)


if __name__ == "__main__":
    sys.exit(main())
