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
- `sd_test.py`: Showdown on the 53 real 2024 contests (research/showdown-cache sd2024 + props_synthk2_sc_2024): every legal CPT+5 lineup, top 4,000 by mean, near97 ranking, graded on the real fields.
- `fullweek.py`: raw (no props) means for every player with recent usage, every game of a week -> research/projections/pbp_raw_means.csv.

## Results (12/9)
- Raw projections, 2025 hold-out (32 Milly labs, lab mean >= 4): r .548 vs .531 for the live box sim on the same inputs (SaberSim .565). QB .379 / .352, RB .575 / .542, WR .470 / .455, TE .408 / .416, DST .335 / .354.
- Role correlations vs real: RMSE .045 (pbp) vs .058 (box) vs .057 (lab copula).
- Game variance with no tuning (2024): margin SD 11.9, total 12.7, team corr +.06 (real 12.5 / 13 / +.05).
- Classic picks (re-rank 5 genlab pools x 32 slates, 3 sim seeds, means matched): neutral vs box, every slate-level |t| < 1.
- Showdown picks (53 real contests, 3 seeds): neutral (150-entry prize +3-6% with 10k draws vs the live 2k; gone at equal draws).

## Round 2 (12/9 PM): pre-game injury report, depth chart, backup QB (`info.py`; TE snap trend tested and dropped)
- Raw projections vs nflverse actuals, players who played: 2025 r .602 -> .627, 2026 wk 4-13 .614 -> .638 (QB .31 -> .46).
  Projections thread (2026 no-props players): .224 -> .348 vs live board .388, SaberSim .466; a blend adds ~0.
- 2024-25 Milly picks (pbpi, 3 seeds): 2025 better than box (n50 top-1% 112 vs 82, n20 46 vs 29), 2024 worse (69 vs 86, 30 vs 43). Mixed.
- Showdown (53 real 2024): neutral.
- 2026 wk 3-12 vs the live stored matrix (`wk26.py`): n150 -0.2..-1.1 top5, n50 -2.8..-4.5 (wk t ~ -2.5), n20 -4.6..-7.7. No live re-draw
  control here (the pools were generated on that matrix), but the n50 / n20 losses are bigger than the known re-draw effect.
- Game-script odds per t375 game (`scripts_t375.py`) for the roadmap track: research/pbpsim/game_scripts_t375.csv.
