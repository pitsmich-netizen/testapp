#!/usr/bin/env python3
from pathlib import Path
db = Path("app/src/main/java/pl/pitsmich/forma/WorkoutDb.java").read_text()
ui = Path("app/src/main/java/pl/pitsmich/forma/MainActivity.java").read_text()
assert "bestE1rmWeight" in db and "bestE1rmReps" in db
assert "int effectiveReps=reps+rir" in db
assert "effectiveReps<=12" in db
assert "p.bestE1rm=estimate" in db
assert "metric==4)return progress.bestE1rm" in ui
assert '"e1RM"' in ui
assert "Największy ciężar:" in ui and "Najlepsze e1RM:" in ui
assert "serie z zapisanym RIR" in ui
assert "e.warmup=0" in db and "s.notes NOT LIKE '%[FORMA:TEST]%'" in db
print("FORMA measurable progress: 9 checks passed")
