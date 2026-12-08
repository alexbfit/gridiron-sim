# SaberSim archive: NFL DraftKings (2024, 2025, 2026 through 12/6)

Scraped 12/8/2026 from SaberSim (7-day subscription). The raw per-slate bundles (full Firestore docs) and all raw leaderboards
are on Alex's PC at `E:\My Backups\SaberSim_Archive\`. This folder holds the lab-ready subset.

## nfl/fields/SS-<date>_millionaire_<contest_id>.csv.gz
Every DK classic Millionaire (5K+ entries, no satellites/MEGA) SaberSim has a final leaderboard for: 71 contests, every
Sunday main slate 2024 wk1 through 2026 wk14, plus the small $3M/$2.5M side Millys and playoff slates.
Same columns as the DK contest-standings export used in `backtests/fields/` (Rank, EntryId, EntryName, TimeRemaining,
Points, Lineup, '', Player, Roster Position, %Drafted, FPTS). The Lineup string is "DST x FLEX x QB x RB x RB x TE x WR x WR x WR".
Player names are SaberSim's (DST = team nickname). `%Drafted` is counted from the full field, FPTS = SaberSim DK actual.
Not available from SaberSim (404): 2024-09-08 $4M (951K entries), 2024-12-01 $2.5M, 2025-09-07 $3.5M, 2026-09-13 $3.5M.
The 2024-10-20 (London week) and 2024-12-22 main slates were not captured.
About 0.3% of player slots carry an unknown SaberSim pid (written as the raw pid) — late adds not in the slate player list.

## nfl/millionaire_index.csv
date, contest_id, name, entries, lineups_in_file, unknown_pids, slate_name, slate_dir, file.

## nfl/players/<slate_dir>.csv.gz  (all 418 DK NFL slates incl. Showdowns)
dk_id, pid, name, team, opp, pos, roster_pos, salary, proj (SaberSim DK mean as stored), proj_std, p25..p99 (SaberSim
percentiles), actual (DK points), gid, proj_own_mme / proj_own_se (SaberSim pre-lock ownership for flagship MME / SE contests),
actual_own_milly (% of the slate's biggest Millionaire field that rostered him, 0-100), milly_contest_id.
Players with an empty proj were inactive/out per SaberSim.

## nfl/contests_index.csv
Every DK NFL contest SaberSim listed for each scraped slate (entries, fee, prize pool, max entries, bucket).
Leaderboards for the other big GPPs (Play-Action, mini-MAX, Showdown Millys) are in /mnt/project-files/data/sabersim/ and on E:.

## tools/
full.js (in-page scraper), ss_archive.py (index packs, fetch leaderboards), to_dk.py (leaderboard -> DK standings), players_out.py.
