-- 020: live Sunday tracker (research queue Q531). jobs/live_tracker.py writes these every ~10 minutes while a slate's games
-- are on: each player's DK points so far from ESPN's live box scores, and for each entered lineup (#1-#11 of the saved
-- ranking, the t3x4+8 upload) its points so far, projected finish, and estimated rank / top-1% / top-10 odds against a
-- simulated field. Information only: nothing reads these to change a pick.
-- Private on purpose: RLS on and NO public policy, so the anon key can't read which players we entered. The service key
-- (GitHub) writes; the owner's dashboard reads them through the Supabase connector.
-- Run once in the Supabase SQL editor.

create table if not exists live_player_points (
  slate_id        uuid not null references slates(slate_id) on delete cascade,
  site_player_id  text not null,
  pts             numeric not null,       -- DK points so far (ESPN box score; 2-pt conversions not included)
  frac_left       numeric not null,       -- share of the player's game still to play (1 = not started, 0 = final)
  updated_at      timestamptz not null default now(),
  primary key (slate_id, site_player_id)
);

create table if not exists live_entries (
  slate_id     uuid not null references slates(slate_id) on delete cascade,
  idx          int not null,              -- rank in the saved ranking (slate_lineups.idx)
  weight       int not null,              -- copies entered (t3x4+8: #1-#3 x4, #4-#11 x1)
  live_pts     numeric,                   -- points so far
  proj_final   numeric,                   -- points so far + projected rest (sim means x share left)
  p10          numeric,
  p90          numeric,
  players_left int,                       -- players whose game hasn't finished
  est_pct      numeric,                   -- expected field percentile at the end (share of the field beaten)
  est_rank     int,                       -- median finishing rank at the room's size
  p_top1pct    numeric,                   -- P(finishes in the top 1%)
  p_top10      numeric,                   -- P(finishes top 10)
  updated_at   timestamptz not null default now(),
  primary key (slate_id, idx)
);

create table if not exists live_slate (
  slate_id      uuid primary key references slates(slate_id) on delete cascade,
  entries_n     int,                      -- room size used for ranks
  field_n       int,                      -- simulated field lineups
  sims          int,
  cut_top1pct   numeric,                  -- median projected final score needed for the top 1%
  cut_top10     numeric,                  -- median projected final score needed for the top 10
  games_final   int,
  games_live    int,
  games_left    int,
  mean_est_pct  numeric,                  -- weighted mean est_pct of the 20 entries (the review metric's live estimate)
  note          text,
  updated_at    timestamptz not null default now()
);

alter table live_player_points enable row level security;
alter table live_entries enable row level security;
alter table live_slate enable row level security;
