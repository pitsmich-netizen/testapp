from pathlib import Path
src=Path("app/src/main/java/pl/pitsmich/forma/ExerciseEquipmentPhotos.java").read_text()
assert "return null;" in src
assert "hasReference(String id) { return false; }" in src
assert "anatomical drawings rather than" in src
assert "dumbbell lateral raise -> dumbbell curl" in src
assert "straight-arm pulldown -> lat pulldown" in src
assert "seated calf raise -> standing/bodyweight calf raise" in src
print("FORMA exercise image catalogue safety checks passed")
