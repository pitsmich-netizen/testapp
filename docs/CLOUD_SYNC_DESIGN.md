# FORMA Cloud Sync — anonymous multi-device pairing

Status: Dedicated Supabase project FORMA is provisioned in Frankfurt. Cloud backup schema, RLS, compare-and-swap RPC, anonymous Auth and one-time pairing Edge Function are implemented. The Android app uses local SQLite as its source of truth.

## User experience
- No email, password, OAuth provider, or personal information is required.
- The first device creates an anonymous Supabase Auth user automatically.
- It initializes a private FORMA group, uploads the complete local backup, and only then displays a one-time 8-digit pairing code.
- The code expires after 10 minutes and can be used once. Enter it on another device; that device creates its own anonymous Auth user and joins the same group.
- Each paired device has its own encrypted refresh token. Losing/uninstalling the only device that owns the anonymous account means the account cannot be recovered; users should keep an already paired device. A future optional identity-linking feature can provide recovery without making it mandatory.
- Pairing never uploads a second device's empty local database before the owner has uploaded the initial backup.

## Supabase setup required once
Enable **Anonymous Sign-Ins** in the FORMA project's Supabase Dashboard:
Authentication → Sign In / Providers → Anonymous Sign-Ins → Enable.
Direct link: https://supabase.com/dashboard/project/vihjatdnywbbhltycgde/auth/providers

Supabase documents that anonymous users receive a normal authenticated JWT with the `is_anonymous` claim, but cannot sign back into the same account after losing their session. The app stores refresh tokens encrypted with Android Keystore AES-GCM. Supabase applies an IP-based anonymous sign-in rate limit; CAPTCHA/Turnstile is recommended if abuse becomes a concern.

## Backend and security
- Project is dedicated to FORMA; never use the unrelated Retail QR Backend.
- The APK contains only the project URL and publishable key. No service-role/secret key.
- `forma_cloud_groups` has RLS enabled and no client grants; only the Edge Function service role manages group membership.
- `forma_cloud_members` exposes only the current user's membership.
- `forma_cloud_backups` is protected by RLS and group membership.
- Authenticated clients can only read backup rows for groups they belong to. Writes go through the SECURITY INVOKER compare-and-swap RPC; a trigger rejects direct table writes.
- Pairing codes are stored as SHA-256 hashes, expire after 10 minutes, are one-time, and are never readable through the Data API. The Edge Function verifies the caller is an anonymous Auth user.
- Disconnect revokes the current device session and stops its scheduled sync; it does not delete the shared cloud backup or other devices.

## Backup and sync behavior
- SQLite remains the local source of truth. Workout logging/saving works offline.
- WorkManager retries when network connectivity returns.
- Backups include the existing WorkoutBackup JSON payload, including sessions, sets, RIR, notes, plan overrides, settings, and remote deletion tombstones.
- A local safety JSON snapshot is created before first upload.
- Revisions use compare-and-swap. Conflicts never silently overwrite either copy.
- Restore requires explicit user confirmation. Manual JSON export/import remains available.

## Release gates
- Anonymous Sign-Ins enabled in the Supabase Dashboard.
- Security Advisor has no critical findings; current warning about leaked-password protection is unrelated because FORMA does not use password authentication.
- Test first device creation, initial backup, second-device pairing, restore, conflict handling, offline save, and disconnect.
- Run all static checks, Android compile/tests, and signed OTA build.
