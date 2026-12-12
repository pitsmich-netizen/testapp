package pl.pitsmich.forma;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/** Java regression tests for adaptive, technique-first double progression. */
public final class ProgressionPolicyTest {
    private static ProgressionPolicy.WorkingSet set(int i,double kg,int reps,int rir) {
        return new ProgressionPolicy.WorkingSet(i,kg,reps,rir);
    }
    private static ProgressionPolicy.Suggestion recommend(
            List<ProgressionPolicy.WorkingSet> rows,int idx) {
        return ProgressionPolicy.recommend(rows,idx,3,8,12,2,2.5);
    }
    private static void check(boolean ok,String what) {
        if(!ok)throw new AssertionError(what);
    }
    private static void target(ProgressionPolicy.Suggestion s,double kg,int reps,boolean increase) {
        check(s!=null,"Missing proposal");
        check(Math.abs(s.weight-kg)<0.0001,"Wrong kg: "+s.weight+" != "+kg);
        check(s.reps==reps,"Wrong reps: "+s.reps+" != "+reps);
        check(s.increaseWeight==increase,"Wrong weight progression flag");
    }
    public static void main(String[] args) {
        // Small relative jump: 30 kg + 2.5 kg = 8.3%, so 12/12/12 permits load.
        List<ProgressionPolicy.WorkingSet> small=Arrays.asList(
            set(0,30,12,2),set(1,30,12,3),set(2,30,12,2));
        target(recommend(small,0),32.5,8,true);

        // Large jump: 10 kg + 2.5 kg = 25%, so reps progress through 13 and 14.
        List<ProgressionPolicy.WorkingSet> at12=Arrays.asList(
            set(0,10,12,3),set(1,10,12,3),set(2,10,12,3));
        target(recommend(at12,0),10,13,false);
        List<ProgressionPolicy.WorkingSet> at13=Arrays.asList(
            set(0,10,13,3),set(1,10,13,3),set(2,10,13,3));
        target(recommend(at13,1),10,14,false);
        List<ProgressionPolicy.WorkingSet> at14=Arrays.asList(
            set(0,10,14,3),set(1,10,14,3),set(2,10,14,3));
        target(recommend(at14,2),12.5,8,true);

        // Every set must meet the ceiling and RIR floor; no premature load jump.
        List<ProgressionPolicy.WorkingSet> mixed=Arrays.asList(
            set(0,10,14,3),set(1,10,14,3),set(2,10,13,3));
        target(recommend(mixed,0),10,14,false);
        target(recommend(mixed,2),10,14,false);

        List<ProgressionPolicy.WorkingSet> missing=Arrays.asList(
            set(0,10,14,3),set(1,10,14,-1),set(2,10,14,3));
        target(recommend(missing,1),10,14,false);
        check(recommend(missing,1).explanation.contains("Brak RIR"),"Missing RIR warning");
        List<ProgressionPolicy.WorkingSet> low=Arrays.asList(
            set(0,10,14,3),set(1,10,14,1),set(2,10,14,3));
        target(recommend(low,1),10,14,false);
        check(recommend(low,1).explanation.contains("RIR 1"),"Low RIR warning");

        // Gradual reps and individual set targets.
        List<ProgressionPolicy.WorkingSet> gradual=Arrays.asList(
            set(0,10,12,3),set(1,10,11,3),set(2,10,10,3));
        target(recommend(gradual,0),10,13,false);
        target(recommend(gradual,1),10,12,false);
        target(recommend(gradual,2),10,11,false);

        // Incomplete, duplicate and invalid histories never fabricate a load increase.
        List<ProgressionPolicy.WorkingSet> incomplete=Arrays.asList(set(0,10,14,3),set(1,10,14,3));
        target(recommend(incomplete,0),10,14,false);
        target(recommend(incomplete,2),10,14,false);
        check(recommend(incomplete,2).explanation.contains("Nowa seria"),
              "Added set should borrow a safe baseline");
        check(recommend(Arrays.asList(set(0,10,14,3),set(0,10,14,3)),0)==null,
              "Duplicate indices must be rejected");

        // A 2 -> 3 set change reuses the last old set for the new third set,
        // but an incomplete previous block must never trigger load increase.
        target(ProgressionPolicy.recommend(Arrays.asList(
            set(0,30,12,3),set(1,30,12,3)),2,3,8,12,2,2.5),30,12,false);
        // A 3 -> 2 change uses the matching first two sets and ignores the
        // now-unplanned third set; the changed block still cannot increase load.
        target(ProgressionPolicy.recommend(Arrays.asList(
            set(0,10,14,3),set(1,10,14,3),set(2,10,14,3)),0,2,8,12,2,2.5),
            10,14,false);
        // An extra historical set is accepted as history, not treated as corruption.
        target(ProgressionPolicy.recommend(Arrays.asList(
            set(0,10,14,3),set(1,10,14,3),set(2,10,14,3),set(3,10,14,3)),
            0,3,8,12,2,2.5),10,14,false);
        // Gapped history cannot be borrowed to invent a new set baseline.
        check(ProgressionPolicy.recommend(Arrays.asList(
            set(0,10,14,3),set(2,10,14,3)),1,3,8,12,2,2.5)==null,
            "Gapped history must not be borrowed");

        // Lower-bound and edge-case protections.
        target(ProgressionPolicy.recommend(Arrays.asList(set(0,20,8,2)),
            0,1,8,12,2,1.25),20,9,false);
        target(ProgressionPolicy.recommend(Arrays.asList(set(0,20,12,2)),
            0,1,8,12,2,1.25),21.25,8,true);
        target(ProgressionPolicy.recommend(Arrays.asList(set(0,0,12,2)),
            0,1,8,12,2,2.5),0,12,false);
        target(ProgressionPolicy.recommend(Arrays.asList(set(0,20,7,2)),
            0,1,8,12,2,2.5),20,8,false);
        check(ProgressionPolicy.recommend(Collections.emptyList(),
            0,3,8,12,2,2.5)==null,"No history should not create a recommendation");
        System.out.println("FORMA adaptive progression: 20 scenarios passed");
    }
}
