# Contest simulator vs the field (CS1, 12/10)

`cs1.py` plays our genlab pools against a simulated field on 31 real 2024-25 Sunday mains (T3-75 labs), in the biggest
$3 20-max room each Sunday (23 are 100K+ Play-Action boards). It uses 10k-draw sets t1-t3 (roadmap q516_gen.py), 5 pool
seeds, t3x4+8 and the live 35% cap. Field = RM43 fitted sampler on pre-lock own, or the real Milly field (oracle).
Rankers: P(top 10), E[prize] on the real PA ladder, P(top 0.1%), each with/without extra player noise a=.5.
`cs1a.py` = paired-vs-k3 table, re-draw control, and calibration of the entered 20's predicted odds.

Runs from the roadmap branch tree (needs backtests/roadmap q279/q424/rm43 and backtests/sabersim/ssload + fields).

Verdict: ranking by field odds loses to k3 (fitted field: gap -2 to -5, top-1% t -3, pct t -8; oracle field: gap +2-3,
prize and pct worse). The sim's top-end odds run ~2x high vs real finishes, hence contest_sim.CAL_SHRINK. The live
`build_lineups --odds` report is info only. Logs: cs1a_all.log, cs1a_100k.log.
