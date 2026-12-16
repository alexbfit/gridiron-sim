import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))
import fa_ownership as F  # noqa: E402

NOW = dt.datetime(2026, 12, 16, 9, 5, tzinfo=dt.timezone.utc)
SM = """<urlset><url><loc>https://www.fantasyalarm.com/articles/nfl/dfs-ownership-breakdown/nfl-dfs-ownership-leverage-week-15-2026-best-chalk-contrarian-plays/200001</loc>
<lastmod>2026-12-15T10:00:00-05:00</lastmod></url>
<url><loc>https://www.fantasyalarm.com/articles/nfl/playbook/nfl-dfs-week-15-picks/200002</loc><lastmod>2026-12-15T10:00:00-05:00</lastmod></url>
<url><loc>https://www.fantasyalarm.com/articles/nfl/dfs-ownership-breakdown/old-week-1/100</loc><lastmod>2026-09-10T10:00:00-05:00</lastmod></url></urlset>"""
PAGE = """<p>Published Dec 15, 2026</p><table><tr><th>Player</th><th>DK Own%</th></tr><tr><td>Bijan Robinson</td><td>38.5%</td></tr></table>"""


def fake(url, timeout=30):
    return SM if url == F.SITEMAP else PAGE


def test_archives_new_ownership_articles_once(tmp_path):
    assert F.run(NOW, fetch=fake, out=tmp_path, log=lambda *_: None) == 1
    txt = (tmp_path / "nfl_200001.csv").read_text()
    assert "Bijan Robinson,38.5%" in txt and "Dec 15, 2026" in txt
    assert F.run(NOW, fetch=fake, out=tmp_path, log=lambda *_: None) == 0


def test_throttled_and_quiet_on_failure(tmp_path):
    assert F.run(NOW.replace(minute=30), fetch=fake, out=tmp_path, log=lambda *_: None) == 0
    def boom(url, timeout=30):
        raise OSError("403")
    assert F.run(NOW, fetch=boom, out=tmp_path, log=lambda *_: None) == 0
