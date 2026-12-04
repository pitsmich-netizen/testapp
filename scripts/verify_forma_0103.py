#!/usr/bin/env python3
"""Exercise guide regression: keep text guides and never show unverified diagrams as equipment photos."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
ui=(root/"app/src/main/java/pl/pitsmich/forma/MainActivity.java").read_text(encoding="utf8")
photos=(root/"app/src/main/java/pl/pitsmich/forma/ExerciseEquipmentPhotos.java").read_text(encoding="utf8")
db=(root/"app/src/main/java/pl/pitsmich/forma/WorkoutDb.java").read_text(encoding="utf8")
assert "ExerciseEquipmentPhotos.hasReference(exerciseId)" in ui
assert "showEquipmentPhoto(exerciseId)" in ui
assert ui.count("appendExerciseIllustration(guide,ex.id);")==2
assert "ExerciseGuides.forId(ex.id,ex.description)" in ui
assert "Powiększ zdjęcie" in ui
# The old upstream catalogue was audited and disabled in 0.10.25 because it
# contained anatomical drawings and incorrect exercise-to-image mappings.
assert "public static String relativePath(String id) { return null; }" in photos
assert "public static boolean hasReference(String id) { return false; }" in photos
assert "anatomical drawings rather than" in photos
assert 'super(context, "forma_workouts.db", null, 12);' in db
assert not (root/"app/src/main/java/pl/pitsmich/forma/ExerciseDiagramView.java").exists()
print("FORMA exercise guide regression passed: text instructions retained; unverified image catalogue safely disabled.")
