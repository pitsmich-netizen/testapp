package pl.pitsmich.forma;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Regression test for all exercises that can appear in the stock FBW plan. */
public final class ExerciseReplacementTest {
    private static void require(boolean condition,String message) {
        if(!condition)throw new AssertionError(message);
    }

    public static void main(String[] args) {
        List<Plan.Exercise> catalogue=Plan.catalogExercises();
        Set<String> ids=new HashSet<>();
        for(Plan.Exercise exercise:catalogue)
            require(ids.add(exercise.id),"Duplicate catalogue exercise: "+exercise.id);

        for(int workout=0;workout<3;workout++) {
            List<Plan.Exercise> active=new ArrayList<>(Plan.exercises(workout));
            for(Plan.Exercise current:active) {
                List<Plan.Exercise> candidates=Plan.replacementCandidates(
                    current.id,active,catalogue,Plan::defaultMuscleGroup);
                require(!candidates.isEmpty(),
                    "No same-muscle replacement for "+current.id+" in "+Plan.title(workout));
                for(Plan.Exercise candidate:candidates) {
                    require(!candidate.id.equals(current.id),"Current exercise included as its own replacement");
                    require(!active.stream().anyMatch(e->e.id.equals(candidate.id)),
                        "Active exercise offered as replacement: "+candidate.id);
                    require(Plan.defaultMuscleGroup(current.id).equals(
                        Plan.defaultMuscleGroup(candidate.id)),
                        "Cross-muscle replacement offered: "+current.id+" -> "+candidate.id);
                }
            }
        }

        for(String id:new String[]{"db_curl","hammer_curl","preacher_curl"}) {
            require(Plan.byId(id)!=null,"Replacement exercise cannot be resolved: "+id);
            require("Biceps".equals(Plan.defaultMuscleGroup(id)),
                "Incorrect muscle group for "+id);
        }
        System.out.println("Session exercise replacement tests passed for all stock FBW exercises.");
    }
}
