-- FORMA full JSON backup snapshot, isolated from Retail QR tables.
create table if not exists public.forma_user_state (
  user_id uuid primary key references auth.users(id) on delete cascade,
  payload jsonb not null,
  schema_version smallint not null default 4 check (schema_version between 1 and 20),
  updated_at timestamptz not null default now(),
  constraint forma_user_state_payload_object check (jsonb_typeof(payload) = 'object')
);

alter table public.forma_user_state enable row level security;

create policy "Users read own FORMA backup"
  on public.forma_user_state for select to authenticated
  using ((select auth.uid()) = user_id);

create policy "Users insert own FORMA backup"
  on public.forma_user_state for insert to authenticated
  with check ((select auth.uid()) = user_id);

create policy "Users update own FORMA backup"
  on public.forma_user_state for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

-- Explicit grants are required for Data API exposure on newly created tables.
grant select, insert, update on public.forma_user_state to authenticated;
