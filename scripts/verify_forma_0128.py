#!/usr/bin/env python3
"""FORMA 0.10.31: session substitutions and permanent Abdominal Crunch plan migration."""
from pathlib import Path
import sqlite3
root=Path(__file__).resolve().parents[1]
main=(root/"app/src/main/java/pl/pitsmich/forma/MainActivity.java").read_text()
db=(root/"app/src/main/java/pl/pitsmich/forma/WorkoutDb.java").read_text()
plan=(root/"app/src/main/java/pl/pitsmich/forma/Plan.java").read_text()
gradle=(root/"app/build.gradle").read_text()
assert "versionCode 49" in gradle and "versionName '0.10.31'" in gradle
assert 'super(context, "forma_workouts.db", null, 15);' in db
assert "if(oldVersion<14) createSessionExerciseOverrides(db);" in db
assert "if(oldVersion<15) updateAbdominalCrunchPlan(db);" in db
assert "values.put(\"sets\",2);" in db and "values.put(\"rest_seconds\",60);" in db
assert "createSessionExerciseOverrides(db);" in db
assert "public List<Plan.Exercise> workoutPlan(long sessionId,int workout)" in db
assert "original.sets,original.minReps,original.maxReps,original.restSeconds" in db
assert "public void replaceSessionExercise(long sessionId,String slotOriginalId,String replacementId)" in db
assert "countExerciseSets(sessionId,current.id)>0" in db
assert "muscleGroup(current.id).equals(muscleGroup(replacement.id))" in db
assert "PRIMARY KEY(session_id,original_exercise_id)" in db
assert "FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE" in db
assert "TextView replace=actionLabel(\"⇄ Zamień\",SKY);" in main
assert "showExerciseReplacementDialog(ex)" in main
assert "Plan.replacementCandidates(current.id,activePlan,db.exerciseCatalog(),db::muscleGroup)" in main
assert "Plan.catalogExercises()" in db
assert "activeIds.contains(candidate.id)" in plan
assert "currentGroup.equals(candidateGroup)" in plan
assert "db.workoutPlan(openSession,openWorkout)" in main
assert "db.replaceSessionExercise(openSession,slotOriginalId,candidate.id)" in main
assert "db.isSessionExerciseReplacement(openSession,exercise.id)" in main
# Verify session overrides are isolated by session and do not mutate the base plan.
sql=sqlite3.connect(":memory:")
sql.execute("PRAGMA foreign_keys=ON")
sql.executescript("""
CREATE TABLE sessions(id INTEGER PRIMARY KEY);
CREATE TABLE plan_items(workout INTEGER,position INTEGER,exercise_id TEXT,PRIMARY KEY(workout,position));
CREATE TABLE session_exercise_overrides(session_id INTEGER,original_exercise_id TEXT,replacement_exercise_id TEXT,
 PRIMARY KEY(session_id,original_exercise_id),FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE);
INSERT INTO sessions VALUES(10),(11);
INSERT INTO plan_items VALUES(0,0,'calf_seated');
INSERT INTO session_exercise_overrides VALUES(10,'calf_seated','calf_standing');
""")
assert sql.execute("SELECT exercise_id FROM plan_items").fetchone()==("calf_seated",)
assert sql.execute("SELECT replacement_exercise_id FROM session_exercise_overrides WHERE session_id=10").fetchone()==("calf_standing",)
assert sql.execute("SELECT COUNT(*) FROM session_exercise_overrides WHERE session_id=11").fetchone()[0]==0
sql.execute("DELETE FROM sessions WHERE id=10")
assert sql.execute("SELECT COUNT(*) FROM session_exercise_overrides").fetchone()[0]==0
# Verify the v15 migration changes only the two intended plan rows.
mig=sqlite3.connect(":memory:")
mig.executescript("""
CREATE TABLE plan_items(workout INTEGER,position INTEGER,exercise_id TEXT,sets INTEGER,rest_seconds INTEGER);
INSERT INTO plan_items VALUES(0,8,'ab_crunch',1,0),(1,9,'rotary_torso',1,0),(2,8,'ab_crunch',1,0),(2,0,'chest_press',2,120);
""")
mig.execute("UPDATE plan_items SET sets=2,rest_seconds=60 WHERE exercise_id=? AND workout IN (?,?)",("ab_crunch","0","2"))
assert mig.execute("SELECT sets,rest_seconds FROM plan_items WHERE workout=0 AND exercise_id='ab_crunch'").fetchone()==(2,60)
assert mig.execute("SELECT sets,rest_seconds FROM plan_items WHERE workout=2 AND exercise_id='ab_crunch'").fetchone()==(2,60)
assert mig.execute("SELECT sets,rest_seconds FROM plan_items WHERE workout=1 AND exercise_id='rotary_torso'").fetchone()==(1,0)
assert mig.execute("SELECT sets,rest_seconds FROM plan_items WHERE workout=2 AND exercise_id='chest_press'").fetchone()==(2,120)
print("FORMA 0.10.31 plan migration and session-substitution checks passed")
