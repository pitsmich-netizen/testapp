#!/usr/bin/env python3
"""FORMA session-only exercise substitutions remain isolated."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
main=(root/"app/src/main/java/pl/pitsmich/forma/MainActivity.java").read_text()
db=(root/"app/src/main/java/pl/pitsmich/forma/WorkoutDb.java").read_text()
gradle=(root/"app/build.gradle").read_text()
assert "versionCode 47" in gradle and "versionName '0.10.29'" in gradle
assert 'super(context, "forma_workouts.db", null, 15);' in db
assert "if(oldVersion<14) createSessionExerciseOverrides(db);" in db
assert "if(oldVersion<15) updateAbCrunchPlan(db);" in db
assert "createSessionExerciseOverrides(db);" in db
assert "public List<Plan.Exercise> workoutPlan(long sessionId,int workout)" in db
assert "original.sets,original.minReps,original.maxReps,original.restSeconds" in db
assert "public void replaceSessionExercise(long sessionId,String slotOriginalId,String replacementId)" in db
assert "countExerciseSets(sessionId,current.id)>0" in db
assert "muscleGroup(current.id).equals(muscleGroup(replacement.id))" in db
assert "PRIMARY KEY(session_id,original_exercise_id)" in db
assert "FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE" in db
assert 'TextView replace=actionLabel("⇄ Zamień",SKY);' in main
assert "showExerciseReplacementDialog(ex)" in main
assert "candidate.id.equals(current.id)||activeIds.contains(candidate.id)" in main
assert "group.equals(db.muscleGroup(candidate.id))" in main
assert "db.workoutPlan(openSession,openWorkout)" in main
assert "db.replaceSessionExercise(openSession,slotOriginalId,selected.id)" in main
assert "db.isSessionExerciseReplacement(openSession,exercise.id)" in main
print("FORMA session-only substitution checks passed")
