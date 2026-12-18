import var2, pubfit, numpy as np, sys
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); import own_model
def pubproj(c, g=None, mult=0.0):
    f = pubfit.fit(c["W"]); pool = c["d"]["pool"]; vals = {}
    for r in c["rows"]:
        v = pool[r["site_player_id"]]; hp = v.get("props") not in (None, "", 0) and v.get("props") == v.get("props")
        base = (float(v.get("proj") or 0) - .55 * r["mean"]) / .45 if hp else r["mean"]
        b, sd = f[r["position"]]
        vals[r["site_player_id"]] = max(b[0] + b[1] * r["mean"] + b[2] * base + b[3] * r["salary"] / 1000 + (g.normal(0, sd * mult) if mult else 0.0), 0.1)
    return vals
def pub(c, g, mult=0.0):
    vals = pubproj(c, g, mult); return own_model.predict(c["rows"], lambda r: vals[r["site_player_id"]])
V = {"pub": lambda c, g: ([pub(c, g)], {}),
     "pub_n1_S4": lambda c, g: ([pub(c, g, 1.0) for _ in range(4)], {}),
     "real_floor985": lambda c, g: ([c["owns"]["real"]], dict(floor=.985)),
     "real_chalk06": lambda c, g: ([c["owns"]["real"]], dict(chalk=.06)),
     "real_beta2": lambda c, g: ([c["owns"]["real"]], dict(beta=2.0)),
     "real_gamma1": lambda c, g: ([c["owns"]["real"]], dict(gamma=1.0))}
if __name__ == "__main__": var2.main(V, "run2c.pkl")
