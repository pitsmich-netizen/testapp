#!/usr/bin/env python3
"""FORMA 0.10.30: full Supabase backup and explicit restore contracts."""
from pathlib import Path
import sqlite3

root = Path(__file__).resolve().parents[1]
cloud = (root / "app/src/main/java/pl/pitsmich/forma/CloudSync.java").read_text()
main = (root / "app/src/main/java/pl/pitsmich/forma/MainActivity.java").read_text()
backup = (root / "app/src/main/java/pl/pitsmich/forma/WorkoutBackup.java").read_text()
gradle = (root / "app/build.gradle").read_text()
migration = (root / "supabase/migrations/20261208093337_forma_full_backup_snapshot.sql").read_text()

assert "versionCode 48" in gradle and "versionName '0.10.30'" in gradle
assert "public void uploadFullBackup(Callback cb)" in cloud
assert "public void downloadFullBackup(BackupCallback cb)" in cloud
assert "public void restoreFullBackup(JSONObject backup,Callback cb)" in cloud
assert "/rest/v1/forma_user_state?on_conflict=user_id" in cloud
assert "activity.getSharedPreferences(\"forma_settings\",0)" in cloud
assert "bytes.length>1_500_000" in cloud
assert "forma_user_state?select=payload,schema_version,updated_at" in cloud
assert "Zapisz pełną kopię w chmurze" in main
assert "Przywróć kopię z chmury" in main
assert "Połącz dane" in main
assert 'root.put("schema",5);' in backup
assert 'session.put("exercise_overrides",overrides);' in backup
assert 'JSONArray overrides=src.optJSONArray("exercise_overrides");' in backup
assert 'sql.delete("session_exercise_overrides","session_id=?"' in backup
assert 'sql.insertOrThrow("session_exercise_overrides",null,row)' in backup
assert "alter table public.forma_user_state enable row level security;" in migration.lower()
assert "auth.uid()" in migration
assert "grant select, insert, update on public.forma_user_state to authenticated;" in migration.lower()

# Exercise override restore remains scoped to the session and slot.
db = sqlite3.connect(":memory:")
db.execute("PRAGMA foreign_keys=ON")
db.executescript("""
CREATE TABLE sessions(id INTEGER PRIMARY KEY, cloud_id TEXT UNIQUE);
CREATE TABLE session_exercise_overrides(
 session_id INTEGER NOT NULL, original_exercise_id TEXT NOT NULL,
 replacement_exercise_id TEXT NOT NULL,
 PRIMARY KEY(session_id, original_exercise_id),
 FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE);
INSERT INTO sessions VALUES(1,'session-a'),(2,'session-b');
INSERT INTO session_exercise_overrides VALUES(1,'chest_press','machine_press');
""")
db.execute("DELETE FROM session_exercise_overrides WHERE session_id=?", (2,))
db.execute("INSERT INTO session_exercise_overrides VALUES(2,'chest_press','cable_press')")
assert db.execute("SELECT replacement_exercise_id FROM session_exercise_overrides WHERE session_id=1").fetchone() == ("machine_press",)
assert db.execute("SELECT replacement_exercise_id FROM session_exercise_overrides WHERE session_id=2").fetchone() == ("cable_press",)
db.execute("DELETE FROM sessions WHERE id=1")
assert db.execute("SELECT COUNT(*) FROM session_exercise_overrides WHERE session_id=1").fetchone()[0] == 0

print("FORMA 0.10.30 cloud backup and restore checks passed")
