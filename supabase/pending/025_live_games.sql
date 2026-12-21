-- 025: live game strip for the sweat tracker page. jobs/live_tracker.py writes one row per game of a tracked slate every
-- ~10 minutes during games: ESPN state, quarter, clock and score. Public game facts only, but kept private like the other
-- live_* tables (RLS on, no public policy); the owner's pages read it through the Supabase connector.
-- Run once in the Supabase SQL editor.

create table if not exists live_games (
  slate_id    uuid not null references slates(slate_id) on delete cascade,
  game_id     text not null,
  away_team   text,
  home_team   text,
  state       text,                       -- pre / in / post (ESPN)
  period      int,
  clock       text,                       -- ESPN display clock, e.g. "7:42"
  detail      text,                       -- ESPN short detail, e.g. "Q3 7:42", "Final", "Sun 8:20 PM EST"
  away_score  int,
  home_score  int,
  frac_left   numeric,                    -- share of the game still to play (1 = not started, 0 = final)
  updated_at  timestamptz not null default now(),
  primary key (slate_id, game_id)
);

alter table live_games enable row level security;
