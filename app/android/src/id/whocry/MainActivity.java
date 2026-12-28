package id.whocry;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.GeolocationPermissions;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.window.OnBackInvokedDispatcher;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.Scanner;

/** Satu layar berisi halaman aplikasi. Halamannya tersimpan di dalam aplikasi; internet hanya dipakai untuk data cuaca. */
public class MainActivity extends Activity {
    /** Alamat yang disediakan Google untuk berkas di dalam aplikasi. Dianggap HTTPS, sehingga GPS dan penyimpanan data bekerja. */
    private static final String HOST = "appassets.androidplatform.net";
    /** Satu-satunya alamat luar yang boleh dihubungi halaman ini. */
    private static final List<String> SOURCES = Arrays.asList("api.open-meteo.com", "single-runs-api.open-meteo.com", "www.bmkg.go.id");

    private WebView web;
    private float top, bottom;                       // tinggi bilah status dan bilah navigasi, dalam piksel CSS
    private boolean loaded;
    private String askedBy;
    private GeolocationPermissions.Callback answer;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        WebView.setWebContentsDebuggingEnabled((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0);
        web = new WebView(this);
        web.setBackgroundColor(Color.TRANSPARENT);   // warna jendela terlihat sampai halamannya tergambar
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setVerticalScrollBarEnabled(false);      // batang gulirnya baru boleh tampil setelah animasi pembuka lewat
        web.postDelayed(() -> web.setVerticalScrollBarEnabled(true), 6000);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        web.setWebViewClient(new Pages());
        web.setWebChromeClient(new Location());

        FrameLayout frame = new FrameLayout(this);
        frame.addView(web);
        setContentView(frame);
        drawBehindBars(frame);
        frame.setOnApplyWindowInsetsListener((view, insets) -> {
            Insets bars = insets.getSystemWindowInsets();
            int keyboard = 0;
            if (Build.VERSION.SDK_INT >= 30) {
                bars = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                keyboard = insets.getInsets(WindowInsets.Type.ime()).bottom;
            }
            float density = getResources().getDisplayMetrics().density;
            top = bars.top / density;
            bottom = keyboard > 0 ? 0 : bars.bottom / density;
            view.setPadding(bars.left, 0, bars.right, keyboard);
            if (loaded) {
                web.evaluateJavascript("for (const [k, v] of [['--atas', " + top + "], ['--bawah', " + bottom + "]]) document.documentElement?.style.setProperty(k, v + 'px')", null);
            } else {
                loaded = true;                       // dimuat setelah tinggi bilahnya diketahui, jadi isi halaman tidak melompat
                if (state == null || web.restoreState(state) == null) web.loadUrl("https://" + HOST + "/");
            }
            return insets;
        });
        if (Build.VERSION.SDK_INT >= 33) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::back);
    }

    private void drawBehindBars(View view) {
        getWindow().setStatusBarColor(Color.TRANSPARENT);
        getWindow().setNavigationBarColor(Color.TRANSPARENT);
        getWindow().setNavigationBarContrastEnforced(false);
        if (Build.VERSION.SDK_INT >= 30) getWindow().setDecorFitsSystemWindows(false);
        else view.setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }

    /** Tombol kembali: halaman sebelumnya, atau keluar tanpa menutup, supaya pembukaan berikutnya langsung tampil. */
    private void back() {
        if (web.canGoBack()) web.goBack();
        else moveTaskToBack(true);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        back();
    }

    @Override
    protected void onPause() {                       // tidak ada yang berjalan selama aplikasi tidak terlihat
        super.onPause();
        web.onPause();
        web.pauseTimers();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.resumeTimers();
        web.onResume();
    }

    @Override
    protected void onSaveInstanceState(Bundle state) {
        super.onSaveInstanceState(state);
        web.saveState(state);
    }

    @Override
    protected void onDestroy() {
        web.destroy();
        super.onDestroy();
    }

    private class Pages extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            Uri url = request.getUrl();
            if (SOURCES.contains(url.getHost())) return null;                         // lewat internet seperti biasa
            String name = "/".equals(url.getPath()) ? "index.html" : String.valueOf(url.getPath()).substring(1);
            if (HOST.equals(url.getHost())) try {
                InputStream file = getAssets().open(name);
                if (!name.equals("index.html")) return reply(200, "OK", type(name), file);
                String page = new Scanner(file, "utf-8").useDelimiter("\\A").next();
                return reply(200, "OK", "text/html", bytes(page.replace("<html lang=\"id\">", String.format(Locale.ROOT, "<html lang=\"id\" style=\"--atas:%.2fpx;--bawah:%.2fpx\">", top, bottom))));
            } catch (IOException e) {
                return reply(404, "Not Found", "text/plain", bytes(""));
            }
            return reply(403, "Forbidden", "text/plain", bytes(""));
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            if (HOST.equals(request.getUrl().getHost())) return false;
            if (String.valueOf(request.getUrl().getScheme()).startsWith("http")) try {   // tautan luar dibuka di browser
                startActivity(new Intent(Intent.ACTION_VIEW, request.getUrl()));
            } catch (ActivityNotFoundException ignored) {
            }
            return true;
        }
    }

    private static InputStream bytes(String text) {
        return new ByteArrayInputStream(text.getBytes(StandardCharsets.UTF_8));
    }

    private static WebResourceResponse reply(int status, String reason, String type, InputStream body) {
        return new WebResourceResponse(type, "utf-8", status, reason, Collections.emptyMap(), body);
    }

    private static String type(String name) {
        switch (name.substring(name.lastIndexOf('.') + 1)) {
            case "js": return "text/javascript";
            case "css": return "text/css";
            case "woff2": return "font/woff2";
            case "webp": return "image/webp";
            default: return "application/octet-stream";
        }
    }

    /** Izin lokasi baru diminta saat halamannya meminta, yaitu ketika "Pakai lokasi saya" diketuk. */
    private class Location extends WebChromeClient {
        @Override
        public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
            if (allowed()) {
                callback.invoke(origin, true, false);
                return;
            }
            askedBy = origin;
            answer = callback;
            requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, 1);
        }
    }

    private boolean allowed() {
        return checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED;
    }

    @Override
    public void onRequestPermissionsResult(int request, String[] permissions, int[] results) {
        if (answer != null) answer.invoke(askedBy, allowed(), false);
        answer = null;
    }
}
