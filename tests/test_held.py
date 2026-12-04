"""Files built before kickoff are committed to a public repository, so they are written sealed and opened after kickoff
(jobs/held.py). What must hold: nothing of the content is readable in the sealed file; only the right key opens it;
a damaged file is refused; it is never opened before its kickoff; with no key nothing is written at all."""
import datetime as dt
import json
import shlex

import pytest

from conftest import run_main

KEY = "DK-2026-03-main"
UTC = dt.timezone.utc


def test_seal_and_open_round_trip_and_refuse_the_wrong_key():
    import held
    doc = json.dumps({"lineups": [["Patrick Mahomes", "Rashee Rice"]] * 400, "note": "x" * 5000}).encode()
    blob = held.seal(doc, {"slate_key": KEY, "built_at": "2026-12-06T17:05:00+00:00", "not_before": "2026-12-06T18:00:00+00:00"}, "k1")
    assert blob.startswith(held.MAGIC) and b"Mahomes" not in blob and b"lineups" not in blob
    assert held.header(blob) == {"slate_key": KEY, "built_at": "2026-12-06T17:05:00+00:00", "not_before": "2026-12-06T18:00:00+00:00"}
    hdr, back = held.unseal(blob, "k1")
    assert back == doc and hdr["slate_key"] == KEY
    assert held.seal(doc, {"a": 1}, "k1") != held.seal(doc, {"a": 1}, "k1")                 # a fresh nonce every time
    with pytest.raises(ValueError): held.unseal(blob, "k2")
    bad = bytearray(blob); bad[-5] ^= 1
    with pytest.raises(ValueError): held.unseal(bytes(bad), "k1")
    moved = blob.replace(b"18:00:00", b"10:00:00")                                           # the kickoff time is signed too
    with pytest.raises(ValueError): held.unseal(moved, "k1")
    with pytest.raises(ValueError): held.header(b"{}")
    assert held.unseal(held.seal(b"", {}, "k"), "k")[1] == b""


def test_release_only_after_kickoff_and_only_with_the_key(tmp_path, monkeypatch):
    import held
    monkeypatch.delenv("HOLD_KEY", raising=False); monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    p = tmp_path / f"{KEY}.json"
    with pytest.raises(RuntimeError): held.write(p, b"{}", KEY, "2026-12-06T17:05:00+00:00", "2026-12-06T18:00:00+00:00")
    assert not p.exists() and not held.hold_path(p).exists()                                 # no key: nothing written
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service")
    p.write_text('{"old": true}')
    hp = held.write(p, b'{"built_at":"2026-12-06T17:05:00+00:00","n":1}', KEY, "2026-12-06T17:05:00+00:00", "2026-12-06T18:00:00+00:00")
    assert hp.name == f"{KEY}.json.hold" and not p.exists()                                  # the plain copy is gone
    assert held.built_at(p) == dt.datetime(2026, 12, 6, 17, 5, tzinfo=UTC) and held.load(p)["n"] == 1
    said = []
    assert held.release([tmp_path], now=dt.datetime(2026, 12, 6, 17, 59, tzinfo=UTC), log=said.append) == [] and hp.exists() and "sealed until" in said[-1]
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY")
    assert held.release([tmp_path], now=dt.datetime(2026, 12, 6, 20, 20, tzinfo=UTC), log=said.append) == [] and hp.exists() and "no key" in said[-1]
    assert held.load(p) is None and held.built_at(p) is not None                             # the header reads without the key
    monkeypatch.setenv("HOLD_KEY", "other")
    assert held.release([tmp_path], now=dt.datetime(2026, 12, 6, 20, 20, tzinfo=UTC), log=said.append) == [] and hp.exists() and "ValueError" in said[-1]
    monkeypatch.delenv("HOLD_KEY"); monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service")
    assert held.release([tmp_path], now=dt.datetime(2026, 12, 6, 20, 20, tzinfo=UTC), log=said.append) == [p]
    assert json.loads(p.read_text())["n"] == 1 and not hp.exists()
    assert held.release([tmp_path, tmp_path / "missing"], log=said.append) == []             # nothing left; a missing folder is fine
    assert run_main("held", ["release", str(tmp_path)], monkeypatch) == 0


@pytest.mark.parametrize("job", ["watch_pool", "shadow_build"])
def test_builds_before_kickoff_are_sealed_and_open_for_grading(job, db, monkeypatch, tmp_path):
    """--hold before kickoff: only a sealed file, with no player or lineup in it. After kickoff grade opens it."""
    import held
    import watch_pool as wp
    monkeypatch.setattr(wp, "SUNDAY_FLAGS", wp.SUNDAY_FLAGS.replace("--candidates 8", "--candidates 2"))
    monkeypatch.setattr(wp, "find_standings", lambda *a, **k: None)
    client = __import__("build_lineups").get_client()
    slate = db.rows("slates")[0]
    ko = wp.first_kickoff(client, slate)
    out = tmp_path / "out"
    base = ["build", "--slate-key", KEY, "--if-due", "--hold", "--out-dir", str(out)] + (["--n", "60"] if job == "watch_pool" else [])
    args = base + ["--now", (ko - dt.timedelta(minutes=50)).isoformat()]
    # no key in the run: refuses, writes nothing
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False); monkeypatch.delenv("HOLD_KEY", raising=False)
    assert run_main(job, args, monkeypatch) == 1 and not list(out.glob("*"))
    monkeypatch.setenv("HOLD_KEY", "test-key")
    assert run_main(job, args, monkeypatch) == 0
    files = sorted(p.name for p in out.glob("*"))
    assert files == [f"{KEY}.json.hold"]
    blob = (out / files[0]).read_bytes()
    names = {r["player_name"].encode() for r in db.rows("slate_board")} | {str(r["site_player_id"]).encode() for r in db.rows("slate_board")}
    assert not any(n in blob for n in names) and b"lineups" not in blob and b"arms" not in blob
    assert held.header(blob)["not_before"] == ko.isoformat()
    doc = held.load(out / f"{KEY}.json")
    assert doc["built_before_kickoff"] is True and (len(doc["lineups"]) == 60 if job == "watch_pool" else len(doc["arms"]["noon"]) == 50)
    # a second run a few minutes later does not rebuild (it reads the build time from the sealed file's header)
    before = blob
    assert run_main(job, base + ["--now", (ko - dt.timedelta(minutes=45)).isoformat()], monkeypatch) == 0 and (out / files[0]).read_bytes() == before
    # asked to hold after kickoff: nothing to hide any more, and --if-due refuses anyway
    assert run_main(job, base + ["--now", (ko + dt.timedelta(minutes=5)).isoformat()], monkeypatch) == 0 and (out / files[0]).read_bytes() == before
    # grading (the real clock is long past this kickoff) opens the sealed file and leaves a plain, graded one
    db.tables["slate_results"] = [{"slate_id": slate["slate_id"], "site_player_id": i, "actual": 10.0} for i in doc["players"]]
    assert run_main(job, ["grade", "--pending", "--out-dir", str(out)], monkeypatch) == 0
    assert sorted(p.name for p in out.glob("*")) == [f"{KEY}.json"]
    assert json.load(open(out / f"{KEY}.json"))["graded"] is not None


def test_workflows_seal_before_kickoff_and_open_after():
    from conftest import ROOT
    refresh = (ROOT / ".github" / "workflows" / "gameday-refresh.yml").read_text()
    nightly = (ROOT / ".github" / "workflows" / "nightly-ingest.yml").read_text()
    assert "watch_pool.py build --latest --if-due --hold" in refresh and "shadow_build.py build --latest --if-due --hold" in refresh
    assert refresh.index("held.py release data/pools data/shadow") < refresh.index("git add -A data/pools data/shadow")
    assert "git add -A data/pools data/shadow" in nightly and "shadow_build.py grade --pending" in nightly
