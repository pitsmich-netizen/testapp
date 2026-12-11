#!/usr/bin/env python3
"""FORMA 0.10.23: share last exercise parameters across FBW days."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
db=(root/"app/src/main/java/pl/pitsmich/forma/WorkoutDb.java").read_text(encoding="utf8")
gradle=(root/"app/build.gradle").read_text(encoding="utf8")
policy=(root/"app/src/main/java/pl/pitsmich/forma/ProgressionPolicy.java").read_text(encoding="utf8")
assert "versionCode 45" in gradle and "versionName '0.10.27'" in gradle
assert 'private long lastExerciseSession(int workout,String exercise)' in db
shared=db.split('private long lastExerciseSession(int workout,String exercise)',1)[1].split('private long lastExerciseSessionForWorkout',1)[0]
assert 'WHERE e.exercise_id=? AND e.warmup=0 AND s.finished_at IS NOT NULL' in shared
assert 's.workout=?' not in shared
assert 's.notes NOT LIKE \'%[FORMA:TEST]%\'' in shared
assert 'private long lastExerciseSessionForWorkout(int workout,String exercise)' in db
day_specific=db.split('private long lastExerciseSessionForWorkout(int workout,String exercise)',1)[1].split('public int expectedSets',1)[0]
assert 'WHERE s.workout=? AND e.exercise_id=?' in day_specific
assert 'long session=lastExerciseSessionForWorkout(workout,exercise.id);' in db
assert 'long session=lastExerciseSession(workout,exercise);' in db
assert 'long priorSession=lastExerciseSession(workout,exercise.id);' in db
assert 'WHERE session_id=? AND exercise_id=? AND warmup=0 ORDER BY set_index ASC' in db
assert 'ProgressionPolicy.recommend(prior,setIndex,expected,' in db
assert 'if(entry.rir<minRir)allSafeRir=false;' in policy
assert 'complete && sameWeight && allAtCeiling && allSafeRir' in policy
print("FORMA 0.10.23: last exact-exercise loads/reps/RIR shared across days; day-specific set counts preserved")
