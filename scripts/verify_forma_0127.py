#!/usr/bin/env python3
from pathlib import Path
import re,sqlite3
root=Path(__file__).resolve().parents[1]
plan=(root/"app/src/main/java/pl/pitsmich/forma/Plan.java").read_text()
db=(root/"app/src/main/java/pl/pitsmich/forma/WorkoutDb.java").read_text()
gradle=(root/"app/build.gradle").read_text()
assert "versionCode 45" in gradle and "versionName '0.10.27'" in gradle
assert 'super(context, "forma_workouts.db", null, 13);' in db
assert "if(oldVersion<13) addRotaryTorsoToFbwB(db);" in db
assert 'f("rotary_torso","Rotary torso na maszynie"' in plan
assert '1,12,15,0,true,2,2)' in plan
assert '"rotary_torso").contains(id))return "Core"' in db
section=plan[plan.index("public static List<Exercise> exercises(int workout)") : plan.index("private static Exercise f(")]
lists=re.findall(r"return Arrays.asList\((.*?)\n        \);",section,re.S)
assert len(lists)==3 and 'rotary_torso' in lists[1]
assert lists[1].index('rotary_torso')>lists[1].index('tri_overhead')
migration=db.split("private static void addRotaryTorsoToFbwB(SQLiteDatabase sql)",1)[1].split("private static void createPlanTable(",1)[0]
assert "workout=1 AND exercise_id='rotary_torso'" in migration
assert 'row.put("sets",1)' in migration and 'row.put("min_reps",12)' in migration
sql=sqlite3.connect(":memory:")
sql.executescript("""
CREATE TABLE plan_items(workout INTEGER,position INTEGER,exercise_id TEXT,sets INTEGER,min_reps INTEGER,max_reps INTEGER,rest_seconds INTEGER,rir_min INTEGER,rir_max INTEGER,PRIMARY KEY(workout,position),UNIQUE(workout,exercise_id));
CREATE TABLE exercise_sets(session_id INTEGER,exercise_id TEXT,weight REAL,reps INTEGER);
INSERT INTO plan_items VALUES(1,0,'lat_close',3,6,10,120,1,2);
INSERT INTO plan_items VALUES(1,1,'row_cable',4,8,12,90,1,2);
INSERT INTO exercise_sets VALUES(8,'pallof',15,12);
""")
sql.execute("""INSERT INTO plan_items SELECT 1,COALESCE(MAX(position),-1)+1,'rotary_torso',1,12,15,0,2,2 FROM plan_items WHERE workout=1 AND NOT EXISTS(SELECT 1 FROM plan_items WHERE workout=1 AND exercise_id='rotary_torso')""")
assert sql.execute("SELECT exercise_id,sets,min_reps,max_reps,rir_min,rir_max FROM plan_items WHERE workout=1 ORDER BY position").fetchall()==[('lat_close',3,6,10,1,2),('row_cable',4,8,12,1,2),('rotary_torso',1,12,15,2,2)]
assert sql.execute("SELECT exercise_id,weight,reps FROM exercise_sets").fetchone()==('pallof',15.0,12)
print("FORMA 0.10.27 Rotary Torso and safe migration checks passed")
