package com.peter.probe;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationManager;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.os.Bundle;
import android.util.Log;
import android.webkit.ValueCallback;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import com.google.android.gms.auth.api.signin.GoogleSignIn;
import com.google.android.gms.auth.api.signin.GoogleSignInAccount;
import com.google.android.gms.auth.api.signin.GoogleSignInOptions;
import com.google.android.gms.common.ConnectionResult;
import com.google.android.gms.common.GoogleApiAvailability;
import com.google.android.gms.location.FusedLocationProviderClient;
import com.google.android.gms.location.LocationServices;
import com.google.android.gms.maps.MapView;
import com.google.android.gms.maps.MapsInitializer;
import com.google.android.gms.tasks.OnCompleteListener;
import com.google.android.gms.tasks.Task;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;

public class MainActivity extends Activity {
    private TextView tv;
    private final StringBuilder sb = new StringBuilder();
    private MapView mapView;

    private void out(final String s) {
        Log.i("PeterProbe", s);
        runOnUiThread(new Runnable() { public void run() {
            sb.append(s).append("\n"); tv.setText(sb.toString());
        }});
    }
    private String safe(String name, Probe p) {
        try { return name + "=" + p.run(); }
        catch (Throwable t) { return name + "=ERR:" + t.getClass().getSimpleName() + ":" + t.getMessage(); }
    }
    interface Probe { Object run() throws Exception; }

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        tv = new TextView(this); tv.setTextSize(13);
        ScrollView sv = new ScrollView(this); sv.addView(tv);
        root.addView(sv, new LinearLayout.LayoutParams(-1, 0, 1f));
        final WebView wv = new WebView(this);
        root.addView(wv, new LinearLayout.LayoutParams(-1, 600));
        try {
            mapView = new MapView(this);
            root.addView(mapView, new LinearLayout.LayoutParams(-1, 300));
        } catch (Throwable t) { out("mapview-create=ERR:" + t); }
        setContentView(root);

        out(safe("gms-availability", new Probe() { public Object run() {
            int r = GoogleApiAvailability.getInstance().isGooglePlayServicesAvailable(MainActivity.this);
            return r + "(" + (r == ConnectionResult.SUCCESS ? "SUCCESS" : "code") + ")";
        }}));
        out(safe("perm-fine-before", new Probe() { public Object run() {
            return checkSelfPermission("android.permission.ACCESS_FINE_LOCATION");
        }}));
        try { requestPermissions(new String[]{"android.permission.ACCESS_FINE_LOCATION"}, 7);
              out("perm-request=sent"); } catch (Throwable t) { out("perm-request=ERR:" + t); }

        out(safe("fused-client", new Probe() { public Object run() {
            LocationServices.getFusedLocationProviderClient(MainActivity.this);
            return "created";
        }}));
        // fused-last only after permission is actually granted: calling it
        // before the grant result lands gave SecurityException (2026-12-27).
        if (checkSelfPermission("android.permission.ACCESS_FINE_LOCATION")
                == PackageManager.PERMISSION_GRANTED) probeFused("initial");
        else out("fused-last=deferred-until-grant");
        out(safe("location-manager", new Probe() { public Object run() {
            LocationManager lm = (LocationManager) getSystemService(LOCATION_SERVICE);
            return "providers=" + lm.getProviders(true) + " lastGps=" + lm.getLastKnownLocation(LocationManager.GPS_PROVIDER);
        }}));
        out(safe("maps-init", new Probe() { public Object run() {
            MapsInitializer.initialize(MainActivity.this);
            if (mapView != null) {
                mapView.onCreate(null);
                mapView.getMapAsync(new com.google.android.gms.maps.OnMapReadyCallback() {
                    public void onMapReady(com.google.android.gms.maps.GoogleMap m) {
                        out("map-ready=" + (m != null) + " type=" + (m == null ? -1 : m.getMapType()));
                    }});
            }
            return "ok";
        }}));
        out(safe("signin", new Probe() { public Object run() {
            GoogleSignInAccount a = GoogleSignIn.getLastSignedInAccount(MainActivity.this);
            Object client = GoogleSignIn.getClient(MainActivity.this,
                new GoogleSignInOptions.Builder(GoogleSignInOptions.DEFAULT_SIGN_IN).requestEmail().build());
            return "account=" + a + " client=" + (client != null);
        }}));
        out(safe("network", new Probe() { public Object run() {
            ConnectivityManager cm = (ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);
            Network n = cm.getActiveNetwork();
            NetworkCapabilities cap = n == null ? null : cm.getNetworkCapabilities(n);
            return "active=" + n + " caps=" + cap;
        }}));
        out(safe("webview", new Probe() { public Object run() {
            wv.getSettings().setJavaScriptEnabled(true);
            // Tap-verifiable page (2026-12-27): big button -> JS bridge log
            // "webtap=ok" + DOM text WEBTAP-OK, so apksim control tap can be
            // asserted via log/nodes/screenshot, not just page-finished.
            wv.addJavascriptInterface(new Object() {
                @android.webkit.JavascriptInterface public void tap() { out("webtap=ok"); }
            }, "PeterBridge");
            wv.setWebViewClient(new WebViewClient() {
                private boolean remoteStarted = false;
                @Override public void onPageFinished(WebView v, String url) {
                    out("webview-finished=" + url);
                    v.evaluateJavascript("1+2", new ValueCallback<String>() {
                        public void onReceiveValue(String r) { out("webview-js=" + r); }});
                    if (url != null && url.contains("example.com")) {
                        // Remote-page proof: real DOM title + body text slice,
                        // not just page-finished (2026-12-28 apksim sample).
                        v.evaluateJavascript(
                            "document.title+'|'+document.body.innerText.slice(0,80)",
                            new ValueCallback<String>() {
                                public void onReceiveValue(String r) {
                                    out("webview-remote=" + r);
                                }});
                    } else if (!remoteStarted) {
                        // Local tap page first (assertable), then remote page
                        // 6s later so interact scripts can tap before nav.
                        remoteStarted = true;
                        v.postDelayed(new Runnable() { public void run() {
                            out("webview-proxy=" + tryWebViewProxy());
                            out("webview-remote-start=https://example.com/");
                            wv.loadUrl("https://example.com/");
                        }}, 6000);
                    }
                }
                @Override public void onReceivedError(WebView v, android.webkit.WebResourceRequest req,
                        android.webkit.WebResourceError e) {
                    out("webview-error=" + e.getErrorCode() + ":" + e.getDescription());
                }
                // Remote page via app-level fetch (2026-12-28): WebView's
                // native stack ignores Java proxy props/*_proxy env and
                // androidx.webkit ProxyController is absent under apksim,
                // so its direct load hits the host intercept banner
                // (ERR_SSL_PROTOCOL_ERROR). Java HTTPS through the
                // loopback relay is 200, so intercept the remote URL,
                // fetch it in Java, and hand the bytes to WebView to
                // render. Proves remote-content rendering; the native
                // WebView network stack remains a documented boundary.
                @Override public android.webkit.WebResourceResponse shouldInterceptRequest(
                        WebView v, android.webkit.WebResourceRequest req) {
                    String u = req.getUrl().toString();
                    if (!u.startsWith("https://example.com")) return null;
                    try {
                        HttpURLConnection c = (HttpURLConnection) new URL(u).openConnection();
                        c.setConnectTimeout(10000); c.setReadTimeout(10000);
                        int code = c.getResponseCode();
                        out("webview-intercept=" + code + " " + u);
                        if (code != 200) return null;
                        return new android.webkit.WebResourceResponse(
                            "text/html", "utf-8", c.getInputStream());
                    } catch (Throwable t) {
                        out("webview-intercept=ERR:" + t.getClass().getSimpleName()
                            + ":" + t.getMessage());
                        return null;
                    }
                }});
            wv.loadDataWithBaseURL(null, "<html><body style='margin:0'>"
                + "<h1 id='t'>PeterProbeWeb</h1>"
                + "<button style='width:100%;height:220px;font-size:48px' "
                + "onclick=\"document.getElementById('t').textContent='WEBTAP-OK';"
                + "document.body.style.background='#2e7d32';PeterBridge.tap()\">WEBTAP</button>"
                + "</body></html>", "text/html", "utf-8", null);
            return "loaded-data";
        }}));
        new Thread(new Runnable() { public void run() {
            // Split DNS / plain HTTP / HTTPS so an SSL failure is attributable:
            // 2026-12-27 HTTPS gave SSLException:Unsupported SSL message, then
            // RuntimeException:NoSuchElementException after proxy-prop injection.
            // Log proxy plumbing (types/ports only, no hostnames) + stack frames
            // so the intercept point (simulator NetworkGate vs OkHttp route
            // selection vs egress proxy) is identifiable from one run.
            try { out("dns=" + java.net.InetAddress.getByName("example.com").getHostAddress()); }
            catch (Throwable t) { out("dns=ERR:" + t.getClass().getSimpleName() + ":" + t.getMessage()); }
            out("proxy-props=" + proxyProps());
            out("proxy-selector=" + proxySelector());
            probeUrl("http", "http://example.com/", null);
            probeUrl("https", "https://example.com/", null);
            probeUrl("https-noproxy", "https://example.com/", java.net.Proxy.NO_PROXY);
            java.net.Proxy explicit = explicitProxy();
            if (explicit != null) probeUrl("https-explicit", "https://example.com/", explicit);
            else out("https-explicit=skip(no https.proxyHost prop)");
        }}).start();
        out("probe-done-sync");
    }
    // Android WebView does not follow Java proxy props or *_proxy env
    // (2026-12-28 apksim: remote load went direct, ERR_SSL_PROTOCOL_ERROR
    // from the host intercept banner). Try androidx.webkit ProxyController
    // reflectively (not a compile dep) pointing at the same proxy the JVM
    // uses (loopback relay under apksim); report outcome, never crash.
    private String tryWebViewProxy() {
        String host = System.getProperty("https.proxyHost");
        String port = System.getProperty("https.proxyPort");
        if (host == null || port == null) return "skip(no proxy props)";
        try {
            Class<?> pc = Class.forName("androidx.webkit.ProxyController");
            Class<?> cfgCls = Class.forName("androidx.webkit.ProxyConfig");
            Class<?> builderCls = Class.forName("androidx.webkit.ProxyConfig$Builder");
            Object builder = builderCls.getDeclaredConstructor().newInstance();
            builderCls.getMethod("addProxyRule", String.class)
                .invoke(builder, host + ":" + port);
            Object cfg = builderCls.getMethod("build").invoke(builder);
            Object controller = pc.getMethod("getInstance").invoke(null);
            java.lang.reflect.Method set = null;
            for (java.lang.reflect.Method m : pc.getMethods())
                if (m.getName().equals("setProxyOverride")) set = m;
            if (set == null) return "no-setProxyOverride";
            Class<?>[] pt = set.getParameterTypes();
            Object[] args = new Object[pt.length];
            args[0] = cfg;
            for (int i = 1; i < pt.length; i++)
                args[i] = pt[i].isAssignableFrom(java.util.concurrent.Executors.class)
                    ? null : (pt[i].getName().contains("Executor")
                        ? java.util.concurrent.Executors.newSingleThreadExecutor()
                        : null);
            set.invoke(controller, args);
            return "setProxyOverride-ok:" + (isLoopback(host) ? "loopback" : "remote")
                + ":" + port;
        } catch (Throwable t) {
            Throwable c = t instanceof java.lang.reflect.InvocationTargetException
                ? ((java.lang.reflect.InvocationTargetException) t).getTargetException() : t;
            return "ERR:" + c.getClass().getSimpleName() + ":" + c.getMessage();
        }
    }
    private String proxyProps() {
        StringBuilder b = new StringBuilder();
        for (String k : new String[]{"https.proxyHost", "http.proxyHost", "socksProxyHost"}) {
            String v = System.getProperty(k);
            String port = System.getProperty(k.replace("Host", "Port"));
            b.append(k).append("=")
             .append(v == null ? "null" : (isLoopback(v) ? "loopback" : "set"))
             .append(":").append(port).append(" ");
        }
        return b.toString().trim();
    }
    private boolean isLoopback(String host) {
        return "127.0.0.1".equals(host) || "localhost".equals(host) || "::1".equals(host);
    }
    private String proxySelector() {
        try {
            java.net.ProxySelector sel = java.net.ProxySelector.getDefault();
            java.util.List<java.net.Proxy> list =
                sel.select(new java.net.URI("https://example.com/"));
            StringBuilder b = new StringBuilder(sel.getClass().getName())
                .append(" select=").append(list == null ? "null" : list.size());
            if (list != null) for (java.net.Proxy p : list) {
                b.append(" [").append(p.type());
                if (p.address() instanceof java.net.InetSocketAddress) {
                    java.net.InetSocketAddress a = (java.net.InetSocketAddress) p.address();
                    b.append(" ").append(isLoopback(a.getHostString()) ? "loopback" : "remote")
                     .append(":").append(a.getPort());
                }
                b.append("]");
            }
            return b.toString();
        } catch (Throwable t) {
            return "ERR:" + t.getClass().getSimpleName() + ":" + t.getMessage();
        }
    }
    private java.net.Proxy explicitProxy() {
        String host = System.getProperty("https.proxyHost");
        String port = System.getProperty("https.proxyPort");
        if (host == null || port == null) return null;
        try {
            return new java.net.Proxy(java.net.Proxy.Type.HTTP,
                new java.net.InetSocketAddress(host, Integer.parseInt(port)));
        } catch (Throwable t) { return null; }
    }
    private void probeUrl(String tag, String u, java.net.Proxy proxy) {
        try {
            HttpURLConnection c = (HttpURLConnection) (proxy == null
                ? new URL(u).openConnection() : new URL(u).openConnection(proxy));
            c.setConnectTimeout(8000); c.setReadTimeout(8000);
            c.setInstanceFollowRedirects(false);
            int code = c.getResponseCode();
            out(tag + "=" + code + " loc=" + c.getHeaderField("Location"));
        } catch (Throwable t) {
            out(tag + "=ERR:" + t.getClass().getSimpleName() + ":" + t.getMessage());
            Throwable cur = t;
            for (int depth = 0; cur != null && depth < 3; depth++, cur = cur.getCause()) {
                StringBuilder b = new StringBuilder(tag + "-stack" + depth + "="
                    + cur.getClass().getName());
                StackTraceElement[] st = cur.getStackTrace();
                for (int i = 0; i < Math.min(st.length, 10); i++)
                    b.append(" <- ").append(st[i].getClassName())
                     .append(".").append(st[i].getMethodName());
                out(b.toString());
            }
        }
    }
    private void probeFused(final String when) {
        out(safe("fused-last-call-" + when, new Probe() { public Object run() {
            FusedLocationProviderClient c =
                LocationServices.getFusedLocationProviderClient(MainActivity.this);
            c.getLastLocation().addOnCompleteListener(new OnCompleteListener<Location>() {
                public void onComplete(Task<Location> t) {
                    out("fused-last-" + when + "=" + (t.isSuccessful()
                        ? String.valueOf(t.getResult()) : "FAIL:" + t.getException()));
                }});
            return "sent";
        }}));
    }
    @Override public void onRequestPermissionsResult(int req, String[] perms, int[] res) {
        boolean granted = res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED;
        out("perm-result=" + (res.length > 0 ? res[0] : -99) + " granted=" + granted);
        if (granted) probeFused("after-grant");
    }
    @Override protected void onResume() { super.onResume(); if (mapView != null) try { mapView.onResume(); } catch (Throwable ignored) {} }
    @Override protected void onPause() { if (mapView != null) try { mapView.onPause(); } catch (Throwable ignored) {} super.onPause(); }
}
