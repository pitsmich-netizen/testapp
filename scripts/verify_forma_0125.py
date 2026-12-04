from pathlib import Path
src=Path("app/src/main/java/pl/pitsmich/forma/ExerciseEquipmentPhotos.java").read_text()
assert "public static String relativePath(String id) { return null; }" in src
assert "public static boolean hasReference(String id) { return false; }" in src
assert "anatomical drawings rather than" in src
assert "dumbbell lateral raise -> dumbbell curl" in src
assert "pulldown -> lat pulldown" in src
assert "seated calf raise -> standing/bodyweight calf raise" in src
print("FORMA exercise image catalogue safety checks passed")
