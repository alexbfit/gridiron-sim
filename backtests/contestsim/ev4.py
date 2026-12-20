import sys, numpy as np, lightgbm as lgb
sys.path.insert(0, "/home/user/gridiron-sim/jobs")
import ev3, own_model
B2425 = None
def own2425(c, vals):
    global B2425
    if B2425 is None: B2425 = lgb.Booster(model_file="/home/user/csfix/own/cl_own_2425.txt")
    pool = [r for r in c["rows"] if vals[r["site_player_id"]] > 0]
    X = own_model.features([r["position"] for r in pool], [r["salary"] for r in pool], [r["team"] for r in pool], [r["opponent"] for r in pool], [vals[r["site_player_id"]] for r in pool])
    y = B2425.predict(X); y = y / y.sum() * 900
    return {r["site_player_id"]: float(v) for r, v in zip(pool, y)}
f100 = lambda c: {r["site_player_id"]: r["mean"] for r in c["rows"]}
V = {"old_heur": lambda c, g: ([c["owns"]["heur"]], {}),
     "f100_shipped": lambda c, g: ([c["owns"]["trained"]], {}),
     "f100_2425": lambda c, g: ([own2425(c, f100(c))], {}),
     "blend_shipped": lambda c, g: ([ev3.own_from(c, ev3.blendproj(c))], {}),
     "blend_2425": lambda c, g: ([own2425(c, ev3.blendproj(c))], {}),
     "real_own": lambda c, g: ([c["owns"]["real"]], {})}
if __name__ == "__main__": ev3.main(V, "ev4.pkl", sds=(7, 11, 13))
