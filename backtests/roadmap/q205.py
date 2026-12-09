"""Q205 (roadmap, sim): are real game-score residual SDs heteroscedastic in the line? nflverse games.csv, REG+POST with closing
total_line / spread_line (home perspective: spread_line = expected home margin). Residuals: total - total_line, result - spread_line.
SD by total-line bucket and |spread| bucket, team-score correlation per bucket; linear SD(line) fit on 2018-23, checked on 2024-25."""
import numpy as np, pandas as pd
g = pd.read_csv("/home/user/ext/games.csv"); g = g[g.season.between(2018, 2025) & g.total.notna() & g.total_line.notna()].copy()
g["rt"] = g.total - g.total_line; g["rm"] = g.result - g.spread_line; g["asp"] = g.spread_line.abs()
g["tb"] = pd.cut(g.total_line, [0, 41, 45, 49, 100], labels=["<41", "41-45", "45-49", "49+"]); g["sb"] = pd.cut(g.asp, [-1, 3, 6.5, 10, 30], labels=["0-3", "3.5-6.5", "7-10", "10+"])
g["fit"] = np.where(g.season <= 2023, "2018-23", "2024-25")
def st(x): return pd.Series(dict(n=len(x), sd_total=x.rt.std(), bias_total=x.rt.mean(), sd_margin=x.rm.std(), corr=np.corrcoef(x.home_score, x.away_score)[0, 1]))
pd.set_option("display.width", 200)
print("by total line"); print(g.groupby(["tb", "fit"], observed=True).apply(st).round(2).unstack("fit").to_string())
print("\nby |spread|"); print(g.groupby(["sb", "fit"], observed=True).apply(st).round(2).unstack("fit").to_string())
for f in ("2018-23", "2024-25"):
    x = g[g.fit == f]
    bt = np.polyfit(x.total_line, np.abs(x.rt) * np.sqrt(np.pi / 2), 1); bm = np.polyfit(x.asp, np.abs(x.rm) * np.sqrt(np.pi / 2), 1)
    print(f"\n{f}: SD_total ~ {bt[1]:.2f} + {bt[0]:.3f} x total_line   SD_margin ~ {bm[1]:.2f} + {bm[0]:.3f} x |spread|   overall sd total {x.rt.std():.2f} margin {x.rm.std():.2f} corr {np.corrcoef(x.home_score, x.away_score)[0, 1]:.3f}")
# hold-out check: does the 2018-23 linear SD predict 2024-25 bucket SDs better than a constant?
tr, te = g[g.fit == "2018-23"], g[g.fit == "2024-25"]
bt = np.polyfit(tr.total_line, np.abs(tr.rt) * np.sqrt(np.pi / 2), 1); c = tr.rt.std()
pred = np.polyval(bt, te.total_line); ll = lambda s: (-np.log(s) - te.rt ** 2 / (2 * s ** 2)).mean()
print(f"\nhold-out normal loglik of total residuals: constant {ll(np.full(len(te), c)):.4f}  linear {ll(pred):.4f}")
bm = np.polyfit(tr.asp, np.abs(tr.rm) * np.sqrt(np.pi / 2), 1); cm = tr.rm.std(); pm = np.polyval(bm, te.asp); llm = lambda s: (-np.log(s) - te.rm ** 2 / (2 * s ** 2)).mean()
print(f"hold-out normal loglik of margin residuals: constant {llm(np.full(len(te), cm)):.4f}  linear {llm(pm):.4f}")
