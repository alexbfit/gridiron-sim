Shadow builds (jobs/shadow_build.py): the Sunday 50 rebuilt on the last board before kickoff, for comparison only.
One file per Sunday slate. Nothing here is entered, and nothing reads these files on game day.

  arms.noon        the Sunday flags as they are, ranked on the stored 2,000 sim draws
  arms.noon_full   the same, ranked on every draw the sim made
  arms.noon_news   noon, plus the news reader's adjustments at confidence >= 0.7
  played           the lineups saved by the 9:30 AM build as they stood when the shadow build ran
  played_first     the earliest copy of those seen
  graded           filled by the nightly run once results are in (and again when a standings file arrives)

  python jobs/shadow_build.py report     the running comparison across Sundays

Before kickoff the file is written sealed (<slate>.json.hold) because this repository is public; the first run after
kickoff opens it (jobs/held.py). sim_seed and sim_url_run name the sim run the build read.
