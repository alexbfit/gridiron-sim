# Research ledger, track 3 (thread "Run third backtest track in parallel")

Same footing as ledger.md: baseline = the builder's real selection (live 400 per builder seed 7/11/13, k3 sort on the
seed-7 matrix, 35% cap); classic tune weeks 3-6, hold 8/10/11/12 (Play-Action fields); n 150 and n 50; numbers are mean
gap of the best lineup to 1st (+/- sd across the 3 seeds), lineups >= top-0.1% summed over week-seeds, and "first" =
week-seeds where the kept set holds a 1st-place score. Scripts: backtests/track3/ on branch claude/project-thread-dc3taf.
Progress metric: held-out weeks where the max-entry (150) set contains a 1st-place score.

## T3-01 (13:10-13:18Z): the modelled pre-lock field as the candidate pool (track3/t301.py)
- Hypothesis: the builder's field sampler (20K lineups, projected ownership, rng seeds 7/11/13) holds lineups closer to
  1st than our 400 (its pool best is often within 7-17 points), and the sim can pick them out.
- n 150 tune | hold: c35 -37.7 | -39.6 (top01 5 | 8); field k3 -42.0 | -42.6; field win count -44.1 | -49.8; field top-0.1%
  rate -46.0 | -39.3 (top01 2 | 3); rules-filtered versions -48.8 to -51.1 | -41.0 to -41.7; live 400 + rules-filtered
  field by top-0.1% rate -37.5 | -39.3 (top01 5 | 6). n 50: every field variant 8-18 worse; union -42.0 | -49.3.
- Verdict: rejected. The field pool does hold near-winners, but no sim score finds them; only 3% of it passes our rules.

## T3-04 (13:13Z): audit for queue Q14 FLEX mix, Q15 DST + own RB, Q18 chalk RB (track3/t304.py)
- Weeks 3-6, 8, 10-12, averages of weekly shares. Real top-0.1% | field sample | our live 150 (3 seeds):
  FLEX RB 44.5% | 37.2% | 50.0%; WR 27.8% | 35.0% | 41.6%; TE 27.8% | 27.8% | 8.4% (0% since week 4: --max-te 1).
  DST + own RB 23.7% | 18.5% | 10.8%. One of the 2 highest projected-owned RBs 60.3% | 44.8% | 46.5%.
- Sim corr(DST, own RB1) 0.13; realized corr of (actual - proj) -0.00 (171 pairs).
- Verdict: Q14 we already favour RB FLEX (no test). Q15 we hold DST + own RB at half the winners' rate, though the
  realized correlation is ~0 (the sim's 0.13 is too high). Q18 winners hold a chalk RB more often (60% vs 47%), hold
  weeks mixed. Q15 and Q18 tested as reserved shares in T3-05; TE FLEX in winners is noted (R23 tested max TE 2).

## T3-03 (13:15-13:38Z): a ranker learned from real top-1% lineups (track3/t303.py)
- Hypothesis: the real fields (8 weeks x ~200-300K entries) show which pre-lock lineup traits reach the top 1%; ranking the
  live 400 by that beats k3. Gradient boosting on salary, projection, projected ownership (sum, log-product, QB), stack and
  bring-back shape, punts, QB salary/proj and the sim's mean/sd/k3, z-scored on the week's modelled field. Trained on all
  top-1% entries + 30K random entries per week. Tune weeks scored leave-one-week-out; hold scored by a model on all of 3-6.
- n 150 tune | hold: c35 -37.7 | -39.6 (top01 5 | 8); ml -36.1 | -43.4 (7 | 1); ml + k3 rank average -36.4 | -44.2 (9 | 2).
  n 50: c35 -41.5 | -40.6; ml -58.1 | -68.8; mix -49.1 | -54.8.
- Verdict: rejected. A small tune gain at n 150 reverses on hold, and n 50 collapses. What reached the top 1% in past weeks
  does not carry to new weeks beyond what k3 already captures.

## T3-06 (13:20-13:38Z): reserved share of lighter stacks (queue Q11, track3/t306.py)
- Extras: MILP optimum per sim draw (400 per week-seed) with QB + 1 own + bring-back (s1b1) or QB + 2 own and no
  bring-back (s2b0). 15% / 30% of n reserved for extras by k3, rest live 400 by k3, joint 35% cap.
- n 150 tune | hold: c35 -37.7 | -39.6; s1b1 15% -40.7 | -39.5, 30% -40.0 | -39.8; s2b0 15% -41.1 | -38.2, 30% -38.9 | -38.5
  (top01 hold 8 for all). n 50: c35 -41.5 | -40.6; every variant worse on tune (-46.0 to -50.2) and on hold except s2b0 15%
  hold -41.2.
- Verdict: rejected. Lighter stacks lose on tune at both sizes; the +1 point on hold at n 150 is inside the seed sd.

## T3-07 (13:38-13:42Z): game-level leverage quotas (queue Q10, track3/t307.py)
- Per game: ptop = share of sim draws where the game's fantasy total is the slate's highest; fshare = the game's QBs'
  projected ownership share. QB-game quotas in the n proportional to ptop, ptop/fshare (lev) or ptop/sqrt(fshare); live 400
  by k3 + 35% inside the quotas, then filled by k3.
- n 150 tune | hold: c35 -37.7 | -39.6 (top01 5 | 8); ptop -38.4 | -38.3 (4 | 9); lev -36.8 | -38.3 (5 | 9).
  n 50: c35 -41.5 | -40.6; ptop -46.1 | -43.8; lev -46.1 | -47.7.
- Verdict: rejected. lev at n 150 is +0.9 / +1.3 (inside the seed sd); at n 50 (the Sunday size) every quota loses 4-7.

## T3-09 (~13:34Z): k3 stability and metric noise (queue Q19 + Q13, track3/t309.py)
- Only one sim matrix exists, so (a) is a split-half check: k3 from draws 0-999 vs 1000-1999 on the live 400.
  The two picks share 64% of the 150 and 41% of the 50; their best lineups differ by sd 7.9 (n 150) / 12.1 (n 50) points.
  The top of the k3 ranking is nearly flat, so a large part of the "seed noise" is plain sim-draw noise in the selection.
- (b) Paired differences vs c35 over 24 week-seeds (t = mean / se). Example, cap 25% at n 150: gap -1.8 (t -2.1), log10
  rank of best -0.09 (t -1.9), top-1% count -1.3 (t -3.2), top-0.1% -0.17 (t -2.1). mean-sort at n 50: gap -8.2 (t -3.3),
  log rank t -2.9, top-0.1% t -2.1, avg points t -2.5. cap 50%: gap ~0 but avg points +3.1 (t +2.5).
- Verdict: use paired t over week-seeds as the standard read. The top-1% count separates rules at least as well as the gap
  to 1st, and log rank tracks the gap. More draws for the final sort (live has 2,000 here) is a candidate live idea: the
  half-draw picks disagree on a third of the 150.

## T3-10 (~13:36Z): ownership only as a tie-break among near-equal k3 (track3/t310.py)
- score = k3 - lam x summed projected ownership (lam 0.05 / 0.1 / 0.2), or k3 + mu x summed log ownership (mu 0.5 / 1).
- n 150 tune | hold: c35 -37.7 | -39.6; all variants -37.7 to -39.2 | -38.9 to -39.9, top01 unchanged (5 | 8).
  n 50: c35 -41.5 | -40.6; every variant worse on tune (-45.0 to -49.5) and hold (-41.2 to -43.6).
- Verdict: rejected. Even a light ownership tilt costs at n 50; k3 alone stays.

## T3-05 (13:16-13:50Z): reserved shares for DST + own RB and for a chalk RB (queue Q15 + Q18, track3/t305.py)
- Extras: MILP optimum per sim draw (builder rules, 400 per week-seed) where the DST has an own-team RB (dstrb), or the
  lineup holds one of the 2 highest projected-owned RBs (chalk). 15% / 30% of n reserved, rest live 400, joint 35% cap.
- n 150 tune | hold: c35 -37.7 | -39.6 (top01 5 | 8); dstrb15 -40.3 | -38.1; dstrb30 -42.5 | -37.9; chalk15 -40.1 | -36.0
  (4 | 9); chalk30 -38.4 | -35.9 (6 | 8). n 50: c35 -41.5 | -40.6; dstrb15 -43.0 | -43.1; dstrb30 -46.4 | -46.9;
  chalk15 -47.9 | -40.1; chalk30 -45.2 | -41.1.
- Verdict: rejected. DST + own RB loses on tune at both sizes (and its real correlation is ~0, T3-04). chalk30 is a weak
  lead at n 150 only (tune -0.7, hold +3.7, outside the 1.1 seed sd) but loses 3.7 on tune and 0.5 on hold at n 50.

## T3-08 (13:42-13:52Z): Showdown audit on the 107-game synthetic set (queue Q05-Q09, track3/t308.py)
- Optimum lineup | 10 best lineups | near97 u1's 150. Spread/total proxied by summed team projections (tertiles).
  Favored-team captain 60.7% | 61.8% | 68.8%. DST in lineup 39.3% | 41.0% | 51.3%. Pass-game captain with an opposing
  pass-game player (or a non-pass captain) 95% for all three. 4+ players from the favorite 48.6% | 44.9% | 52.4%.
- Team split (bigger side): close games 3-3 44% | 38% | 26%, 5-1 11% | 12% | 26%; mid spread 3-3 29% | 34% | 24%, 5-1 14% |
  19% | 29%; lopsided 3-3 36% | 34% | 22%, 5-1 17% | 19% | 33%. near97 builds 5-1 onslaughts about twice as often as
  they win, at every spread, and 3-3 splits too rarely.
- Captain position by total: low total TE 19% | 18% | 8%; high total QB 28% | 22% | 19%, RB 17% | 25% | 34%.
- Verdict: Q07 no gap (no test). Q09: the opposite of the hypothesis; lopsided games don't need more onslaughts, and we
  already over-build them. Tests next (T3-11): cap 5-1 splits, a 3-3 minimum, a DST cap, then captain-position tweaks.

## T3-12 (~13:38Z): does the final sort need more sim draws? (track3/t312.py)
- Lab proxy (one 2,000-draw matrix): k3 on 250 / 500 / 1,000 draws (disjoint blocks, averaged) vs all 2,000. Live 400, 35%.
- n 50 tune | hold: 250 -48.0 | -46.0; 500 -46.5 | -44.0; 1,000 -45.8 | -43.7; 2,000 -41.5 | -40.6 (top01 hold 2.8 / 4.0 /
  5.0 / 6.0). Steady gain with draws on both splits. n 150: flat (-38.3 to -39.6 hold).
- Verdict: lead for the live build. At n 50 (the Sunday size) the sort is still improving at 2,000 draws, which supports
  ranking on the full 10,000 (`--matrix full`, already run in the shadow build since 12/6). Round 23 (2024-25, p90, n 150)
  found +0.9 +/- 1.0; that matches the flat n 150 here. Check the shadow build's 12/6 and 12/13 results when graded.

## T3-11 (~13:35-13:44Z): Showdown team-split and DST caps (from T3-08, track3/t311.py)
- 107 synthetic games (synth13 salary map), near97 u1 order with quotas. Optimum / top-10 hits, tune 46 games | hold 61:
  base 2 / 11 | 7 / 23; no 5-1 at all 3 / 11 | 9 / 20; 5-1 <= 15% 3 / 11 | 8 / 19; 3-3 >= 35% 2 / 11 | 4 / 22;
  DST <= 40% 3 / 12 | 5 / 22; all three 3 / 11 | 5 / 17. Mean log10 best rank: base best or tied on both splits.
- Verdict: rejected. Building fewer onslaughts moves the optimum count by 1-2 games (noise) and costs top-10 hits on hold.
  The audit gap (we build 5-1 twice as often as it wins) does not cost us the optimum.

## T3-13 (~13:40Z): optimise k3 directly by hill-climbing live candidates (track3/t313.py)
- Hypothesis: the builder's candidates come from a MILP and are then sorted by k3, so they are not k3-optimal. Best
  single-player swap (same position, salary <= 50K, builder rules, TE 1) that raises k3, repeated up to 6 times, on the
  top 120 live candidates. Average k3 gain 1.4-3.0 points. Pool = live 400 + climbed; k3 + 35%.
- n 150 tune | hold: c35 -37.7 | -39.6 (top01 5 | 8); hc -37.4 | -36.5 (top01 2 | 14). n 50: c35 -41.5 | -40.6; hc
  -45.4 | -40.6 (1 | 4). Climbed lineups alone: much worse (-50.6 | -46.0).
- Verdict: lead at n 150 (hold +3.1, outside the 1.1 seed sd, top-0.1% hits 8 -> 14), not at n 50 (tune -3.9).

## T3-15 (~13:43Z): hill-climb split-draw check for noise-fitting (track3/t315.py)
- Climb all 400 live candidates on draws 0-999. hc = sort on draws 1000-1999 (c35 also on 1000-1999 here, so both are
  weaker than the full-draw baseline); hcx = sort on all 2,000.
- Same-half read, n 150 tune | hold: c35(B) -38.9 | -37.0 (3 | 8); hc -40.3 | -35.9 (3 | 13). n 50: c35(B) -44.9 | -46.0;
  hc -44.7 | -42.7. Paired over week-seeds, hold top-0.1% t +2.2 (4 wins, 0 losses) at n 150.
- hcx against the true full-draw baseline (c35 -37.7 | -39.6, n 50 -41.5 | -40.6): n 150 -36.7 | -35.1 (top01 7 | 15),
  n 50 -45.8 | -38.8.
- Verdict: the n 150 gain survives selection on draws the climb never saw, so it is not just noise-fitting. n 50 stays
  mixed (tune worse in 2 of 3 versions; one week-seed, week 6 seed 11, where live already beat 1st, drives the tune mean).
  Clean three-way rerun in T3-17.

## T3-02 (13:12-13:50Z): optimizer "randomness" pool (track3/t302.py)
- Candidate = MILP optimum (builder rules) of mean + lam x (draw - mean), lam 0.35 / 0.6 / 1.0 (1.0 = R53's per-draw
  optimum); 400 draws per week-seed (seed 7 = draws 0-399, 11 = 400-799, 13 = 800-1199). k3 + 35% on all 2,000 draws.
- n 150 tune | hold: c35 -37.7 | -39.6 (top01 5 | 8); pools alone: m0.35 -39.3 | -41.8, m0.6 -42.0 | -43.1, m1.0 -44.1 |
  -41.0 (top01 0-2 on hold). Live 400 + pool: u0.35 -39.6 | -37.7 (9 hold), u0.6 -37.3 | -38.6, u1.0 -36.9 | -39.4.
  n 50: c35 -41.5 | -40.6; m pools -46.7 to -57.7 | -46.4 to -47.7; u0.35 -45.4 | -38.3; u0.6 -42.3 | -40.6.
- Verdict: rejected. Partial-noise pools are worse than the live 400 alone; mixing them in flips sign between tune and hold.

## T3-16 (~13:45Z): hill-climb with relaxed rules (track3/t316.py, split protocol of T3-15)
- te2 = climb may put a 2nd TE in FLEX; qbrb = climb may add the QB's own RB. hcx = sort on all 2,000 (true baseline
  c35 -37.7 | -39.6, n 50 -41.5 | -40.6; plain hcx -36.7 | -35.1, n 50 -45.8 | -38.8).
- te2 hcx: n 150 -33.6 | -36.5 (top01 12 | 12); n 50 -43.7 | -41.0. qbrb hcx: n 150 -37.5 | -38.9 (11 | 9), 2 tune
  week-seeds with 1st; n 50 -43.3 | -40.8.
- Verdict: TE FLEX climbing helps tune at n 150 (+4.1, mostly week 3, when TE FLEX was still allowed live) but not hold vs
  plain hcx. QB + own RB adds nothing on hold. Neither fixes n 50. Plain hcx stays the lead version.

## T3-20 (~13:55Z): the 20-entry plan (queue Q38, track3/t320.py)
- From the live 400 (k3 + 35%): odd20 = #1,3..39 of the n-50 set (live plan); top20 = first 20 of it; cap20 = k3 + 35% at n
  20; top20of150 = first 20 of the n-150 set. Play-Action, paired per week-seed vs odd20.
- tune | hold gap: odd20 -50.0 | -48.3; top20 -64.1 | -48.6 (tune paired -14.1, t -3.2); cap20 -51.3 | -53.8 (hold -5.6,
  t -3.2); top20of150 -66.7 | -48.7. top20 has more average points on hold (+10.5, t +2.6) but fewer on tune (-3.6, t -3.0).
- Verdict: keep the live plan (every other of the 50). Neither alternative wins on both splits.

## T3-21 (~14:00Z): QB-stack partner rank audit (queue Q43, track3/t321.py)
- Partner = QB's own-team WR/TE, ranked by projection among the team's pass-catchers. Averages of weekly shares, real 1st
  (8 lineups) | real top-0.1% | field sample | our live 150:
  stack holds the #1: 75% | 69% | 57% | 85%; stack without the #1: 12.5% | 22% | 24% | 15%; mean partner rank 1.8 | 1.8 |
  1.9 (ours). Stack sizes 0/1/2/3: top-0.1% 8% / 38% / 49% / 4%; ours 0 / 0 / 99% / 1% (rules force 2).
- Verdict: a modest gap (we lean on the #1 target a bit more than winners). Tested as a reserved share in T3-22.

## T3-17 (~14:05Z): clean hill-climb comparison, all sorts on the full 2,000 draws (track3/t317.py)
- hcF = live 400 + every live candidate climbed on all 2,000 draws; hcA = live 400 + climbed on draws 0-999 only.
- n 150 tune | hold: c35 -37.7 | -39.6 (top01 5 | 8); hcF -38.9 | -35.7 (4 | 16); hcA -36.7 | -35.1 (7 | 15).
  Paired per week-seed, hcA: tune +1.1 (4 wins / 1 loss), hold +4.5 (t +2.7, 7 / 2), top-0.1% hold +0.58 (t +2.2, 4 / 0),
  all 24 week-seeds +2.8 (t +2.2, 11 / 3).
- n 50: c35 -41.5 | -40.6; hcF -48.7 | -40.4; hcA -45.8 | -38.8 (paired tune -4.4, t -1.3; hold +1.9, t +0.9).
- Verdict: LEAD for 150-max contests. hcA is the first change in this track that is better on tune AND hold at n 150 with
  a paired t above 2 on hold, and it doubles held-out top-0.1% hits (8 -> 15). Climbing on half the draws beats climbing
  on all of them (less noise-fitting). Still 0 held-out weeks with a 1st-place score. Not for n 50 yet: T3-23 tries
  cross-fitted scores so climbed lineups are ranked on draws they were not climbed on.

## T3-18 (~14:10Z): do the n-150 leads add up? (queue Q31, track3/t318.py)
- F = QB-game floor (RM4 Q21, f 0.8), H = hill-climb hcA (T3-17), K = chalk30 (T3-05). All 8 combinations, one joint
  35% cap; n50of150 = best 50 by k3 of the n-150 set.
- n 150 tune | hold (top01): c35 -37.7 | -39.6 (5 | 8); F -36.6 | -34.8 (6 | 9); H -36.7 | -35.1 (7 | 15); K -38.4 | -35.9
  (6 | 8); FH -35.9 | -36.1 (4 | 10, 2 tune firsts); FK -38.7 | -35.7; HK -36.8 | -36.5 (8 | 9); FHK -35.6 | -35.5 (7 | 7).
- n 50: every variant worse than c35 on tune (-44.2 to -48.5 vs -41.5); hold c35 -40.6, H -38.8, others -40.0 to -45.1.
  n50of150: all far worse on tune (-51.9 to -58.4).
- Verdict: the leads overlap rather than add. H alone has the most held-out top-0.1% hits (15) and the smallest seed sd;
  adding F or K raises the seed sd without moving the mean. Keep H as the single n-150 lead.

## T3-19 (~14:10Z): hill-climb objectives (queue Q41, track3/t319.py, split protocol, sort k3 on all 2,000)
- n 150 tune | hold (top01): c35 -37.7 | -39.6 (5 | 8); climb on k3 -36.7 | -35.1 (7 | 15); k5 -39.2 | -35.8 (4 | 13);
  t01 (share above the fitted top-0.1% line) -38.0 | -37.9 (6 | 12); p99 -35.6 | -38.2 (8 | 11, 3 tune week-seeds with 1st).
- n 50: c35 -41.5 | -40.6; k3 -45.8 | -38.8; k5 -49.2 | -39.6; t01 -46.2 | -40.2 (hold top01 9); p99 -48.8 | -41.3.
- Verdict: k3 stays the climb objective (best hold, lowest sd). p99 finds more tune 1sts but loses hold; t01 and k5 trail.

## T3-22 (~14:15Z): reserved stacks without the QB's #1 pass-catcher (queue Q43, track3/t322.py)
- Extras: MILP optimum per sim draw with x_QB + x_(his #1 projected WR/TE) <= 1. 15% / 30% reserved, rest live 400.
- n 150 tune | hold: c35 -37.7 | -39.6 (5 | 8); no1_15 -40.1 | -38.0 (4 | 8); no1_30 -39.9 | -34.7 (4 | 9, hold seed sd 5.2).
  n 50: no1_15 -44.6 | -42.8; no1_30 -44.6 | -47.5.
- Verdict: rejected. Worse on tune at both sizes; the n 150 hold gain at 30% comes with a 5-point seed sd.

## T3-23 (~14:15Z): cross-fitted hill-climb, aimed at n 50 (track3/t323.py)
- Climb on draws 0-999 (A) and separately on 1000-1999 (B); A-climbed lineups scored by k3 on B, B-climbed on A, live by
  all 2,000. xfitA = live + A-climbed only; xfit = both. hcA repeated as reference (identical to T3-17).
- n 150 tune | hold: hcA -36.7 | -35.1 (7 | 15); xfitA -38.6 | -36.8 (5 | 13); xfit -41.4 | -35.9 (2 | 12).
  n 50: c35 -41.5 | -40.6; hcA -45.8 | -38.8; xfitA -44.6 | -40.1; xfit -43.6 | -40.0.
- Verdict: rejected. Scoring climbed lineups out of sample removes most of the n 150 gain and does not fix n 50. The hcA
  gain is not an artefact of in-sample scoring (it survives T3-15's split), but the n 50 tune loss is real: at 50 entries
  the climbed lineups crowd out live ones that hit on tune.

## T3-25 (~14:20Z): more starting points for the climb (track3/t325.py)
- Starts = live 400 + T3-02's lam-0.35 MILP pool (400 partly-noised optima). hcA protocol (climb on draws 0-999, sort k3 on
  all 2,000, 35% cap). hc2 = live + climbed live + climbed extra pool; hc2raw = hc2 + the unclimbed extra pool.
- n 150 tune | hold (top01): c35 -37.7 | -39.6 (5 | 8); hcA -36.7 | -35.1 (7 | 15); hc2 -35.7 | -34.8 (8 | 15, hold seed sd
  0.1); hc2raw -37.2 | -32.5 (8 | 16). Paired vs c35 over 24 week-seeds: hc2 +3.4 (t +2.2, 10 / 5); hc2raw +3.8 (t +2.4,
  12 / 3), hold +7.1 (t +3.2, 8 / 1).
- n 50: c35 -41.5 | -40.6; hc2 -48.4 | -38.8; hc2raw -46.6 | -36.6 (tune paired -5 to -7).
- Verdict: n 150 lead strengthens: a bigger, climbed pool keeps improving the 150 on both splits (hold gap to 1st -39.6 ->
  -32.5, top-0.1% 8 -> 16). n 50 still loses on tune. Next: re-test on 34 synthetic weeks (T3-31), and a reserved-share
  version for n 50 (T3-26).

## T3-26 (~14:22Z): climbed lineups as a reserved share, for n 50 (track3/t326.py)
- r% of n from the climbed set (T3-18 cache), the rest live 400 by k3, joint 35% cap.
- n 50 tune | hold: c35 -41.5 | -40.6; plain H -45.8 | -38.8; r10 -47.5 | -37.6 (hold top01 9); r20 -46.4 | -37.4; r30 -47.3 |
  -38.3; r50 -47.4 | -38.3. Paired: tune -5 to -6 (t about -2) for every share, hold +2.3 to +3.3.
- n 150: r10-r50 all between c35 and plain H (H is best).
- Verdict: rejected for n 50. Even a 10% share loses on tune; the n 50 tune set (12 week-seeds) consistently prefers the
  untouched live order. The n 50 question moves to the 34-week synthetic set (T3-31 reports n 50 too).

## T3-24 (~14:30Z): iterated local search (track3/t324.py)
- hcA, then 4 kicks per lineup (2 random non-QB players replaced, re-climb on draws 0-999, keep if k3 on A improves).
  ils = live + climbed + best kicked optimum; ilsall = also every kicked local optimum (pool ~1,000-1,350).
- n 150 tune | hold (top01): c35 -37.7 | -39.6 (5 | 8); hcA -36.7 | -35.1 (7 | 15); ils -37.8 | -33.3 (4 | 17);
  ilsall -38.0 | -35.0 (5 | 17). n 50: hcA -45.8 | -38.8; ils -49.3 | -37.7; ilsall -48.9 | -37.2.
- Verdict: deeper search adds held-out top-0.1% hits (17) but gives back the tune gain; plain hcA is the steadier
  version. Not adopted over hcA.

## T3-28 (~14:37Z): zero-point mass of low-tier players (queue Q40, track3/t328.py)
- Real share of players under 2 DK points vs the sim's share of draws under 2, 2026 weeks 3-12, by position-rank tier
  (tune | hold): RB 25-48 0.32 / 0.33 | 0.53 / 0.44; RB 49+ 0.84 / 0.75 | 0.86 / 0.84; WR 25-48 0.14 / 0.19 | 0.20 / 0.23;
  WR 49+ 0.63 / 0.68 | 0.75 / 0.73; TE 25-48 0.64 / 0.59 | 0.68 / 0.65; TE 1-12 0.21 / 0.07 | 0.08 / 0.10 (n 48, noise).
- Re-drawing to the tune-week real zero mass: n 150 -37.6 | -39.8 (c35 -37.7 | -39.6); n 50 -45.0 | -41.2 (-41.5 | -40.6).
- Verdict: rejected. The sim's zero mass is already close to reality (gaps of a few points with mixed sign); forcing it
  changes nothing at n 150 and hurts n 50.

## T3-27 (~14:45Z): climb from ~1,200 extra starts (all three T3-02 pools, track3/t327.py)
- n 150 tune | hold (top01): hcA -36.7 | -35.1 (7 | 15); hc3 -40.7 | -34.1 (4 | 15); hc3raw -40.0 | -31.8 (4 | 16).
  n 50: hc3 -47.9 | -38.8; hc3raw -49.1 | -38.8.
- Verdict: past T3-25's single extra pool, more starts keep helping hold but now cost 3-4 points on tune. The pattern
  across T3-24/25/27 (more search: hold up, tune down) says the extra gain is week-specific, not general. hcA, or hc2 at
  most, is the version to carry forward.

## T3-32 (~14:50Z): which pre-lock signal ranks the top fantasy game best (queue Q33, track3/t332.py)
- Real top game = most DK points over the game's players. Mean rank of the real top game / top-1 / top-3 hit rate:
  2026 wk 3-12 (10 weeks): sim P(top) 2.90 / 0.20 / 0.80; sim mean total 3.10 / 0.20 / 0.80; sim p90 total 2.90 / 0.20 /
  0.80; top-16 projection sum 3.40 / 0.30 / 0.60. Sim P(top) log-loss 2.09 vs uniform 2.57.
  2024 (17 weeks, synthetic slates): market total 3.76 / 0.24 / 0.47; props-implied points 3.00 / 0.35 / 0.65; sim P(top)
  3.12 / 0.35 / 0.59. 2025 (18): market 3.00 / 0.39 / 0.61; props 2.72 / 0.39 / 0.67; sim 2.83 / 0.39 / 0.61.
- Verdict: no better signal than the sim's P(top game) that Q21 already uses; the props-implied total ties it and the
  market game total is worst. Close; no Q21 rerun needed.

## T3-29 (~14:55Z): hill-climb on the re-correlated matrix (queue Q56, main R78's recorr, track3/t329.py)
- n 150 tune | hold (top01): c35 orig -37.7 | -39.6 (5 | 8); c35 corrected -39.8 | -37.2 (4 | 8); hcA orig -36.7 | -35.1
  (7 | 15); hcA corrected -36.6 | -37.6 (7 | 14). n 50: orig -41.5 | -40.6 vs corrected -42.6 | -41.8; hcA orig -45.8 |
  -38.8 vs corrected -44.7 | -42.5.
- Verdict: the corrected correlations don't improve the climb (hold 2.5 worse, tune equal). The climb's gain does not come
  from the mis-set role correlations. Keep the original matrix for hcA.

