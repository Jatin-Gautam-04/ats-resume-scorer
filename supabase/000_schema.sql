-- New projects only. Run before 001_history_policies.sql.
create table if not exists public.analyses (
 id uuid primary key default gen_random_uuid(),
 user_id uuid not null references auth.users(id),
 filename text not null,
 ats_score double precision not null,
 keyword_match double precision default 0,
 missing_keywords jsonb default '[]'::jsonb,
 analysis_result jsonb not null,
 created_at timestamptz not null default now()
);
alter table public.analyses enable row level security;
create index if not exists analyses_user_created on public.analyses(user_id, created_at desc);
