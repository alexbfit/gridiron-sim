import var2, numpy as np, sys
sys.path.insert(0, "/home/user/gridiron-sim/jobs"); import own_model
def tr(c, pj): return own_model.predict(c["rows"], pj)
def ssproj(c):
    return lambda r: c["ss"].get(r["site_player_id"], 0.0)
V = {"real_20k": lambda c, g: ([c["owns"]["real"]], {}),
     "heur_20k": lambda c, g: ([c["owns"]["heur"]], {}),
     "trained_20k": lambda c, g: ([c["owns"]["trained"]], {}),
     "trained_on_SSproj": lambda c, g: ([tr(c, ssproj(c))], {}),
     "trained_x_heur_.5": lambda c, g: ([{k: (max(c["owns"]["trained"].get(k, 0), .05) * max(c["owns"]["heur"].get(k, 0), .05)) ** .5 for k in c["owns"]["heur"]}], {})}
if __name__ == "__main__": var2.main(V, "run2a.pkl")
