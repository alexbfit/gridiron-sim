"""Candidate pool for one 2026 week and seed, built exactly like the Sunday build (live flags, pregame props).
Usage: pool.py <week> <seed>  ->  out/pool_<week>_<seed>.pkl
Saves every candidate the builder solved (in order), the 50 it kept (live p90 ranking), and for seed 7 the board:
player table + the blended sim matrix the builder ranked with."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('weekly')
import sys, json, shlex, pickle, time, shutil
import numpy as np

import hx, build_lineups as bl, ext_projections as xp
W, SEED, TAG, EXTRA = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], " ".join(sys.argv[4:]); KEY = f"DK-2026-{W:02d}-main"
t0 = time.time()
slate0 = hx.slate_of(KEY); rest = hx.HistRest(slate0)
flags, info = xp.choose(rest, KEY, out_dir=OUT)
pf = f"{OUT}/ext_{TAG}_{W}_{SEED}.csv"
if info.get("file"): shutil.copy(info["file"], pf); flags = flags.replace(info["file"], pf)
sys.argv = ['x'] + shlex.split(f"--slate-key {KEY} --contest gpp --n 50 --candidates 8 --stack 2 --bringback --max-exp 0.35 --min-uniq 4 --fade 0 --seed {SEED} " + flags + " " + EXTRA)
args = bl.parse_args(); client = bl.get_client()
slate, rows, ext, own_model, matrix = bl.load_board(client, KEY)
cands = []; orig = bl.lineup_stats
def cap(ids, byid, proj, own, matrix):
    out = orig(ids, byid, proj, own, matrix); cands.append(list(ids)); return out
bl.lineup_stats = cap
kept, _, proj, own_map = bl.build(args, slate, rows, ext, own_model, matrix, quiet=True)
n_cand = int(min(600, max(args.n, round(args.n * args.candidates))))
out = dict(week=W, seed=SEED, tag=TAG, extra=EXTRA, flags=flags, setup=info.get("setup"), books=info.get("book_rows"), props_when=rest.when, props_src=rest.src,
           cands=[[str(i) for i in c] for c in cands[:n_cand]], fill=[[str(i) for i in c] for c in cands[n_cand:]],
           kept=[[str(i) for i in L["ids"]] for L in kept], opts=dict(no_qb_rb=getattr(args, "no_qb_rb", None), no_dst_vs=getattr(args, "no_dst_vs", None),
           max_te=args.max_te, min_uniq=args.min_uniq, max_exp=args.max_exp))
if getattr(bl, "LAST_CAND_DRAWS", None) is not None: out["cand_draws"] = np.asarray(bl.LAST_CAND_DRAWS)[:len(out["cands"])]
if False:
    act = {str(r['site_player_id']): float(r['actual'] or 0) for r in hx.allrows(f"slate_results?select=site_player_id,actual&slate_id=eq.{slate['slate_id']}")}
    G = {x['game_id']: x for x in hx.g("games?select=game_id,gametime,gameday&game_id=in.(" + ",".join(slate['game_ids']) + ")")}
    out["players"] = {str(r['site_player_id']): dict(name=r['player_name'], pos=r['position'], team=r['team'], opp=r.get('opponent'), salary=r['salary'], game=r.get('game_id'),
                      proj=float(proj(r)) if r['mean'] is not None else 0.0, own=float(own_map.get(r['site_player_id'], 0)), act=act.get(str(r['site_player_id'])),
                      status=bl.eff_status(r), sim_mean=r['mean'], props=r.get('props')) for r in rows}
    out["matrix"] = {str(k): np.asarray(v, dtype=np.float32) for k, v in matrix.items()}
    out["games"] = G; out["own_model"] = own_model
pickle.dump(out, open(f"{OUT}/var_{TAG}_{W}_{SEED}.pkl", "wb"))
print(f"{TAG} wk{W} seed {SEED}: setup {info.get('setup')} books {info.get('book_rows')} props {rest.when} | candidates {len(out['cands'])} fill {len(out['fill'])} kept {len(kept)} | {time.time()-t0:.0f}s", flush=True)
