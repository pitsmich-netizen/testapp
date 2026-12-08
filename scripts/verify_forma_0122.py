#!/usr/bin/env python3
"""FORMA 0.10.22: Pallof -> abdominal crunch in FBW C, with safe SQLite migration."""
from pathlib import Path
import re
import sqlite3

root=Path(__file__).resolve().parents[1]
plan=(root/"app/src/main/java/pl/pitsmich/forma/Plan.java").read_text(encoding="utf-8")
db=(root/"app/src/main/java/pl/pitsmich/forma/WorkoutDb.java").read_text(encoding="utf-8")
gradle=(root/"app/build.gradle").read_text(encoding="utf-8")
assert "versionCode 45" in gradle and "versionName '0.10.27'" in gradle
assert 'super(context, "forma_workouts.db", null, 13);' in db
assert 'if(oldVersion<12) replacePallofWithAbCrunch(db);' in db
assert "private static void replacePallofWithAbCrunch(SQLiteDatabase sql)" in db

# The default FBW A/C have two Crunch sets; FBW B remains at 20 sets.
section=plan[plan.index("public static List<Exercise> exercises(int workout)"):
             plan.index("private static Exercise f(")]
lists=re.findall(r"return Arrays.asList\((.*?)\n        \);",section,re.S)
assert len(lists)==3
days=[re.findall(r'f\("([^"]+)".*?,(\d+),(\d+),(\d+),(\d+),(true|false),(\d+),(\d+)\)',chunk)
      for chunk in lists]
assert len(days[0])==9 and sum(int(row[1]) for row in days[0])==20
assert len(days[1])==10 and sum(int(row[1]) for row in days[1])==20
assert len(days[2])==9 and sum(int(row[1]) for row in days[2])==20
assert days[0][-1][0]=="ab_crunch"
assert days[2][-1]==("ab_crunch","2","12","15","60","false","2","2")
assert not any(row[0]=="pallof" for row in days[2])
assert "legacyExercises(int workout)" in plan
assert 'e("pallof"' in plan # Historical sessions remain renderable.

# Execute the exact SQL concatenated by the Java migration, not a rewritten query.
fragment=db.split("private static void replacePallofWithAbCrunch(SQLiteDatabase sql)",1)[1]
fragment=fragment.split("private static void addRotaryTorsoToFbwB(",1)[0]
statement="".join(re.findall(r'"([^"]+)"',fragment))
assert statement.startswith("UPDATE plan_items SET exercise_id='ab_crunch'")
assert "AND NOT EXISTS" in statement
assert "WHERE workout=2 AND exercise_id='pallof'" in statement

def legacy():
    sql=sqlite3.connect(":memory:")
    sql.executescript("""
        CREATE TABLE plan_items(
            workout INTEGER NOT NULL,position INTEGER NOT NULL,exercise_id TEXT NOT NULL,
            sets INTEGER NOT NULL,min_reps INTEGER NOT NULL,max_reps INTEGER NOT NULL,
            rest_seconds INTEGER NOT NULL,rir_min INTEGER NOT NULL,rir_max INTEGER NOT NULL,
            PRIMARY KEY(workout,position),UNIQUE(workout,exercise_id));
        CREATE TABLE sessions(id INTEGER PRIMARY KEY,workout INTEGER,started_at INTEGER);
        CREATE TABLE exercise_sets(session_id INTEGER,exercise_id TEXT,set_index INTEGER,
            weight REAL,reps INTEGER,rir INTEGER);
        INSERT INTO plan_items VALUES(0,8,'ab_crunch',1,12,15,0,2,2);
        INSERT INTO plan_items VALUES(1,8,'tri_overhead',2,10,15,75,1,2);
        INSERT INTO plan_items VALUES(2,7,'calf_seated',2,12,20,60,1,2);
        INSERT INTO plan_items VALUES(2,8,'pallof',1,10,15,0,2,3);
        INSERT INTO sessions VALUES(99,2,1730000000);
        INSERT INTO exercise_sets VALUES(99,'pallof',0,12.5,12,2);
    """)
    return sql

sql=legacy()
sql.execute(statement)
assert sql.execute("SELECT exercise_id,sets,min_reps,max_reps,rest_seconds,rir_min,rir_max "
                   "FROM plan_items WHERE workout=2 AND position=8").fetchone()==(
                       "ab_crunch",1,12,15,0,2,2)
assert sql.execute("SELECT exercise_id FROM plan_items WHERE workout=0").fetchone()[0]=="ab_crunch"
assert sql.execute("SELECT exercise_id FROM plan_items WHERE workout=1").fetchone()[0]=="tri_overhead"
assert sql.execute("SELECT exercise_id,weight,reps,rir FROM exercise_sets").fetchone()==(
    "pallof",12.5,12,2)
sql.execute(statement)
assert sql.execute("SELECT count(*) FROM plan_items WHERE workout=2 AND exercise_id='ab_crunch'").fetchone()[0]==1

custom=legacy()
custom.execute("UPDATE plan_items SET sets=2,min_reps=8,max_reps=12,"
               "rest_seconds=75,rir_min=1,rir_max=3 WHERE workout=2 AND exercise_id='pallof'")
custom.execute(statement)
assert custom.execute("SELECT exercise_id,sets,min_reps,max_reps,rest_seconds,rir_min,rir_max "
                      "FROM plan_items WHERE workout=2 AND position=8").fetchone()==(
                          "ab_crunch",2,8,12,75,1,3)

already=legacy()
already.execute("INSERT INTO plan_items VALUES(2,6,'ab_crunch',1,12,15,0,2,2)")
already.execute(statement)
assert already.execute("SELECT count(*) FROM plan_items WHERE workout=2").fetchone()[0]==3
assert already.execute("SELECT count(*) FROM plan_items WHERE workout=2 AND exercise_id='pallof'").fetchone()[0]==1

without=legacy()
without.execute("DELETE FROM plan_items WHERE workout=2 AND exercise_id='pallof'")
without.execute(statement)
assert without.execute("SELECT count(*) FROM plan_items WHERE workout=2").fetchone()[0]==1

print("FORMA 0.10.22: FBW C migration, two-set A/C Crunch plan, existing/custom plans, old history, collision and idempotence OK")
