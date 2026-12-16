-- 022 (Q697, display only): slate_board gets a `modeled` flag. On a slate that has a sim, a DK-salary player the sim
-- never modeled (no 'sim' projection row) only has the baseline fallback (~0.6 pts) and plays ~1% of the time; ~290 of
-- them per main slate. Pages and the dashboard can hide or zero them. 2026 wk9-13 hold-out: zeroing them lifts full-board
-- within-game rank corr .80 -> .861 (SaberSim .828). The view's other columns are unchanged (new column appended last),
-- so `select *` readers and the builders are unaffected. Run once in the Supabase SQL editor.
create or replace view slate_board as
 SELECT s.slate_id, s.slate_key, s.site, s.season, s.week, s.slate_name,
    ss.site_player_id, ss.player_id, ss.player_name, ss."position", ss.roster_positions, ss.team, ss.opponent, ss.game_id,
    ss.salary, ss.status, ss.avg_points, ss.game_info, ss.matched_by,
    ir.report_status AS injury_report, ir.practice_status, ir.primary_injury,
    p.method, p.mean, p.stdev, p.median, p.p15, p.p85, p.p95, p.floor, p.ceiling, p.boom_prob, p.bust_prob, p.games_used,
    p.components,
    CASE WHEN ss.salary > 0 THEN round(p.mean / (ss.salary::numeric / 1000.0), 2) ELSE NULL::numeric END AS value,
    (p.method = 'sim' OR NOT EXISTS (SELECT 1 FROM slate_projections x WHERE x.slate_id = s.slate_id AND x.method = 'sim')) AS modeled
   FROM slates s
     JOIN slate_salaries ss ON ss.slate_id = s.slate_id
     LEFT JOIN injury_reports ir ON ir.player_id = ss.player_id AND ir.season = s.season AND ir.week = s.week AND ir.season_type = 'REG'::text
     LEFT JOIN LATERAL ( SELECT sp.method, sp.mean, sp.stdev, sp.median, sp.p15, sp.p85, sp.p95, sp.floor, sp.ceiling,
            sp.boom_prob, sp.bust_prob, sp.games_used, sp.components
           FROM slate_projections sp
          WHERE sp.slate_id = ss.slate_id AND sp.site_player_id = ss.site_player_id
          ORDER BY (CASE sp.method WHEN 'sim'::text THEN 0 WHEN 'baseline'::text THEN 1 ELSE 2 END)
         LIMIT 1) p ON true;
