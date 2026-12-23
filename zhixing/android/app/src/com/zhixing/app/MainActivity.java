package com.zhixing.app;

import android.app.Activity;
import android.content.ContentValues;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.MediaStore;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;

public class MainActivity extends Activity {
    private WebView wv;
    private ValueCallback<Uri[]> fileCb;

    private static final int REQ_PICK = 7;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        wv = new WebView(this);
        WebSettings st = wv.getSettings();
        st.setJavaScriptEnabled(true);
        st.setDomStorageEnabled(true);
        st.setAllowFileAccess(true);
        st.setAllowContentAccess(true);
        st.setMediaPlaybackRequiresUserGesture(false);
        wv.setWebViewClient(new WebViewClient());
        wv.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (fileCb != null) fileCb.onReceiveValue(null);
                fileCb = cb;
                Intent i = new Intent(Intent.ACTION_GET_CONTENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("application/json");
                i.setType("*/*");
                startActivityForResult(Intent.createChooser(i, "选择 zhixing JSON 备份"), REQ_PICK);
                return true;
            }
        });
        wv.addJavascriptInterface(new JsBridge(), "ZhixingAndroid");
        setContentView(wv);
        wv.loadUrl("file:///android_asset/app/index.html");
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == REQ_PICK && fileCb != null) {
            ValueCallback<Uri[]> cb = fileCb;
            fileCb = null;
            if (res != RESULT_OK || data == null || data.getData() == null) {
                cb.onReceiveValue(null);
                return;
            }
            Uri uri = data.getData();
            try {
                String json = readAll(getContentResolver().openInputStream(uri));
                final String js = "importJSONText(" + org.json.JSONObject.quote(json) + ")";
                runOnUiThread(() -> wv.evaluateJavascript(js, null));
                cb.onReceiveValue(new Uri[]{uri});
            } catch (IOException e) {
                cb.onReceiveValue(null);
                toast("读取文件失败");
            }
        }
    }

    private static String readAll(InputStream in) throws IOException {
        StringBuilder sb = new StringBuilder();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(in, "UTF-8"))) {
            String line;
            while ((line = r.readLine()) != null) sb.append(line).append('\n');
        }
        return sb.toString();
    }

    private void toast(String m) {
        Toast.makeText(this, m, Toast.LENGTH_SHORT).show();
    }

    public class JsBridge {
        @JavascriptInterface
        public void exportJSON(String payload, String filename) {
            runOnUiThread(() -> {
                try {
                    if (Build.VERSION.SDK_INT >= 29) {
                        ContentValues v = new ContentValues();
                        v.put(MediaStore.Downloads.DISPLAY_NAME, filename);
                        v.put(MediaStore.Downloads.MIME_TYPE, "application/json");
                        v.put(MediaStore.Downloads.RELATIVE_PATH, "Download/");
                        Uri uri = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
                        if (uri == null) throw new IOException("insert failed");
                        try (OutputStream out = getContentResolver().openOutputStream(uri)) {
                            out.write(payload.getBytes("UTF-8"));
                        }
                    } else {
                        java.io.File dir = android.os.Environment.getExternalStoragePublicDirectory(android.os.Environment.DIRECTORY_DOWNLOADS);
                        java.io.File f = new java.io.File(dir, filename);
                        try (OutputStream out = new java.io.FileOutputStream(f)) {
                            out.write(payload.getBytes("UTF-8"));
                        }
                    }
                    toast("已导出到下载目录：" + filename);
                } catch (Throwable e) {
                    toast("导出失败（需 Android 10+）：" + e.getMessage());
                }
            });
        }

        @JavascriptInterface
        public void pickImport() {
            runOnUiThread(() -> {
                Intent i = new Intent(Intent.ACTION_GET_CONTENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("*/*");
                startActivityForResult(Intent.createChooser(i, "选择 zhixing JSON 备份"), REQ_PICK);
            });
        }
    }

    @Override
    public void onBackPressed() {
        if (wv != null && wv.canGoBack()) {
            wv.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
