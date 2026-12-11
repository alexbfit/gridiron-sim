# LSX (12/11): late swap conditioned on each lineup's real 1 PM score — REJECTED

Question (Alex idea 4): after the 1 PM games, re-pick each entry's 4 PM players based on how its early players actually scored
(busted -> chase ceiling, leading -> protect). Does it add big hits?

Setup: entries = live t3x4+8 of k3 (35% cap) from 400 pools. Early points = real actuals; late slots re-optimised (salary/DK positions kept).
- 2024-25: 29 real mains (t375 labs, SS draws scaled to props means), pool seeds 7/11 x 3 optimiser draw sets.
- 2026 wk 3-13: live props pipeline (f100, as-of 10k sims), 3 sim seeds (pool built + swap optimised on its own seed, model graded on the other two).
- Graded on the real Milly field and the biggest $3 20-max Play-Action board. Target tau = real 10th / top-1% ratio from the other year (2026: other weeks).

Arms: cond_all (every entry maximises P(beat 10th | early score)), alive (top 5 by that chance only), bust (bottom half by early score -> ceiling),
split (alive protect a top-1% finish, busts chase 10th), meanfix (control: max conditional mean).

Result (results.txt): no arm adds a top-10 or a top-0.1% entry in any season (top-0.1% totals: none 6/6/19, swaps 6/6/18-19).
Top-1% and gap-to-10th flip sign by year. bust/split raise mean PA percentile ~+.012 (mid-pack, mostly 2025), not the top end.
Model P(any top-0.1%) on held-out draws is flat or down. Fifth late-swap version rejected (R57, Q214, Q427, Q559). Late swap stays news-only.
