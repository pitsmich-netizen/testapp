# FORMA Cloud Sync — implementation design

Status: Supabase project provisioned; cloud backup schema and app integration implemented on the feature branch. Email delivery and first-device acceptance testing remain release gates.
Target first app release: 0.11.0. No production data is uploaded until the user signs in and explicitly enables cloud sync.

## Goals

- Preserve SQLite as the local source of truth. Logging a workout must never depend on network availability.
- Back up the complete existing `WorkoutBackup.exportData()` payload, including sessions, sets, RIR, notes, session exercise overrides, custom plans, personal exercises, load settings, muscle-group overrides, schedule, settings, and pending remote deletions.
- Restore to a new phone without losing local-only work.
- Prevent silent last-write-wins overwrites when two devices changed the backup independently.
- Keep the existing manual JSON export/import available as an offline escape hatch.

## Provider and isolation

Use a **new, dedicated Supabase project for FORMA**, separate from the existing Retail QR Backend project. Never reuse that unrelated project's database or credentials.

The GitHub repository is public, so it must contain no user workout exports, Supabase secret/service-role keys, signing keys, or credentials. The Android app may contain only the project's URL and publishable key. Authorization is enforced by Supabase Auth plus RLS.

## Sign-in

- Passwordless email Magic Link, requested only after the user taps "Połącz z chmurą".
- Use a FORMA-specific callback URI (for example `pl.pitsmich.forma://auth/callback`) registered in AndroidManifest and Supabase Auth redirect allow-list.
- Use PKCE where supported by the selected client implementation; verify state/code exchange and reject callbacks that do not match the pending auth attempt.
- No silent account creation from arbitrary sync requests; account creation policy is an explicit product decision during setup.
- Store refresh/session credentials encrypted with Android Keystore-backed AES-GCM. Never log tokens or include them in backup JSON.

## Supabase email setup required before sign-in testing

In the FORMA project's Dashboard, open **Authentication → Email Templates → Magic Link** and use a template that displays the six-digit token (the Android app verifies the OTP; it does not consume a browser redirect). For example:

```html
<h2>FORMA — kod logowania</h2>
<p>Twój jednorazowy kod logowania:</p>
<p style="font-size:28px;font-weight:bold;letter-spacing:6px">{{ .Token }}</p>
<p>Kod jest jednorazowy. Nie przekazuj go nikomu.</p>
```

Configure a verified custom SMTP sender under **Authentication → SMTP Settings** before production use. Supabase's default mailer is suitable only for limited testing and can be rate-limited. The Android app's six-digit OTP screen requires the template to include `{{ .Token }}`.

## Storage model (single encrypted-in-transit JSON backup per account)

One row per authenticated user in `public.forma_cloud_backups`:

- `user_id uuid primary key references auth.users(id) on delete cascade`
- `revision bigint not null`
- `schema_version integer not null`
- `payload jsonb not null` — the validated WorkoutBackup JSON document
- `checksum text not null` — SHA-256 of canonical payload bytes
- `device_id uuid not null`
- `updated_at timestamptz not null default now()`

Enable RLS. Authenticated users can select/insert/update/delete only rows where `user_id = (select auth.uid())`. Explicitly grant the required table privileges to `authenticated`; new Supabase projects no longer automatically expose new tables through the Data API. Do not grant access to `anon`.

A database RPC named `forma_sync_backup(expected_revision, payload, checksum, device_id, schema_version)` performs compare-and-swap:
- first upload creates revision 1 only when expected revision is 0 and no row exists;
- subsequent upload increments revision only if the stored revision equals expected_revision;
- mismatch returns a conflict result and never overwrites remote data;
- function runs as SECURITY INVOKER with a fixed search_path, validates auth.uid(), and relies on RLS. Authenticated clients can read and write their own row, but a trigger rejects direct table writes unless the request is inside the RPC transaction; the RPC sets a transaction-local guard and performs compare-and-swap.
Revoke execute from PUBLIC/anon and grant execute only to authenticated. No service-role key in the APK.

## Sync behavior

1. Local workout save/finish commits to SQLite first.
2. A unique WorkManager job is enqueued; network constraints apply and exponential backoff retries failures.
3. On sync, app fetches remote revision + checksum. If remote revision equals the last acknowledged revision, upload the local complete snapshot using compare-and-swap.
4. If local and remote checksums match, mark the revision acknowledged without uploading.
5. If both sides changed since the last acknowledged revision, stop and show a conflict screen with explicit choices: keep this phone's copy, restore cloud copy, or export both JSON copies. Never merge by guessing.
6. On a fresh install/new phone, after sign-in show cloud backup preview (date, session count, set count, app schema). Restore only after explicit confirmation. Preserve the existing local database and use the existing transactional restore path.
7. Remote deletes are represented by pending_remote_deletes tombstones and are uploaded as part of every backup. Explicit cloud restore applies those tombstones to local sessions while retaining the tombstones for other offline devices; do not compact them until a multi-device acknowledgement/retention policy exists.

## UI

Settings → Backups:
- Status: Not connected / Connected / Sync pending / Synced / Conflict / Error.
- Actions: Connect account, Sync now, Restore from cloud, Disconnect.
- Show last successful sync time and remote backup summary.
- Disconnect stops scheduled work, clears locally stored auth tokens, and best-effort revokes the current Supabase session; it does not delete cloud data.
- Sync errors never block workout entry, save, timer, or history.

## Backup safety and compatibility

- Extend WorkoutBackup schema only with backward-compatible optional fields; keep schema 5 import support.
- Before first cloud upload, create a local JSON safety snapshot in app-private storage (or require successful manual backup); do not upload automatically before the user opts in.
- Validate payload size and schema before upload/download; retain current 16 MB import limit unless tests justify a different limit.
- Restore must remain transactional. A failed restore must leave SQLite untouched.
- Never automatically replace an existing local history on sign-in. Always show preview and require confirmation.

## Implementation phases

### Phase A — foundation (0.11.0)
- Dedicated Supabase project and schema/RLS/RPC.
- Passwordless email OTP and Android Keystore AES-GCM session storage.
- Cloud backup API, WorkManager retry, status UI, conflict flow.
- Instrumented/unit tests for auth state, compare-and-swap, offline retry, duplicate jobs, checksum, schema compatibility, and restore rollback.
- No changes to workout plan or progression logic.

### Phase B — progression insights (0.12.0)
- Analyze completed sessions using actual performed sets and recorded RIR.
- Compare like-for-like exercise/load/reps and avoid recommendations from single anomalous sessions.
- Keep existing progression policy as baseline; add explanatory trend summaries only after regression tests.

### Phase C — monthly report (0.13.0)
- Monthly totals and trends derived locally from SQLite.
- Counts exclude warm-up sets where appropriate and distinguish direct from indirect muscle-group work.
- Export/share report; no extra personal data sent to cloud beyond the already opted-in backup.

## Release gates

- Dedicated Supabase project is ACTIVE_HEALTHY.
- RLS tests prove account A cannot read/write account B's backup; anon cannot access.
- No secret/service-role key appears in APK, Git history, CI logs, or repository.
- Offline workout save works with airplane mode.
- New-phone restore and conflict scenarios pass using disposable test accounts.
- Existing manual JSON backup/restore regression tests pass.
- Android CI and signed OTA build pass. Only then publish 0.11.0.

## Current blocker

Supabase currently has an unrelated project named `Retail QR Backend`. It must not be reused. Provisioning FORMA requires choosing the organization for a separate project; the connected account currently exposes one organization. Project `FORMA` is provisioned in `eu-central-1`. The backup table, RLS policies and compare-and-swap RPC are deployed. No workout data has been uploaded. Supabase Auth email OTP is used (six-digit code); the hosted project's Magic Link email template must be configured to include `{{ .Token }}` and production SMTP must be configured before real-user sign-in. The Supabase default mailer may be rate-limited and is not suitable for production delivery.
