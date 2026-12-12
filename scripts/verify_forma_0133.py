#!/usr/bin/env python3
"""Ensure every built-in exercise has a technique guide shown in all relevant UI flows."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
plan = (root / "app/src/main/java/pl/pitsmich/forma/Plan.java").read_text()
guides = (root / "app/src/main/java/pl/pitsmich/forma/ExerciseGuides.java").read_text()
main = (root / "app/src/main/java/pl/pitsmich/forma/MainActivity.java").read_text()

catalogue_ids = set(re.findall(r'(?:f|e)\("([^"]+)"', plan))
guide_ids = set(re.findall(r'case "([^"]+)"', guides))
missing = sorted(catalogue_ids - guide_ids)
unused = sorted(guide_ids - catalogue_ids)
assert not missing, f"Missing technique guides for built-in exercises: {missing}"
assert not unused, f"Technique guides without a built-in exercise: {unused}"
assert catalogue_ids, "No built-in exercises found in Plan.java"

assert '"Technika i ustawienie"' in main
assert '"Szybka instrukcja techniki"' in main
assert "ExerciseGuides.forId(ex.id,ex.description)" in main
assert "ExerciseGuides.forId(candidate.id,candidate.description)" in main

start = main.index("private void showExerciseReplacementDialog")
end = main.index("// A rest period is needed", start)
chooser = main[start:end]
assert "ExerciseGuides.forId(candidate.id,candidate.description)" in chooser
assert "db.replaceSessionExercise(openSession,slotOriginalId,candidate.id)" in chooser

print(f"Exercise technique guide checks passed: {len(catalogue_ids)} built-in exercises, all guides mapped and displayed.")
