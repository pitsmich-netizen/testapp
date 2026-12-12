-- Shared FORMA account: each anonymous device gets its own Auth user,
-- while all paired users access one shared backup through group membership.

create table public.forma_cloud_groups (
  id uuid primary key default gen_random_uuid(),
  created_by uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);

create table public.forma_cloud_members (
  group_id uuid not null references public.forma_cloud_groups(id) on delete cascade,
  user_id uuid not null unique references auth.users(id) on delete cascade,
  role text not null check (role in ('owner','member')),
  created_at timestamptz not null default now(),
  primary key (group_id,user_id)
);
alter table public.forma_cloud_members enable row level security;
create policy "Users can view their own FORMA memberships"
  on public.forma_cloud_members for select to authenticated
  using ((select auth.uid()) = user_id);
grant select on public.forma_cloud_members to authenticated;
revoke all on public.forma_cloud_members from anon;

-- Preserve any existing per-user backup by migrating it into a one-member group.
insert into public.forma_cloud_groups(created_by)
select user_id from public.forma_cloud_backups
on conflict do nothing;
insert into public.forma_cloud_members(group_id,user_id,role)
select g.id,b.user_id,'owner'
from public.forma_cloud_backups b
join public.forma_cloud_groups g on g.created_by=b.user_id
on conflict (user_id) do nothing;

alter table public.forma_cloud_backups add column group_id uuid;
update public.forma_cloud_backups b
set group_id=m.group_id
from public.forma_cloud_members m
where m.user_id=b.user_id;
alter table public.forma_cloud_backups alter column group_id set not null;
alter table public.forma_cloud_backups add constraint forma_cloud_backups_group_id_key unique(group_id);

drop policy if exists "Users can read their own FORMA backup" on public.forma_cloud_backups;
drop policy if exists "Users can create their own FORMA backup" on public.forma_cloud_backups;
drop policy if exists "Users can update their own FORMA backup" on public.forma_cloud_backups;
alter table public.forma_cloud_backups drop constraint forma_cloud_backups_pkey;
alter table public.forma_cloud_backups drop column user_id;
alter table public.forma_cloud_backups add primary key(group_id);

create policy "FORMA members can read their shared backup"
  on public.forma_cloud_backups for select to authenticated
  using (exists (
    select 1 from public.forma_cloud_members m
    where m.group_id=forma_cloud_backups.group_id and m.user_id=(select auth.uid())
  ));
create policy "FORMA members can insert their shared backup"
  on public.forma_cloud_backups for insert to authenticated
  with check (exists (
    select 1 from public.forma_cloud_members m
    where m.group_id=forma_cloud_backups.group_id and m.user_id=(select auth.uid())
  ));
create policy "FORMA members can update their shared backup"
  on public.forma_cloud_backups for update to authenticated
  using (exists (
    select 1 from public.forma_cloud_members m
    where m.group_id=forma_cloud_backups.group_id and m.user_id=(select auth.uid())
  ))
  with check (exists (
    select 1 from public.forma_cloud_members m
    where m.group_id=forma_cloud_backups.group_id and m.user_id=(select auth.uid())
  ));

create index forma_cloud_members_group_idx on public.forma_cloud_members(group_id);

-- Pairing codes are private to the Edge Function's service-role client.
create table public.forma_pair_codes (
  id uuid primary key default gen_random_uuid(),
  group_id uuid not null references public.forma_cloud_groups(id) on delete cascade,
  code_hash text not null unique check (code_hash ~ '^[0-9a-f]{64}$'),
  created_by uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz not null default now(),
  expires_at timestamptz not null,
  used_at timestamptz,
  attempts integer not null default 0 check (attempts between 0 and 5)
);
alter table public.forma_pair_codes enable row level security;
revoke all on public.forma_pair_codes from public, anon, authenticated;

create or replace function public.forma_sync_backup(
  expected_revision bigint,
  backup_payload jsonb,
  backup_checksum text,
  backup_device_id uuid,
  backup_schema_version integer
)
returns jsonb language plpgsql security invoker
set search_path = pg_catalog, public, pg_temp
as $$
declare
  current_user_id uuid := auth.uid();
  current_group_id uuid;
  saved public.forma_cloud_backups%rowtype;
begin
  if current_user_id is null then
    raise exception 'Authentication required' using errcode = '42501';
  end if;
  select group_id into current_group_id
    from public.forma_cloud_members where user_id=current_user_id;
  if current_group_id is null then
    raise exception 'Device is not paired to a FORMA account' using errcode = '42501';
  end if;
  if expected_revision < 0 or backup_payload is null
     or jsonb_typeof(backup_payload) <> 'object'
     or octet_length(backup_payload::text) > 16000000
     or backup_checksum !~ '^[0-9a-f]{64}$'
     or backup_device_id is null
     or backup_schema_version < 1 or backup_schema_version > 100 then
    raise exception 'Invalid FORMA backup payload' using errcode = '22023';
  end if;
  perform set_config('forma.cloud_backup_rpc','enabled',true);
  if expected_revision = 0 then
    insert into public.forma_cloud_backups
      (group_id,revision,schema_version,payload,checksum,device_id,updated_at)
    values (current_group_id,1,backup_schema_version,backup_payload,
      backup_checksum,backup_device_id,now())
    on conflict (group_id) do nothing returning * into saved;
  else
    update public.forma_cloud_backups
       set revision=revision+1,schema_version=backup_schema_version,
           payload=backup_payload,checksum=backup_checksum,
           device_id=backup_device_id,updated_at=now()
     where group_id=current_group_id and revision=expected_revision
    returning * into saved;
  end if;
  if found then
    return jsonb_build_object('status','saved','revision',saved.revision,
      'checksum',saved.checksum,'updated_at',saved.updated_at);
  end if;
  select * into saved from public.forma_cloud_backups where group_id=current_group_id;
  return jsonb_build_object('status','conflict','revision',coalesce(saved.revision,0),
    'checksum',saved.checksum,'updated_at',saved.updated_at);
end;
$$;

revoke all on function public.forma_sync_backup(bigint,jsonb,text,uuid,integer) from public, anon;
grant execute on function public.forma_sync_backup(bigint,jsonb,text,uuid,integer) to authenticated;
