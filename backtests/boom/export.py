"""Boom-candidate track (thread omkwte): READ-ONLY export of 2026 main-slate snapshot history + context to
backtests/boom/raw/*.jsonl.gz for offline analysis. Writes nothing to Supabase."""
import gzip, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "jobs"))
from common import get_client, fetch_all

c = get_client()
out = os.path.join(os.path.dirname(__file__), "raw"); os.makedirs(out, exist_ok=True)

def dump(name, rows):
    with gzip.open(os.path.join(out, f"{name}.jsonl.gz"), "wt") as f:
        for r in rows: f.write(json.dumps(r, default=str) + "\n")
    print(name, len(rows), flush=True)

slates = [s for s in fetch_all(c.table("slates").select("slate_id,season,week,slate_name,slate_key,game_ids,starts_at").eq("season", 2026), order="slate_id")
          if (s["slate_name"] or "").startswith("DK Week") and (s["slate_name"] or "").endswith("main")]
dump("slates", slates)
ids = [s["slate_id"] for s in slates]
hist, live, sal, res = [], [], [], []
for sid in ids:
    hist += fetch_all(c.table("slate_projections_history").select("hist_id,op,archived_at,slate_id,site_player_id,player_id,player_name,position,team,salary,method,mean,median,components,updated_at").eq("slate_id", sid), order="hist_id")
    live += fetch_all(c.table("slate_projections").select("slate_id,site_player_id,player_id,player_name,position,team,opponent,salary,method,mean,stdev,p85,p95,boom_prob,components,updated_at").eq("slate_id", sid), order=["site_player_id", "method"])
    sal += fetch_all(c.table("slate_salaries").select("slate_id,site_player_id,player_id,player_name,position,team,opponent,game_id,salary,projected_ownership,status").eq("slate_id", sid), order="site_player_id")
    res += fetch_all(c.table("slate_results").select("slate_id,site_player_id,player_id,method,proj_mean,actual,played,own_actual").eq("slate_id", sid), order=["site_player_id", "method"])
dump("hist", hist); dump("live", live); dump("salaries", sal); dump("results", res)
for t, sel, order in [("player_game_stats", "player_id,season,week,season_type,position,team,targets,carries,receptions,receiving_yards,rushing_yards,target_share,dk_points", ["player_id", "week", "season_type"]),
                      ("player_snaps", "player_id,season,week,season_type,team,offense_snaps,offense_pct", ["player_id", "week", "season_type"]),
                      ("games", "game_id,season,week,gameday,gametime,home_team,away_team,home_score,away_score,spread_line,total_line", "game_id"),
                      ("games_history", "hist_id,archived_at,game_id,season,week,spread_line,total_line,lines_updated_at", "hist_id"),
                      ("injury_reports", "player_id,season,week,season_type,team,position,player_name,report_status,practice_status,updated_at", ["player_id", "week", "season_type"])]:
    try:
        dump(t, fetch_all(c.table(t).select(sel).eq("season", 2026), order=order))
    except Exception as e:
        print("FAIL", t, e)
