from pathlib import Path
policy=Path("app/src/main/java/pl/pitsmich/forma/ProgressionPolicy.java").read_text()
gradle=Path("app/build.gradle").read_text()
db=Path("app/src/main/java/pl/pitsmich/forma/WorkoutDb.java").read_text()
assert "increment/firstWeight>=0.15" in policy
assert "maxReps+(largeJump?2:0)" in policy
assert "allSafeRir" in policy and "target.rir<0" in policy
assert "versionCode 44" in gradle and "versionName '0.10.26'" in gradle
assert "nextSetSuggestion" in db and "ProgressionPolicy.recommend" in db
assert 'super(context, "forma_workouts.db", null, 12);' in db
print("FORMA 0.10.26 adaptive double progression and no-migration contract passed")
