package pl.pitsmich.forma;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.util.UUID;

import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** Anonymous device pairing and revision-checked cloud backup. SQLite remains authoritative. */
public final class CloudSync {
    private static final String BASE_URL="https://vihjatdnywbbhltycgde.supabase.co";
    private static final String PUBLISHABLE_KEY="sb_publishable_8r4sBaBU62xaEVLYo0N0sw_TobkwFME";
    private static final String PREFS="forma_cloud";
    private static final String SESSION_KEY="encrypted_session";
    private static final String KEY_ALIAS="forma_cloud_session_v1";
    private static final String WORK_NAME="forma-cloud-periodic-sync";
    private CloudSync(){}

    public static final class Result {
        public final String status,message;
        public final long revision;
        public final JSONObject remoteBackup;
        Result(String status,String message,long revision,JSONObject remoteBackup){
            this.status=status;this.message=message;this.revision=revision;this.remoteBackup=remoteBackup;
        }
    }

    private static SharedPreferences prefs(Context c){
        return c.getApplicationContext().getSharedPreferences(PREFS,Context.MODE_PRIVATE);
    }
    public static boolean isConnected(Context c){
        return prefs(c).getBoolean("paired",false) && loadSession(c)!=null;
    }
    public static String connectedEmail(Context c){ return isConnected(c)?"Konto FORMA (bez e-maila)":""; }
    public static String status(Context c){
        return prefs(c).getString("status",isConnected(c)?"Urządzenie sparowane":"Niepołączono");
    }
    public static String lastSync(Context c){
        long time=prefs(c).getLong("last_sync",0);
        if(time<=0)return "Jeszcze nie synchronizowano";
        return android.text.format.DateFormat.format("dd.MM.yyyy, HH:mm",time).toString();
    }

    private static JSONObject ensureAnonymousSession(Context context) throws Exception {
        JSONObject existing=loadSession(context);
        if(existing!=null)return validSession(context);
        JSONObject response=request("POST","/auth/v1/signup",new JSONObject(),null);
        if(response.optString("access_token").isEmpty() ||
           response.optString("refresh_token").isEmpty() || response.optJSONObject("user")==null)
            throw new Exception("Supabase nie utworzył anonimowej sesji. Sprawdź, czy w projekcie FORMA włączono Anonymous Sign-Ins.");
        JSONObject user=response.getJSONObject("user");
        if(!user.optBoolean("is_anonymous",false))
            throw new Exception("Supabase zwrócił konto inne niż anonimowe.");
        JSONObject session=new JSONObject();
        session.put("access_token",response.getString("access_token"));
        session.put("refresh_token",response.getString("refresh_token"));
        session.put("expires_at",System.currentTimeMillis()/1000L+response.optLong("expires_in",3600));
        session.put("user_id",user.optString("id",""));
        if(session.optString("user_id").isEmpty())throw new Exception("Brak identyfikatora urządzenia.");
        saveSession(context,session);
        prefs(context).edit().putString("status","Sesja anonimowa gotowa — sparuj urządzenie").apply();
        return session;
    }

    public static String createPairingCode(Context context,WorkoutDb db,SharedPreferences settings) throws Exception {
        JSONObject session=ensureAnonymousSession(context);
        JSONObject initialize=new JSONObject();initialize.put("action","initialize");
        request("POST","/functions/v1/forma-pairing",initialize,session.getString("access_token"));
        // Do not expose a pairing code until the owner's complete initial backup is safely stored.
        Result initial=sync(context,db,settings);
        if(!"synced".equals(initial.status))
            throw new Exception("Najpierw rozwiąż konflikt lub zakończ pierwszą synchronizację. "+initial.message);
        JSONObject args=new JSONObject();args.put("action","create");
        JSONObject response=request("POST","/functions/v1/forma-pairing",args,session.getString("access_token"));
        String code=response.optString("code","");
        if(!code.matches("[0-9]{8}"))throw new Exception("Nie udało się utworzyć kodu parowania.");
        prefs(context).edit().putBoolean("paired",true)
            .putString("status","Urządzenie sparowane — oczekuje na synchronizację").apply();
        enqueuePeriodic(context);enqueueNow(context);
        return code;
    }

    public static void joinPairingCode(Context context,String code) throws Exception {
        JSONObject session=ensureAnonymousSession(context);
        JSONObject args=new JSONObject();args.put("action","join");args.put("code",code.trim());
        request("POST","/functions/v1/forma-pairing",args,session.getString("access_token"));
        prefs(context).edit().putBoolean("paired",true).putLong("revision",0)
            .putString("checksum","").putBoolean("first_upload_done",false)
            .putString("status","Urządzenie sparowane — sprawdzam kopię w chmurze").apply();
        enqueuePeriodic(context);enqueueNow(context);
    }

    public static void disconnect(Context context){
        JSONObject oldSession=loadSession(context);
        prefs(context).edit().remove(SESSION_KEY).putBoolean("paired",false)
            .putString("status","Niepołączono").apply();
        androidx.work.WorkManager.getInstance(context).cancelUniqueWork(WORK_NAME);
        androidx.work.WorkManager.getInstance(context).cancelUniqueWork("forma-cloud-sync-now");
        if(oldSession!=null){
            new Thread(()->{
                try{
                    request("POST","/auth/v1/logout",new JSONObject(),oldSession.getString("access_token"));
                }catch(Exception ignored){ /* Local credentials are already removed; remote expiry remains bounded. */ }
            }).start();
        }
    }

    public static void enqueuePeriodic(Context context){
        if(!isConnected(context))return;
        androidx.work.Constraints constraints=new androidx.work.Constraints.Builder()
            .setRequiredNetworkType(androidx.work.NetworkType.CONNECTED).build();
        androidx.work.PeriodicWorkRequest work=
            new androidx.work.PeriodicWorkRequest.Builder(CloudSyncWorker.class,
                6,java.util.concurrent.TimeUnit.HOURS)
                .setConstraints(constraints)
                .setBackoffCriteria(androidx.work.BackoffPolicy.EXPONENTIAL,
                    30,java.util.concurrent.TimeUnit.SECONDS).build();
        androidx.work.WorkManager.getInstance(context).enqueueUniquePeriodicWork(
            WORK_NAME,androidx.work.ExistingPeriodicWorkPolicy.KEEP,work);
    }

    public static void enqueueNow(Context context){
        if(!isConnected(context))return;
        androidx.work.Constraints constraints=new androidx.work.Constraints.Builder()
            .setRequiredNetworkType(androidx.work.NetworkType.CONNECTED).build();
        androidx.work.OneTimeWorkRequest work=
            new androidx.work.OneTimeWorkRequest.Builder(CloudSyncWorker.class)
                .setConstraints(constraints)
                .setBackoffCriteria(androidx.work.BackoffPolicy.EXPONENTIAL,
                    30,java.util.concurrent.TimeUnit.SECONDS).build();
        androidx.work.WorkManager.getInstance(context).enqueueUniqueWork(
            "forma-cloud-sync-now",androidx.work.ExistingWorkPolicy.REPLACE,work);
    }

    public static Result sync(Context context,WorkoutDb db,SharedPreferences settings) throws Exception {
        JSONObject local=WorkoutBackup.exportData(db,settings);
        String localChecksum=checksum(local);
        JSONObject remote=downloadRemote(context);
        SharedPreferences state=prefs(context);
        long acknowledged=state.getLong("revision",0);
        String acknowledgedChecksum=state.getString("checksum","");
        if(remote==null){
            if(acknowledged>0){
                state.edit().putString("status","Konflikt — kopia w chmurze nie jest dostępna").apply();
                return new Result("conflict","Kopia zdalna zniknęła lub nie jest dostępna.",0,null);
            }
            return upload(context,local,localChecksum,0,false);
        }
        long remoteRevision=remote.optLong("revision",0);
        String remoteChecksum=remote.optString("checksum","");
        if(remoteRevision<acknowledged){
            state.edit().putString("status","Konflikt — starsza wersja kopii w chmurze").apply();
            return new Result("conflict","Wersja w chmurze ma niższy numer niż ostatnio potwierdzona.",remoteRevision,
                remote.optJSONObject("payload"));
        }
        if(remoteChecksum.equals(localChecksum)){
            acknowledge(context,remoteRevision,localChecksum);
            return new Result("synced","Dane są już aktualne.",remoteRevision,null);
        }
        if(remoteRevision==acknowledged){
            return upload(context,local,localChecksum,remoteRevision,false);
        }
        if(acknowledged==0 || !localChecksum.equals(acknowledgedChecksum)){
            state.edit().putString("status","Konflikt — zmiany na telefonie i w chmurze").apply();
            return new Result("conflict","Obie kopie zawierają niezależne zmiany.",remoteRevision,
                remote.optJSONObject("payload"));
        }
        state.edit().putString("status","Nowa kopia w chmurze — wymaga potwierdzenia").apply();
        return new Result("remote_newer","W chmurze jest nowsza kopia. Wybierz, co zrobić.",
            remoteRevision,remote.optJSONObject("payload"));
    }

    /** Explicit user choice: keep this phone's copy and replace the current cloud revision. */
    public static Result keepPhoneCopy(Context context,WorkoutDb db,SharedPreferences settings) throws Exception {
        JSONObject remote=downloadRemote(context);
        long revision=remote==null?0:remote.optLong("revision",0);
        JSONObject local=WorkoutBackup.exportData(db,settings);
        return upload(context,local,checksum(local),revision,true);
    }

    public static JSONObject downloadRemote(Context context) throws Exception {
        JSONObject session=validSession(context);
        JSONArray rows=requestArray("GET","/rest/v1/forma_cloud_backups?select=revision,schema_version,payload,checksum,device_id,updated_at&limit=1",null,
            session.getString("access_token"));
        if(rows.length()==0)return null;
        return rows.getJSONObject(0);
    }

    public static void acknowledgeRestored(Context context,JSONObject remote){
        if(remote==null)return;
        acknowledge(context,remote.optLong("revision",0),remote.optString("checksum",""));
    }

    private static Result upload(Context context,JSONObject payload,String checksum,long expectedRevision,boolean explicitKeepPhone) throws Exception {
        SharedPreferences state=prefs(context);
        if(expectedRevision==0 && state.getBoolean("first_upload_done",false) && !explicitKeepPhone){
            state.edit().putString("status","Konflikt — brak zdalnej kopii").apply();
            return new Result("conflict","Nie można automatycznie odtworzyć usuniętej kopii.",0,null);
        }
        // Keep a private local safety snapshot before the first network upload.
        java.io.File safety=new java.io.File(context.getFilesDir(),"forma-before-first-cloud-upload.json");
        if(!safety.exists()){
            try(java.io.FileOutputStream out=new java.io.FileOutputStream(safety)){
                out.write(payload.toString(2).getBytes(StandardCharsets.UTF_8));
                out.getFD().sync();
            }
        }
        JSONObject args=new JSONObject();
        args.put("expected_revision",expectedRevision);
        args.put("backup_payload",payload);
        args.put("backup_checksum",checksum);
        args.put("backup_device_id",deviceId(context));
        args.put("backup_schema_version",payload.optInt("schema",5));
        JSONObject response=request("POST","/rest/v1/rpc/forma_sync_backup",args,
            validSession(context).getString("access_token"));
        if(!"saved".equals(response.optString("status"))){
            state.edit().putString("status","Konflikt — kopia w chmurze zmieniła się w trakcie zapisu").apply();
            return new Result("conflict","Kopia zdalna została zmieniona. Niczego nie nadpisano.",
                response.optLong("revision",0),null);
        }
        long revision=response.optLong("revision",expectedRevision+1);
        state.edit().putBoolean("first_upload_done",true).apply();
        acknowledge(context,revision,checksum);
        return new Result("synced","Kopia zapisana w chmurze.",revision,null);
    }

    private static void acknowledge(Context context,long revision,String checksum){
        prefs(context).edit().putLong("revision",revision).putString("checksum",checksum)
            .putBoolean("first_upload_done",true).putLong("last_sync",System.currentTimeMillis())
            .putString("status","Zsynchronizowano").apply();
    }

    private static String deviceId(Context context){
        SharedPreferences p=prefs(context);
        String id=p.getString("device_id",null);
        if(id==null){id=UUID.randomUUID().toString();p.edit().putString("device_id",id).apply();}
        return id;
    }

    private static JSONObject validSession(Context context) throws Exception {
        JSONObject session=loadSession(context);
        if(session==null)throw new Exception("Najpierw sparuj to urządzenie z kontem FORMA.");
        long expires=session.optLong("expires_at",0);
        if(expires>System.currentTimeMillis()/1000L+90)return session;
        JSONObject body=new JSONObject();
        body.put("refresh_token",session.getString("refresh_token"));
        JSONObject refreshed=request("POST","/auth/v1/token?grant_type=refresh_token",body,null);
        refreshed.put("expires_at",System.currentTimeMillis()/1000L+refreshed.optLong("expires_in",3600));
        if(refreshed.optString("refresh_token").isEmpty())
            refreshed.put("refresh_token",session.getString("refresh_token"));
        if(refreshed.optJSONObject("user")==null){
            JSONObject user=new JSONObject();
            user.put("email",session.optString("email",""));
            user.put("id",session.optString("user_id",""));
            refreshed.put("user",user);
        }
        refreshed.put("email",session.optString("email",""));
        refreshed.put("user_id",session.optString("user_id",""));
        saveSession(context,refreshed);
        return refreshed;
    }

    private static void saveSession(Context context,JSONObject session) throws Exception {
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE,secretKey());
        byte[] iv=cipher.getIV();
        byte[] encrypted=cipher.doFinal(session.toString().getBytes(StandardCharsets.UTF_8));
        byte[] packed=new byte[iv.length+encrypted.length];
        System.arraycopy(iv,0,packed,0,iv.length);
        System.arraycopy(encrypted,0,packed,iv.length,encrypted.length);
        prefs(context).edit().putString(SESSION_KEY,Base64.encodeToString(packed,Base64.NO_WRAP)).apply();
    }

    private static JSONObject loadSession(Context context){
        String encoded=prefs(context).getString(SESSION_KEY,null);
        if(encoded==null)return null;
        try{
            byte[] packed=Base64.decode(encoded,Base64.NO_WRAP);
            byte[] iv=java.util.Arrays.copyOfRange(packed,0,12);
            byte[] encrypted=java.util.Arrays.copyOfRange(packed,12,packed.length);
            Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.DECRYPT_MODE,secretKey(),new GCMParameterSpec(128,iv));
            return new JSONObject(new String(cipher.doFinal(encrypted),StandardCharsets.UTF_8));
        }catch(Exception error){
            prefs(context).edit().remove(SESSION_KEY).putString("status","Sesja wygasła — połącz konto ponownie").apply();
            return null;
        }
    }

    private static SecretKey secretKey() throws Exception {
        KeyStore store=KeyStore.getInstance("AndroidKeyStore");store.load(null);
        if(store.containsAlias(KEY_ALIAS))return (SecretKey)store.getKey(KEY_ALIAS,null);
        KeyGenerator generator=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore");
        generator.init(new KeyGenParameterSpec.Builder(KEY_ALIAS,
            KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setRandomizedEncryptionRequired(true).build());
        return generator.generateKey();
    }

    private static String checksum(JSONObject payload) throws Exception {
        JSONObject stable=new JSONObject(payload.toString());
        stable.remove("exported_at"); // Export timestamps must not create fake revisions.
        return sha256(stable.toString());
    }

    private static String sha256(String value) throws Exception {
        byte[] digest=MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8));
        StringBuilder out=new StringBuilder(64);
        for(byte b:digest)out.append(String.format(java.util.Locale.ROOT,"%02x",b&0xff));
        return out.toString();
    }

    private static JSONObject request(String method,String path,JSONObject body,String accessToken) throws Exception {
        HttpURLConnection connection=open(method,path,body,accessToken);
        try{
            int code=connection.getResponseCode();
            String response=read(code>=400?connection.getErrorStream():connection.getInputStream());
            if(code<200||code>=300)throw new Exception(errorMessage(code,response));
            return response.isEmpty()?new JSONObject():new JSONObject(response);
        }finally{connection.disconnect();}
    }
    private static JSONArray requestArray(String method,String path,JSONObject body,String accessToken) throws Exception {
        HttpURLConnection connection=open(method,path,body,accessToken);
        try{
            int code=connection.getResponseCode();
            String response=read(code>=400?connection.getErrorStream():connection.getInputStream());
            if(code<200||code>=300)throw new Exception(errorMessage(code,response));
            return new JSONArray(response);
        }finally{connection.disconnect();}
    }
    private static HttpURLConnection open(String method,String path,JSONObject body,String accessToken) throws Exception {
        HttpURLConnection connection=(HttpURLConnection)new URL(BASE_URL+path).openConnection();
        connection.setRequestMethod(method);connection.setConnectTimeout(15000);connection.setReadTimeout(25000);
        connection.setRequestProperty("apikey",PUBLISHABLE_KEY);
        connection.setRequestProperty("Accept","application/json");
        if(accessToken!=null)connection.setRequestProperty("Authorization","Bearer "+accessToken);
        if(body!=null){
            connection.setDoOutput(true);connection.setRequestProperty("Content-Type","application/json");
            byte[] bytes=body.toString().getBytes(StandardCharsets.UTF_8);
            connection.setFixedLengthStreamingMode(bytes.length);
            try(OutputStream out=connection.getOutputStream()){out.write(bytes);}
        }
        return connection;
    }
    private static String read(InputStream input) throws Exception {
        if(input==null)return "";
        try(InputStream in=input;ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] buffer=new byte[8192];int count;
            while((count=in.read(buffer))!=-1){
                if(out.size()+count>17_000_000)throw new Exception("Odpowiedź kopii przekracza limit 17 MB.");
                out.write(buffer,0,count);
            }
            return out.toString(StandardCharsets.UTF_8.name());
        }
    }
    private static String errorMessage(int code,String response){
        try{
            JSONObject error=new JSONObject(response);
            String message=error.optString("msg",error.optString("message",error.optString("error_description","")));
            if(message.isEmpty())message=error.optString("error","");
            return "Supabase HTTP "+code+(message.isEmpty()?".":": "+message);
        }catch(Exception ignored){return "Supabase HTTP "+code+".";}
    }
}
