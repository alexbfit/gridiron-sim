import var2, numpy as np, sys
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); import own_model
B = {"QB": (-3.1, .9, .885, 1.31), "RB": (-4.103, .849, 1.07, 1.17), "WR": (-1.57, .802, .741, .93), "TE": (-.94, .862, .535, .68), "DST": (-1.385, 1.069, .464, .58)}
def cons(c, g, mult):
    def f(r):
        a, b, s, sd = B[r["position"]]
        return max(a + b * r["mean"] + s * r["salary"] / 1000 + (g.normal(0, sd * mult) if mult else 0.0), 0.1)
    vals = {r["site_player_id"]: f(r) for r in c["rows"]}
    return own_model.predict(c["rows"], lambda r: vals[r["site_player_id"]])
def mk(S, mult): return lambda c, g: ([cons(c, g, mult) for _ in range(S)], {})
V = {"cons_mean": mk(1, 0), "cons_n1_S4": mk(4, 1.0), "cons_n1_S8": mk(8, 1.0), "cons_n1.5_S6": mk(6, 1.5),
     "trained_blendproj": lambda c, g: ([own_model.predict(c["rows"], lambda r: float(c["d"]["pool"][r["site_player_id"]].get("proj") or 0))], {})}
if __name__ == "__main__": var2.main(V, "run2b.pkl")
