from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
cloud = (root / "app/src/main/java/pl/pitsmich/forma/CloudSync.java").read_text(encoding="utf-8")
worker = (root / "app/src/main/java/pl/pitsmich/forma/CloudSyncWorker.java").read_text(encoding="utf-8")
activity = (root / "app/src/main/java/pl/pitsmich/forma/MainActivity.java").read_text(encoding="utf-8")
gradle = (root / "app/build.gradle").read_text(encoding="utf-8")
initial = (root / "supabase/migrations/20261212181828_forma_cloud_backup_initial.sql").read_text(encoding="utf-8").lower()
hardening = (root / "supabase/migrations/20261212182542_enforce_compare_and_swap_with_invoker_trigger.sql").read_text(encoding="utf-8").lower()
pairing = (root / "supabase/migrations/20261213090000_forma_anonymous_device_pairing.sql").read_text(encoding="utf-8").lower()
group_rls = (root / "supabase/migrations/20261212193742_secure_forma_cloud_groups_rls.sql").read_text(encoding="utf-8").lower() if (root / "supabase/migrations/20261213093000_secure_forma_cloud_groups_rls.sql").exists() else ""
member_acl = (root / "supabase/migrations/20261212194039_restrict_forma_cloud_members_to_read_only.sql").read_text(encoding="utf-8").lower()
design = (root / "docs/CLOUD_SYNC_DESIGN.md").read_text(encoding="utf-8")

checks = {
    "dedicated project URL and publishable key only": "vihjatdnywbbhltycgde.supabase.co" in cloud and "sb_publishable_" in cloud and "service_role" not in cloud.lower() and "sb_secret_" not in cloud.lower(),
    "no legacy anon JWT embedded": not re.search(r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.", cloud),
    "encrypted Android Keystore session": "AndroidKeyStore" in cloud and "AES/GCM/NoPadding" in cloud,
    "anonymous auth flow": "/auth/v1/signup" in cloud and "is_anonymous" in cloud and "/auth/v1/otp" not in cloud,
    "one-time pairing flow": "/functions/v1/forma-pairing" in cloud and "createPairingCode" in cloud and "joinPairingCode" in cloud,
    "pairing code only after first backup": "Result initial=sync(context,db,settings)" in cloud,
    "revision compare-and-swap RPC": "/rest/v1/rpc/forma_sync_backup" in cloud and "expected_revision" in cloud and '"conflict"' in cloud,
    "stable checksum ignores export timestamp": "stable.remove(\"exported_at\")" in cloud,
    "cloud tombstones are applied": "WorkoutBackup.restoreCloud" in activity and "applyRemoteDeletes" in (root / "app/src/main/java/pl/pitsmich/forma/WorkoutBackup.java").read_text(encoding="utf-8"),
    "logout revokes remote session": "/auth/v1/logout" in cloud,
    "background network constrained sync": "NetworkType.CONNECTED" in cloud and "PeriodicWorkRequest" in cloud and "Result.retry()" in worker,
    "explicit conflict choices": "Zachowaj kopię z telefonu" in activity and "Przywróć kopię z chmury" in activity,
    "restore applies remote deletion tombstones": "WorkoutBackup.restoreCloud" in activity and "applyRemoteDeletes" in (root / "app/src/main/java/pl/pitsmich/forma/WorkoutBackup.java").read_text(encoding="utf-8"),
    "WorkManager dependency": "androidx.work:work-runtime:2.10.1" in gradle,
    "RLS enabled": "enable row level security" in initial and "auth.uid()" in initial,
    "direct writes guarded": "security invoker" in hardening and "guard_forma_cloud_backup_writes" in hardening and "forma.cloud_backup_rpc" in hardening and "grant select, insert, update on public.forma_cloud_backups to authenticated" in hardening,
    "RPC-only authenticated writes": "grant execute on function public.forma_sync_backup" in hardening and "security invoker" in hardening,
    "anonymous pairing setup documented": "anonymous sign-ins" in design.lower() and "10 minutes" in design.lower(),
    "group table is RLS protected with no client grants": "enable row level security" in group_rls and "revoke all" in group_rls and "authenticated" in group_rls,
    "membership table is read-only to clients": "revoke all" in member_acl and "grant select" in member_acl and "grant insert" not in member_acl,
    "pairing codes are private and hashed": "forma_pair_codes" in pairing and "code_hash" in pairing and "revoke all" in pairing,
}
failed = [name for name, ok in checks.items() if not ok]
for name, ok in checks.items():
    print(("PASS" if ok else "FAIL") + "  " + name)
if failed:
    raise SystemExit("Cloud sync verification failed: " + ", ".join(failed))
print("FORMA cloud sync static verification passed.")
