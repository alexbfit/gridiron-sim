# Week 14 (Sun 12/13) classic: pre-registered shadow arms

Written 2026-12-08 ~20:11Z by track 3, before any week-14 result exists. Grade after the Play-Action (and any other) week-14
standings land. Nothing here changes the live build; these are lab arms replayed on the week-14 pool and matrix.

## Inputs (fixed now)
- Pool: the live week-14 candidates (pool_14_<seed>.pkl, seeds 7/11/13 as the replay produces them), seed-7 matrix
  (2,000 draws) and, separately, the full 10,000-draw matrix (DK-2026-14-main_full).
- Selection baseline: k3 = mean + 3 sd, 35% exposure cap (live). Entered 20 = kept 50 every other (kept[0:40:2]).

## Arms
1. live: k3 + 35%, n 150 / 50 / entered 20.
2. floor: QB-game floor f 0.8 (Q21; lineups with QB in game g >= ceil(P(g is the top fantasy game) x n x 0.8)), n 150 only.
   Status going in: weak lead (T3-62: +1.0 over 11 weeks, t 0.6).
3. news cuts-only (roadmap RM30): the Sunday news overrides applied only when they lower a projection, n 150 / 50 / 20.
4. hcS (single-swap k3 hill-climb, sorted on all draws), n 150: control only; it is dead on synthetic 2024-25 (T3-37/41).
5. full matrix: live selection ranked on the 10,000 draws instead of 2,000 (PR 10 question), n 150 / 50 / 20.

## Metrics (decided now)
- Gap of the best lineup to 1st place; log10 of the best rank; counts of lineups at or above the top-0.1% and top-1% lines;
  entered-20 mean actual points; gap to the hindsight optimum (DK rules) as a secondary.
- Read each arm vs live per seed (7/11/13) and in mean. One week cannot confirm anything: a lead "survives" week 14 if it
  is not worse than live on the mean of the 3 seeds; it "fails" if it is worse by more than 5 points of gap at its n.

## Appended 2026-12-09 ~06:55Z by track 3 (before any week-14 result; existing arms above unchanged)
Concentration arms for the Sunday 20 in $3 20-max Play-Action rooms (roadmap Q262/Q264/Q268/Q279/Q281, researcher Q288/Q290). Order the entered 20 by k3 (live kept50[0:40:2]); idx = 0..19.
6. t3x4+8, single seed (7, also read 11/13): the top 3 of the live 20 entered 4 times each, plus the next 8 distinct (idx 3..10) = 20 entries.
7. rand3of10 (Q290): 3 lineups drawn uniformly from the top 10 of the live 20 (fixed draw: numpy default_rng(14).choice(10, 3, replace=False)), x4, plus the next 8 distinct of the rest in k3 order.
8. control: t3x4+8 from the 3-seed union (pools 7/11/13 deduped, k3 + 35% kept 50, every other 20).
9. control: arm 8 ranked on the 10,000-draw full matrix.
- Grading: real prize in every $3 20-max room of the week-14 main (merge our entries into the board, ties split), ROI, top-1% entries, vs live20 (the 20 distinct, one each), per seed and in mean. One week decides nothing; a "fail" is ROI below live20 in 2+ of 3 seeds AND on the mean.
- g5 template share (T3-81b, if its 5-seed read holds) is NOT pre-registered here; it will be added only before lock if confirmed.

## Appended 2026-12-09 ~10:20Z by track 3 (researcher Q332 / Q336; before any week-14 or TNF 12/10 result; arms above unchanged)
### 10. Sim calibration pack (Q203 + Q330 "dep"), classic week 14
- Pack: MARGIN_SD 12.5 / TOTAL_SD 13.0; OTHER_TGT floor .05 -> .01; team yards 225 + 5.3 x pts (sd 62); depth mults RB2 .9 / RB3 .6 / RB4 .4, WR4 .6 / WR5 .4, TE2 .7 / TE3 .4.
  Code: backtests/track3/resim_patch.py arm dep (+ the SIM_* env SDs) in .github/workflows/t3-resim.yml, seed 7, 2,000 draws.
- When: re-sim base and dep from the same final pre-lock DB state (after the last Sunday pipeline run, before the 1 PM ET lock). Re-sims read the DB, so both arms run in one workflow run.
- Grade (t406.py with W 14): (a) calibration, the pre-stated pass: WR hi/mid bias closer to 0 than base and WR p90 exceedance closer to .10, with no position x tier cell worse by more than 1.0; (b) picks: live 400 pools (7/11/13) ranked k3 + 35% on each arm, n 150/50/20, same metrics as arms 1-5. It "fails" if worse than base by 5+ gap points at any n on the 3-seed mean.
### 11. Same pack, TNF 12/10 MIN@NE Showdown
- Main track captures the TNF inputs (replay-inputs workflow) before the slate is rebuilt; the stored inputs.json must include the DK salaries, which resim_sd_t3.py reads (DK's draft-group CSV drops CPT rows after the slate).
- Re-sim t3base (13.5/10.5), t3sd (12.5/13.0), t3dep (12.5/13.0 + --pack dep), seed 20261209, 10k draws, via .github/workflows/t3-resim-sd.yml with the TNF group / date 2026-12-10 / slate key. Grade with t407.py (tag 2026-12-10): near97 u1, 150 entries, cap none / 5, full + 4 blocks of 2.5k; top-1% and top-0.1% picks, best rank. Same "fail" rule as RM17: judge on hit counts, not the single best rank.

### Grading protocol (Q336; applies to every arm in this file)
1. Actual points: call apply_real_points first, using the DK FPTS from the standings (Q313: the pool's own actuals can be 9-10 points off).
2. Played baseline: Alex's actual entries, read from his rows in the week-14 standings files. Do NOT use weekly/played_top20.txt (only 10/20 matched in Q313).
3. Bars (1st, top-0.1%, top-1%) come from the same standings, per contest; for the room-ROI arms, merge our entries into each real board, split ties, and apply that room's payout table.
4. Record every arm (pass or fail) in ledger-track3.md before any tuning. No arm or threshold changes after a result is seen.

## Appended 2026-12-09 ~10:42Z by track 3 (before any week-14 result)
10b. Same as arm 10, plus a WR-only TAIL_STRETCH of .25 (resim_patch.py arm deptw; T3-119: WR p90 exceedance about .10, p97 about .025 on 2026 wk 3-13). Same run, inputs, grading and fail rule as arm 10. Showdown TNF arm 11 stays on dep (no deptw pack in resim_sd_t3.py).

## Note 2026-12-09 ~10:55Z by track 3 (still before any week-14 result; no arm or rule changed)
T3-121: all earlier re-sims leaked same-week box scores. On leak-free re-sims, arms 10 / 10b (dep / deptw) are negative on history (n50 / n20 top-1% hits 15-17 vs 24 and 5-6 vs 14 over 31 cells). They stay registered and get graded as written, with that prior noted. The Q203 SDs alone are mildly positive on clean data. Run the week-14 re-sims with the "_asof" suffix (no effect pre-lock, but keeps the code path identical): base_asof / dep_asof / deptw_asof. Also add new_asof as arm 10c (Q203 SDs only), registered now.

## Appended 2026-12-09 ~13:50Z by main (Q387; before any week-14 result; arms above unchanged)
### 12. Early Only shadow build (no entries)
- What: on Sunday 12/13, before the 1 PM ET lock, run the full side-slate pipeline (`side-slate` workflow: salaries, Kalshi + props, projections, 10,000-sim, 50 GPP lineups) on DK's Early Only classic draft group, with slate_type `early`, so the slate key is DK-2026-14-early. Nothing is entered.
- Arm: t3x4+8 from that build's k3 order (#1-#3 x4 plus #4-#11), the same rule as the live Sunday 20 (PR 10). Also record the 20 distinct (#1-#20) as the control.
- Inputs are frozen at the build's run time (the last pipeline pass before lock). No re-run after any 1 PM kickoff.
- Grade:
  - (a) If a real Early $3 20-max board is available (Alex's standings export, or any later archive), merge our 20 into it, apply the payout table and split ties. Record prize, ROI, top-1% entries and the best rank.
  - (b) Otherwise, use DK actual points (apply_real_points route; ESPN box scores from Actions if no standings). Record the best lineup's points, the gap to the hindsight optimum, and the t3x4+8 vs 20-distinct mean points.
  - Record (a) or (b) in ledger.md under Q387 whatever the result. One week decides nothing; this only starts the live 2026 record for Early.

## Update 12/9 ~13:55Z: Q203 is now LIVE
PR 14 (MARGIN_SD 12.5 / TOTAL_SD 13.0) merged with Alex's OK, squash b32be90. From TNF 12/10 on, the live sim uses the new SDs. The shadow arm is now the OLD SDs (13.5 / 10.5, set through env SIM_MARGIN_SD / SIM_TOTAL_SD in a dry-run re-sim). Grade new (live) vs old (shadow) the same way as pre-registered; the sign convention flips.

## Appended 2026-12-09 ~15:35Z by main (Q401; before any week-14 result; arms above unchanged)
### 13. Sun-Mon shadow build
- Same as arm 12, on DK's Sun-Mon classic draft group (week 14: 157850, 14 games; side-slate `group=sunmon slate_type=sunmon props=true`, key DK-2026-14-sunmon), run in the same Sunday pre-lock window, from the same scheduled task.
- Arms: t3x4+8 (#1-#3 x4 plus #4-#11) and the 20 distinct as the control. No late swap. The lineups are frozen at the pre-lock build; Q391's SNF/MNF swap value is NOT graded here.
- Grade: same (a)/(b) rule as arm 12, against the Sun-Mon $3 20-max board ("Play-Action (Sun-Mon)" or whichever room the side-slate log's ROOM lines flag), after MNF ends. Record it under Q401 in ledger.md whatever the result.
- Note (12/9 15:16Z): Alex chose to ENTER Early Only and Sun-Mon $3 20-max rooms from Sunday 12/13 (20 lineups each, t3x4+8). If he enters, arms 12/13 are graded on his real entries (read from his rows in the standings), and the shadow build is the pre-lock reference.

## Appended 2026-12-09 ~16:15Z by main (Q408; before any week-14 result; arms above unchanged)
### 14. SaberSim-means shadow (main and Early)
- Why: T3-145. On 2026 Early, t3x4+8 makes +56% on our blend vs +234% on SaberSim means (top-1% hits 8 vs 21). Alex's SS subscription lapses ~12/15, so week 14 is the only live SS-vs-blend read.
- Inputs: SaberSim's pre-lock DK projections for the week-14 main and Early Only slates, pulled Sunday 12/13 between 10:00 and 12:30 PM ET (before the 1 PM lock). The pull time is recorded with the data. If the pull fails or comes after any kickoff, this arm is void; it isn't re-run.
- Build: the same live builder settings as each slate's live build. Use the 2026 SaberSim setup (`--ext-file <ss.csv> --ext-sim 1.0`, as the 9:30 task's SaberSim branch does) through build_lineups as a dry run (no --save, no entries). Then t3x4+8 (#1-#3 x4 + #4-#11), plus the 20 distinct as the control.
- Grade: against the same boards and rules as arms 6 (main) and 12 (Early): real $3 20-max room prize with ties split, ROI, top-1% entries. Report each slate's SS minus blend by ROI and top-1% hits. One week decides nothing; it only checks the sign of T3-145 live.
- Note 12/9 16:25Z (main): Alex chose to build the REAL Early entries on SaberSim means. Arm 12's entry build is now side-slate with ss_file (SaberSim 1.0, runner-only copy; the main build is unaffected). The blend Early build (slate_type earlyb) becomes the shadow. Arm 14's Early SS-vs-blend comparison is unchanged, with the roles swapped.
- Note 12/9 16:33Z (main): Alex REVERSED the choice at 16:28Z. Real Early entries run on OUR projections (blend). SaberSim is a no-entry shadow only (slate_type earlyss). Arm 12 is as originally written; arm 14 compares the SS shadow against the entries.

- (12/9 17:57Z) Alex on the roadmap card: "Keep Sun-Mon, skip Early". Sunday 12/13 REAL entries: Sun-Mon $3 20-max room only (arm 13, t3x4+8, our projections). Arm 12 (Early) is now a no-entry shadow, graded the same way. Arm 14 (SaberSim) stays a shadow. Main slate unchanged.

## Appended 2026-12-09 ~22:00Z by main (researcher Q453; BEFORE TNF 12/10 kickoff and any week-14 result; arms above unchanged)
### Primary metric, seeds and pass bar for every TNF 12/10 Showdown variant (a)-(n) and week-14 arms 12-14
Why: T3-144 (re-sim seeds matter), Q443 (lab draw sets add ~38 points of noise), Q424 (mean field percentile has ~1.5x the power of ROI). These rules are fixed now and can't be changed after a result is seen.

**TNF variants (tnf_grade.py, tag 2026-12-10, real field = Alex's standings export of the main TNF Showdown room; also any small-field room he exports, read separately).**
- Reads: 5 per variant. The full 10k-draw matrix plus 4 disjoint blocks of 2.5k draws act as the seed set for every matrix-only variant (a, c, d, e, f, g, j, k, m, n, plus the 3- and 20-entry sets). Re-sim variants: (l) runs resim_sd.py at 3 seeds (20261210, 20261211, 20261212) for the live 12.5/13.0 SDs and the old 13.5/10.5 shadow, plus a same-seed re-draw control (base re-sim at a 4th seed, 20261213). (b) market tilt runs on the same 5 reads (roadmap rm9.py).
- Primary metric: mean count of our 150 lineups in the real top 1%, over the 5 reads. Secondary: mean top-0.1% count, total solo top-3 (rank <= 3 with no real field copy). Best and 2nd-best rank are reported only, never judged (RM17).
- Baseline per variant: the same matrix's live cap5 for capped variants (a, c, e cap5, f is no-cap so vs (d), j cap5, k cap5, m cap5, n cap5); (d) no cap for no-cap variants (e/n/m/j/k no cap, f). Variants (e), (g), (n) are read on their own matrices (kd, kfix, kdK) against orig's same selection.
- Bar (one game decides nothing; it can only veto or agree):
  - FAIL: below its baseline in at least 4 of 5 reads AND a mean deficit of 1.0+ top-1% picks.
  - AGREE: above its baseline in at least 4 of 5 reads.
  - Otherwise NEUTRAL.
  - For (n) kdK, the kicker re-correlation PR (research/patches/kdK_showdown.patch) goes ahead unless (n) FAILS at cap5 or no cap. For every other variant, nothing goes live on TNF alone. It only enters the Q454 pooled record.
- 3-entry and 20-entry sets: primary = mean real-field percentile of the entries over the 5 reads (Q424-style; top-1% counts are too sparse at n 3/20). Same FAIL/AGREE rule with a .05 percentile margin instead of 1.0 picks.

**Week-14 classic arms 12 (Early shadow), 13 (Sun-Mon, ENTERED), 14 (SaberSim shadow).**
- Primary metric: mean field percentile of the 20 entries (t3x4+8, copies counted) on the real $3 20-max board for that slate (share of other entries beaten, ties half; clock.py's definition). Secondary: ROI on the room's payout (merged and tie-split for shadows) and top-1% count. Best rank reported only.
- Seeds: the live build is one run (it's what gets entered), so arm 13 is graded as entered. For the shadows (12, 14) also report the 20-distinct control from the same build. No re-sims. If roadmap's labx pools exist for the slate, add the lab re-rank at seeds 7/11/13 as a noise band.
- Bar: one Sunday decides nothing. Each arm's percentile goes into the Q454 pooled record (one row per arm per week, research/live/clock.csv; shadows go in as slate "<slate>-shadow"). Decisions use the pooled record only: Q424 thresholds (.45 / .49 / .52 after 4 / 8 / 16 Sundays) and Q432's Bayes rooms. Early comes back as an entered slate only if its shadow pooled percentile clears .49 over 6-8 Sundays (Q425). Arm 14 (SS minus ours, percentile difference) is report-only: SaberSim is never entered.
