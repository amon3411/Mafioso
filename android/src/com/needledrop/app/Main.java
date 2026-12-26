package com.needledrop.app;
import android.app.Activity;import android.os.Bundle;import android.webkit.*;import android.content.Intent;import android.net.Uri;
import android.Manifest;import android.content.pm.PackageManager;import android.os.Build;
public class Main extends Activity{
 static final String HOME="http://192.168.1.104/local/mafioso/index.html?app=1";
 static final int CAM_REQ=1742;
 WebView w;
 PermissionRequest camReq;
 String[] camRes;
 @Override protected void onCreate(Bundle b){super.onCreate(b);
  w=new WebView(this);WebSettings s=w.getSettings();
  s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setMediaPlaybackRequiresUserGesture(false);
  s.setCacheMode(WebSettings.LOAD_NO_CACHE);
  w.setWebChromeClient(new WebChromeClient(){
   @Override public void onPermissionRequest(final PermissionRequest request){
    runOnUiThread(new Runnable(){public void run(){handlePerm(request);}});
   }
  });
  w.setWebViewClient(new WebViewClient(){
   @Override public boolean shouldOverrideUrlLoading(WebView v,String u){
    if(u.startsWith("http://192.168.1.104"))return false;
    startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(u)));return true;}
   @Override public void onReceivedError(WebView v,int c,String d,String u){
    v.loadData("<body style='background:#141018;color:#f6f1f8;font:16px sans-serif;padding:32px'><h2>Can't reach your music</h2><p>Mafioso needs your home Wi-Fi (or Tailscale). Connect, then tap below.</p><p><a style='color:#ffb454' href='"+HOME+"'>Try again</a></p>","text/html",null);}
  });
  setContentView(w);if(b!=null)w.restoreState(b);else w.loadUrl(HOME);}
 void handlePerm(PermissionRequest request){
  String origin=request.getOrigin()==null?"":request.getOrigin().toString();
  boolean trusted=origin.startsWith("http://192.168.1.104/")||origin.startsWith("https://192.168.1.104/");
  if(!trusted){request.deny();return;}
  boolean wantsCam=false;
  for(String r:request.getResources())if(PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(r)){wantsCam=true;break;}
  if(!wantsCam){request.deny();return;}
  camReq=request;camRes=request.getResources();
  if(Build.VERSION.SDK_INT>=23&&checkSelfPermission(Manifest.permission.CAMERA)!=PackageManager.PERMISSION_GRANTED){
   requestPermissions(new String[]{Manifest.permission.CAMERA},CAM_REQ);
  }else{
   grantCam();
  }
 }
 void grantCam(){if(camReq!=null){try{camReq.grant(camRes);}catch(Exception e){}camReq=null;camRes=null;}}
 void denyCam(){if(camReq!=null){try{camReq.deny();}catch(Exception e){}camReq=null;camRes=null;}}
 @Override public void onRequestPermissionsResult(int code,String[] perms,int[] res){
  if(code==CAM_REQ){
   if(res.length>0&&res[0]==PackageManager.PERMISSION_GRANTED)grantCam();else denyCam();
  }else super.onRequestPermissionsResult(code,perms,res);
 }
 @Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);w.saveState(b);}
 @Override public void onBackPressed(){if(w.canGoBack())w.goBack();else moveTaskToBack(true);}
}
