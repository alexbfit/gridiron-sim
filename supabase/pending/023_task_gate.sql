-- 023: close the public-key hole on the three "save" RPCs (audit 12/16, Alex 12/16 "yes lock it down").
--
-- save_lineups / save_news / log_task_run are SECURITY DEFINER and were callable by anyone holding the public
-- (publishable) key that ships in web/config.js: they could replace the recorded lineups before kickoff, write
-- news notes the Sunday build applies, or flood the run log.
--
-- After this migration a call is accepted only from:
--   * the service-role key (GitHub Actions) or a direct database session (pg_cron, SQL editor);
--   * the public key PLUS the private task key in an "x-task-key" request header (the Claude scheduled tasks;
--     jobs/common.py and jobs/runlog.py add the header from GS_TASK_KEY or the key file);
--   * save_lineups only: the signed-in site owner (profiles.is_owner), for the web builder's export.
-- Only the SHA-256 of the task key is stored. Rotate: update task_gate set key_hash = encode(sha256('<new>'::bytea), 'hex').
-- Kill switch (accept-and-log instead of refuse): update task_gate set enforce = false.
--
-- The key hash is NOT in this file: set it when applying (see the last statement).

create table if not exists task_gate (
  id        int primary key default 1 check (id = 1),
  key_hash  text,
  enforce   boolean not null default true,
  updated_at timestamptz not null default now()
);
alter table task_gate enable row level security;          -- no policies: service role / owner only
insert into task_gate (id) values (1) on conflict do nothing;

create table if not exists task_gate_log (                -- keyless calls seen while enforce = false
  id bigserial primary key, at timestamptz not null default now(), fn text, role text, had_key boolean
);
alter table task_gate_log enable row level security;

create or replace function task_write_ok(p_fn text, p_owner_ok boolean default false)
returns void language plpgsql security definer set search_path = public as $$
declare
  r    text := auth.role();
  hdr  text := nullif(current_setting('request.headers', true), '');
  k    text := case when hdr is null then null else hdr::json ->> 'x-task-key' end;
  g    task_gate%rowtype;
begin
  if r is null or r = 'service_role' then return; end if;            -- direct session / private key
  if p_owner_ok and r = 'authenticated'
     and exists (select 1 from profiles where id = auth.uid() and is_owner) then return; end if;
  select * into g from task_gate where id = 1;
  if k is not null and g.key_hash is not null and encode(sha256(convert_to(k, 'UTF8')), 'hex') = g.key_hash then return; end if;
  if g.enforce is false then
    insert into task_gate_log (fn, role, had_key) values (p_fn, r, k is not null);
    return;
  end if;
  raise exception '% refused: this call needs the private task key (x-task-key) or the service key', p_fn
    using errcode = '42501';
end;
$$;
revoke all on function task_write_ok(text, boolean) from public, anon, authenticated;

-- Put the check at the top of each function's live body (no retyped copies of the bodies).
do $$
declare f record; d text;
begin
  for f in select p.oid, p.proname from pg_proc p
           where p.pronamespace = 'public'::regnamespace and p.proname in ('save_lineups', 'save_news', 'log_task_run') loop
    d := pg_get_functiondef(f.oid);
    if position('task_write_ok' in d) > 0 then continue; end if;
    d := regexp_replace(d, E'\\nbegin\\r?\\n',
           E'\nbegin\n  perform task_write_ok(' || quote_literal(f.proname) || ', ' || (f.proname = 'save_lineups')::text || E');\n');
    if position('task_write_ok' in d) = 0 then raise exception 'could not patch %', f.proname; end if;
    execute d;
  end loop;
end $$;

-- the temporary SaberSim drop table took anonymous inserts
drop policy if exists ss_drop_ins on ss_drop;

-- when applying: update task_gate set key_hash = '<sha256 hex of the task key>', updated_at = now();
