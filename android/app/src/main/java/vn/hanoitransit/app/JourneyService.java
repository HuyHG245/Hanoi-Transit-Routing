package vn.hanoitransit.app;

import android.app.*;
import android.content.*;
import android.content.pm.ServiceInfo;
import android.location.*;
import android.os.*;
import org.json.*;
import java.util.*;

/** Local-only, one explicitly boarded leg. No raw GPS uploaded, no restart after process kill. */
public class JourneyService extends Service implements LocationListener {
    public static volatile boolean active=false;
    public static volatile String message="Chưa bật theo dõi nền.";
    private static final String CHANNEL="journey", ALERTS="stop-alerts";
    private double[] lat,lon,seconds;
    private String target;
    private int progress;
    private final Set<String> alerts=new HashSet<>();
    private LocationManager manager;
    private Location last;
    private long started;
    private final Handler timer=new Handler(Looper.getMainLooper());
    private final Runnable expiry=()->stopSelf();
    public static JSONObject validate(String raw)throws JSONException{
        JSONObject j=new JSONObject(raw);JSONArray p=j.getJSONArray("points"),t=j.getJSONArray("seconds");
        if(p.length()<2||p.length()>500||t.length()!=p.length()-1||j.getString("target").length()>300||j.getInt("progress")<0||j.getInt("progress")>=p.length())throw new JSONException("Invalid leg");
        for(int i=0;i<p.length();i++){JSONObject q=p.getJSONObject(i);double a=q.getDouble("lat"),b=q.getDouble("lon");if(!Double.isFinite(a)||!Double.isFinite(b)||Math.abs(a)>90||Math.abs(b)>180)throw new JSONException("Invalid coordinates");}
        for(int i=0;i<t.length();i++){double x=t.getDouble(i);if(!Double.isFinite(x)||x<=0||x>21600)throw new JSONException("Invalid duration");}return j;
    }
    @Override public void onCreate(){super.onCreate();NotificationManager n=getSystemService(NotificationManager.class);n.createNotificationChannel(new NotificationChannel(CHANNEL,"Theo dõi hành trình",NotificationManager.IMPORTANCE_LOW));n.createNotificationChannel(new NotificationChannel(ALERTS,"Nhắc xuống xe",NotificationManager.IMPORTANCE_HIGH));}
    private Notification notification(String title,String body,boolean ongoing){PendingIntent open=PendingIntent.getActivity(this,1,new Intent(this,MainActivity.class),PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);PendingIntent stop=PendingIntent.getService(this,2,new Intent(this,JourneyService.class).setAction("stop"),PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);Notification.Builder b=new Notification.Builder(this,ongoing?CHANNEL:ALERTS).setSmallIcon(R.drawable.transit).setContentTitle(title).setContentText(body).setStyle(new Notification.BigTextStyle().bigText(body)).setContentIntent(open).setOngoing(ongoing).setOnlyAlertOnce(ongoing);if(ongoing)b.addAction(new Notification.Action.Builder(null,"Dừng",stop).build());return b.build();}
    @Override public int onStartCommand(Intent intent,int flags,int id){
        if(intent==null||"stop".equals(intent.getAction())){stopSelf();return START_NOT_STICKY;}
        try{JSONObject j=validate(intent.getStringExtra("leg"));JSONArray p=j.getJSONArray("points"),t=j.getJSONArray("seconds");lat=new double[p.length()];lon=new double[p.length()];seconds=new double[t.length()];for(int i=0;i<p.length();i++){lat[i]=p.getJSONObject(i).getDouble("lat");lon[i]=p.getJSONObject(i).getDouble("lon");}for(int i=0;i<t.length();i++)seconds[i]=t.getDouble(i);target=j.getString("target");progress=j.getInt("progress");alerts.clear();JSONArray a=j.optJSONArray("alerts");if(a!=null)for(int i=0;i<a.length();i++)alerts.add(a.getString(i));last=null;started=SystemClock.elapsedRealtime();timer.removeCallbacks(expiry);timer.postDelayed(expiry,21600000);
            Notification n=notification("Đang theo dõi hành trình","Chờ GPS chính xác · xuống tại "+target,true);if(Build.VERSION.SDK_INT>=29)startForeground(101,n,ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION);else startForeground(101,n);manager=getSystemService(LocationManager.class);manager.removeUpdates(this);boolean enabled=false;for(String provider:new String[]{LocationManager.GPS_PROVIDER,LocationManager.NETWORK_PROVIDER})try{if(manager.isProviderEnabled(provider)){manager.requestLocationUpdates(provider,5000,5,this,Looper.getMainLooper());enabled=true;}}catch(Exception ignored){}if(!enabled)throw new IllegalStateException("GPS disabled");active=true;message="Đang theo dõi nền đến "+target+" (ETA mô hình tại lúc bật).";
        }catch(Exception e){message="Không thể chạy GPS nền. Kiểm tra quyền và dịch vụ vị trí.";stopSelf();}return START_NOT_STICKY;
    }
    private static double metres(double a,double b,double c,double d){float[] out=new float[1];Location.distanceBetween(a,b,c,d,out);return out[0];}
    @Override public void onLocationChanged(Location f){if(!active)return;if(SystemClock.elapsedRealtime()-started>21600000){stopSelf();return;}long age=SystemClock.elapsedRealtimeNanos()-f.getElapsedRealtimeNanos();if(age<0||age>30000000000L||!f.hasAccuracy()||f.getAccuracy()>100||f.getAccuracy()<0)return;
        if(last!=null){double elapsed=(f.getElapsedRealtimeNanos()-last.getElapsedRealtimeNanos())/1e9;if(elapsed<0||f.distanceTo(last)>45*elapsed+f.getAccuracy()+last.getAccuracy()+30)return;}last=new Location(f);
        int best=-1;double distance=Double.POSITIVE_INFINITY;for(int i=progress;i<Math.min(lat.length,progress+5);i++){double d=metres(f.getLatitude(),f.getLongitude(),lat[i],lon[i]);if(d<distance){distance=d;best=i;}}double fraction=0;
        if(best>=0&&distance<=Math.max(85,f.getAccuracy()+30))progress=best;else{best=-1;distance=Double.POSITIVE_INFINITY;double scale=111195,ls=scale*Math.cos(Math.toRadians(f.getLatitude()));for(int i=progress;i<Math.min(lat.length-1,progress+4);i++){double x=(lon[i]-f.getLongitude())*ls,y=(lat[i]-f.getLatitude())*scale,dx=(lon[i+1]-lon[i])*ls,dy=(lat[i+1]-lat[i])*scale,den=dx*dx+dy*dy;if(den==0)continue;double q=Math.max(0,Math.min(1,-(x*dx+y*dy)/den)),d=Math.hypot(x+q*dx,y+q*dy);if(d<distance){distance=d;best=i;fraction=q;}}if(best<0||distance>Math.max(85,f.getAccuracy()+30))return;progress=best;}
        double remaining=0;for(int i=progress;i<seconds.length;i++)remaining+=seconds[i];if(progress<seconds.length)remaining-=fraction*seconds[progress];int min=(int)Math.ceil(Math.max(0,remaining)/60);double end=metres(f.getLatitude(),f.getLongitude(),lat[lat.length-1],lon[lon.length-1]);String threshold=progress==lat.length-1&&end+f.getAccuracy()<=100?"near":min>0&&min<=5?"5":min>0&&min<=10?"10":null;
        message="Đang theo dõi nền · còn khoảng "+min+" phút tới "+target+" (mô hình).";NotificationManager nm=getSystemService(NotificationManager.class);nm.notify(101,notification("Hanoi Transit · GPS đang chạy",message,true));
        if(threshold!=null&&alerts.add(threshold)){if(!threshold.equals("10"))alerts.add("10");if(threshold.equals("near"))alerts.add("5");nm.notify(102,notification("Chuẩn bị xuống xe",threshold.equals("near")?"Đã gần "+target+". Kiểm tra trạm trước khi xuống.":"Còn khoảng "+min+" phút tới "+target+". Hãy thu xếp đồ đạc cá nhân.",false));}
        if("near".equals(threshold))stopSelf();
    }
    @Override public void onProviderDisabled(String provider){message="GPS có thể đã bị tắt; kiểm tra vị trí.";}
    @Override public void onProviderEnabled(String provider){}
    @Override public void onStatusChanged(String provider,int status,Bundle extras){}
    @Override public void onDestroy(){timer.removeCallbacks(expiry);if(manager!=null)manager.removeUpdates(this);active=false;if(!message.startsWith("Không thể"))message="Đã dừng theo dõi nền.";stopForeground(STOP_FOREGROUND_REMOVE);super.onDestroy();}
    @Override public IBinder onBind(Intent intent){return null;}
}
