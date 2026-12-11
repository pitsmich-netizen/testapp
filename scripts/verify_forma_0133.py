#!/usr/bin/env python3
"""FORMA 0.10.33: every replacement choice exposes its technique guide."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
plan = (root / "app/src/main/java/pl/pitsmich/forma/Plan.java").read_text()
guides = (root / "app/src/main/java/pl/pitsmich/forma/ExerciseGuides.java").read_text()
main = (root / "app/src/main/java/pl/pitsmich/forma/MainActivity.java").read_text()
gradle = (root / "app/build.gradle").read_text()

assert "versionCode 51" in gradle and "versionName '0.10.33'" in gradle
catalogue_ids = set(re.findall(r'(?:f|e)\\("([^"]+)"', plan))
guide_ids = set(re.findall(r'case "([^"]+)"', guides))
missing = sorted(catalogue_ids - guide_ids)
assert not missing, f"Missing technique guides for built-in exercises: {missing}"

start = main.index("private void showExerciseReplacementDialog")
end = main.index("// A rest period is needed", start)
chooser = main[start:end]
assert "ExerciseGuides.forId(candidate.id,candidate.description)" in chooser
assert "ScrollView" in chooser and "setItems(labels" not in chooser
assert "db.replaceSessionExercise(openSession,slotOriginalId,candidate.id)" in chooser
print("FORMA 0.10.33 replacement technique instruction checks passed")
