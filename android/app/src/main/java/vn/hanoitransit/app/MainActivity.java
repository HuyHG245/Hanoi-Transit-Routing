package vn.hanoitransit.app;

import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.*;
import android.provider.Settings;
import android.webkit.*;
import android.widget.*;
import android.view.*;
import androidx.webkit.*;
import org.json.JSONObject;
import java.util.Collections;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

/** Standalone local Python engine. Native messages remain main-frame/origin scoped. */
public class MainActivity extends Activity {
    private WebView web;
    private String origin;
    private String sessionToken;
    private boolean destroyed;
    private GeolocationPermissions.Callback geoCallback;
    private String geoOrigin;
    private boolean visible;
    private JavaScriptReplyProxy reply;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private String pendingLeg;
    private final Runnable poll = new Runnable(){ public void run(){ status(); if(visible)handler.postDelayed(this,2000); }};
    static String cleanOrigin(String raw){
        try { Uri u=Uri.parse(raw.trim()); if(!"http".equals(u.getScheme())||!"127.0.0.1".equals(u.getHost())||u.getPort()!=17654||u.getUserInfo()!=null||u.getQuery()!=null||u.getFragment()!=null||!(u.getPath()==null||u.getPath().isEmpty()||u.getPath().equals("/")))return null;
            return "http://127.0.0.1:17654";
        }catch(Exception e){return null;}
    }
    private boolean trusted(String url){try{Uri u=Uri.parse(url);return origin!=null&&origin.equals(cleanOrigin(u.getScheme()+"://"+u.getEncodedAuthority()));}catch(Exception e){return false;}}
    @Override public void onCreate(Bundle state){super.onCreate(state);startLocal();}
    private void startLocal(){
        TextView loading=new TextView(this);loading.setGravity(Gravity.CENTER);loading.setText("Đang khởi động dữ liệu giao thông…");setContentView(loading);
        new Thread(()->{try{
            synchronized(Python.class){if(!Python.isStarted())Python.start(new AndroidPlatform(getApplicationContext()));}
            JSONObject info=new JSONObject(Python.getInstance().getModule("backend_android").callAttr("start").toString());
            String local=cleanOrigin(info.getString("origin")),token=info.getString("token");if(local==null||token.isEmpty())throw new IllegalStateException();
            runOnUiThread(()->{if(destroyed||isFinishing())return;origin=local;sessionToken=token;open();});
        }catch(Exception e){android.util.Log.e("HanoiTransit","Local engine initialization failed",e);runOnUiThread(()->{if(destroyed||isFinishing())return;new AlertDialog.Builder(this).setTitle("Không khởi động được dữ liệu").setMessage("Thử lại hoặc kiểm tra Logcat trong Android Studio.").setPositiveButton("Thử lại",(d,b)->startLocal()).setNegativeButton("Thoát",(d,b)->finish()).show();});}}).start();
    }
    private boolean locationGranted(){return checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION)==PackageManager.PERMISSION_GRANTED||checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION)==PackageManager.PERMISSION_GRANTED;}
    private boolean notificationsGranted(){return Build.VERSION.SDK_INT<33||checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)==PackageManager.PERMISSION_GRANTED;}
    private void open(){
        if(web!=null){web.destroy();reply=null;}LinearLayout layout=new LinearLayout(this);layout.setOrientation(LinearLayout.VERTICAL);layout.setBackgroundColor(0xfff2f6f4);
        // Native status/settings bar; pad system insets on Android 15 edge-to-edge.
        layout.setOnApplyWindowInsetsListener((v,i)->{if(Build.VERSION.SDK_INT>=30){android.graphics.Insets a=i.getInsets(WindowInsets.Type.systemBars());v.setPadding(a.left,a.top,a.right,a.bottom);}return i;});
        web=new WebView(this);CookieManager.getInstance().setAcceptCookie(true);layout.addView(web,new LinearLayout.LayoutParams(-1,0,1));setContentView(layout);
        WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setGeolocationEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);s.setSupportMultipleWindows(false);
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){if(!r.isForMainFrame())return false;return !trusted(r.getUrl().toString());}
            @Override public void onReceivedHttpAuthRequest(WebView w,HttpAuthHandler h,String host,String realm){h.cancel();}
        });
        web.setWebChromeClient(new WebChromeClient(){
            @Override public void onGeolocationPermissionsShowPrompt(String o,GeolocationPermissions.Callback c){if(!trusted(o)){c.invoke(o,false,false);return;}if(locationGranted()){c.invoke(o,true,false);return;}if(geoCallback!=null)geoCallback.invoke(geoOrigin,false,false);geoOrigin=o;geoCallback=c;requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION,Manifest.permission.ACCESS_COARSE_LOCATION},10);}
            @Override public void onGeolocationPermissionsHidePrompt(){if(geoCallback!=null){geoCallback.invoke(geoOrigin,false,false);geoCallback=null;}}
        });
        if(WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER))WebViewCompat.addWebMessageListener(web,"HanoiNative",Collections.singleton(origin),(v,msg,source,main,proxy)->{
            if(!main||!trusted(source.toString())||!trusted(v.getUrl()))return;reply=proxy;try{String raw=msg.getData();if(raw==null||raw.length()>200000)return;JSONObject data=new JSONObject(raw);String action=data.optString("action");if(action.equals("status")){status();return;}if(action.equals("stop")){stopService(new Intent(this,JourneyService.class));send(false,"Đã yêu cầu dừng theo dõi nền.");return;}if(!visible||!action.equals("start"))return;String leg=data.getJSONObject("leg").toString();JourneyService.validate(leg);new AlertDialog.Builder(this).setTitle("Theo dõi khi khóa màn hình?").setMessage("GPS sẽ tiếp tục chạy trên chặng đã chọn, kèm thông báo thường trực. Chỉ xử lý trên thiết bị. Có thể dừng bất kỳ lúc nào.").setPositiveButton("Bắt đầu",(d,b)->{pendingLeg=leg;requestServicePermissions();}).setNegativeButton("Hủy",(d,b)->send(false,"Đã hủy.")).show();}catch(Exception e){send(false,"Không thể bắt đầu theo dõi nền.");}
        });
        web.loadUrl(origin+"/",Collections.singletonMap("X-HTR-Session",sessionToken));
    }
    private void requestServicePermissions(){if(!locationGranted()){requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION,Manifest.permission.ACCESS_COARSE_LOCATION},11);return;}if(!notificationsGranted()){if(Build.VERSION.SDK_INT>=33)requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},12);return;}launchService();}
    private void launchService(){if(pendingLeg==null||!locationGranted()||!notificationsGranted()){pendingLeg=null;send(false,"Cần quyền GPS, thông báo và mở ứng dụng.");return;}if(!visible)return;try{startForegroundService(new Intent(this,JourneyService.class).putExtra("leg",pendingLeg));send(true,"Đang khởi động theo dõi nền…");}catch(Exception e){send(false,"Không khởi động được dịch vụ GPS.");}pendingLeg=null;}
    @Override public void onRequestPermissionsResult(int req,String[] perms,int[] result){super.onRequestPermissionsResult(req,perms,result);if(req==10&&geoCallback!=null){geoCallback.invoke(geoOrigin,locationGranted(),false);geoCallback=null;}if(req==11){if(locationGranted())requestServicePermissions();else{pendingLeg=null;send(false,"Chưa cấp quyền vị trí.");}}if(req==12)launchService();}
    private void status(){send(JourneyService.active,JourneyService.message);}
    private void send(boolean active,String message){if(reply==null)return;try{reply.postMessage(new JSONObject().put("active",active).put("message",message).toString());}catch(Exception ignored){}}
    @Override protected void onResume(){super.onResume();visible=true;if(pendingLeg!=null&&locationGranted()&&notificationsGranted())launchService();handler.removeCallbacks(poll);handler.post(poll);}
    @Override protected void onPause(){visible=false;handler.removeCallbacks(poll);super.onPause();}
    @Override protected void onDestroy(){destroyed=true;handler.removeCallbacks(poll);if(web!=null)web.destroy();super.onDestroy();}
}
