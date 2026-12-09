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

## T3-34 (~15:05Z): are climbed lineups near-duplicates? min-uniq in the final selection (track3/t334.py)
- Closest-other-lineup overlap in the kept set: live c35 5.75 / 9 players at n 150 (5.59 at n 50), hcA 6.55 (6.30). The
  climbed set does hold nearer copies.
- Selection with "new pick differs from every kept lineup by >= u players", k3 + 35%. n 150 tune | hold (top01):
  c35 -37.7 | -39.6 (5 | 8); c35 u4 -37.8 | -40.8 (4 | 1); H -36.7 | -35.1 (7 | 15); H u2 -34.1 | -36.5 (9 | 12, 2 tune
  1sts); H u3 -35.5 | -39.1; H u4 -42.2 | -38.3. Paired vs c35, H u2: tune +3.7, hold +3.1 (t +2.1), all +3.4 (t +1.9, 10 / 4).
- n 50: H u2 -47.9 | -39.0; H u3 -46.2 | -39.9; H u4 -44.8 | -48.9 (c35 -41.5 | -40.6).
- Verdict: u2 gives the most balanced n 150 version so far (about +3.5 on both splits), at the cost of some held-out
  top-0.1% hits (12 vs 15). Diversity is not the cause of the n 50 loss (no u level fixes it). Carry H and H u2 forward.

## T3-33 (~15:30Z): 2,000 vs 10,000 sim draws for the final sort, on 2024-25 synthetic slates (track3/t333.py)
- Synthetic slates rebuilt with 10,000 draws (t330b.py); live-like 400 per week (t331 gen recipe, built on the first 2,000
  draws, seed 7); k3 + 35% on 1,000 / 2,000 / 10,000 draws. Graded by gap of best-of-n to the hindsight optimum (no field).
- Paired vs 2,000 draws (17 + 18 weeks): 2024 n 150 10K +1.3 (t +0.5), n 50 +0.6 (t +0.2), 20-entry plan -3.1 (t -0.9);
  2025 n 150 -1.2 (t -0.5), n 50 -1.0 (t -0.6), 20-entry +1.8 (t +0.8). 1,000 draws vs 2,000: -2.2 / +2.2 / -1.7 (2024),
  +0.8 / -2.1 / -1.7 (2025). Average points per lineup move by less than 1.
- Verdict: no gain from 10,000 draws on 35 weeks. T3-12's slope below 2,000 in the 2026 lab does not extend past 2,000
  here. Downgrade the --matrix full lead to "no evidence either way"; not worth a live change on this basis.
- Note: "lineups within 10 points of the hindsight optimum" is always 0 here; the unconstrained optimum is too strict a
  bar, so gap-to-optimum is the only usable synthetic metric.

## T3-35 / T3-36 (~15:40Z): which part of the climb matters (track3/t335.py, t336.py)
- hcS = climb only the non-stack slots (QB, his WR/TE stack mates and the bring-back stay fixed). hc1 = one swap only.
- n 150 tune | hold (top01): c35 -37.7 | -39.6 (5 | 8); hcA -36.7 | -35.1 (7 | 15); hcS -36.7 | -34.5 (6 | 14); hc1 -38.6 |
  -36.9 (3 | 8). n 50: hcS -45.8 | -37.8; hc1 -45.5 | -38.5 (c35 -41.5 | -40.6).
- Verdict: the climb's gain comes from the non-stack slots (value plays, FLEX, second RB/WR), not from re-picking the
  stack; one swap is not enough. hcS is as good as hcA and keeps the builder's stack mix intact.

## T3-38 (~16:15Z): re-fill the non-stack slots by MILP at generation time (queue Q75, track3/t338.py)
- For each live candidate: keep QB, stack mates, bring-back players and DST; on draws 0-999 find the draws where that core
  is in its own top 10%; re-fill the rest by MILP (builder rules) on the players' mean over those draws. hcS here also keeps
  the DST fixed (T3-35 did not).
- n 150 tune | hold (top01): c35 -37.7 | -39.6 (5 | 8); hcS -35.5 | -36.5 (9 | 12); refill -38.5 | -38.1 (1 | 11);
  refill + hcS -34.8 | -35.3 (11 | 14). n 50: c35 -41.5 | -40.6; hcS -46.3 | -42.1; refill -44.9 | -44.9; both -44.8 |
  -42.9. Entered 20: c35 -50.0 | -48.3; hcS -61.3 | -52.8; refill -56.8 | -52.7; both -48.1 | -51.7.
- Verdict: the generation-level refill does not fix n 50 or the entered 20 (both worse than live). Combined with hcS it gives
  the best n 150 balance in the 2026 lab (+2.9 tune, +4.3 hold), but see T3-31: on 2024 synthetic slates the climb loses.

## T3-39 (~16:25Z): what the climb swaps in (diagnostic, track3/t339.py)
- Swapped-out vs swapped-in players (mean). 2026 lab: projection 13.17 -> 13.22, cv (sim sd / mean) 0.66 -> 0.72, p99 minus
  mean 24.4 -> 26.5, actual minus projection +0.23 -> -0.23. Synthetic 2024: projection 11.59 -> 11.60, cv 0.67 -> 0.67,
  p99 tail 26.8 -> 27.1, actual minus projection +1.65 -> +1.01. Synthetic 2025: cv equal, residual 1.06 -> 1.14.
- Verdict: in the real sim the climb buys player-specific upside (higher cv, longer p99 tail) at equal projection. The
  synthetic sims give every player of a position the same cv, so there the climb can only chase draw noise and
  correlation; that makes T3-31/37 a weak test of this particular lead (it tests "climb on noise", which loses in 2024).
  A fair out-of-sample test needs player-level variance in the synthetic sim (e.g. SaberSim percentiles or props
  alt-line ladders, Q16).

## T3-31 (14:15-16:25Z): hill-climb re-test on 2024-25 synthetic classic slates (queue Q47, track3/t330_build.py, t331.py)
- Build: 34 main slates (2024 wk 1-17, 2025 wk 1-18 minus small ones) from 7am props + nflverse actuals, 8-man lineups (no
  DST), salaries by projection rank from a real 2026 DK ladder, gamma marginals with position cv, R76 real role copula,
  2,000 draws. Live-like 400 from the roadmap gen.py recipe, seeds 7/11/13. Metric: best-of-n gap to the hindsight optimum.
- Paired hcA vs c35 (51 / 54 week-seeds): 2024 n 150 -3.9 (t -3.5, 12 wins / 30 losses), n 50 -3.0 (t -1.7); 2025 n 150 -1.0
  (t -0.8, 20 / 20), n 50 -0.4 (t -0.3).
- Verdict: the climb does not carry over to the synthetic seasons (2024 clearly worse). With T3-39: the synthetic sim has
  no player-level variance, so this tests the climb chasing noise, not chasing real upside. The 2026 lead stands only as
  "real-sim specific"; it needs a synthetic set with player-level variance before any live change (T3-40).

## T3-40 (~16:45Z): synthetic slates with player-level variance from alt-line ladders (T3h, track3/t340_build.py)
- Each player's cv = position cv x (his ladder spread / position median), clipped 0.6-1.6; spread = (y10 - y50) / y50 of his
  main yards ladder (QB pass, RB rush, WR/TE receiving), P(over) from price x 0.93. Ladders found for 88% (2024) / 94%
  (2025) of players; cv now varies across players (sd 0.19 / 0.24).
- Side finding: the books' ladder spread predicts real booms. Share scoring over 2x projection, above vs below the median
  spread: 2024 QB 5.0% vs 2.2%, RB 13.8 vs 10.3, WR 17.2 vs 12.5, TE 19.9 vs 9.2; 2025 QB 4.3 vs 3.7, RB 16.9 vs 11.2, WR 14.9
  vs 9.5, TE 16.4 vs 11.6. (Partly confounded with low projections; worth a proper test as a live sim input: Q16-style.)
- Next: T3-41 re-runs c35 vs hcA / hcS / Hu2 / F on this set.

## T3-42 (~16:55Z): is the ladder-spread boom signal just low projections? (queue Q79a, track3/t342.py)
- Logistic regression, fit 2024, scored 2025 (players with ladders). y = actual > 2x projection: base log proj + position
  AUC 0.619 -> 0.619 with spread added, log-loss 0.3515 -> 0.3510; spread coefficient +0.06 (90% bootstrap -0.09 to +0.21),
  2025-fit +0.04. y = actual >= 25: AUC 0.793 -> 0.792, coefficient +0.09 (-0.10 to +0.28), 2025-fit -0.01.
- Verdict: the T3-40 side finding is the low-projection confound. Given projection and position, the ladder spread adds
  no boom information. No case for an Odds API re-pull of 2026 ladders. (T3-41 still uses it only to vary cv.)

## T3-37 / T3-43 (~17:40Z): climb variants and the QB-game floor on the 2024-25 synthetic slates (track3/t337.py, t343.py)
- Paired vs c35 on best-of-n gap to the hindsight optimum (2024 51 week-seeds, 2025 54):
  n 150: hcA 2024 -3.9 (t -3.5) / 2025 -1.0 (t -0.8); hcS -4.1 (t -3.8) / -1.0; Hu2 -2.9 (t -2.8) / -0.8; floor f 0.8 0.0 /
  -0.5. n 50: hcA -3.0 / -0.4; hcS -2.8 / -0.2; Hu2 -3.4 / -0.9; floor f 0.8 +2.0 (t +1.3) / -0.3.
  Floor sweep 2024: f 0.4 / 0.8 / 1.2 at n 150 +0.3 / 0.0 / -0.5; at n 50 +0.2 / +2.0 / +2.6 (all t <= 1.3).
- Verdict: no climb variant survives the synthetic seasons; the QB-game floor is flat. Both n-150 leads from the 2026 lab
  (hcA family, Q21 floor) look like 2026-specific fits unless the variance-aware set (T3-41) says otherwise.

## T3-44 (~17:55Z): live settings re-checked on the 35 synthetic weeks (track3/t344.py, saved T3-37 pools)
- Paired vs k3 + 35% (gap to hindsight optimum), 2024 | 2025. n 150: mean -0.4 | -0.2; k2 -0.5 | +0.4; k4 +0.1 | +0.4; p99
  0.0 | +1.6; cap 25% -0.3 | +2.0 (t +2.5); cap 50% -0.2 | +1.0. n 50: mean +0.7 | +0.1; p99 +1.8 | -0.3; cap 25% +0.5 |
  +1.2; cap 50% -1.4 | -2.2 (t -2.3). Entered 20: mean +4.2 (t +1.9) | -0.1; cap 25% +0.9 | +2.2.
- Floor sweep 2025 (T3-43): f 0.4 / 0.8 / 1.2 at n 150 +0.1 / -0.5 / +1.2, n 50 +0.6 / -0.3 / -0.7 (all |t| < 1).
- Verdict: k3 + 35% holds up; no sort beats it on both seasons. Cap 50% is worse at n 50 in both (supports the cap).
  Cap 25% is slightly better in both seasons at every size (+0.3 to +2.2, one t 2.5) but R21/R38 found 25% worse on the
  real 2026 fields, so no change; a weak note only.

## T3-41 (~18:40Z): climb variants and the QB-game floor on the variance-aware synthetic set (track3/t341.py, t343.py)
- Same as T3-37 on synthv (T3-40, per-player cv from alt ladders). Paired vs c35, 2024 (51 week-seeds) | 2025 (54):
  n 150: hcA -2.2 (t -1.6) | +0.6 (t +0.4); hcS -2.2 | +0.2; Hu2 -1.2 | +0.1; floor f 0.8 +1.8 (t +1.3, 22 / 9) | +4.1
  (t +2.3, 22 / 13). n 50: hcA -1.5 | -0.8; hcS -1.9 | -1.1; Hu2 -1.1 | -1.4; floor f 0.8 +1.2 | +4.2 (t +1.9).
  Floor sweep 2024: f 0.4 / 0.8 / 1.2 at n 150 -0.7 / +1.8 / +3.1 (t +2.3, 26 / 6); at n 50 +0.2 / +1.2 / +3.8 (t +2.3, 28 / 7).
- Verdict: the hill-climb lead is dead: even with player-level variance it is flat-to-negative on 2 synthetic seasons.
  The QB-game floor (RM4 Q21, P(game is the slate's top fantasy game) x n x f) turns positive on both seasons once
  players have their own variance, at n 150 AND n 50, and grows with f. 2025 sweep running (T3-46).

## T3-47 (~18:05Z): QB-game floor strength on the real 2026 fields (track3/t347.py)
- Paired vs c35 (12 week-seeds per split), tune | hold: n 150 f 0.8 +1.1 (t +0.8) | +4.8 (t +2.0, 6 / 2); f 1.2 +0.5 | +3.9;
  f 1.6 -0.4 | +3.8. n 50: f 0.8 -2.7 | +0.6; f 1.2 -4.3 | +1.5; f 1.6 -3.9 | +0.7. Entered 20: f 0.8 -1.8 | -0.7; f 1.2 -3.6 |
  +2.5; f 1.6 -8.8 | +1.9.
- Verdict: at n 150 the floor f 0.8 is now positive on three independent sets (2026 real fields tune and hold, synthv 2024
  +1.8, synthv 2025 +4.1) and flat on the plain synthetic set. That makes it the strongest n-150 candidate this track has
  (better supported than the dead hill-climb). At n 50 / the entered 20 the 2026 tune weeks still say no. Still 0 held-out
  weeks with a 1st-place score, so not a breakthrough by the progress metric.

## T3-46 (~18:08Z): floor sweep on variance-aware 2025 (track3/t343.py synthv 2025)
- Paired vs c35 (54 week-seeds): n 150 f 0.4 / 0.8 / 1.2 +3.1 (t +2.3) / +4.1 (t +2.3) / +3.3 (t +1.7); n 50 +3.5 (t +2.0) /
  +4.2 (t +1.9) / +5.1 (t +2.2).
- Summary of the QB-game floor across sets (paired gain, n 150 | n 50, f 0.8): 2026 real tune +1.1 | -2.7, hold +4.8 | +0.6;
  synthv 2024 +1.8 | +1.2; synthv 2025 +4.1 | +4.2; plain synth 2024 0.0 | +2.0, 2025 -0.5 | -0.3.
- Verdict: LEAD (n 150, f 0.8). Positive on every set with per-player variance, flat where the sim has none. n 50 is
  positive on both synthv seasons but negative on the 12 real tune week-seeds; not yet for the Sunday 20.


## T3-48 (~18:15Z, Q93): entered 20 concentrated on fewer QBs (track3/t348.py)
- 2026 real fields, seeds 7/11/13. Base = kept-50 every other. Variants from the live 400 in k3 order: top 20 of the kept 50;
  QB limited to the 1 / 2 / 3 QBs with the highest k3-weighted share of the kept 50 (QBs exempt from the cap); QBs of the sim's
  top-2 games by P(top).
- Mean gap to 1st, tune | hold: base -50.0 | -48.3 (top-0.1% hits 1 | 2, 1 first); top20 -64.1 | -48.6; q1 -80.7 | -61.5;
  q2 -60.4 | -54.1; q3 -57.7 | -52.8; g2 -52.5 | -65.9.
- Verdict: REJECTED. Every concentration is worse, the tighter the worse. The every-other 20 stays.

## T3-49 (~18:18Z, Q101): how likely did the sim think the real winner was? (track3/t349.py)
- Real 1st-place lineup scored on the seed-7 matrix vs the live 400: its k3 percentile is 0.50 / 0.00 / 0.14 / 0.03 | 0.77 /
  0.04 / 0.79 / 0.23 (wk 3-6 | 8-12; median ~0.2). Sim P(total >= winning score): winner 0.000-0.0055, our k3 #1 lineup
  0.000-0.0115; the k3 #1 is at least as likely as the real winner in 7 of 8 weeks. Top-10 real lineups look the same.
- Verdict: the winners are not lineups the sim liked and we failed to rank; the sim gives them ~0.1-0.5% like our best.
  No ranking fix is hiding here.

## T3-50 (~18:20Z, Q101 follow-up): are the sim's slate-level tails too thin? (track3/t350.py)
- Real hindsight optimum vs per-draw optimums of 300 sim draws (seed-7 matrix). Real optimum's percentile in the sim, DK
  rules: .03 .56 .63 .05 | .80 .68 .22 .36 (mean .42); builder rules: .13 .54 .63 .10 | .92 .87 .34 .35. The real 1st-place
  score sits at the sim optimum's p0-p37 (p62-83 only in week 10).
- Verdict: the sim's joint tails are about right (if anything the sim optimum runs a little high). Together with T3-49 and
  main R112 (team variance right): the classic miss is chance plus the projections' information, not tail width or ranking.

## T3-51 (~18:25Z): rank by the sim's chance of beating a winning bar instead of k3 (track3/t351.py)
- Score = mean over draws of sigmoid((total - bar) / 4), bar = quantile 0.05 / 0.10 / 0.25 of the sim per-draw optimum
  (T3-50), or q0.10 - 25; 35% cap; seeds 7/11/13; paired vs k3.
- n 150: q05 +0.5 | +1.8 (t 1.3); q10 0.0 | -0.1; q25 -1.7 | +0.6; q10m25 +0.2 | +1.6 (t 1.0). n 50: all worse, -2.0 to
  -11.6, t down to -3.8 on hold. n 20: all worse.
- Verdict: REJECTED. Bar-exceedance ranking is flat at 150 and clearly worse at 50/20 (too few draws clear the bar, so it
  ranks on noise). k3 stays.

## T3-45 (~17:50-18:30Z): candidate randomness z 0.15 (live) vs 0.30 vs 0.45 on the synthetic slates (track3/t345.py)
- Synthetic 2024 / 2025 (plain synth), 400 candidates, seeds 7 and 11, k3 + 35%; paired vs z 0.15, gap to the optimum.
- 2024: z 0.30 n150 +0.4 / n50 +1.6 / n20 +3.1 / pool +0.4 (all t <= 1.2); z 0.45 -0.3 / +2.8 / +3.4 / -0.7.
  2025: z 0.30 +3.0 (t 1.5, 22 / 9) / +0.5 / +3.5 / +1.4; z 0.45 +2.1 / +1.5 / +1.2 / +0.6.
- Verdict: z 0.30 is positive at every size in both seasons but never significant. Worth a real-2026 check with the offline
  builder copy (T3-55, running).

## T3-52 (~18:32Z, Q102): rushing QBs as a boom group (track3/t352.py, t352b.py)
- QBs with proj >= 10, prior-4-week mean rushing yards (nflverse; 2026 file now in cache/ps2026w.csv). Boom = DK >= 1.5 x proj
  and >= 28. Real vs sim boom rate by rush tercile: 2024 low .099/.078, mid .151/.116, high .146/.139 (sim synthv); 2025 .062/
  .087, .100/.119, .098/.149; 2026 lab .098/.102, .121/.102, .067/.114 (30+: .067 real vs .110 sim in the high tercile).
  Logit fit 2024 -> 2025: AUC .588 proj only vs .598 with rushing.
- Verdict: REJECTED. Rushing QBs do not boom beyond their projection; the sim already gives the high-rush tercile MORE boom
  than they deliver in 2025 and 2026. No tail widening.

## T3-53 (~18:35Z): team-level floor on top of the QB-game floor (track3/t353.py)
- Floors by QB game (g, Q21), by QB team (t, P(team is the slate's top fantasy team)), or both (gt); f 0.8 / 1.2.
- 2026 real, n 150 paired vs c35, tune | hold: g0.8 +1.1 | +4.8 (t 2.0); t0.8 -0.4 | +3.3; gt0.8 +0.8 | +4.9 (t 2.0); n 50:
  g0.8 -2.7 | +0.6; t0.8 -11.6 | -3.5 (t -3.0 all); gt0.8 -4.4 | +1.9. Synthv n 150: 2024 g0.8 +1.8 / t0.8 +2.8 / gt0.8 +3.7
  (t 2.5); 2025 +4.1 / +4.7 / +4.5. n 50: 2024 g1.2 +3.8, t0.8 +2.3; 2025 g0.8 +4.2, t0.8 +5.3.
- Verdict: the team floor adds nothing that holds on the real fields (t alone is badly worse at n 50 on 2026); gt ~ g. The
  plain QB-game floor f 0.8 stays the n-150 lead.

## T3-54 (~18:38Z, Q98 classic part): DST tails in the 2026 classic matrices (track3/t354.py)
- 214 DSTs (weeks 3-12): 12.6% under the sim p10, 9.3% over p90 (skill players 8.5% / 8.9%). So the classic DST lower tail is
  only slightly narrow (R100's 19% was Showdown/props). Widening below the median x1.3 / x1.6 or both tails x1.3: n 150
  -0.1 to -0.9, n 50 -0.4 to -2.1, n 20 worse in tune.
- Verdict: REJECTED for classic; leave the DST draws alone.

## T3-55 (~18:45-19:05Z): candidate randomness z 0.30 vs 0.15 on the real 2026 fields (track3/genz.py, t355.py)
- Both pools regenerated with the offline builder copy (roadmap/gen.py, RM3) for weeks 3-6 / 8-12, seeds 7/11/13, 400
  candidates; k3 + 35%. The copy at z 0.15 is within seed noise of the stored live 400 (n 150 tune -32.8 vs -37.7, hold -38.8
  vs -39.6).
- z 0.30 vs z 0.15, paired: n 150 tune -5.4 (t -3.0, 2 / 8) | hold +2.9 (t 1.0); n 50 -4.5 | -1.1; n 20 -6.0 | -3.6 (means).
- Verdict: REJECTED. The small synthetic plus (T3-45) does not survive the real fields; live z 0.15 stays.

## T3-57 (~19:18Z, Q115): cap QB + pass-catcher pairs on top of k3 + 35% (track3/t357.py)
- No QB + same-team WR/TE pair in more than 10 / 15 / 20% of n; live 400, seeds 7/11/13, real 2026 fields; paired vs c35.
- n 150: p10 -0.3 | +0.3; p15 -2.2 | +0.4; p20 -0.9 | -0.6 (tune | hold). n 50: -4.8 | -7.3 (t -3.3); -3.7 | -6.4; -4.2 |
  -4.9. n 20 worse in every arm.
- Verdict: REJECTED. Forcing different partners costs at 50 / 20 and is flat at 150.

## T3-56 (~19:10-19:45Z, Q120): classic candidates generated on the game-pace-corrected sim (track3/t356_mat.py, gengf.py, t356.py)
- Seed-7 matrix with main's shared per-game pace factor (showdown/gfactor.py, opponents' offense corr 0.05 -> 0.22, means
  kept) = gfmat. 400 candidates per week-seed from the offline builder copy on gfmat (same seeds as the T3-55 z 0.15 copy
  pools). Arms pool/rank: base/base, base/gf (R120 re-rank), gf/gf, gf/base; k3 + 35%.
- Paired vs base/base, tune | hold: n 150 base/gf 0.0 | -0.3; gf/gf -0.3 | +0.8; gf/base +0.1 | +1.9 (t 1.1). n 50 base/gf
  -2.3 | +1.4; gf/gf -0.3 | +3.3 (t 1.3); gf/base +0.1 | +3.4 (t 1.7). n 20 (means): gf/gf -1.0 | -3.9; gf/base -6.2 | +3.8.
  Bring-back mix of the kept 50 moves only a little toward RBs (RB 434 -> 478 of ~1,270).
- Verdict: NOT ADOPTED. Generating on the corrected sim changes the pools little; small hold-only pluses at 150/50, mixed at
  20, nothing on tune. Shelved as a sim-calibration note (the pace factor is real, but it doesn't move classic picks).

## T3-58 (~19:50Z, Q118): DST choice rules (track3/t358.py)
- Audit (2026 wk 3-6, 8-12): DST projection rank / share in the slate's top 6, and opponent offense rank (sum of the opponent's
  skill sim means) / share facing the 6 weakest: 1st-place lineups 5.6 / .62, 6.8 / .38 (n 8); top-0.1% 6.6 / .54, 6.4 / .58;
  field 7.0 / .49, 6.8 / .53; our kept 50 7.0 / .48, 7.0 / .53. Winners' DSTs look like everyone's.
- Arms (live 400, seeds 7/11/13): d6 = DST among the top 6 projected; o6 = DST faces a bottom-6 offense. Paired vs c35:
  n 150 d6 +1.5 | +0.9; o6 -0.6 | +3.9 (t 2.3). n 50 d6 -0.6 | -5.5 (t -2.6); o6 -1.3 | -0.4. n 20 o6 -2.6 | +5.8 (means).
- Verdict: REJECTED. No DST pattern separates winners, and the rules are hold-only or negative at 50.

## T3-59 (~19:57Z, Q128): lineup-level calibration of our kept lineups' tails (track3/t359.py)
- Actual score's PIT in its own sim distribution, every kept-150 lineup (2026 wk 3-6, 8-12, seeds 7/11/13, n 3,518):
  mean .523; > p90 12.6% (nominal 10%), > p99 0.94% (1%), > p99.9 0 (0.1%, ~3.5 expected but lineups are heavily
  correlated within a week), < p10 9.3%. k3 top 20: > p90 21.7%, > p99 1.5%. Double bring-back lineups (n 227, few weeks):
  PIT .70, > p90 25%. 3-catcher stacks (n 37): .42. Synthv 2024: > p99 0.71%; synthv 2025: > p90 7.1%, > p99 0.17%.
- Verdict: the sim is NOT optimistic about our 2026 lineups' tails (if anything slightly pessimistic at p90); 2025 synthetic
  runs optimistic, 2024 about right. No change to k3's 3-sd weight from this. Double bring-back looked hot -> T3-60b.

## T3-60 (~20:00Z, Q130 + Q131 + double bring-back reserve): (track3/t360.py)
- (a) Q130 k3 on the draws where the whole slate is in its top 30%: n 150 +0.7 | +1.7 (t 1.2); n 50 -4.6 | -3.1 (t -2.1 all);
  n 20 -5.9 | -2.9 (means). REJECTED.
- (b) Reserve 10% / 20% of n for the best-k3 double bring-back lineups (7-75 such lineups per live 400): bb10 n 150 -1.9 |
  0.0, n 50 -1.7 | -0.2; bb20 n 150 -4.1 | +1.4, n 50 -5.3 | +0.2. REJECTED (T3-59's hot PIT is a few weeks, not a rule).
- (c) Q131 control: every-other-of-50's best score sits at the 60th percentile of 200 random 20-subsets of the same kept 50
  (per week-seed 0.10-0.82). The k3 order inside the 50 adds a little at the margin; the 50 itself does the work.

## T3-61 (~19:50-20:08Z, Q116): projection-ensemble candidate pool (track3/genens.py, t361.py, t361b.py)
- Baseline-method means pulled from slate_projections_history (last snapshot before the sim run; cache/weekly/
  baseline_means.pkl, weeks 4-13; MAE vs the blend ~1.8). Three 134-candidate sub-pools from the offline builder copy, each
  on one projection (blend / baseline / props, p85 shifted with the mean); union ranked by the common k3 on the stored matrix,
  35% cap. Vs the 400 blend-only copy pool, same seeds 7/11/13. "base+props" = the two non-blend sub-pools only (268).
- Real fields (gap to 1st), tune 4-6 | hold 8-12: ens n 150 -14.1 (t -2.8) | +4.1; base+props n 150 -14.7 (t -2.8) | +10.4
  (t 3.6); n 50 ens -7.6 | -1.3, base+props -11.0 | +6.8; n 20 about 0.
- All weeks 4-13 by gap to the hindsight optimum: ens n 150 -2.7 (t -1.2), n 50 -3.4, n 20 -0.9; base+props -0.9 / -1.3 /
  -0.8. Per week n 150 base+props: -10 -21 -13 +1 | +9 +2 +18 +9 +6 -9 (wk 4-7 | 8-13).
- Verdict: REJECTED. The alternate projections swing results by +-10-20 points a week depending on which method happened to
  be right, with no sign across the season (worse early, better wk 8-12, worse again wk 13). The blend-only pool stays.

## T3-62 (~20:05Z): QB-game floor on every 2026 week 3-13, graded by gap to the hindsight optimum (track3/t362.py)
- Adds weeks 7, 9, 13 (no stored field bars; week 13 seeds 11/13 from the offline copy). f 0.8 / 1.2 paired vs c35.
- n 150: f 0.8 old weeks +3.0 (t 2.0) but new weeks 7/9/13 -4.3 (t -1.1; wk 7 -5.7, wk 13 -9.5); all 11 weeks +1.0 (t 0.6,
  11 / 6). f 1.2 all +1.3 (t 0.9, 13 / 4). n 50 all -1.3 / -1.2. n 20 all -0.7 / +0.3.
- Verdict: the floor lead WEAKENS out of sample. It is a small, non-significant n-150 plus (+1, t < 1 across 11 weeks), still
  positive on synthv but not something to ship on its own. Downgraded from "best n-150 lead" to "weak lead".

## T3-63 (~20:09Z, Q122): our entered 20 against every real classic field on disk (track3/t363.py)
- Entered 20 (kept-50 every other, seeds 7/11/13) placed in each field (median over seeds of the best place; hits per 20):
  wk10 PA 198K best 8,225; wk11 PA 1,347 (top-1% 1.0 per 20, top-0.1% 0.33); wk12 PA 11,458; wk12 Pocket Cup 130K 9,545;
  wk13 First Down 112K 6,176; wk13 Front Four 8.9K 646; wk13 PA 197K 10,319; wk13 freeroll 44K 1,712. Top-3 and top-10: 0 in
  every contest. Single best-k3 lineup: median place 3.3K-97K.
- Verdict: no contest gives a real top-3 yet. Our best of 20 lands at about the top 0.7-7% of each field regardless of size,
  so top-3 odds scale roughly with 1 / field size: the small Front Four (8.9K, $4) is the cheapest place to chase a top-3,
  in line with main R121 for Showdown. Too few fields for a per-$ ranking beyond that.

## T3-64 (~20:10Z): k and cap grid on all 2026 weeks 3-13, gap to the hindsight optimum (track3/t364.py)
- mean + k sd, k 2 / 3 / 4 / 5 x cap 25 / 35 / 45%, live 400 (wk 13 copy for seeds 11/13), paired vs k3 c35 (33 week-seeds).
- Every one of the 11 alternatives is worse at n 150, n 50 and n 20 (n 150 -0.7 to -3.5; n 50 -1.2 to -5.4; n 20 -1.4 to
  -7.4; cap 45% worst, t -2 to -3.6).
- Verdict: live k3 + 35% confirmed on the widest 2026 set (now incl. weeks 7, 9, 13).

## Note (~20:15Z, from roadmap RM38): generation-level seed noise
- Live-rule copy pools at seeds 7/11/13 vs 17/19 differ by 5-12 points of mean gap (tune n 150 -32.8 vs -44.4, hold -38.8 vs
  -33.4): 7/11/13 are lucky on tune and unlucky on hold. So T3-55 (z 0.30: tune -5.4 / hold +2.9), T3-56 (gf: hold-only +) and
  T3-61 (ensemble: tune - / hold +) carry that pattern and need 5 seeds per arm. Re-running T3-55 / T3-56 on seeds 17/19 (T3-65).

## T3-65 (~20:00-20:30Z): T3-55 / T3-56 re-read on 5 seeds per arm (track3/genz_s5.py, gengf_s5.py, t365.py)
- Seeds 7/11/13/17/19, base = copy z 0.15 at the same 5 seeds; real 2026 fields; paired vs base, tune | hold.
- z 0.30: n 150 -1.2 | -1.0; n 50 -1.3 | -1.7; n 20 -1.2 | -2.1 (all |t| < 1). gf/gf: +1.2 | -1.4; 0.0 | -0.7; -0.9 | -5.5
  (t -2.5). gf/base: +1.4 | -0.1; +0.7 | -0.5; -1.4 | -1.5. Base seed spread at n 150: tune sd 6.8, hold 4.5.
- Verdict: both stay REJECTED, and the 3-seed hold pluses of T3-55 / T3-56 were seed noise, as RM38 warned. From here on,
  generation-level arms use 5 seeds per arm with the same 5 for the base.

## T3-66 (~20:35Z): SaberSim's own calibration, every archived Millionaire main slate 2024-26 (track3/t366.py)
- 51 main slates, players with proj >= 3. Share of actuals above SS p50 / p85 / p95 / p99 (nominal .50 / .15 / .05 / .01):
  2024 .478 / .155 / .057 / .013; 2025 .486 / .157 / .060 / .019; 2026 .483 / .151 / .056 / .013. Corr(proj, actual) .596 /
  .610 / .586. QB p99 exceeded 1.7-2.5% (thin), RB 2024 under-hit (bias -1.4). Overall SaberSim marginals are well calibrated,
  p99 slightly thin.

## T3-67 (~20:40Z): our 2026 sim vs SaberSim on the same players, weeks 3-13 (track3/t367.py; cache ss_means.pkl)
- 1,885 matched player-weeks (name + team). Corr with actual: ours .581, SS .595, 50/50 average .591; SS better in 10 of 11
  weeks; MAE 5.30 / 5.27 / 5.27. By position SS ahead on RB / WR / TE, equal on QB / DST. Our sd is ~1.04x SS's (DST 0.84x).
  Coverage above p50 / p85 / p95 / p99: ours .511 / .161 / .050 / .010 (our medians a bit low, tails fine), SS .476 / .150 /
  .051 / .012. Our QB p99 never hit (0 / 228).

## T3-68a (~20:45Z): re-rank on draws rescaled to SaberSim means, 2026 real fields, 5 seeds (track3/t368.py)
- Base copy pools (z 0.15, seeds 7/11/13/17/19) ranked by k3 on our matrix vs on the matrix rescaled per player to the SS mean
  (rr-ss) or the 50/50 average (rr-avg). Paired gap to 1st, tune | hold (20 week-seeds each):
  rr-ss n 150 +0.1 | +6.1 (t 3.0, 8 / 0); n 50 -3.5 | +7.2 (t 2.3); n 20 -7.9 (t -3.2) | +2.3.
  rr-avg n 150 +0.8 | +5.5 (t 2.7, 7 / 1); n 50 -1.6 | +2.6; n 20 +2.9 | -2.2.
- Generation on the rescaled matrix (gen-ss, gen-avg, 80 pools) running.

## T3-69 (~20:55Z): SaberSim means on the 2024-25 synthetic slates (track3/t369.py)
- Saved synthv pools (seeds 7/11/13) re-ranked on draws rescaled to SS means / 50-50 average; gap to the hindsight optimum.
  Projection corr with actual: 2024 props .549, SS .545, avg .552; 2025 .559 / .564 / .566.
- 2024 (45 week-seeds): ss n 150 +2.4 (t 1.3), n 50 +2.4, n 20 +3.9; avg +2.6 (t 1.9) / +2.1 / +0.4.
  2025 (54): ss +2.6 (t 1.7) / +5.0 (t 3.1) / +4.1 (t 2.2); avg +2.9 (t 2.1) / +4.3 (t 2.8) / +3.1 (t 1.8).
- Read so far: blending SaberSim means into the ranking (50/50) is positive at every size in both synthetic seasons and at
  n 150 on 2026 (hold +5.5, tune +0.8); n 20 mixed on 2026. The most consistent lead track 3 has found. Caveat: live use needs
  SaberSim projections every week (subscription ends ~12/15).

## T3-70 (~21:08Z, Q159): distil SaberSim's mean from data we already have (track3/t370.py; cache dist_means.pkl)
- 2026 matched players (T3-67). Per position, OLS of the SS mean on our blend, props (blend if missing) + has-props flag,
  salary ($K), pool ownership, our sim sd. Fit weeks 3-8 -> test 9-13: corr with actual ours .621, SS .636, distilled .636.
  Fit 9-13 -> test 3-8: .552 / .564 / .557. corr(distilled, SS) .97-.99.
- Coefficients (all weeks): SS leans more on props (~.43-.58) and salary (+.22 to +.49 per $1K) than our blend, plus a little
  ownership for RB / WR (+.11 / +.13 per % owned). I.e. most of SaberSim's edge over our blend is "trust the market more"
  (props lines, DK salary, ownership), which we have every week without SaberSim.

## T3-71 (~21:12Z, Q159): re-rank on the distilled mean, 2026 real fields, 5 seeds (track3/t371.py)
- Cross-fitted distilled means (weeks 3-8 from a 9-13 fit and vice versa); draws rescaled; copy pools z 0.15; paired vs base.
- rr-dist n 150 -1.2 | +5.0 (t 2.6, 8 / 1); n 50 +0.3 | +5.1 (t 2.0); n 20 -3.0 | +6.2 (t 1.7). rr-davg (50/50 ours +
  distilled) -0.4 | +2.4; +0.9 | +4.2 (t 2.1); -3.7 | +2.3. Reference rr-avg (real SS): +0.8 | +5.5; -1.6 | +2.6; +2.9 | -2.2.
- Read: the distilled mean gets about the same gain as real SaberSim on hold, flat on tune. A projection-blend change (more
  weight on props + salary) may carry the SaberSim gain without the subscription. Next: refit on 2024-25 SS slates (props +
  salary + SS ownership, no our-blend) and test on 2026; generation on the shifted sim (running).

## T3-72 (~21:16Z, Q158/Q159 on 2024-25): what beats props without SaberSim? (track3/t372.py)
- 4,389 player-weeks (synthv props projection joined to the SS slates; real DK salary; SS pre-lock ownership). Per position
  OLS of actual on props (+ salary, + ownership), fit 2024, test 2025: corr props .559, SS .564, fitted props .557, + salary
  .556, + salary + own .559, avg(props, SS) .566.
- Read: on 2024-25, 7am props alone are about as accurate as SaberSim; salary and ownership add nothing. SaberSim's 2026
  edge over our blend (T3-67) is mostly that our blend moves away from props.

## T3-73 (~21:19Z): re-rank on props-only means, 2026 real fields, 5 seeds (track3/t373.py)
- Draws rescaled to props (blend where no props; ~80% of players have props) or the 50/50 props + blend; copy pools z 0.15.
- rr-props n 150 -1.6 | +5.7 (t 3.0, 8 / 0); n 50 -3.0 | +5.7 (t 2.1); n 20 -3.9 | +1.7. rr-pavg -1.5 | +2.4; -1.5 | +2.5;
  -3.4 | +3.5. Props vs blend corr with actual: wk 4 .486 vs .465, wk 8 .515 vs .515, wk 12 .655 vs .556.
- Read: props-only gives the same tune-flat / hold +5-6 pattern as SaberSim and the distilled mean, without any subscription.
  Caveat (R103): the live blend flags were tuned on weeks 3-12, so tune weeks favour the blend in-sample; hold is the fair read.
  The SaberSim lead is really a "trust the props more" lead. Generation arms on the shifted sim still running.

## T3-68b (~21:45Z): generation on the 50/50 (ours + SaberSim) shifted sim, 5 seeds (track3/genss.py, t368.py)
- 40 copy pools generated AND ranked on the rescaled matrix (gen-avg) vs base copy z 0.15, 2026 real fields, paired:
  n 150 -0.2 | +7.0 (t 2.2); n 50 -4.1 | +6.7 (t 2.1); n 20 -4.3 | +3.7 (tune | hold). Same tune-flat / hold-up shape as the
  re-rank. (gen-ss pools stopped at 9; not graded.)

## T3-74 (~21:50Z): the market-shift re-rank on the LIVE pools, all 2026 weeks 3-13, gap to the hindsight optimum (track3/t374.py)
- Live 400 (seeds 7/11/13; wk 13 copy for 11/13), paired vs live ranking. Weeks 3-6 | 7-12 | 13 | all 11:
  rr-avg n 150 -2.9 | +2.5 (t 2.2) | +0.1 | +0.3; n 50 -3.9 | -1.8 | +9.8 | -1.5; n 20 -9.7 | -1.6 | -9.7 | -5.3 (t -1.8).
  rr-props n 150 +0.6 | +3.2 (t 2.4) | +0.1 | +2.0 (t 1.6); n 50 -9.7 | -2.1 | +9.8 | -3.8; n 20 -10.8 | -3.9 | +17.8 | -4.4.
  rr-ss and rr-pavg similar or flatter. Most of the hold gain comes from week 10 (+8.5 to +10.4 in every arm).
- Verdict: the SaberSim / props shift is NOT robust. On the copy pools with 5 seeds it looked like hold +5-7, but on the live
  pools across 11 weeks it is a small n-150 plus (props +2.0, t 1.6; SS 50/50 +0.3) and negative at n 50 / 20. Pool-set and
  week-10 noise drove T3-68a / 69 / 71 / 73. Kept as a weak n-150 lead next to the QB-game floor; nothing to ship. The
  synthetic 2024-25 gain (T3-69) is the strongest part of it and needs a real-field check on the 2024-25 Milly boards once the
  main track's replay caches exist.

## Note (~22:00Z): T3-66 used SaberSim's raw `actual` column, which misses bonuses and some players (main track's ssload
   gotcha). Its coverage numbers are biased low in the upper tail; redo with ssload's solved actuals before relying on them.
   T3-67 / T3-69..74 used our own actuals (2026 pools, nflverse for 2024-25) and are unaffected.

## T3-75 build (~22:00Z): real-field classic lab on the SaberSim Millionaires (track3/t375_build.py, genlab.py, t375.py)
- 32 Sunday main slates 2024-25 (biggest Milly per date; 2024-12-01 uses a 5K Milly), cache/sabersim/lab_<cid>.pkl.
  Players: SS-projected QB/RB/WR/TE/DST; actuals solved by ssload from lineup totals. Draws (2,000): each player's own SS
  quantile ladder (p25..p99, tails extended) on a Gaussian copula with R76 role correlations + DST rules. Three means on the
  same draws: ss, props (7am props from synthv, SS where missing; ~50% of players have props), avg.
- Pools: offline builder copy (live rules, min-uniq 3, TE 1, 35% usage block) on the avg means, 400 per slate-seed.

## T3-75 (~22:45Z, 1 seed): ranking means on the real 2024-25 Milly fields (track3/t375.py)
- Seed-7 pools, 15 + 17 slates: vs SS-mean k3 ranking, props-mean ranking n 150 -3.2 | -0.4, n 50 +0.4 | -4.8 (t -2.1), n 20
  -2.9 | -5.0; avg n 150 -2.2 | +1.1, n 50 +2.1 | -1.3, n 20 +2.3 | +2.6 (2024 | 2025). No 1st-place score in any arm; live
  baseline gap to 1st about -37 (n 150), -45 (n 50), -55 (n 20).

## T3-76 (~23:55Z, 3 seeds + partial 4th; Q169): live classic rules re-graded on 32 real Milly fields 2024-25 (track3/t376.py)
- Pools: genlab (offline builder copy) on the 50/50 means; live = k3 + 35% on SS-mean draws. Paired gap to 1st, 2024 (tune)
  | 2025 (hold), ~51 slate-seeds each; top-1% count change summed.
- n 150: floor f 0.8 +2.2 (t 2.1, 18 / 4, top-1% +21) | +0.6 (t 0.6, -10); floor f 1.2 +0.7 | +1.7 (t 1.6, +9); k2 +0.4 | +0.7;
  k4 +0.5 | +0.4; cap 25% -2.3 (t -2.9) | -1.0; cap 45% -1.7 | +0.2; avg means -0.5 | +0.8; props means -1.1 | 0.0.
- n 50: floor 0.8 +1.4 | -1.6; floor 1.2 +1.3 | -1.4; k4 +2.7 (t 2.8) | -1.9 (t -2.3); cap 25% +0.9 | -2.7 (t -3.0); props
  +0.1 | -2.3. n 20: floor 0.8 / 1.2 +3.0 / +3.1 | -1.0 / -0.2; avg +0.6 | +1.3; props -2.4 | -1.4.
- Read: on real fields k3 + 35% stays the best ranking (no alternative wins both seasons except tiny k2 / k4 at 150). The
  QB-game floor is positive at n 150 in both seasons (f 1.2: +0.7 / +1.7; f 0.8: +2.2 / +0.6), matching 2026 (+1.0) and the
  synthetic sets: a small, consistent n-150 gain (about +1 to +2 points of gap). At n 50 / 20 it helps in 2024 and hurts in
  2025. Props / SaberSim mean shifts are not supported on real fields. 5-seed confirmation running.

## T3-77 (~00:10Z, Q156 follow-up): de-sharpen the sim on the real Milly lab (track3/t377.py)
- Roadmap Q156: SS-ladder draws are ~2x overconfident about which lineups reach the real top 0.1% (slope ~0.5, both years);
  our 2026 live sim barely separates the real top 0.1% from the rest (Q156b). Here: extra noise on the SS-mean draws, mean
  kept: idiosyncratic per player-draw x exp(s z - s^2/2), s .2 / .35 / .5 (i), or a per-game common factor g .15 / .3 (g).
  Re-rank the genlab pools (k3 + 35%), ~55 slate-seeds per season, paired vs live, 2024 | 2025:
  n 150: i.2 +0.4 | -0.4; i.35 +1.0 | +0.1; i.5 +1.2 | +0.6; g.15 +0.5 | +1.1 (t 1.6); g.3 +1.4 | +0.8 (top-1% +29 | -3).
  n 50: i.2 +2.0 | -1.4 (t -2.0); i.35 +1.4 | -1.6; i.5 +0.7 | -2.9 (t -2.3); g.15 +2.6 | -1.9 (t -2.0); g.3 +2.3 | -1.0.
  n 20: i.35 +3.3 (t 3.0) | +1.6; g.15 +2.1 | +0.1; others mixed in 2025.
- Read: a noisier sim helps a little at n 150 in both seasons (like the QB-game floor: both spread the 150 wider) but hurts
  n 50 in the 2025 hold-out. Not a fix by itself; reliability-slope check of these matrices goes to the roadmap's q156 script.

## T3-76/77 5-seed confirmation (12/9 ~00:58Z)
Same setup as T3-76/77, seeds 7/11/13/17/19 (n 85 per season = 17 labs x 5 seeds; avg means, live k3 + 35%, real Milly fields). Paired gap to 1st vs live:
- n150: floor0.8 2024 +2.9 (t 3.1) / 2025 +0.8 (t 1.1); floor1.2 +1.7 (t 1.6) / +1.9 (t 2.3); k2 +1.2 / +0.4; k4 +0.8 / +0.4; cap25 -1.7 / -1.2 (worse); cap45 -0.9 / 0.0; props means -1.0 / -1.0.
- n50: floor0.8 +1.7 / -0.8; floor1.2 +1.6 / -0.1; k2 +0.9 (t 2.1) / +0.8 (t 1.3); k4 +1.9 / -1.0.
- n20: floors +1.9-2.3 / ~0; k2 -0.6 / +2.0.
- Noise arms (T3-77): g0.15 n150 +0.7 (t 1.9) / +1.2 (t 2.0), n50 +2.2 / -0.1, n20 +1.7 / +2.2; g0.3 and i0.2-0.5 fade or flip in 2025 at n50.
Verdict: QB-game floor f 1.2 is the only rule that holds out at n150 (2025 +1.9, t 2.3, top-1% picks +8), still ~flat at n50/20. g0.15 (small per-game common factor on the draws) is a weak both-season lead. 35% cap confirmed again (25% clearly worse). Nothing at the breakthrough level; still 0 held-out 1st places.

## T3-78 SaberSim solved actuals: QB/DST not identified (12/9 ~01:00Z) — DATA BUG
ssload solves each rostered player's actual from lineup totals. Every DK classic lineup has exactly 1 QB and 1 DST, so QB+c / DST-c fits every lineup total equally: the solved QB and DST actuals are off by a slate constant. Checked vs nflverse DK QB points (ps<yr>w.csv): the shift is an exact constant per slate (median-abs spread 0.00 on all 32 labs), c = 3.5 to 7.7 (QBs too LOW, DSTs too HIGH by c). Before the fix rostered QBs averaged 11.6 vs 16.9 proj; after, 17.7 vs 16.9 (2024).
- Lineup totals and all lineup-level grading (gap to 1st, top-1% counts, T3-75..77, RM/R lab grading) are UNAFFECTED.
- Player-level analyses of QB or DST actuals from the archive are biased: projection accuracy by position, calibration tables, winner-attribute QB/DST points, QB-stack correlation from actuals.
- Fix: track3/ssfix.py (copy in research/t375/) writes P[i]['act_fix'] and lab['qb_shift'] into each lab_<cid>.pkl. For ssload itself, anchor QBs to nflverse (or any external QB/DST number) per slate.
Corrected calibration of the SS ladder (proj >= 4, act_fix): >p90 share 2024 | 2025: QB .145 | .111, RB .106 | .132, WR .151 | .119, TE .135 | .118, DST .070 | .066 (DST overprojected: act 4.1 vs ss 6.3). WR upper tail thin on the SS ladder too, matching main R157 on the live sim.

## T3-79 WR tail widening / position mean refit, re-rank only (12/9 ~01:05Z)
Main R157 lead. Re-ranked the 5-seed avg genlab pools on SS draws with: WR stretch above median x1.3 / x1.6, WR+TE x1.3, position mean scale fit on 2024 (posm: QB x1.05, RB x.92, WR x1.07, TE x1.03, DST x.65), posm+wr1.3. Paired vs live, 2024 | 2025 (n 85 each):
- n150: wr1.3 +0.4 | +0.7 (top1% +17 | -15); wr1.6 +0.3 | +1.4 (t 1.5; top1% +12 | -12); wrte1.3 +0.6 | +0.8; posm +0.3 | -0.4; posm+wr1.3 +0.5 | +0.1.
- n50: wr1.6 +2.9 (t 2.5) | +0.2; wr1.3 +1.5 | -0.3; posm -0.1 | -1.7.
- n20: wr1.3 +1.9 | +2.7 (t 2.1); others mixed.
Verdict: position mean refit rejected (hurts 2025). WR tail widening: small gap gains, but 2025 top-1% pick counts drop at n150, so not adopted from re-rank alone. Fair test is generation on the widened draws (pool composition changes); queued after genlab2 (stk3/g5), 3 seeds.

## T3-83 (Q198) team-level shared shock: real vs sim team-total spread (12/9 ~01:17Z)
t381.py. Per lab team (players with act_fix and proj >= 3, >= 3 players), z = (real sum - sim mean) / sim sd on the SS-ladder copula draws:
- var(z) team 0.89 (2024) / 0.92 (2025); game 0.82 / 0.87; player 1.21 / 1.19. PIT above p90: team .091 / .081, game .079 / .081; above p97 .024 / .011.
- avg-mean draws: team var(z) 0.99 / 0.99, mean z +0.15 / +0.12 (avg underprojects, as T3-78).
Verdict: REJECTED. The ratio is below 1 (the bar was > 1.2): the lab's team and game totals are already as wide as reality or slightly wider, so a team shock would make it worse. The sim's player-level spread is about 10% too tight (var 1.2, both tails). So the T3-77 g0.15 gain is not a calibration fix; if it holds, it works as a ranking/diversification effect.

## T3-82 (Q199) floor 1.2 + game factor g0.15 combined (12/9 ~01:20Z)
t380.py, 5 seeds, real Milly fields, paired vs live, 2024 | 2025. Noise realization NS0 (= T3-77 draws) and NS1 (fresh draws):
- n150: floor +1.7 | +1.9 (t 2.3); g NS0 +0.7 | +1.2, NS1 +0.1 | +0.6; both NS0 +1.4 | +2.2 (t 2.3), NS1 +0.6 | +2.0 (t 2.3). Top-1% picks: both +28/+25 | +2/-6 vs floor +28 | +8.
- n50: both NS0 +1.6 | -0.7, NS1 +2.6 | -0.3 (floor alone +1.6 | -0.1).
- n20: both +0.5 | -0.6, +1.2 | +0.9.
Verdict: the gains do NOT add. The combination is no better than floor alone at n150 and slightly worse on 2025 top-1% picks. g0.15's own gain depends on the noise realization (NS1 about half of NS0), so g0.15 is dropped. The floor f 1.2 at n150 stays the only hold-out survivor. Next: check f 1.2 on the 2026 live pools (11 weeks), then decide on a PR card.
- Cross-dataset tally for the floor f 1.2 at n150 (paired vs live): 2024 Milly +1.7 (t 1.6), 2025 Milly +1.9 (t 2.3), 2026 live weeks 3-13 +1.3 (t 0.9, T3-62). Positive in all three; pooled about +1.6. At n50 it is about 0 / -0.1 / -1.2, and the Sunday build is n50 (20 entered). So it matters only if 150-max is played; not PR-grade for the current build.

## T3-84 how to choose the entered 20 from the n50 build (12/9 ~01:25Z)
t382.py (real Milly fields, 5 seeds) and t382b.py (2026 weeks 3-13 live pools, gap to hindsight optimum, 3 seeds). Live = kept50[0:40:2].
- Milly 2024 | 2025: top20 (first 20 of kept50) -0.3 | -0.4; sel20 (select 20 directly, 35% cap) +2.2 | +1.0; cap50 (20, 50% cap) +1.4 | +1.8; cap25 +0.3 | -0.2. None significant (t <= 1.8).
- 2026: top20 -10.0 (t -3.8); sel20 -1.5; cap50 -3.2; cap25 -2.5.
Verdict: REJECTED. The every-other pick from the kept 50 stays: it is clearly better than the first 20 on 2026, and the small Milly gains for sel20/cap50 flip sign on 2026.

## T3-85 (roadmap Q157 at 5 seeds): real role-pair correlations in the lab sim (12/9 ~01:30Z)
t385.py (copy of roadmap q157b: labs re-simmed with the 2024 real within-game role-pair residual correlations, same SS ladders; genlab avg pools, 5 seeds, k3 + 35%). Refit vs old, 2024 (fit) | 2025 (hold):
- n150 gap +1.2 (t 1.8, w11/l3, top1% +11) | +1.0 (t 1.5, w12/l7, top1% +3)
- n50 +0.6 | +0.6; n20 +0.2 | +1.9.
Verdict: LEAD CONFIRMED (all 6 cells positive at 5 seeds, matching roadmap's 3-seed read; none significant alone). Main changes: same-team QB-WR .39 -> .27, QB-TE .27 -> .14, DST-own RB/WR/TE negative, DST-opp RB -.23, same-team RB-RB -.11. Next: measure the LIVE 2026 sim's table and test an Iman-Conover re-correlation of the live matrices on 2026 weeks 3-13.

## T3-86/87 live 2026 sim's role-pair links vs real; re-correlating the live matrices (12/9 ~01:36Z)
T3-86 (t386.py), copula-scale within-game pair correlations, live sim (weeks 3-13) vs real 2026 (PIT residuals) vs real 2024 / 2025 (roadmap Q157):
- same QB-WR live .20 vs real .26 / .27 / .30 (live too LOW; the SS lab was too high at .39). same QB-TE .22 vs .27 / .14 / .26 (ok).
- same QB-RB live .19 vs real .01 / .02 / .07 (too HIGH; moot for building since no_qb_rb blocks it). DST-own RB +.10 vs -.00 / -.04 / -.07; DST-own QB +.11 vs -.07 / -.03 / -.14 (too high).
- DST-own WR/TE -.02 vs -.07..-.16; DST-opp WR -.05 vs -.06 / -.20 / -.17; same RB-RB +.02 vs -.10 / -.11 / -.17; opp QB-QB -.01 vs +.27 / +.03 / +.17.
T3-87 (t387.py): reorder each live matrix's draws through a Gaussian copula (marginals kept). Control ic0 = copula with the live sim's own correlation matrix; refit = live correlations shifted by (real 24/25 mean - live category mean) for same-game pairs. 2026 weeks 3-13, 3 seeds, gap to hindsight optimum:
- ic0 vs live: n150 +0.8, n50 -3.9 (t -2.7), n20 -3.2. The reorder alone LOSES structure the live sim has (tail or non-Gaussian dependence), so it can't be used as the delivery method.
- refit vs ic0 (the correlation effect itself): n150 +0.3, n50 +0.9, n20 +0.4 (all t < 1).
Verdict: the direction agrees with the lab (T3-85: +1.0 to +1.9 on 2025 hold), but the effect on the live sim is small and needs a sim-side change (correlation inputs in the sim job), not a post-hoc reorder. Sim-backlog lead: lower DST-own skill links, raise same QB-WR to ~.27, add a negative same-team RB-RB link. Not PR-grade alone.

## T3-88 (Q200) n20 pick rules on the real 20-max Play-Action boards (12/9 ~01:42Z)
t388.py. The 98 Main-slate Play-Action 20-max boards on the 31 lab Sundays (42 in 2024, 56 in 2025, median 3,963 entries; 8 more were 404 at SaberSim) were fetched from the public SaberSim bucket and stored as /home/user/lb/pa/*.npz (points + payout only). Setup: 5 seeds, SS draws, k3 + 35%. Lab ROI is inflated by the SS projections, so read the differences, not the levels.
- live (kept50[0:40:2]): ROI 2024 +.12 (trimmed +.07), 2025 +.19 (+.10); cash .31 / .36; top-1% picks 73 / 106.
- sel20: trimmed +.33 / +.10. Per-date return, capped at 50x: +.36 [-.02, +.93] / +.02 [-.13, +.17]; top-1% +23 / -4.
- cap50 (20 at a 50% cap): trimmed +.22 / +.16; capped diff +.15 [+.02, +.30] / +.07 [-.05, +.21]; dates w9/l6, w9/l8; top-1% +25 / -6.
- floor1.2: +.16 / -.00; top-1% +46 / -24. k2: ~0 / ~0. k4: +.06 / -.05, top-1% -39 in 2025.
Verdict: no rule clearly beats live on the 2025 hold-out. cap50 is the only rule positive in both seasons on PA money, but it is weak on 2025, and on 2026 (T3-84b) it was -3.2 on gap to optimum. It goes in the weak-lead column; live stays. The floor and k4 lose top-1% picks in 2025 at n20, which confirms they are n150-only ideas.

## T3-89/90 (Q201) late-window QB tilt (12/9 ~01:44Z)
t389.py: kickoff windows from nflverse games.csv (late = 16:00+ ET), QBs with proj >= 10, 31 labs. Late share, 2024 | 2025:
- Slate QBs .33 / .32; field proj own .37 / .36; sim QB mean mass .34 / .33; sim p90 mass .34 / .33; REAL QB points .34 / .33.
- Our genlab pool .44 / .39; our kept 150 .47 / .39.
So the sim is calibrated on late vs early QBs, and the tilt comes from the generator (the pool is already late-heavy before ranking). This is likely structural: late windows have fewer games, so stack/game constraints concentrate there.
t390.py: in selection, cap late-QB lineups at the field's late share x 1.0 / 1.2. n150 +0.4 / +0.1 (2024), +0.1 / 0.0 (2025); n50 +0.7 (t 2.5) / -0.4; n20 +0.8 / +0.3. The cap almost never binds in 2025 (w1/l0).
Verdict: no lever. The tilt costs nothing we can measure, and the sim is not miscalibrated. Q201 done.

## T3-91 (Q202 scoping): the live sim's game-score split is miscalibrated (12/9 ~02:05Z)
The live sim (jobs/simulate.py) is a structural play/usage sim with no role-pair correlation table, so Q202's "swap the table" can't be done as written. The links come from the game draw: margin ~ N(spread, MARGIN_SD 13.5), total ~ N(total, TOTAL_SD 10.5), and team points = (total +/- margin)/2.
- Implied correlation of the two teams' points: (10.5^2 - 13.5^2) / (10.5^2 + 13.5^2) = -0.25.
- Real (nflverse games.csv, residuals vs closing lines): SD of total 12.5-13.3 and SD of margin 11.5-13.1 in 2022-2026, so the team-score residual correlation is about +0.05 (2022 .14, 2023 -.01, 2024 -.02, 2025 .08, 2026 .11).
- This one setting explains several measured gaps: opponents' offense corr (live .05 vs real .22, R118), opp QB-QB (live -.01 vs real +.03 to +.27), and DST-own skill links (live +.08 to +.11 vs real -.03 to -.16; the DST scores off opponent points, which the sim makes anti-correlated with own points).
- Proposed fix (sim inputs only): MARGIN_SD 12.5, TOTAL_SD 13.0. Team-points variance stays about the same (sd 8.55 -> 9.0) and the correlation goes from -0.25 to about +0.04.
- Pick impact is unknown. A pure offense pace factor (T3-56/65, gfmat) did not move picks at 5 seeds, but that version left DSTs untouched. A fair test needs an offline re-sim of 2026 weeks 3-13 with the new SDs (export-only, no writes to the live tables), then 5-seed generation. Queued as Q203; it needs the sim inputs for past weeks (Supabase, read-only via an Actions workflow).

## T3-92 (Q203) re-sim of 2026 weeks 3-13 with the game-score SDs fixed (12/9 ~02:12Z)
Workflow .github/workflows/t3-resim.yml on this branch: simulate.py --dry-run --seed 7 --sims 2000 per main slate, arm old (MARGIN_SD 13.5 / TOTAL_SD 10.5) vs new (12.5 / 13.0) through a lab-only env override (SIM_MARGIN_SD / SIM_TOTAL_SD; unset in production). Matrices in backtests/packed/resim/<arm>/. It reads the current DB state, so both arms share the same inputs; compare old vs new only. Side effect: the push touched jobs/simulate.py, which triggered slate-pipeline with no files (it imported nothing, and one run-log row was written). Avoid further simulate.py pushes.
t392.py:
- Re-sim old reproduces the live structure (opp offense corr .039 vs live .047; own offense vs own DST .089 vs .085).
- New: opp offense corr .159 (real ~.22); own offense vs own DST -.011. Pair links move toward real: DST-own RB .10 -> .05, DST-own WR/TE -.02 -> -.04, opp QB-WR .04 -> .06, opp QB-RB -.04 -> .01. Same-team links are unchanged.
- Re-ranking the live 400 pools (k3 + 35%, gap to hindsight optimum, 3 seeds, n 31) new vs old: n150 +0.8 (t 1.5, w3/l1), n50 +2.2 (t 2.0, w9/l3), n20 +0.6 (t 0.2, w16/l9).
Verdict: PROMISING. It is a principled calibration fix, every link moves toward real, and the re-rank is positive at all three sizes. Generation test running (genrs.py: pools generated on re-sim old vs new, 5 seeds, 110 pools; genlab2 paused).
- T3-92b replication on main's independent re-sim (seed 20261209, branch hnk60b backtests/packed/resim/base vs sd125_130), same live pools, n 31: n150 -0.5 (t -0.6), n50 +1.6 (t 1.6, w5/l2), n20 +3.1 (t 1.4, w16/l10). Average of the two re-sims: n150 +0.2, n50 +1.9, n20 +1.8. The n50/n20 sign holds on both draws; these are the sizes the Sunday build uses.

## T3-94 (Q210) per-QB coverage floor, selection level (12/9 ~03:50Z)
t394.py (Milly, 5 seeds) and t394b.py (2026 weeks 3-13, 3 seeds, gap to optimum). The top-K projected QBs each anchor at least ceil(m*N) of the selected lineups (their best k3 lineups first, 35% cap), and the rest go by k3. Results 2024 | 2025 | 2026:
- n150: K6 m.03 +0.6 | +0.1 | +0.1; K6 m.05 +0.9 (t 2.3) | +0.1 | +0.7; K10 m.03 +1.9 (t 3.1) | 0.0 | +0.6. For comparison, the game floor f1.2 is +1.7 | +1.9 | +1.3.
- n50: K6 m.03 +1.2 | +0.3 | -4.2 (t -2.3); K10 m.03 +2.7 | -0.4 | -4.6 (t -2.2).
- n20: K10 m.03 +3.7 | +0.9 | -5.7 (t -2.3).
Verdict: REJECTED. The gain shows only on the 2024 fit year. It is flat on the 2025 hold-out, and on 2026 it clearly hurts at n50/20, the Sunday sizes. At n150 it is weaker than the game floor. A generation-level version (anchoring QBs in the 400) is not worth the CPU, given these numbers.

## T3-93 (Q203) generation on the re-sim, 5 seeds (12/9 ~05:05Z)
genrs.py: 400-candidate pools generated on re-sim old vs new matrices (proj = the pool's blend, z .15), seeds 7/11/13/17/19, weeks 3-13 (n 55 week-seeds). t393.py ranks each pool by k3 + 35% on either matrix. Metrics: gap to the hindsight optimum, top-5 mean (roadmap Q141: steadier than the max), and top-0.1% counts on the weeks with field bars. Arms are pool/rank vs old/old:
- new/new (the full fix): n150 gap +0.4, top5 +0.5, top.1% 85 vs 82; n50 +0.6, -0.2, 34 vs 28; n20 -1.0, -1.8 (t -1.2), 15 vs 15.
- old/new (rank only on the fixed sim): n150 -0.4, 0.0, 87 vs 82; n50 +0.2, +0.4, 40 vs 28; n20 0.0, 0.0, 23 vs 15.
- new/old: about 0 everywhere, top.1% 78 / 31 / 13.
Verdict: the fix makes the sim match reality: opponents' offense link .04 -> .16 (real .22), DST-own links toward negative, team-score corr -0.25 -> ~+0.05. Pick effect at 5 seeds is neutral on gap and top-5, and slightly positive on top-0.1% hits, mostly through ranking (n50 40 vs 28, n20 23 vs 15). Generating on it adds nothing, and the n20 top-5 is -1.8 (t -1.2). Not a breakthrough. It is a principled calibration fix that is pick-neutral to slightly positive; it becomes a PR candidate (MARGIN_SD 12.5, TOTAL_SD 13.0 in jobs/simulate.py) if Alex wants calibration fixes that don't hurt picks. Next: Q212 arms (spread-dependent link; totals +1).

## T3-95 (Q212) re-sim arms: SDs by spread size, totals +1.1 (12/9 ~05:08Z)
These arms came out of the t3-resim workflow, built on the fly by backtests/track3/resim_patch.py (jobs/ itself is never edited), all with seed 7:
- bump: new SDs plus total +1.1
- split: TOTAL/MARGIN 13.1/12.3 for |spread| < 7 and 11.3/13.8 for >= 7
- splitbump: both
t395.py ranks the genrs 'old' pools (5 seeds, n 55) and the live 400 pools (3 seeds, n 31) on each matrix, vs re-sim old. Read as gap | top5 | top.1% hits.
- new (Q203): gen n50 +0.2 | +0.4 | 40 vs 28; gen n20 0.0 | 0.0 | 23 vs 15; live n50 +2.2 | +0.8 | 8 vs 4.
- bump: gen n50 -0.2 | -1.2 | 30; gen n20 +0.2 | -2.6 (t -2.2) | 20; live n20 -2.0 | -2.6.
- split: gen n150 +1.3 (t 1.9) | +0.3 | 80 vs 82; gen n50 -0.6 | -1.5 | 30; gen n20 -1.1 | -2.2 (t -2.3) | 12.
- splitbump: worst, gen n50 -2.9 (t -2.4) | -2.7 | 22.
Verdict: REJECTED, all three. Both refinements are real in the data (roadmap Q205), but each makes picks worse than the plain SD fix, and the combination is worst. Q203's plain fix (12.5 / 13.0) stays the only candidate.

## T3-96 (Q250) the Q203 mechanism on the real Milly fields (12/9 ~05:40Z)
t396.py / t396b.py: a per-game, per-draw factor imposes a chosen correlation between the two teams' offense fantasy totals on the SS lab draws. DSTs move against the opponent's offense; means are kept. The genlab avg pools (5 seeds) are re-ranked by k3 + 35%. The lab as built sits at .17. Results 2024 | 2025 below.
- T3-96 (team-points framing): -.25 (old live, points) vs +.05. At n150 the +.05 arm gains +.3 | +.4 top5 and +9 | +5 top-1%; n50 -.4 | +1.0; n20 -.2 | +1.9 (t 2.3, top-1% +7). The -.25 arm vs the lab base: 2025 n50 -1.3 top5 (t -2.2), top-1% -9.
- T3-96b (offense-fantasy framing: .05 = live old, .16 = live with the fix, .22 = real R118): o16 vs o05 gives n150 -.4 | +.2 top5 (top-1% -19 | +3), n50 +.8 | +.3, n20 -.2 | -.1. o22 vs o05 gives n150 -.4 | +.5, n50 +1.1 | +.4, n20 -.3 | +.3.
Verdict: the live-style anti-correlation is never better on 2025, and the more realistic links are neutral to slightly positive. The bar was "never worse", and that fails on two cells: n150 2024 top-1% (-10 to -19) and n20 2024 (about -0.3 top5). Weak real-money backing for the Q203 fix: it does no harm on 2025 hold-out and is positive at n50 in both years. It stays a calibration PR candidate, not a pick improvement.

## T3-80/81 (Q194 part + WR-tail lead) pools generated on WR-widened draws, real Milly (12/9 ~05:45Z)
genlab2 rule wr13 (WR draws stretched x1.3 above the median, mean follows), seeds 7/11/13, 32 labs; t378.py shares vs the base avg pool, ranked on SS draws (wrr = ranked on the widened draws). Paired vs base, 2024 | 2025:
- n150: s100 -0.7 | +0.4 (top1% +4 | -15); s15 -2.3 | -0.9; s30 -3.7 (t -2.3) | -2.5 (t -2.1), top1% -27 in 2025.
- n50: s100 +0.4 | -2.5 (t -1.7); s30wrr +0.7 | -3.4 (t -2.1), top1% -19.
- n20: s100 +1.5 | +2.1; s15 +2.0 | +0.8; s30wrr +4.1 (t 2.1) | -1.2.
Verdict: REJECTED. Pools from a WR-widened sim lose on the 2025 hold-out at n150/50 and drop top-1% picks; the n20 plus doesn't hold for the wrr arms. The WR tail is thin by calibration (main R157, T3-78), but fattening it doesn't help picks. This closes the WR-tail lead (re-rank T3-79 and generation here). stk3 was dropped (MIP too slow); g5 pools at 120 candidates are running.

## T3-97 (Q256) spread stretch on top of the Q203 fix (12/9 ~05:55Z)
t397.py: on the re-sim 'new' matrix, Y = mean + k(x - mean) per player, all non-DST x1.1 or WR x1.25, rank-only on the genrs old pools (5 seeds) and the live pools (3 seeds), vs plain new. Every cell is within +/-0.9 (|t| <= 1.3) on gap and top-5. Top-0.1% hits: all1.1 87/40/24 vs 87/40/23; wr1.25 85/44/20.
Verdict: NEUTRAL, REJECTED. Extra spread adds nothing on top of the SD fix. With T3-79/80 this closes the tail-width leads for classic.

## T3-98 (Q249) edge by week of season, real 20-max Play-Action rooms (12/9 ~06:00Z)
From t388.pkl (live k3 + 35%, 5 seeds, every-other 20; SS projections in the lab), ROI by week bucket. 90% CIs are bootstrapped over dates.
- 2024: wk 1-4 +.37 (trimmed +.23) [-.12, +.86]; wk 5-12 -.20 (-.27) [-.46, +.07]; wk 13-18 +.24 (+.11).
- 2025: wk 1-4 +.24 (-.04) [-.56, +1.56]; wk 5-12 -.03 (-.07); wk 13-18 +.45 (+.30) [-.08, +.97].
- Cash .29-.43; top-1% hits per 20 .20-.47, with no early-week deficit.
Verdict: no sign the edge is concentrated after week 4. Mid-season (5-12) is the weakest bucket in both years, and late season the strongest in 2025. Intervals are wide (4-8 dates per bucket). Caveat: the lab uses SaberSim projections, which don't suffer our own early-season data gap. So this says nothing against fewer rooms in weeks 1-4 when our own projections are weaker. No change to the room count.

## T3-81b (Q194) 5+-from-one-game template pools (g5), 2 seeds (12/9 ~06:30Z)
genlab2 rule g5 (QB's game must hold 5+ of the 9) at 120 candidates, seeds 7/11. t378.py swaps the last 15% / 30% of the base avg 400 for g5 candidates, k3 + 35% on SS draws. Real Milly fields, paired vs base, 2024 | 2025:
- n150: s15 -2.2 | -0.2; s30 -0.5 | +1.5.
- n50: s15 -2.7 (t -2.0) | +0.1; s30 +1.3 | +0.9.
- n20: s15 +1.3 | +2.5; s30 +1.9 | +3.9 (t 1.3), top-1% +3 | +6.
Verdict: a LEAD at n20 (positive in both years, the Sunday size) and mildly at n50 for s30, but only 2 seeds. Extending to seeds 13/17/19 before judging.

## T3-81c / T3-99 (Q194) g5 template share on 5 seeds, and on the real Play-Action rooms (12/9 ~07:05Z)
t378.py, 5 seeds (n 75 in 2024, 85 in 2025), gap vs base, 2024 | 2025:
- n150: s15 -0.8 | +0.3; s30 -0.7 | +1.1 (top-1% -12 in 2025).
- n50: s15 -0.1 | +0.1; s30 +1.1 | 0.0.
- n20: s15 +0.4 | +3.3 (t 2.0, top-1% +8 | +9); s30 -0.3 | +3.4 (t 2.0, top-1% +3 | +13).
t399.py, entered 20 on the real 20-max Play-Action boards (98 boards, 5 seeds; t388 grading):
- base ROI +.12 | +.19 (trimmed +.07 | +.10)
- s15 +.83 | +1.76 (trimmed +.12 | +1.16)
- s30 +.81 | +1.90 (trimmed +.09 | +1.30); top-1% entries 81 | 143 vs 73 | 106
- Per-date return, capped at 50x cost: s30 +.32 | +1.33; dates w10/l5 | w12/l5; median date +.13 | +.23.
- One date dominates each year (2024-12-08 +3.97; 2025-11-02 +21.2). Without the top 2 dates: s30 -.10 | +.11; s15 -.10 | +.01. Leave-one-date-out minimum: -.07 | +.20.
Verdict: LEAD for the Sunday 20, the strongest n20 result track 3 has had, but lottery-shaped. Gap and top-1% counts are positive in 2025 (t 2.0), and the median date is positive in both years. Most of the money comes from 1-2 slates where a one-game blowup was the winning build. Next: 2026 check on the live pools (geng5.py, g5 at 120 candidates, 3 seeds; gap to optimum, top-5, top-0.1% bars). The Q280 1200-candidate run is paused for it.

## T3-99b g5 share on 2026 live pools (12/9 ~07:20Z)
t399b.py: live 400 pool (seeds 7/11/13) with its last 15% / 30% replaced by g5 candidates from the offline copy (geng5.py, 120 candidates); k3 + 35% on the live matrix; weeks 3-13, n 31. Read as s15 | s30.
- n150: gap -1.3 | -3.8 (t -1.9); top5 -1.8 | -3.1 (t -2.5)
- n50: gap -3.7 | -6.8 (t -3.3); top5 -2.4 (t -2.5) | -4.5 (t -4.5)
- n20: gap -3.8 | -4.0; top5 -0.6 | -2.2; mean -0.9 | -1.7 (t -2.1)
- top-0.1% hits: 16/8/4 vs 13/8/3 (s15), 13/7/3 (s30)
Verdict: FAILS on 2026. The g5 share is worse at every size on our own sim and pools. With roadmap Q303's placebo noise (room-ROI arm differences sd 24-30 points per seed-year), the 2024-25 Play-Action ROI jump was within noise plus one or two blowup slates. Caveat: the 2026 base is the real builder pool and the g5 part comes from the offline copy, a generator mix; but the size of the loss (t -2.5 to -4.5 on top-5) is too large to blame on that. REJECTED. Not added to week 14. Q284 (g5 inside t3x4+8) and Q306 (steer g5 to the blowup game) are moot.

## T3-100 (Q280) one seed at 1,200 candidates vs a 3-seed union: STOPPED, underpowered (12/9 ~07:35Z)
genlab2 at 1,200 candidates takes over an hour per slate (500 candidates at ~1,650 s, and it slows as the uniqueness constraints grow), so 32 slates would take ~12 hours on 4 cores. More importantly, roadmap Q309's placebo MDE for room ROI is ~75 points per year at 1 seed. Q279's union lift (+19 / +24 points of ROI for t3x4+8) is below that, so one 1,200-candidate seed can't separate "3x one seed" from "union" anyway. Stopped. If it matters for the live change, the cheaper answer is that the union is 3 independent jitter streams, and a 1,200 run of one stream is the same thing with a 3x uniqueness load. Prefer the union (3 builder seeds, dedupe), which is also faster live (3 x 400 in parallel). Grader t400.py is kept for a later run.

## T3-101 track-3 leads vs roadmap Q309 noise thresholds (12/9 ~07:40Z)
Roadmap's paired placebo MDEs (80% power, 32 Sundays, 1 seed): gap n20/50/150 = 7.1/4.5/2.7; top5 4.5/2.8/1.9; room ROI ~75 points/yr (1 seed), ~35 (5 seeds). At 5 seeds, divide by at most sqrt(5) (seeds share a slate, so less in practice).
- QB-game floor f1.2, n150: gap +1.7 / +1.9 at 5 seeds vs an MDE of about 1.2-2.7. Borderline. It stays the only n150 survivor, at "weak lead".
- Q203 SD fix: gap/top5 deltas of 0.2-0.8 are well under the MDE, so "pick-neutral" is the honest reading. The top-0.1% hit gain (n50 40 vs 28 over 55 week-seeds = +.22 per slate) is above the per-slate n50 MDE of .09, but with 2026's 11 weeks only. It stays a calibration PR candidate.
- g5 n20 PA ROI (+60 to +170 points): above the 5-seed ~35 MDE, but driven by 1-2 slates and failing on 2026 (T3-99b). Rejected stands.
- Q157 links (+1.0 to +1.2 gap at n150) and cap50 for n20 (+.15 / +.07 capped ROI): under the MDE. Weak leads at most.
No track-3 result clears both a hold-out and the noise floor. Still 0 held-out first places.

## T3-102 (Q207) WR under-projection: where it is and whether a shift helps (12/9 ~07:50Z)
Bias by position x salary tier, 2026 weeks 3-13 (proj >= 5; re-sim old means, which read today's DB, so the sim column is indicative), as sim bias | blend bias:
- WR: hi -2.1 | -1.0; mid -2.3 | -1.2; lo -0.9 | -0.1
- RB hi: +1.8 | +1.1
- TE hi: -4.4 | +0.6 (n 12)
- QB hi: -2.7 | -0.9 (n 14)
WR actuals beat the sim's p90 13-20% of the time. The structural sim moves points from top WRs to top RBs, and the blend (15% sim) removes about half of that.
t402.py: shifts per position x tier, fit on weeks 3-8 (shrunk by n/(n+30)), applied to the live draws on held-out weeks 9-13, live 400 re-ranked by k3 + 35%. The weeks 3-8 fit is unstable: hi WR comes out -0.5 there against -1.0 over all weeks.
- Hold (n 13), all-positions shift: n150 gap +1.7, n50 -1.7, n20 -3.8.
- Hold, WR-only shift: n150 +0.7, n50 +0.2, n20 -5.6 (top5 -2.3).
Verdict: REJECTED as a ranking fix. The tier bias isn't stable week-block to week-block, and shifting means hurts the Sunday sizes. The sim's RB-vs-WR split is a real structural miscalibration (likely target share vs carry share at the top of the depth chart), but the blend already halves it, and the lab shows no pick value in fixing means (see also T3-79 posm). Q207 closed as diagnosis only.
