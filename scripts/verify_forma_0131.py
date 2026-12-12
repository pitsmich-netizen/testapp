#!/usr/bin/env python3
"""FORMA 0.10.31: local-first data, opt-in cloud backup, substitutions and cross-day load suggestions."""
from pathlib import Path
root = Path(__file__).resolve().parents[1]
main = (root / "app/src/main/java/pl/pitsmich/forma/MainActivity.java").read_text()
db = (root / "app/src/main/java/pl/pitsmich/forma/WorkoutDb.java").read_text()
gradle = (root / "app/build.gradle").read_text()
assert "versionCode 49" in gradle and "versionName '0.10.31'" in gradle
assert "CloudSync" in main
assert "SUPABASE" in main
assert "Synchronizuj teraz" in main
assert "Zapisz pełną kopię w chmurze" not in main
assert "Przywróć kopię z chmury" in main
assert "Zapisz pełną kopię JSON" in main
assert "Przywróć kopię JSON" in main
assert "private long lastExerciseSession(int workout,String exercise)" in db
shared_query = db.split("private long lastExerciseSession(int workout,String exercise)", 1)[1].split("private long lastExerciseSessionForWorkout", 1)[0]
assert "WHERE e.exercise_id=?" in shared_query
assert "s.workout=?" not in shared_query
assert "long session=lastExerciseSession(workout,exercise);" in db
assert "long priorSession=lastExerciseSession(workout,exercise.id);" in db
assert "int expected=expectedSets(workout,exercise);" in db
assert "Suggestion uses the latest occurrence of this exercise across FBW A/B/C." in db
assert "public void replaceSessionExercise(long sessionId,String slotOriginalId,String replacementId)" in db
assert 'values.put("sets",2);' in db and 'values.put("rest_seconds",60);' in db
print("FORMA 0.10.31 local-first, opt-in cloud and cross-day load suggestion checks passed")
