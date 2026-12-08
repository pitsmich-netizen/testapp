#!/usr/bin/env python3
"""FORMA 0.10.29: permanent Abdominal Crunch plan update, preserving user data."""
from pathlib import Path
import sqlite3
root=Path(__file__).resolve().parents[1]
plan=(root/"app/src/main/java/pl/pitsmich/forma/Plan.java").read_text()
db=(root/"app/src/main/java/pl/pitsmich/forma/WorkoutDb.java").read_text()
gradle=(root/"app/build.gradle").read_text()
workflow=(root/".github/workflows/android-apk.yml").read_text()
assert "versionCode 47" in gradle and "versionName '0.10.29'" in gradle
assert 'super(context, "forma_workouts.db", null, 15);' in db
assert "if(oldVersion<15) updateAbCrunchPlan(db);" in db
assert "WHERE exercise_id='ab_crunch' AND workout IN (0,2)" in db
assert plan.count(',2,12,15,60,false,2,2)') == 2
assert "verify_forma_0129.py" in workflow
sql=sqlite3.connect(":memory:")
sql.executescript("""
CREATE TABLE plan_items(workout INTEGER,position INTEGER,exercise_id TEXT,sets INTEGER,
 min_reps INTEGER,max_reps INTEGER,rest_seconds INTEGER,rir_min INTEGER,rir_max INTEGER);
CREATE TABLE exercise_sets(session_id INTEGER,exercise_id TEXT,set_index INTEGER,weight REAL,reps INTEGER);
INSERT INTO plan_items VALUES
 (0,8,'ab_crunch',1,12,15,0,2,2),
 (1,9,'rotary_torso',1,12,15,0,2,2),
 (2,8,'ab_crunch',1,13,16,30,1,2),
 (2,0,'chest_press',2,8,12,120,2,2);
INSERT INTO exercise_sets VALUES (100,'ab_crunch',0,35,12);
""")
sql.execute("UPDATE plan_items SET sets=2, rest_seconds=60 WHERE exercise_id='ab_crunch' AND workout IN (0,2)")
rows=sql.execute("SELECT workout,sets,min_reps,max_reps,rest_seconds,rir_min,rir_max FROM plan_items WHERE exercise_id='ab_crunch' ORDER BY workout").fetchall()
assert rows==[(0,2,12,15,60,2,2),(2,2,13,16,60,1,2)]
assert sql.execute("SELECT sets,rest_seconds FROM plan_items WHERE exercise_id='rotary_torso'").fetchone()==(1,0)
assert sql.execute("SELECT sets,rest_seconds FROM plan_items WHERE exercise_id='chest_press'").fetchone()==(2,120)
assert sql.execute("SELECT weight,reps FROM exercise_sets WHERE session_id=100 AND exercise_id='ab_crunch'").fetchone()==(35.0,12)
print("FORMA 0.10.29 Abdominal Crunch plan migration checks passed")
