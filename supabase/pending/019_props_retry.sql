-- 019: a second chance for the Sunday sportsbook props before the 9:30 build.
-- The 7:00 AM pull failed on 10/18, 11/15 and 11/22 and was only rescued by a manual run. This adds a 9:00 AM ET
-- gameday-refresh with props on. It is free when the 7 AM pull worked: props.py --ensure sees today's sportsbook
-- rows and pulls nothing. When they are missing or short it pulls (~84 Odds API credits), about 30 minutes before
-- the build. The run takes 1-2 minutes.
-- Needs 014 (gh_dispatch). Run once in the Supabase SQL editor.
select cron.unschedule(jobname) from cron.job where jobname in ('gtw_sun0900_edt', 'gtw_sun0900_est');
select cron.schedule('gtw_sun0900_edt', '0 13 * * 0', $$select public.gh_dispatch('gameday-refresh.yml', 9, 0, '{"props":"true"}')$$);
select cron.schedule('gtw_sun0900_est', '0 14 * * 0', $$select public.gh_dispatch('gameday-refresh.yml', 9, 0, '{"props":"true"}')$$);
select jobname, schedule from cron.job where jobname like 'gtw_%' order by jobname;
