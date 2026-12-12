-- 021: data freshness watchdog (jobs/freshness.py, .github/workflows/freshness-watch.yml).
-- data_freshness: one row per pipeline input (age, completeness, last refresh / alert), shown on the dashboard.
-- watchdog_log:   every dispatch and alert the watchdog made (dedupes scheduled slots; audit trail).
-- Private: RLS on, no anon policy. The workflow writes with the service key; the dashboard reads through the owner's
-- Supabase connector.
-- pg_cron: dispatch freshness-watch every 5 min, plus a self-check that re-dispatches it if the table hasn't been
-- written in 20 min (a queued or dead run). Needs 014 (gh_dispatch_now + the github_pat vault secret).
-- Apply AFTER the PR that adds freshness-watch.yml is merged (dispatching a workflow that isn't on main returns 404).

create table if not exists public.data_freshness (
  key            text primary key,
  area           text,
  consumers      text,
  status         text,
  detail         text,
  updated_at     timestamptz,
  age_min        int,
  count          int,
  need           int,
  heal_workflow  text,
  heals_since_ok int default 0,
  last_heal_at   timestamptz,
  last_alert_at  timestamptz,
  last_action    text,
  checked_at     timestamptz default now()
);
alter table public.data_freshness enable row level security;

create table if not exists public.watchdog_log (
  id     bigserial primary key,
  at     timestamptz not null default now(),
  key    text not null,
  action text not null,         -- dispatch | alert
  detail text
);
create index if not exists watchdog_log_at on public.watchdog_log (at desc);
alter table public.watchdog_log enable row level security;

select cron.unschedule(jobname) from cron.job where jobname in ('gtw_freshness', 'gtw_freshness_selfcheck');
select cron.schedule('gtw_freshness', '*/5 * * * *', $$select public.gh_dispatch_now('freshness-watch.yml', '{}'::jsonb)$$);
select cron.schedule('gtw_freshness_selfcheck', '2-59/10 * * * *', $$
  select public.gh_dispatch_now('freshness-watch.yml', '{}'::jsonb)
  where coalesce((select max(checked_at) from public.data_freshness where key = 'watchdog'), 'epoch') < now() - interval '20 minutes'
$$);
-- keep 30 days of the log
select cron.unschedule(jobname) from cron.job where jobname = 'gtw_watchdog_log_trim';
select cron.schedule('gtw_watchdog_log_trim', '40 8 * * *', $$delete from public.watchdog_log where at < now() - interval '30 days'$$);

select jobname, schedule from cron.job where jobname like 'gtw_%' order by jobname;
