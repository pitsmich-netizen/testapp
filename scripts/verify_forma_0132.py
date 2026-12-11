#!/usr/bin/env python3
"""FORMA 0.10.32: session exercise replacement catalogue regression checks."""
from pathlib import Path
root = Path(__file__).resolve().parents[1]
plan = (root / "app/src/main/java/pl/pitsmich/forma/Plan.java").read_text()
db = (root / "app/src/main/java/pl/pitsmich/forma/WorkoutDb.java").read_text()
main = (root / "app/src/main/java/pl/pitsmich/forma/MainActivity.java").read_text()
gradle = (root / "app/build.gradle").read_text()

assert "versionCode 50" in gradle and "versionName '0.10.32'" in gradle
assert "public static List<Exercise> catalogExercises()" in plan
assert "public static List<Exercise> replacementCandidates(" in plan
assert 'f("db_curl"' in plan and 'f("hammer_curl"' in plan and 'f("preacher_curl"' in plan
assert '"bi_cable","db_curl","hammer_curl","preacher_curl"' in plan
assert "new ArrayList<>(Plan.catalogExercises())" in db
assert "Plan.replacementCandidates(current.id,activePlan,db.exerciseCatalog(),db::muscleGroup)" in main
assert "activeIds.contains(candidate.id)" in plan
assert "currentGroup.equals(candidateGroup)" in plan
print("FORMA 0.10.32 exercise replacement catalogue checks passed")
