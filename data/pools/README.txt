Watch pools (jobs/watch_pool.py): 1,000 extra lineups per Sunday main slate in a mix of shapes, kept only to see what
ends up in them. Nothing here is entered anywhere and nothing reads these files on game day.

One file per slate. "lineups" hold player ids, the shape (pass catchers with the QB, opponents brought back), the pool
rank by the Sunday ranking key, and after grading the real points and, when a contest standings file exists, where the
lineup would have finished. "graded" is the summary.

Weeks 3-12 of 2026 carry "backfill": true: they were replayed on 2026-12-01 from each week's stored pre-kickoff sim and
last pre-kickoff sportsbook lines (week 3 on that week's SaberSim file), so they show what the pool would have held.
From week 13 on the pool is built by the game-day refresh before kickoff.

Before kickoff the file is written sealed (<slate>.json.hold) because this repository is public; the first run after
kickoff opens it (jobs/held.py).
