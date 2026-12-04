package pl.pitsmich.forma;

import android.content.Context;
import android.widget.ImageView;

/**
 * Exercise image catalogue intentionally disabled.
 *
 * The previous upstream collection contained anatomical drawings rather than
 * real equipment photographs, and several exercise IDs were mapped to the
 * wrong movement (e.g. dumbbell lateral raise -> dumbbell curl, straight-arm
 * pulldown -> lat pulldown, seated calf raise -> standing/bodyweight calf raise).
 * Do not show misleading diagrams as equipment photos. Re-enable only after
 * adding and verifying a genuinely photo-based, exercise-specific catalogue.
 */
public final class ExerciseEquipmentPhotos {
    private ExerciseEquipmentPhotos() {}

    public static String relativePath(String id) { return null; }
    public static boolean hasReference(String id) { return false; }

    public static void into(Context context,String exerciseId,ImageView view,Runnable loaded,Runnable missing) {
        if(missing!=null) missing.run();
    }

    public static String sourceUrl(){return "https://github.com/numbhill/gym-exercise-images";}
}
