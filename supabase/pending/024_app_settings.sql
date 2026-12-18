-- 024: app_settings, a private key/value table for settings that must not sit in this public repository.
-- First use: key 'ntfy_topic' = the private ntfy topic that phone alerts go to (jobs/notify.py).
-- RLS on with no policies: only the service-role key (GitHub Actions) and direct database sessions can read it.
-- APPLIED 12/18 (phone-alerts thread). The topic value is NOT in this file; set or rotate it with:
--   insert into app_settings (key, value) values ('ntfy_topic', '<topic>')
--   on conflict (key) do update set value = excluded.value, updated_at = now();
-- Turn phone alerts off: delete from app_settings where key = 'ntfy_topic';

create table if not exists app_settings (
  key        text primary key,
  value      text,
  updated_at timestamptz not null default now()
);
alter table app_settings enable row level security;
revoke all on app_settings from anon, authenticated;
