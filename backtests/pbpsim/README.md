# pbpsim: play-by-play NFL game simulator (lab prototype, 12/9/2026)

Plays every snap of every game N times (vectorised over simulations), then scores DraftKings points. Not used by `jobs/`.

- `prep.py`: nflverse play-by-play 2016-2026 (GitHub releases) -> one play table.
- `models.py`: league models for season S, fit only on seasons < S (season weight 0.8 per year back): dropback vs designed run
  (down x distance, field position, score x time), 4th-down go / FG / punt, FG make by distance, PAT, two-point decisions by score
  and time, empirical outcome pools (completions by target position, zone and down class; designed runs by ball-carrier position;
  sacks; scrambles; fumbles; INT / fumble return TDs; punts; kickoffs), seconds between snaps by result and situation, penalties
  (pre-snap, play-wiping and added-on, by kind and side), wind effects on completion, pass rate and FG make; team and referee-crew
  penalty rates as of the week.
- `asof.py`: as of (S, W): head-coach pass-rate-over-expected and 4th-down aggressiveness offsets, team pace, player usage
  (target / carry share on the current team, red-zone and goal-line multipliers), catch rate and yards-per-catch / carry vs
  expected, QB sack / scramble / INT / accuracy / yards multipliers.
- `engine.py`: the snap loop. Also timeouts, the two-minute warning, kneel-downs, end-of-half kicks, overtime, in-game injuries
  (backup QB takes over), safeties, return TDs. DK points incl. DST and kicker.
- `slate.py`: runs a SaberSim Milly lab slate. Team offense efficiency is calibrated to the spread / total; player usage is
  adjusted until sim means hit the target means (props / projections), then draws are rescaled to the exact target.
- `box.py`: the live `jobs/simulate.py` run on the same as-of nflverse inputs, for a like-for-like comparison.
- `run_arms.py`, `evalx.py`, `picks.py`: produce matrices, grade projection accuracy / role correlations / tails, and re-rank
  the fixed genlab pools on the real Milly fields (track 3's t375 labs).
