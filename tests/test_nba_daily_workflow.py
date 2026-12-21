"""nba-daily.yml: GitHub's late timer must not rebuild (and overwrite) a day that is already built."""
import datetime as dt
import os
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
import yaml

STEPS = yaml.safe_load((Path(__file__).resolve().parent.parent / ".github/workflows/nba-daily.yml").read_text())["jobs"]["nba"]["steps"]


@pytest.mark.parametrize("event,built,skip", [("schedule", True, True), ("schedule", False, False), ("workflow_dispatch", True, False)])
def test_gate(tmp_path, event, built, skip):
    if built:
        d = tmp_path / "data/sports/nba" / dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()
        d.mkdir(parents=True)
        (d / "projections.csv").write_text("x")
    out = tmp_path / "out"
    out.touch()
    script = next(s["run"] for s in STEPS if s.get("id") == "gate")
    subprocess.run(["bash", "-e", "-c", script], cwd=tmp_path, check=True, env={**os.environ, "GITHUB_EVENT_NAME": event, "GITHUB_OUTPUT": str(out)})
    assert ("skip=true" in out.read_text()) is skip


def test_every_later_step_respects_the_gate():
    i = next(k for k, s in enumerate(STEPS) if s.get("id") == "gate")
    assert all("steps.gate.outputs.skip != 'true'" in str(s.get("if")) for s in STEPS[i + 1:])
