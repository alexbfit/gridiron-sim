# Contest-sim field calibration (12/18/2026, thread "Fix contest sim's top-finish odds")

Question: the `--odds` report (first drafted in the never-merged PR 31) read about 2x too high at the top. T3-194 showed the
sim's player tails are fine against the real field, so the modeled field was the suspect. This lab measures the field model
directly and fixes it. Shipped code: `jobs/contest_sim.py` (fitted_field, odds_core, field_odds), `jobs/build_lineups.py --odds`.

## Lab
- 2026 weeks 3-13: the 11 real Millionaire fields (118-162K real lineups each, project files research/t3pools26/field26.tgz),
  the stored pools (pool26.tgz), genlab f100_live 400-candidate pools (gen26.tgz), as-of 10k re-sims seeds 7/11/13
  (branch claude/project-thread-dc3taf, backtests/packed/resim/live10k_asof*_c) rescaled to props (f100 = live since PR 41).
- `real.py` then `real2.py`: score EVERY real field lineup in every 5th draw (2,000 draws) and store, per draw, the real
  field's 1st / 10th / top-0.1% / top-1% lines and the exact number of real entries ahead of each of our entered 20
  (k3, 35% cap, top 3 x4 + next 8).
- `ev3.py` / `ev4.py`: sample a modeled field (20K lineups) per week-seed under each variant, run the production odds math
  (`cs_new.py` = contest_sim.odds_core) and compare with the exact odds against the real field in the same draws.
- Setup: git archive the three resim dirs to /home/user/rs, untar field26 to /home/user/f26, pool26 to /home/user/f26/pool,
  gen26 to /home/user/lab. `own2425.py` trains the 2024-25-only ownership model (player files on branch claude/project-thread-f0tkmk).

## Trap found (affects research/q706 too)
Keeping only the top 40-50K field lineups by mean + 2.5 sd before taking per-draw lines understates the real lines by
6-10 points (top 1% 182 vs 192, 1st 245 vs 251): the lineups that top a given draw are the ones holding that draw's boom
players, not the ones with the best average ceiling. Q706/Q707's "sim P(1st)" numbers used that shortcut and are too high.

## Result (ev4.log; modeled-field odds / real-field odds, sums over 33 week-seeds)
| field model | top 1% | top 0.1% | top 10 | 1st | E[prize] |
|---|---|---|---|---|---|
| heuristic ownership + RM43 (PR 31 draft) | 1.95 | 1.92 | 1.56 | 1.03 | 1.33 |
| trained ownership fed our props projection (today's live own_used) | 0.65 | 0.37 | 0.14 | 0.05 | 0.12 |
| trained ownership fed the public-view projection (shipped) | 1.18 | 1.11 | 0.91 | 0.71 | 0.83 |
| same, ownership model trained on 2024-25 only (true hold-out) | 1.29 | 1.23 | 1.09 | 0.88 | 1.00 |
| real ownership + RM43 | 1.11 | 1.16 | 1.19 | 1.11 | 1.17 |

Per week the shipped model's log-ratio sd is .29 (top 1%) / .58 (top 0.1%) vs .38 / .68 for the draft and .54 / .93 for
our-projection ownership. Typical (geometric-mean) week: 1.24x / 1.26x.

## What was learned
1. The draft's 2x came from the heuristic ownership: its field's top-1% line sits 11 points under the real one.
2. Better ownership accuracy alone does not fix it. The trained model fed OUR projection (avg miss ~1.0 vs 1.6) overshoots
   the other way (0.37x at top 0.1%): the modeled field piles onto the players our lineups were built on. Fed SaberSim's
   projection the same model reads 1.05 / 1.02 (run2a). The field has to be predicted from what the public believes.
3. Pre-lock stand-in for the public view: each propped player's projection at props weight .55 (the blend cl_own was
   trained with). A fitted consensus (our projection + model projection + salary, `pubfit.py`) and belief-noise scenarios
   (run2b/2c, ev3) did not beat it; noise made the odds read higher.
4. Ownership-model input matters beyond this report: cl_own fed the live 100%-props projection has avg miss 0.8-2.0 by
   week (2.02 in week 12) vs 0.75-1.2 fed the .55 blend. Flagged to the ownership thread.
5. Tail: past the sample's top 50 the field's count ahead is exp(-((t-u)/b)^1.10), not exponential (which put the 1st-place
   line 5.5 points and the 10th-place line 2 points too high from a 20K sample; 1.10 is within ~1 point on 4 test weeks).
6. RM43 structure tweaks (salary floor, chalk share, stack boosts) move the real-ownership row by .03 at most.

## Limits
- "Truth" is the same lineups against the real field in our sim. Against real results 2026 ran hot (20 top-1% and 6.3
  top-0.1% finishes per seed vs 13 / 3.1 predicted) on three weeks; top-10 / 1st / prize cannot be checked on 11 weeks.
- CS1's 2024-25 boards were not re-run: there the real-field oracle read as high as the fitted field (2024: 93 predicted
  vs 5 real top-1%), so that overconfidence is the 2024-25 lab's SaberSim-quantile draws and pools, not the field model.
- Fields are Millionaire fields; a $3 20-max room is reshaped with `--room` (own_model.by_room) but not separately graded.
