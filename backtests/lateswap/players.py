"""Per-week player table for the matchup check: the projection the Sunday build used (pregame props), ownership, actual."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import paths
OUT = paths.cache('lateswap')
import sys, json, shlex, shutil

import hx, build_lineups as bl, ext_projections as xp
W = int(sys.argv[1]); KEY = f"DK-2026-{W:02d}-main"
slate0 = hx.slate_of(KEY); rest = hx.HistRest(slate0)
flags, info = xp.choose(rest, KEY, out_dir=f"{OUT}/tmp{W}") if __import__('os').makedirs(f"{OUT}/tmp{W}", exist_ok=True) is None else None
sys.argv = ['x'] + shlex.split(f"--slate-key {KEY} --contest gpp --n 1 --candidates 2 --stack 2 --bringback --max-exp 1 --min-uniq 4 --fade 0 --seed 7 " + flags)
args = bl.parse_args(); client = bl.get_client()
slate, rows, ext, own_model, matrix = bl.load_board(client, KEY)
_, _, proj, own_map = bl.build(args, slate, rows, ext, own_model, matrix, quiet=True)
act = {str(r['site_player_id']): r['actual'] for r in hx.allrows(f"slate_results?select=site_player_id,actual&slate_id=eq.{slate['slate_id']}")}
games = hx.g("games?select=game_id,home_team,away_team,gameday,gametime,spread_line,total_line&game_id=in.(" + ",".join(slate['game_ids']) + ")")
out = [dict(id=str(r['site_player_id']), name=r['player_name'].strip(), pos=r['position'], team=r['team'], opp=r.get('opponent'), salary=r['salary'],
            sim=r['mean'], proj=float(proj(r)) if r['mean'] is not None else None, own=float(own_map.get(r['site_player_id'], own_map.get(str(r['site_player_id']), 0)) or 0),
            status=bl.eff_status(r), actual=(None if act.get(str(r['site_player_id'])) is None else float(act[str(r['site_player_id'])]))) for r in rows]
json.dump(dict(week=W, setup=info.get('setup'), books=info.get('book_rows'), games=games, players=out), open(f'{OUT}/players_{W}.json', 'w'))
print(W, info.get('setup'), info.get('book_rows'), len(out), sum(p['actual'] is not None for p in out))
