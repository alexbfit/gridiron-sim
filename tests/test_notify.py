"""Phone alerts (jobs/notify.py, notify_run.py): payload shape, no-topic no-op, failure-streak dedupe, and the
inactives watcher's phone text (names the player, unlike the public issue comment)."""
import datetime as dt
import json
from zoneinfo import ZoneInfo

import notify
import notify_run
from conftest import run_main

ET = ZoneInfo("America/New_York")


def _reset(monkeypatch, topic=None):
    monkeypatch.setattr(notify, "_topic_cache", [])
    if topic:
        monkeypatch.setenv("NTFY_TOPIC", topic)
    else:
        monkeypatch.delenv("NTFY_TOPIC", raising=False)


def test_no_topic_is_a_quiet_noop(monkeypatch):
    _reset(monkeypatch)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    monkeypatch.setattr(notify.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no network")))
    assert notify.send("t", "b") is False


def test_send_posts_json(monkeypatch):
    _reset(monkeypatch, "topic-abc")
    sent = []

    class R:
        status = 200
        def read(self): return b"{\"id\": \"m1\"}"
        def __enter__(self): return self
        def __exit__(self, *a): return False

    monkeypatch.setattr(notify.urllib.request, "urlopen", lambda req, timeout=0: sent.append(json.loads(req.data)) or R())
    assert notify.send("Out: **X**", "@alexbfit\n\n**ENTERED** `y`", priority=9, tags="a, b", click="https://e.x/1")
    p = sent[0]
    assert p["topic"] == "topic-abc" and p["title"] == "Out: X" and p["message"] == "ENTERED y"
    assert p["priority"] == 5 and p["tags"] == ["a", "b"] and p["click"] == "https://e.x/1"


def test_send_never_raises(monkeypatch):
    _reset(monkeypatch, "t")
    monkeypatch.setattr(notify.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("down")))
    assert notify.send("t", "b") is False


def test_payload_caps_body_and_drops_non_https_click():
    p = notify.payload("t", "x", "y" * 10000, click="javascript:alert(1)")
    assert len(p["message"].encode()) <= notify.MAX_BODY + 4 and "click" not in p


def _run(name="showdown", concl="failure", branch="main"):
    return {"name": name, "conclusion": concl, "head_branch": branch, "event": "workflow_dispatch", "run_number": 7}


def test_run_alerts_once_per_failure_streak():
    day = dt.datetime(2026, 12, 20, 11, 0, tzinfo=ET)
    t = notify_run.decide(_run(), "success", day)
    assert t[0] == "FAILED: showdown" and t[2] == 4
    assert notify_run.decide(_run(), "failure", day) is None
    assert notify_run.decide(_run(concl="success"), "failure", day)[0] == "Recovered: showdown"
    assert notify_run.decide(_run(), None, dt.datetime(2026, 12, 20, 3, 0, tzinfo=ET))[2] == 2      # overnight: silent


def test_run_ready_alerts_only_for_builds_off_thread_branches():
    day = dt.datetime(2026, 12, 20, 11, 0, tzinfo=ET)
    assert notify_run.decide(_run("nba-daily", "success"), "success", day)[0].startswith("NBA lineups ready")
    assert notify_run.decide(_run("sunday-build", "success", "claude/sunday-wk15"), "success", day)[2] == 4
    assert notify_run.decide(_run("nba-daily", "success", "claude/project-thread-x"), "success", day) is None
    assert notify_run.decide(_run("freshness-watch", "success"), "success", day) is None


def test_inactives_phone_text_names_entered_player():
    import inactives_watch as iw
    ev = [{"player": "A Guy", "team": "SEA", "position": "WR", "status": "Out", "kickoff_et": "Sun 04:25 PM", "slate_key": "DK-2026-15-main",
           "lineups": "#1 #2", "entered": "yes", "suggested_swap": "B Guy (9.1 proj, $4,000)"},
          {"player": "C Guy", "team": "DAL", "position": "RB", "status": "Doubtful", "kickoff_et": "Sun 01:00 PM", "slate_key": "DK-2026-15-main",
           "lineups": "#30", "entered": "no"}]
    title, body, pri = iw.phone_text(ev, None)
    assert pri == 5 and "A Guy" in title and "swap -> B Guy" in body and body.index("A Guy") < body.index("C Guy")
    title, body, pri = iw.phone_text(ev[1:], None)
    assert pri == 3 and "not entered" in title
