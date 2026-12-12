package pl.pitsmich.forma;

import android.content.Context;
import androidx.annotation.NonNull;
import androidx.work.Worker;
import androidx.work.WorkerParameters;

/** Network-constrained background sync; never blocks local workout writes. */
public final class CloudSyncWorker extends Worker {
    public CloudSyncWorker(@NonNull Context context,@NonNull WorkerParameters parameters){
        super(context,parameters);
    }
    @NonNull @Override public Result doWork(){
        Context context=getApplicationContext();
        if(!CloudSync.isConnected(context))return Result.success();
        WorkoutDb db=new WorkoutDb(context);
        try{
            CloudSync.sync(context,db,context.getSharedPreferences("forma_settings",0));
            return Result.success();
        }catch(Exception error){
            return isStopped()?Result.failure():Result.retry();
        }finally{db.close();}
    }
}
