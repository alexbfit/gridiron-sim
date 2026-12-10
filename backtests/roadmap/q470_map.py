"""Q470 helper: per Sunday date (2024-25 REG), night teams (Sunday kickoff >= 20:00 or Monday) -> factor (T - SHADE) / T, T = implied team total from closing total_line / spread_line (nflverse games.csv). Writes /home/user/q182/q470_map.pkl {date: {team: (T, is_night)}}."""
import pandas as pd, pickle, datetime as dt
g = pd.read_csv("/home/user/ext_dl/games.csv"); g = g[g.season.isin([2024, 2025]) & (g.game_type == "REG")].copy()
g["home_team"] = g.home_team.replace("LA", "LAR"); g["away_team"] = g.away_team.replace("LA", "LAR")
M = {}
for _, r in g.iterrows():
    day = dt.date.fromisoformat(r.gameday); wd = r.weekday
    if wd == "Sunday": sun = day; night = str(r.gametime) >= "20:00"
    elif wd == "Monday": sun = day - dt.timedelta(days=1); night = True
    else: continue
    th = (r.total_line + r.spread_line) / 2; ta = (r.total_line - r.spread_line) / 2
    M.setdefault(sun.isoformat(), {})[r.home_team] = (th, night); M[sun.isoformat()][r.away_team] = (ta, night)
pickle.dump(M, open("/home/user/q182/q470_map.pkl", "wb")); print(len(M), "Sundays; e.g.", list(M.items())[0][1])
