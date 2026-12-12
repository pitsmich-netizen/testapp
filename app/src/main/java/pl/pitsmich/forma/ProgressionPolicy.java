package pl.pitsmich.forma;

import java.util.List;

/**
 * Conservative, deterministic double-progression policy.
 * Reads completed working sets only; never writes workout data.
 */
public final class ProgressionPolicy {
    private ProgressionPolicy() { }

    public static final class WorkingSet {
        public final int index, reps, rir;
        public final double weight;
        public WorkingSet(int index,double weight,int reps,int rir) {
            this.index=index;this.weight=weight;this.reps=reps;this.rir=rir;
        }
    }
    public static final class Suggestion {
        public final double weight;
        public final int reps;
        public final boolean increaseWeight;
        public final String explanation;
        Suggestion(double weight,int reps,boolean increaseWeight,String explanation) {
            this.weight=weight;this.reps=reps;this.increaseWeight=increaseWeight;
            this.explanation=explanation;
        }
    }

    /**
     * Normal progression: build reps to maxReps, then add load.
     * If the next available load jump is >=15% of the current load, allow
     * two extra reps (maxReps+2) before increasing weight. This avoids
     * forcing disproportionate jumps on light exercises.
     */
    public static Suggestion recommend(List<WorkingSet> previous,int targetIndex,
            int expectedSets,int minReps,int maxReps,int minRir,double increment) {
        if(previous==null || expectedSets<1 || expectedSets>12 || targetIndex<0 ||
            targetIndex>=expectedSets || minReps<1 || maxReps<minReps ||
            maxReps>1000 || minRir<0 || minRir>4 ||
            !Double.isFinite(increment)||increment<=0)return null;

        WorkingSet target=null;
        WorkingSet lastContiguous=null;
        boolean complete=previous.size()==expectedSets;
        boolean[] seen=new boolean[12];
        boolean sameWeight=true, allAtCeiling=true, allSafeRir=true;
        double firstWeight=-1;
        for(WorkingSet entry:previous) {
            // Historical sets beyond today's plan are valid history; only
            // malformed indices/duplicates are rejected.
            if(entry==null || entry.index<0 || entry.index>=12 ||
                !Double.isFinite(entry.weight) || entry.weight<0 || entry.weight>2000 ||
                entry.reps<1 || entry.reps>1000 || entry.rir< -1 || entry.rir>4)
                return null;
            if(seen[entry.index])return null;
            seen[entry.index]=true;
            if(entry.index<expectedSets) {
                if(entry.index==targetIndex)target=entry;
                if(firstWeight<0)firstWeight=entry.weight;
                if(Math.abs(firstWeight-entry.weight)>0.001)sameWeight=false;
                if(entry.reps<maxReps)allAtCeiling=false;
                if(entry.rir<minRir)allSafeRir=false;
            }
        }
        int contiguous=0;
        while(contiguous<12 && seen[contiguous])contiguous++;
        if(contiguous>0) {
            for(WorkingSet entry:previous)
                if(entry.index==contiguous-1)lastContiguous=entry;
        }
        for(int i=0;i<expectedSets;i++)if(!seen[i])complete=false;

        // A newly added set has no direct historical counterpart. Reuse the
        // last contiguous working set as a conservative starting point.
        // This is a baseline only: complete remains false, so it cannot
        // trigger a weight increase.
        boolean borrowedSet=false;
        if(target==null && previous.size()==contiguous && targetIndex==contiguous && lastContiguous!=null) {
            target=lastContiguous;
            borrowedSet=true;
        }
        if(target==null)return null;

        // A jump of at least 15% is considered large; allow two more clean
        // reps at the current load before suggesting it.
        boolean largeJump=firstWeight>0 && increment/firstWeight>=0.15;
        int repCeiling=maxReps+(largeJump?2:0);
        allAtCeiling=true;
        for(WorkingSet entry:previous)
            if(entry.index<expectedSets && entry.reps<repCeiling)allAtCeiling=false;

        if(complete && sameWeight && allAtCeiling && allSafeRir &&
            firstWeight>0 && firstWeight+increment<=2000) {
            return new Suggestion(firstWeight+increment,minReps,true,
                largeJump
                    ? "Wszystkie serie osiągnęły "+repCeiling+" powtórzeń przy RIR ≥"+minRir+
                      ". Skok ciężaru jest duży, więc najpierw wykorzystaliśmy dodatkowe powtórzenia. Spróbuj wyższego ciężaru od dolnego zakresu."
                    : "Wszystkie serie osiągnęły górny zakres przy równym ciężarze i RIR ≥"+
                      minRir+". Spróbuj wyższego ciężaru, zaczynając od dolnego zakresu powtórzeń.");
        }
        if(borrowedSet)
            return new Suggestion(target.weight,target.reps,false,
                "Nowa seria — punkt wyjścia z ostatniej poprzedniej serii. Bez automatycznego zwiększania ciężaru.");
        if(target.rir<0)
            return new Suggestion(target.weight,target.reps,false,
                "Brak RIR przy tej serii. Zachowaj wynik i wpisz RIR przed oceną zwiększenia ciężaru.");
        if(target.rir<minRir)
            return new Suggestion(target.weight,target.reps,false,
                "Ostatnio RIR "+target.rir+" (cel ≥"+minRir+
                "). Nie zwiększaj obciążenia; zadbaj o technikę i zapas.");
        if(target.reps<repCeiling)
            return new Suggestion(target.weight,target.reps+1,false,
                largeJump && target.reps>=maxReps
                    ? "Utrzymaj ciężar. Następny dostępny skok jest duży, więc do "+repCeiling+
                      " powtórzeń budujemy progresję małymi krokami, zachowując RIR ≥"+minRir+"."
                    : "Utrzymaj ciężar i spróbuj wykonać o jedno poprawne powtórzenie więcej z RIR ≥"+
                      minRir+".");
        return new Suggestion(target.weight,target.reps,false,
            "Utrzymaj ciężar. Zwiększenie wymaga pełnego bloku serii na poziomie "+
            repCeiling+" powtórzeń i RIR ≥"+minRir+".");
    }
}
