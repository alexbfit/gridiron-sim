import io
import sys
import urllib.error
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "jobs"))
import fetch_dk_salaries as F  # noqa: E402


class Resp(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


def fake(codes, seen):
    def urlopen(req, timeout=60):
        seen.append(req.get_header("User-agent"))
        c = codes.pop(0)
        if c != 200:
            raise urllib.error.HTTPError(req.full_url, c, "x", {}, None)
        return Resp(b"ok")
    return urlopen


def test_403_retries_plain_ua(monkeypatch):
    seen = []
    monkeypatch.setattr(F.urllib.request, "urlopen", fake([403, 200], seen))
    assert F.fetch("https://x") == b"ok"
    assert seen[0].startswith("Mozilla") and seen[1] is None      # browser UA, then urllib's default


def test_403_everywhere_pauses_then_raises(monkeypatch):
    seen, naps = [], []
    monkeypatch.setattr(F.urllib.request, "urlopen", fake([403] * 4, seen))
    with pytest.raises(urllib.error.HTTPError):
        F.fetch("https://x", _sleep=naps.append)
    assert len(seen) == 4 and naps == [8]


def test_other_errors_not_retried(monkeypatch):
    seen = []
    monkeypatch.setattr(F.urllib.request, "urlopen", fake([404], seen))
    with pytest.raises(urllib.error.HTTPError):
        F.fetch("https://x")
    assert len(seen) == 1
