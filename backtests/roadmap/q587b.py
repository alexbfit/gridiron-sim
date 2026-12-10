"""Q587b: 2026 wk 4-13 check of g1.0 at R 0.9 / 0.95 / 1.0 (q563e frame)."""
import q563
from q550 import greedy
def arms_for(L, T, P):
    k3 = T.mean(0) + 3 * T.std(0); mx = T.max(1).mean(); A = {"k3d20": q563.arms_for_orig(L, T, P)["k3d20"]}
    for r in (0.9, 0.95, 1.0): A[f"g{r}"] = greedy(T >= r * mx, k3)
    return A
q563.arms_for_orig = q563.arms_for; q563.arms_for = arms_for
src = open("q563e.py").read().replace('/home/user/q182/q563e.pkl', '/home/user/q182/q587b.pkl').replace('ar.pop("c3"); ar.pop("c4")', 'pass').replace('for a in ("g1.0", "q3", "q4"):', 'for a in ("g0.9", "g0.95", "g1.0"):').replace('dd = p["g1.0"] - p["q4"]', 'dd = p["g0.95"] - p["g1.0"]')
exec(compile(src, "q587b", "exec"), {"__name__": "__main__"})
