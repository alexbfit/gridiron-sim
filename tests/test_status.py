"""IR tag vs this week's official report (DK's IR tag is set at the early-week salary import)."""
import build_lineups as bl
import simulate as sim


def test_ir_with_questionable_report_is_active_q():
    assert sim.eff_status("IR", "Questionable") == "Q"
    assert bl.eff_status({"status": "IR", "injury_report": "Questionable"}) == "Q"


def test_other_tags_unchanged():
    assert sim.eff_status("IR", None) == "IR"
    assert sim.eff_status("IR", "Out") == "IR"
    assert sim.eff_status("O", "Questionable") == "O"
    assert sim.eff_status("Q", "Out") == "OUT"
    assert bl.eff_status({"status": "IR", "injury_report": "Doubtful"}) == "IR"
    assert bl.eff_status({"status": None, "injury_report": "Out"}) == "OUT"
    assert bl.eff_status({"status": "Q", "injury_report": None}) == "Q"
