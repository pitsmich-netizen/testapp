create or replace function public.guard_forma_cloud_backup_writes()
returns trigger language plpgsql security invoker
set search_path = pg_catalog, public, pg_temp
as $$
begin
  if current_setting('forma.cloud_backup_rpc', true) is distinct from 'enabled' then
    raise exception 'FORMA backups must be written through forma_sync_backup'
      using errcode = '42501';
  end if;
  return new;
end;
$$;

revoke all on function public.guard_forma_cloud_backup_writes() from public, anon, authenticated;
drop trigger if exists forma_cloud_backup_rpc_only on public.forma_cloud_backups;
create trigger forma_cloud_backup_rpc_only before insert or update on public.forma_cloud_backups
for each row execute function public.guard_forma_cloud_backup_writes();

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
  saved public.forma_cloud_backups%rowtype;
begin
  if current_user_id is null then
    raise exception 'Authentication required' using errcode = '42501';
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
      (user_id,revision,schema_version,payload,checksum,device_id,updated_at)
    values (current_user_id,1,backup_schema_version,backup_payload,
      backup_checksum,backup_device_id,now())
    on conflict (user_id) do nothing returning * into saved;
  else
    update public.forma_cloud_backups
       set revision=revision+1,schema_version=backup_schema_version,
           payload=backup_payload,checksum=backup_checksum,
           device_id=backup_device_id,updated_at=now()
     where user_id=current_user_id and revision=expected_revision
    returning * into saved;
  end if;
  if found then
    return jsonb_build_object('status','saved','revision',saved.revision,
      'checksum',saved.checksum,'updated_at',saved.updated_at);
  end if;
  select * into saved from public.forma_cloud_backups where user_id=current_user_id;
  return jsonb_build_object('status','conflict','revision',coalesce(saved.revision,0),
    'checksum',saved.checksum,'updated_at',saved.updated_at);
end;
$$;

revoke all on public.forma_cloud_backups from public, anon;
grant select, insert, update on public.forma_cloud_backups to authenticated;
revoke all on function public.forma_sync_backup(bigint,jsonb,text,uuid,integer) from public, anon;
grant execute on function public.forma_sync_backup(bigint,jsonb,text,uuid,integer) to authenticated;
