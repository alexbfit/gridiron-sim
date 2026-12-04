"""The standard test bed. Every new test runs on this, so results can be compared with each other.

Change it only on purpose, and say so in the write-up: a result on a different bed is not comparable with the index.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

SEASON = 2026
WEEKS = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]        # main slates replayed (add a week once its results are in)
SEEDS = [7, 11, 13]                               # 7 is the seed the Sunday build uses
LIVE_SEED = 7

# The Sunday build, as run since 2026-12-01. The projection flags ($SS) are added per week by jobs/ext_projections.py.
SUNDAY_FLAGS = "--contest gpp --n 50 --candidates 8 --stack 2 --bringback --max-exp 0.35 --min-uniq 4 --fade 0 --rank k3"
RANK = "k3"                                       # mean + 3 sd of the simulated total; p90 before 2026-12-01
ENTERED = slice(0, 40, 2)                         # the 20 entered: every other of the 50 (#1, 3 ... 39)

# Contests the entries go in (sizes and fees as of 2026-12-06; payout tables: weekly/pay.py -> payouts.json)
CONTESTS = {"play_action": dict(fee=3, entries=198176, max_entries=20), "front_four": dict(fee=4, entries=8917, max_entries=20)}

# What every test reports, in this order. Dollars last: they hang on one or two finishes.
MEASURES = ["average points per lineup", "best lineup minus 3rd place", "lineups in the top 1% and top 0.1% of the real field",
            "weeks better out of weeks tested", "standard error across weeks (seeds averaged within a week)", "dollars, as a footnote"]


def field_weeks():
    """Weeks with a real contest field on disk (harness/hx.py STANDINGS)."""
    import hx
    return sorted(w for w, p in hx.STANDINGS.items() if os.path.exists(p))
