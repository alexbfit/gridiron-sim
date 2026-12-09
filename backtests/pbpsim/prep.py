"""Load nflverse pbp 2016-2026 into one compact play table with the columns the sim needs."""
import pandas as pd, numpy as np
C = ['game_id','season','season_type','week','home_team','away_team','posteam','defteam','qtr','game_seconds_remaining','half_seconds_remaining',
     'down','ydstogo','yardline_100','score_differential','play_type','pass','rush','sack','qb_scramble','pass_attempt','complete_pass',
     'air_yards','yards_after_catch','yards_gained','receiver_player_id','rusher_player_id','passer_player_id','touchdown','pass_touchdown','rush_touchdown',
     'interception','fumble_lost','penalty','spread_line','total_line','two_point_attempt','field_goal_result','kick_distance','extra_point_result',
     'qb_kneel','qb_spike','out_of_bounds','return_touchdown','touchback','return_yards','home_coach','away_coach','td_team','safety',
     'posteam_timeouts_remaining','defteam_timeouts_remaining','home_score','away_score','play_id','punt_blocked','field_goal_attempt','kicker_player_id',
     'two_point_conv_result','drive','fixed_drive','end_yard_line','posteam_type','roof','wind','temp','no_huddle','shotgun','fumble','penalty_yards','penalty_team','penalty_type','first_down_penalty','desc','timeout_team','extra_point_attempt','two_point_attempt','defensive_two_point_conv']
fr = []
for y in range(2016, 2027):
    d = pd.read_parquet(f'/root/nfl/pbp_{y}.parquet', columns=list(dict.fromkeys(c for c in C)))
    fr.append(d)
d = pd.concat(fr, ignore_index=True)
d['coach'] = np.where(d.posteam == d.home_team, d.home_coach, d.away_coach)
d['def_coach'] = np.where(d.posteam == d.home_team, d.away_coach, d.home_coach)
d.to_parquet('/root/nfl/plays.parquet')
print(d.shape, d.season.value_counts().sort_index().to_dict())
