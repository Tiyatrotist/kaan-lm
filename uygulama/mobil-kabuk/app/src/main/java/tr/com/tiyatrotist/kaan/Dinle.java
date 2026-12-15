package tr.com.tiyatrotist.kaan;

import android.Manifest;
import android.animation.ValueAnimator;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.animation.ObjectAnimator;
import android.animation.PropertyValuesHolder;
import android.animation.AnimatorSet;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.speech.RecognitionListener;
import android.speech.RecognitionSupport;
import android.speech.RecognitionSupportCallback;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.window.OnBackInvokedDispatcher;
import android.view.animation.OvershootInterpolator;
import android.view.animation.PathInterpolator;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;


import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Konuşarak sorma: site (uygulama içindeyken) mikrofon düğmesiyle burayı açar (intent://…;scheme=kaan-dinle;S.tema=…).
 * Ses YALNIZ cihaz içi tanıyıcıyla yazıya çevrilir (createOnDeviceSpeechRecognizer; bulut yedeği yok, ses telefondan çıkmaz).
 * Bitince metin sitenin ?soru=…&ses=1 adresiyle Kaan'a döner.
 * Görünüm (skill kaan-tasarim §2b-5): alttan yaylı açılan sayfa, tutamaç + aşağı çekerek vazgeç (✕ yok), canlı ses dalgası,
 * büyük canlı metin, tek büyük firuze "Bitti" düğmesi; sitenin renkleri ve yazı tipi; açık/koyu temayı site bildirir.
 */
public class Dinle extends Activity {
    private static final int IZIN_ISTEGI = 7;

    // Sitenin belirteçleri (stil/tokenlar.css)
    private int zemin, yuzey2, murekkep, murekkep2, vurgu, vurguUstu, tutamac, hataRengi;
    private Typeface yazi, yaziOrta;

    private SpeechRecognizer taniyici;
    private Intent niyet;
    private FrameLayout kok;
    private LinearLayout sayfa;
    private Dalga dalga;
    private TextView durum, metin;
    private Dugme anaDugme;
    private TextView yaziDugme;
    private String sonMetin = "";
    private boolean bitti, kapaniyor;

    // Köprü (kapi/kopru.py): site belirteci verdiyse söz adresle değil sunucu üzerinden sayfaya gider → sayfa yeniden YÜKLENMEZ.
    // mod "sesli": ekran açık kalır, cevap buraya döner, cihazda okunur, sonra kendiliğinden yeniden dinlenir (dokunuş yok).
    private String kopru;
    private boolean sesli;
    private volatile boolean kopruAcik;
    private TextToSpeech okuyucu;
    private boolean okuyucuHazir, konusuyor;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        // targetSdk 36: onBackPressed artık çağrılmıyor (tahmini geri); geri yine kapat()'a gitsin ki site de haber alsın
        if (Build.VERSION.SDK_INT >= 33) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::kapat);
        renkleriKur();
        kopru = getIntent() == null ? null : getIntent().getStringExtra("kopru");
        if (kopru != null && !kopru.matches("[A-Za-z0-9_-]{20,64}")) kopru = null;
        sesli = kopru != null && "sesli".equals(getIntent().getStringExtra("mod"));
        if (sesli) { tamEkranKur(); okuyucuKur(); }   // sesli sohbet: alttan sayfa değil, sitenin sesli ekranıyla aynı tek ekran
        else arayuzKur();
        niyet = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR")
                .putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
                .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true);
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) hazirla();
        else requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, IZIN_ISTEGI);
    }

    private void renkleriKur() {
        String tema = getIntent() == null ? null : getIntent().getStringExtra("tema");
        boolean koyu = "koyu".equals(tema) || (tema == null
                && (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES);
        zemin = Color.parseColor(koyu ? "#1F2123" : "#FCFCFC");
        yuzey2 = Color.parseColor(koyu ? "#292C2E" : "#E7E9E9");
        murekkep = Color.parseColor(koyu ? "#ECEFEF" : "#1A1C1D");
        murekkep2 = Color.parseColor(koyu ? "#A2A8AB" : "#586062");
        vurgu = Color.parseColor(koyu ? "#4FD0BF" : "#066B65");
        vurguUstu = Color.parseColor(koyu ? "#06201D" : "#F0FFFD");
        tutamac = Color.parseColor(koyu ? "#404447" : "#BEC3C4");
        hataRengi = Color.parseColor(koyu ? "#FF8F6D" : "#B3361A");
        yazi = getResources().getFont(R.font.red_hat_text_regular);
        yaziOrta = getResources().getFont(R.font.red_hat_text_medium);
    }

    @Override
    public void onRequestPermissionsResult(int kod, String[] izinler, int[] sonuclar) {
        if (kod != IZIN_ISTEGI) return;
        if (sonuclar.length > 0 && sonuclar[0] == PackageManager.PERMISSION_GRANTED) hazirla();
        else bilgi("Mikrofon izni verilmedi", "Ayarlar → Uygulamalar → Kaan → İzinler'den açabilirsin.", "Tamam", v -> kapat());
    }

    /** Cihaz içi tanıyıcı ve Türkçe paket denetimi (Android 13+); paket yoksa indirme önerilir. */
    private void hazirla() {
        if (Build.VERSION.SDK_INT < 31 || !SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
            bilgi("Bu telefonda olmuyor", "Bu telefonda cihaz içi ses tanıma yok. Sorunu yazarak sorabilirsin.", "Tamam", v -> kapat());
            return;
        }
        taniyici = SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
        taniyici.setRecognitionListener(dinleyici);
        if (Build.VERSION.SDK_INT < 33) { basla(); return; }
        taniyici.checkRecognitionSupport(niyet, getMainExecutor(), new RecognitionSupportCallback() {
            @Override public void onSupportResult(RecognitionSupport d) {
                if (turkce(d.getInstalledOnDeviceLanguages())) basla();
                else if (turkce(d.getPendingOnDeviceLanguages())) bilgi("Türkçe ses paketi iniyor", "Birkaç dakika sonra yeniden dene.", "Tamam", v -> kapat());
                else if (turkce(d.getSupportedOnDeviceLanguages())) bilgi("Türkçe ses paketi gerekiyor",
                        "Konuşman telefonda yazıya çevrilsin diye paket bir kez indirilir. Ses yine telefondan çıkmaz.", "İndir", v -> {
                            taniyici.triggerModelDownload(niyet);
                            bilgi("İndirme başladı", "Bitince mikrofona yeniden bas.", "Tamam", x -> kapat());
                        });
                else bilgi("Bu telefonda olmuyor", "Telefonun ses tanıyıcısı Türkçeyi cihaz içinde desteklemiyor. Sorunu yazarak sorabilirsin.", "Tamam", v -> kapat());
            }
            @Override public void onError(int e) { basla(); }   // bazı cihazlar desteği bildiremiyor: denemeye geç
        });
    }

    private static boolean turkce(List<String> diller) {
        for (String d : diller) if (d.toLowerCase().startsWith("tr")) return true;
        return false;
    }

    private void basla() {
        if (konusuyor) { konusuyor = false; okuyucu.stop(); }
        if (taniyici == null) { hazirla(); return; }
        bitti = false;
        sonMetin = "";
        durumYaz("Dinliyorum");
        metinYaz(sesli ? "" : "Sorunu söyle…", true);
        kureDurumu("dinliyor");
        dalga.calis(true);
        anaDugmeGoster(true);
        try {
            taniyici.startListening(niyet);
            kok.performHapticFeedback(HapticFeedbackConstants.CONFIRM);
        } catch (RuntimeException e) {
            bilgi("Olmadı", "Ses tanıma başlatılamadı.", "Yeniden dene", v -> basla());
        }
    }

    private void gonder(String s) {
        if (bitti) return;
        s = s.trim();
        if (s.isEmpty()) { bilgi("Seni duyamadım", "Biraz daha yakından ve net konuşmayı dene.", "Yeniden dene", v -> basla()); return; }
        bitti = true;
        kok.performHapticFeedback(HapticFeedbackConstants.CONFIRM);
        if (kopru != null) { kopruyleGonder(s); return; }
        adresleGonder(s);
    }

    /** Eski yol (köprü yoksa ya da ulaşılamazsa): siteyi #soru=… adresiyle açar. Brave'de sayfa yeniden yüklenebilir. */
    private void adresleGonder(String s) {
        // # ile: açık Kaan sekmesinde yalnız adresin # kısmı değişir → sayfa yeniden YÜKLENMEZ (site hashchange ile alır)
        // Ana ekran bileşeninden açıldıysa (KaanBileseni): "sor" → yeni sohbette doğrudan sorulur, "sesli" → sesli sohbet modunda
        String bilesen = getIntent() == null ? null : getIntent().getStringExtra("bilesen");
        String on = "sor".equals(bilesen) ? "yeni=1&gonder=1&" : "sesli".equals(bilesen) ? "yeni=1&sesli=1&" : "";
        Uri adres = Uri.parse(getString(R.string.site)).buildUpon()
                .encodedFragment(on + "ses=1&soru=" + Uri.encode(s.length() > 2000 ? s.substring(0, 2000) : s)).build();
        Intent ac = new Intent(this, Acici.class).setAction(Intent.ACTION_VIEW).setData(adres)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        cikisAnimasyonu(() -> { startActivity(ac); finish(); overridePendingTransition(0, 0); });
    }

    private void kopruyleGonder(String s) {
        durumYaz("Gönderiyorum");
        dalga.calis(false);
        String soru = s.length() > 2000 ? s.substring(0, 2000) : s;
        new Thread(() -> {
            boolean oldu = kopruYaz("soru", soru);
            runOnUiThread(() -> {
                if (isFinishing()) return;
                if (!oldu) { kopru = null; sesli = false; adresleGonder(soru); return; }
                if (!sesli) { cikisAnimasyonu(() -> { finish(); overridePendingTransition(0, 0); }); return; }
                durumYaz("Düşünüyorum");
                metinYaz(soru, true);
                kureDurumu("dusunuyor");
                anaDugme.setVisibility(View.GONE);
                yaziDugme.setVisibility(View.GONE);
                kopruDinle();
            });
        }).start();
    }

    /** Siteye kısa mesaj (soru / kapat). Ana iş parçacığında çağırma. */
    private boolean kopruYaz(String tur, String m) {
        try {
            HttpURLConnection b = (HttpURLConnection) new URL(getString(R.string.site).replaceAll("/+$", "") + "/v1/kopru/" + kopru + "/site").openConnection();
            b.setConnectTimeout(6000);
            b.setReadTimeout(8000);
            b.setRequestMethod("POST");
            b.setDoOutput(true);
            b.setRequestProperty("Content-Type", "application/json");
            try (OutputStream o = b.getOutputStream()) {
                o.write(new JSONObject().put("tur", tur).put("metin", m).toString().getBytes(StandardCharsets.UTF_8));
            }
            int k = b.getResponseCode();
            b.disconnect();
            return k == 200;
        } catch (Exception e) {
            return false;
        }
    }

    /** Sesli modda sitenin cevabını bekler (uzun bekleme; her istek en çok 25 sn). Köprü kapanınca ekran kapanır. */
    private void kopruDinle() {
        if (kopruAcik) return;
        kopruAcik = true;
        String adres = getString(R.string.site).replaceAll("/+$", "") + "/v1/kopru/" + kopru + "/uygulama";
        new Thread(() -> {
            int hata = 0;
            while (kopruAcik) {
                try {
                    HttpURLConnection b = (HttpURLConnection) new URL(adres).openConnection();
                    b.setConnectTimeout(6000);
                    b.setReadTimeout(35000);
                    int k = b.getResponseCode();
                    if (k == 404) { kopruAcik = false; runOnUiThread(this::kapatSessiz); return; }
                    if (k != 200) throw new Exception("kod " + k);
                    ByteArrayOutputStream t = new ByteArrayOutputStream();
                    try (InputStream g = b.getInputStream()) { byte[] p = new byte[4096]; int n; while ((n = g.read(p)) > 0) t.write(p, 0, n); }
                    JSONArray l = new JSONObject(t.toString("UTF-8")).getJSONArray("mesajlar");
                    hata = 0;
                    for (int i = 0; i < l.length(); i++) {
                        JSONObject m = l.getJSONObject(i);
                        String tur = m.optString("tur"), metin = m.optString("metin");
                        runOnUiThread(() -> kopruMesaji(tur, metin));
                    }
                } catch (Exception e) {
                    if (++hata >= 4) { kopruAcik = false; runOnUiThread(() -> bilgi("Bağlantı koptu", "Kaan'a ulaşılamadı. Biraz sonra yeniden dene.", "Tamam", v -> kapat())); return; }
                    try { Thread.sleep(1500); } catch (InterruptedException x) { return; }
                }
            }
        }).start();
    }

    private void kopruMesaji(String tur, String m) {
        if (isFinishing() || kapaniyor) return;
        if ("yazi".equals(tur)) { if (!m.isEmpty()) { durumYaz("Düşünüyorum"); kaanYaz(m); } return; }
        if ("hata".equals(tur)) { bilgi("Olmadı", m.isEmpty() ? "Bir sorun oluştu." : m, "Yeniden konuş", v -> basla()); return; }
        if ("cevap".equals(tur)) oku(m);
    }

    private void okuyucuKur() {
        okuyucu = new TextToSpeech(this, d -> {
            if (d != TextToSpeech.SUCCESS) return;
            int r = okuyucu.setLanguage(new Locale("tr", "TR"));
            okuyucuHazir = r != TextToSpeech.LANG_MISSING_DATA && r != TextToSpeech.LANG_NOT_SUPPORTED;
        });
        okuyucu.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            @Override public void onStart(String k) { }
            @Override public void onDone(String k) { runOnUiThread(() -> okumaBitti()); }
            @Override public void onError(String k) { runOnUiThread(() -> okumaBitti()); }
            @Override public void onStop(String k, boolean yarida) { }
            @Override public void onRangeStart(String k, int bas, int son, int kare) { runOnUiThread(() -> kureVur()); }
        });
    }

    /** Cevabı cihazın sesiyle okur; okurken dalga konuşur, "Sözünü kes" düğmesi hemen dinlemeye geçer. */
    private void oku(String m) {
        kaanYaz(m.isEmpty() ? "…" : m);
        yaziDugme.setVisibility(View.GONE);
        if (duraklatildi) { durumYaz("Dinleme duraklatıldı"); kureDurumu("duraklatildi"); return; }
        if (!okuyucuHazir || m.trim().isEmpty()) {   // ses yok: metni göster, dinlemeyi küreye dokunuşa bırak
            durumYaz(okuyucuHazir ? "Konuşmak için dokun" : "Bu telefonda Türkçe ses yok · konuşmak için dokun");
            kureDurumu("bekliyor");
            return;
        }
        konusuyor = true;
        durumYaz("Konuşuyorum · sözümü kesmek için dokun");
        kureDurumu("konusuyor");
        okuyucu.speak(m.length() > 3900 ? m.substring(0, 3900) : m, TextToSpeech.QUEUE_FLUSH, null, "kaan");
    }

    private void okumaBitti() {
        if (!konusuyor || isFinishing() || kapaniyor) return;
        konusuyor = false;
        dalga.duzey(0);
        basla();
    }

    private final RecognitionListener dinleyici = new RecognitionListener() {
        @Override public void onReadyForSpeech(Bundle p) { }
        @Override public void onBeginningOfSpeech() { }
        @Override public void onRmsChanged(float db) {
            float d = Math.max(0f, Math.min(1f, (db + 2f) / 12f));
            dalga.duzey(d);
            if (kureTas != null && "dinliyor".equals(kureDurum)) { float o = 1f + 0.07f * d; kureTas.animate().scaleX(o).scaleY(o).setDuration(90).start(); }
        }
        @Override public void onBufferReceived(byte[] t) { }
        @Override public void onEndOfSpeech() { durumYaz("Yazıya çeviriyorum"); dalga.duzey(0); }
        @Override public void onError(int e) {
            if (bitti) return;
            if ((e == SpeechRecognizer.ERROR_NO_MATCH || e == SpeechRecognizer.ERROR_SPEECH_TIMEOUT) && !sonMetin.isEmpty()) { gonder(sonMetin); return; }
            if (e == SpeechRecognizer.ERROR_CLIENT || e == SpeechRecognizer.ERROR_SERVER_DISCONNECTED) {   // örnek ölü: yenisini kur
                taniyici.destroy();
                taniyici = SpeechRecognizer.createOnDeviceSpeechRecognizer(Dinle.this);
                taniyici.setRecognitionListener(this);
            }
            switch (e) {
                case SpeechRecognizer.ERROR_NO_MATCH:
                case SpeechRecognizer.ERROR_SPEECH_TIMEOUT:
                    bilgi("Seni duyamadım", "Biraz daha yakından ve net konuşmayı dene.", "Yeniden dene", v -> basla()); break;
                case SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS:
                    bilgi("Mikrofon izni yok", "Ayarlar → Uygulamalar → Kaan → İzinler'den açabilirsin.", "Tamam", v -> kapat()); break;
                case SpeechRecognizer.ERROR_RECOGNIZER_BUSY:
                    bilgi("Ses tanıyıcı meşgul", "Biraz sonra yeniden dene.", "Yeniden dene", v -> basla()); break;
                case SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED:
                case SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE:
                    bilgi("Türkçe ses paketi yok", "Telefonun ses ayarlarından Türkçe paketi indirebilirsin.", "Tamam", v -> kapat()); break;
                default:
                    bilgi("Olmadı", "Ses tanınamadı.", "Yeniden dene", v -> basla());
            }
        }
        @Override public void onResults(Bundle r) { gonder(ilk(r, sonMetin)); }
        @Override public void onPartialResults(Bundle r) {
            String s = ilk(r, sonMetin);
            if (!s.equals(sonMetin)) { sonMetin = s; metinYaz(s, false); }
        }
        @Override public void onEvent(int t, Bundle p) { }
    };

    private static String ilk(Bundle b, String yedek) {
        ArrayList<String> l = b == null ? null : b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
        return l == null || l.isEmpty() || l.get(0) == null || l.get(0).isEmpty() ? yedek : l.get(0);
    }

    @Override
    protected void onDestroy() {
        kopruAcik = false;
        if (okuyucu != null) okuyucu.shutdown();
        if (taniyici != null) taniyici.destroy();
        super.onDestroy();
    }

    @Override
    public void onBackPressed() { kapat(); }

    // ---------------------------------------------------------------- durumlar

    private void durumYaz(String s) { durum.setText(s); }

    private void metinYaz(String s, boolean ipucu) {
        if (sesli) metin.setTypeface(yaziOrta);   // senin sözün sans ve gri, Kaan'ın cevabı serif (kaanYaz) — sitedeki gibi
        metin.setTextColor(ipucu || sesli ? murekkep2 : murekkep);
        metin.setText(s);
    }

    /** Bilgi/hata durumu: dalga durur, başlık + açıklama, altta tek hap düğme. */
    private void bilgi(String baslik, String aciklama, String dugme, View.OnClickListener is) {
        dalga.calis(false);
        kureDurumu("hata");
        durumYaz(baslik);
        metinYaz(aciklama, true);
        anaDugmeGoster(false);
        yaziDugme.setText(dugme);
        yaziDugme.setOnClickListener(is);
    }

    private void anaDugmeGoster(boolean dinlerken) {
        if (sesli) { anaDugme.setVisibility(View.GONE); if (dinlerken) yaziDugme.setVisibility(View.GONE); else { yaziDugme.setVisibility(View.VISIBLE); yaziDugme.setAlpha(0); yaziDugme.animate().alpha(1).setDuration(260).start(); } return; }
        anaDugme.setVisibility(dinlerken ? View.VISIBLE : View.GONE);
        yaziDugme.setVisibility(dinlerken ? View.GONE : View.VISIBLE);
        if (dinlerken) {
            anaDugme.setScaleX(0.6f); anaDugme.setScaleY(0.6f);
            anaDugme.animate().scaleX(1).scaleY(1).setDuration(420).setInterpolator(new OvershootInterpolator(1.6f)).start();
        } else {
            yaziDugme.setAlpha(0); yaziDugme.setTranslationY(dp(8));
            yaziDugme.animate().alpha(1).translationY(0).setDuration(320).setInterpolator(new PathInterpolator(0.2f, 0.8f, 0.2f, 1f)).start();
        }
    }

    /** Vazgeç / bitir: köprü varsa site de haber alır (sesli sohbet kapanır, dinleme beklemesi biter). */
    private void kapat() {
        if (kopru != null && !kapaniyor) { new Thread(() -> kopruYaz("kapat", "")).start(); }
        kapatSessiz();
    }

    private void kapatSessiz() {
        kopruAcik = false;
        if (okuyucu != null) okuyucu.stop();
        if (taniyici != null) taniyici.cancel();
        cikisAnimasyonu(() -> { finish(); overridePendingTransition(0, 0); });
    }

    // ---------------------------------------------------------------- görünüm

    private int dp(float d) { return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, d, getResources().getDisplayMetrics())); }

    private void arayuzKur() {
        getWindow().setNavigationBarColor(zemin);
        getWindow().setStatusBarColor(Color.TRANSPARENT);
        if (Build.VERSION.SDK_INT >= 31) {   // arkadaki Kaan bulanıklaşır (cihaz destekliyorsa; yoksa yalnız karartma)
            getWindow().addFlags(WindowManager.LayoutParams.FLAG_BLUR_BEHIND);
            getWindow().getAttributes().setBlurBehindRadius(dp(18));
        }

        kok = new FrameLayout(this);
        kok.setBackgroundColor(Color.argb(0, 0, 0, 0));
        kok.setOnClickListener(v -> kapat());

        sayfa = new LinearLayout(this);
        sayfa.setOrientation(LinearLayout.VERTICAL);
        sayfa.setGravity(Gravity.CENTER_HORIZONTAL);
        sayfa.setPadding(dp(24), dp(10), dp(24), dp(28));
        GradientDrawable z = new GradientDrawable();
        z.setColor(zemin);
        z.setCornerRadii(new float[]{dp(28), dp(28), dp(28), dp(28), 0, 0, 0, 0});
        sayfa.setBackground(z);
        sayfa.setClickable(true);
        sayfa.setOnTouchListener(new Surukle());

        View tut = new View(this);   // tutamaç: aşağı çekerek vazgeç (✕ yok, skill §2b-2)
        GradientDrawable tz = new GradientDrawable();
        tz.setColor(tutamac);
        tz.setCornerRadius(dp(3));
        tut.setBackground(tz);
        LinearLayout.LayoutParams tl = new LinearLayout.LayoutParams(dp(36), dp(5));
        tl.bottomMargin = dp(22);
        sayfa.addView(tut, tl);

        dalga = new Dalga(this, vurgu);
        sayfa.addView(dalga, new LinearLayout.LayoutParams(dp(120), dp(72)));

        durum = new TextView(this);
        durum.setTypeface(yaziOrta);
        durum.setTextSize(13);
        durum.setTextColor(vurgu);
        durum.setLetterSpacing(0.02f);
        durum.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams dl = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        dl.topMargin = dp(14);
        sayfa.addView(durum, dl);

        metin = new TextView(this);
        metin.setTypeface(yazi);
        metin.setTextSize(24);
        metin.setLineSpacing(0, 1.2f);
        metin.setGravity(Gravity.CENTER);
        metin.setMinHeight(dp(96));
        metin.setMaxLines(5);
        LinearLayout.LayoutParams ml = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        ml.topMargin = dp(10);
        ml.bottomMargin = dp(22);
        sayfa.addView(metin, ml);

        anaDugme = new Dugme(this, vurgu, vurguUstu);
        anaDugme.setContentDescription("Bitti");
        anaDugme.setOnClickListener(v -> { v.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY); if (taniyici != null) taniyici.stopListening(); durumYaz("Yazıya çeviriyorum"); });
        sayfa.addView(anaDugme, new LinearLayout.LayoutParams(dp(72), dp(72)));

        yaziDugme = new TextView(this);   // hap düğme: bilgi durumlarında tek eylem
        yaziDugme.setTypeface(yaziOrta);
        yaziDugme.setTextSize(16);
        yaziDugme.setTextColor(vurguUstu);
        yaziDugme.setGravity(Gravity.CENTER);
        yaziDugme.setPadding(dp(28), 0, dp(28), 0);
        GradientDrawable yz = new GradientDrawable();
        yz.setColor(vurgu);
        yz.setCornerRadius(dp(999));
        yaziDugme.setBackground(yz);
        yaziDugme.setVisibility(View.GONE);
        sayfa.addView(yaziDugme, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, dp(52)));

        kok.addView(sayfa, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.BOTTOM));
        setContentView(kok);
        durumYaz("Hazırlanıyor");

        // Giriş: perde koyulaşır, sayfa yaylı yükselir
        sayfa.setTranslationY(dp(420));
        sayfa.animate().translationY(0).setDuration(520).setInterpolator(new OvershootInterpolator(0.7f)).start();
        ValueAnimator p = ValueAnimator.ofInt(0, 120).setDuration(300);
        p.addUpdateListener(a -> kok.setBackgroundColor(Color.argb((int) a.getAnimatedValue(), 0, 0, 0)));
        p.start();
    }

    private void cikisAnimasyonu(Runnable sonra) {
        if (kapaniyor) return;
        kapaniyor = true;
        dalga.calis(false);
        if (sesli) {   // tek ekran: sitenin sesli ekranı gibi sönerek kapanır
            sayfa.animate().alpha(0).scaleX(0.98f).scaleY(0.98f).setDuration(220).setInterpolator(new PathInterpolator(0.3f, 0f, 0.8f, 0.15f)).start();
            kok.postDelayed(sonra, 220);
            return;
        }
        float kalan = sayfa.getHeight() - sayfa.getTranslationY();
        long sure = (long) Math.max(160, Math.min(300, kalan / 3.2f));
        sayfa.animate().translationY(sayfa.getHeight() + dp(24)).setDuration(sure).setInterpolator(new PathInterpolator(0.3f, 0f, 0.8f, 0.15f)).start();
        int bas = Color.alpha(((android.graphics.drawable.ColorDrawable) kok.getBackground()).getColor());
        ValueAnimator p = ValueAnimator.ofInt(bas, 0).setDuration(sure);
        p.addUpdateListener(a -> kok.setBackgroundColor(Color.argb((int) a.getAnimatedValue(), 0, 0, 0)));
        p.start();
        kok.postDelayed(sonra, sure);
    }

    // ---------------------------------------------------------------- sesli sohbet: tek ekran

    private FrameLayout kure;
    private ImageView kureTas;
    private final View[] halkalar = new View[2];
    private final List<android.animation.Animator> kureAnimleri = new ArrayList<>();
    private String kureDurum = "";
    private boolean duraklatildi;
    private Yuvarlak duraklatDugme;

    /** Sitenin sesli sohbet ekranının (#sesli) aynısı: üstte başlık, ortada taş küre, altında durum + büyük metin,
     *  en altta duraklat / bitir. Küreye dokunmak: dinlerken "bitti", konuşurken sözünü kes, beklerken dinle. */
    private void tamEkranKur() {
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_TRANSLUCENT_STATUS | WindowManager.LayoutParams.FLAG_TRANSLUCENT_NAVIGATION);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
        getWindow().setNavigationBarColor(zemin);
        getWindow().setStatusBarColor(zemin);
        if (Color.luminance(zemin) > 0.5f)
            getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);

        kok = new FrameLayout(this);
        kok.setBackgroundColor(zemin);
        sayfa = new LinearLayout(this);
        sayfa.setOrientation(LinearLayout.VERTICAL);
        sayfa.setGravity(Gravity.CENTER_HORIZONTAL);
        sayfa.setPadding(dp(24), dp(40), dp(24), dp(28));
        sayfa.setBackgroundColor(zemin);

        TextView baslik = new TextView(this);
        baslik.setText("Sesli sohbet");
        baslik.setTypeface(yaziOrta);
        baslik.setTextSize(15);
        baslik.setTextColor(murekkep2);
        sayfa.addView(baslik, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        sayfa.addView(new View(this), new LinearLayout.LayoutParams(1, 0, 1f));

        int cap = Math.min(dp(224), Math.round(getResources().getDisplayMetrics().widthPixels * 0.52f));
        kure = new FrameLayout(this);
        kure.setClipChildren(false);
        sayfa.setClipChildren(false);
        kok.setClipChildren(false);
        for (int i = 0; i < 2; i++) {
            View h = new View(this);
            GradientDrawable g = new GradientDrawable();
            g.setShape(GradientDrawable.OVAL);
            g.setStroke(dp(2), vurgu);
            h.setBackground(g);
            h.setAlpha(0);
            halkalar[i] = h;
            kure.addView(h, new FrameLayout.LayoutParams(cap, cap));
        }
        kureTas = new ImageView(this);
        kureTas.setImageResource(R.drawable.bilesen_tas);
        kureTas.setScaleType(ImageView.ScaleType.CENTER_CROP);
        kureTas.setClipToOutline(true);
        GradientDrawable daire = new GradientDrawable();
        daire.setShape(GradientDrawable.OVAL);
        kureTas.setBackground(daire);
        kureTas.setElevation(dp(10));
        kure.addView(kureTas, new FrameLayout.LayoutParams(cap, cap));
        kure.setContentDescription("Konuş");
        kure.setOnClickListener(v -> { v.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY); kureyeDokun(); });
        sayfa.addView(kure, new LinearLayout.LayoutParams(cap, cap));

        sayfa.addView(new View(this), new LinearLayout.LayoutParams(1, 0, 1f));

        durum = new TextView(this);
        durum.setTypeface(yaziOrta);
        durum.setTextSize(15);
        durum.setTextColor(murekkep2);
        durum.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams dl = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        dl.topMargin = dp(20);
        sayfa.addView(durum, dl);

        metin = new TextView(this);
        metin.setTypeface(yaziOrta);
        metin.setTextSize(22);
        metin.setLineSpacing(0, 1.15f);
        metin.setGravity(Gravity.CENTER | Gravity.BOTTOM);
        metin.setMaxLines(5);
        metin.setEllipsize(android.text.TextUtils.TruncateAt.START);
        LinearLayout.LayoutParams ml = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(160));
        ml.topMargin = dp(12);
        sayfa.addView(metin, ml);

        yaziDugme = new TextView(this);   // yalnız hata/bilgi durumlarında tek eylem (Yeniden dene, Tamam)
        yaziDugme.setTypeface(yaziOrta);
        yaziDugme.setTextSize(16);
        yaziDugme.setTextColor(vurguUstu);
        yaziDugme.setGravity(Gravity.CENTER);
        yaziDugme.setPadding(dp(28), 0, dp(28), 0);
        GradientDrawable yz = new GradientDrawable();
        yz.setColor(vurgu);
        yz.setCornerRadius(dp(999));
        yaziDugme.setBackground(yz);
        yaziDugme.setVisibility(View.GONE);
        LinearLayout.LayoutParams yl = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, dp(48));
        yl.topMargin = dp(8);
        sayfa.addView(yaziDugme, yl);

        LinearLayout alt = new LinearLayout(this);
        alt.setGravity(Gravity.CENTER);
        duraklatDugme = new Yuvarlak(this, yuzey2, murekkep, false);
        duraklatDugme.setContentDescription("Dinlemeyi duraklat");
        duraklatDugme.setOnClickListener(v -> duraklatDegistir());
        Yuvarlak bitir = new Yuvarlak(this, Color.argb(36, Color.red(hataRengi), Color.green(hataRengi), Color.blue(hataRengi)), hataRengi, true);
        bitir.setContentDescription("Sesli sohbeti bitir");
        bitir.setOnClickListener(v -> kapat());
        LinearLayout.LayoutParams bl = new LinearLayout.LayoutParams(dp(64), dp(64));
        alt.addView(duraklatDugme, bl);
        LinearLayout.LayoutParams bl2 = new LinearLayout.LayoutParams(dp(64), dp(64));
        bl2.leftMargin = dp(32);
        alt.addView(bitir, bl2);
        LinearLayout.LayoutParams al = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        al.topMargin = dp(28);
        sayfa.addView(alt, al);

        // eski yerleşimin parçaları: kodun geri kalanı bunlara dokunuyor, burada görünmezler
        dalga = new Dalga(this, vurgu);
        anaDugme = new Dugme(this, vurgu, vurguUstu);
        dalga.setVisibility(View.GONE);
        anaDugme.setVisibility(View.GONE);

        kok.addView(sayfa, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        setContentView(kok);
        durumYaz("Hazırlanıyor");
        kureDurumu("bekliyor");
        sayfa.setAlpha(0);
        sayfa.setScaleX(1.04f);
        sayfa.setScaleY(1.04f);
        sayfa.animate().alpha(1).scaleX(1).scaleY(1).setDuration(420).setInterpolator(new PathInterpolator(0.05f, 0.7f, 0.1f, 1f)).start();
    }

    private void kaanYaz(String m) {
        if (!sesli) { metinYaz(m, false); return; }
        metin.setTypeface(Typeface.SERIF);
        metin.setTextColor(murekkep);
        metin.setText(m);
    }

    /** Küre hareketi sitedeki gibi: dinlerken nefes + yayılan halkalar, düşünürken küçülüp atar, konuşurken kelimede vurur. */
    private void kureDurumu(String d) {
        if (kure == null || d.equals(kureDurum)) return;
        kureDurum = d;
        for (android.animation.Animator a : kureAnimleri) a.cancel();
        kureAnimleri.clear();
        for (View h : halkalar) { h.setAlpha(0); h.setScaleX(1); h.setScaleY(1); }
        float olcek = "dusunuyor".equals(d) ? 0.82f : "konusuyor".equals(d) ? 0.94f : 1f;
        kure.animate().scaleX(olcek).scaleY(olcek).setDuration(420).setInterpolator(new OvershootInterpolator(1.4f)).start();
        kureTas.animate().scaleX(1).scaleY(1).setDuration(200).start();
        kureTas.setAlpha("hata".equals(d) ? 0.45f : "bekliyor".equals(d) || "duraklatildi".equals(d) ? 0.75f : 1f);
        durum.setTextColor("hata".equals(d) ? hataRengi : murekkep2);
        if (azHareket()) return;
        if ("dinliyor".equals(d)) {
            for (int i = 0; i < 2; i++) {
                ObjectAnimator a = ObjectAnimator.ofPropertyValuesHolder(halkalar[i],
                        PropertyValuesHolder.ofFloat(View.ALPHA, 0.55f, 0f),
                        PropertyValuesHolder.ofFloat(View.SCALE_X, 1f, 1.45f),
                        PropertyValuesHolder.ofFloat(View.SCALE_Y, 1f, 1.45f));
                a.setDuration(2200);
                a.setStartDelay(i * 1100L);
                a.setRepeatCount(ObjectAnimator.INFINITE);
                a.setInterpolator(new PathInterpolator(0.2f, 0.8f, 0.2f, 1f));
                a.start();
                kureAnimleri.add(a);
            }
        } else if ("dusunuyor".equals(d)) {
            ObjectAnimator a = ObjectAnimator.ofPropertyValuesHolder(kureTas,
                    PropertyValuesHolder.ofFloat(View.SCALE_X, 1f, 0.92f), PropertyValuesHolder.ofFloat(View.SCALE_Y, 1f, 0.92f));
            a.setDuration(600);
            a.setRepeatCount(ObjectAnimator.INFINITE);
            a.setRepeatMode(ObjectAnimator.REVERSE);
            a.start();
            kureAnimleri.add(a);
        }
    }

    private void kureVur() {
        if (kureTas == null || !"konusuyor".equals(kureDurum) || azHareket()) return;
        kureTas.animate().cancel();
        kureTas.setScaleX(1.07f);
        kureTas.setScaleY(1.07f);
        kureTas.animate().scaleX(1).scaleY(1).setDuration(320).setInterpolator(new OvershootInterpolator(2f)).start();
    }

    private boolean azHareket() {
        return android.provider.Settings.Global.getFloat(getContentResolver(), android.provider.Settings.Global.ANIMATOR_DURATION_SCALE, 1f) == 0f;
    }

    private void kureyeDokun() {
        if ("dusunuyor".equals(kureDurum)) return;
        if (konusuyor) { okuyucu.stop(); okumaBitti(); return; }
        if ("dinliyor".equals(kureDurum)) { if (taniyici != null) taniyici.stopListening(); durumYaz("Yazıya çeviriyorum"); return; }
        if (duraklatildi) duraklatDegistir(); else basla();
    }

    private void duraklatDegistir() {
        duraklatildi = !duraklatildi;
        duraklatDugme.secili(duraklatildi);
        duraklatDugme.setContentDescription(duraklatildi ? "Dinlemeyi sürdür" : "Dinlemeyi duraklat");
        if (duraklatildi) {
            if (konusuyor) { konusuyor = false; okuyucu.stop(); }
            if (taniyici != null) taniyici.cancel();
            bitti = true;
            durumYaz("Dinleme duraklatıldı");
            kureDurumu("duraklatildi");
        } else if (!"dusunuyor".equals(kureDurum)) basla();
    }

    /** Sesli ekranın yuvarlak düğmesi: mikrofon (duraklat) ya da çarpı (bitir); basınca yaylı küçülür. */
    private static class Yuvarlak extends View {
        private final Paint zemin = new Paint(Paint.ANTI_ALIAS_FLAG), cizgi = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final int zeminRengi, simgeRengi;
        private final boolean carpi;
        private boolean secili;
        private final Path yol = new Path();

        Yuvarlak(Context c, int z, int s, boolean carpi) {
            super(c);
            zeminRengi = z; simgeRengi = s; this.carpi = carpi;
            cizgi.setStyle(Paint.Style.STROKE);
            cizgi.setStrokeCap(Paint.Cap.ROUND);
            cizgi.setStrokeJoin(Paint.Join.ROUND);
            setClickable(true);
        }

        void secili(boolean s) { secili = s; invalidate(); }

        @Override protected void onDraw(Canvas c) {
            float w = getWidth(), h = getHeight(), r = Math.min(w, h) / 2, k = r / 12f * 0.75f;
            zemin.setColor(secili ? simgeRengi : zeminRengi);
            c.drawCircle(w / 2, h / 2, r, zemin);
            cizgi.setColor(secili ? zeminRengi | 0xFF000000 : simgeRengi);
            cizgi.setStrokeWidth(1.8f * k);
            c.save();
            c.translate(w / 2 - 12 * k, h / 2 - 12 * k);
            yol.reset();
            if (carpi) { yol.moveTo(6 * k, 6 * k); yol.lineTo(18 * k, 18 * k); yol.moveTo(18 * k, 6 * k); yol.lineTo(6 * k, 18 * k); }
            else {   // sitenin i-mikrofon simgesi
                yol.addRoundRect(new RectF(9 * k, 3.5f * k, 15 * k, 14.5f * k), 3 * k, 3 * k, Path.Direction.CW);
                yol.addArc(new RectF(5.5f * k, 5 * k, 18.5f * k, 18 * k), 0, 180);
                yol.moveTo(12 * k, 18 * k); yol.lineTo(12 * k, 20.5f * k);
            }
            c.drawPath(yol, cizgi);
            c.restore();
        }

        @Override public boolean onTouchEvent(MotionEvent e) {
            if (e.getActionMasked() == MotionEvent.ACTION_DOWN) animate().scaleX(0.92f).scaleY(0.92f).setDuration(120).start();
            if (e.getActionMasked() == MotionEvent.ACTION_UP || e.getActionMasked() == MotionEvent.ACTION_CANCEL)
                animate().scaleX(1f).scaleY(1f).setDuration(380).setInterpolator(new OvershootInterpolator(2f)).start();
            return super.onTouchEvent(e);
        }
    }

    /** Sayfayı aşağı çekerek vazgeçme: parmağı izler; bırakınca yeterince çekildiyse kapanır, yoksa yaylı geri döner. */
    private class Surukle implements View.OnTouchListener {
        private float y0, dy;
        private long t0;
        @Override public boolean onTouch(View v, MotionEvent e) {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN: y0 = e.getRawY(); t0 = System.currentTimeMillis(); dy = 0; return true;
                case MotionEvent.ACTION_MOVE:
                    dy = Math.max(0, e.getRawY() - y0);
                    sayfa.setTranslationY(dy);
                    return true;
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:
                    float hiz = dy / Math.max(1, System.currentTimeMillis() - t0);
                    if (dy > dp(110) || hiz > 0.9f) kapat();
                    else sayfa.animate().translationY(0).setDuration(420).setInterpolator(new OvershootInterpolator(1.2f)).start();
                    return true;
            }
            return false;
        }
    }

    // ---------------------------------------------------------------- özel çizimler

    /** Canlı ses dalgası: beş yuvarlak çubuk; ses düzeyini yumuşatarak izler, sessizlikte yavaşça nefes alır. */
    private static class Dalga extends View {
        private final Paint boya = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF kutu = new RectF();
        private final float[] carpan = {0.55f, 0.85f, 1f, 0.8f, 0.6f};
        private float hedef, gorunen, sondurum = 1f;
        private boolean calisiyor;
        private final long t0 = System.currentTimeMillis();

        Dalga(Context c, int renk) { super(c); boya.setColor(renk); }

        void duzey(float d) { hedef = d; }

        void calis(boolean c) { calisiyor = c; if (!c) hedef = 0; invalidate(); }

        @Override protected void onDraw(Canvas c) {
            float w = getWidth(), h = getHeight();
            float cubuk = w / 9.5f, ara = cubuk * 0.6f;
            float bas = (w - (5 * cubuk + 4 * ara)) / 2;
            gorunen += (hedef - gorunen) * 0.22f;
            sondurum += ((calisiyor ? 1f : 0.35f) - sondurum) * 0.12f;
            float t = (System.currentTimeMillis() - t0) / 1000f;
            for (int i = 0; i < 5; i++) {
                float nefes = 0.16f + 0.08f * (float) Math.sin(t * 2.2f + i * 0.9f);
                float oran = Math.min(1f, nefes + gorunen * carpan[i] * (0.85f + 0.15f * (float) Math.sin(t * 9f + i * 1.7f)));
                float yuk = Math.max(cubuk, h * oran);
                float x = bas + i * (cubuk + ara);
                kutu.set(x, (h - yuk) / 2, x + cubuk, (h + yuk) / 2);
                boya.setAlpha((int) (255 * sondurum * (0.55f + 0.45f * oran)));
                c.drawRoundRect(kutu, cubuk / 2, cubuk / 2, boya);
            }
            if (calisiyor || Math.abs(gorunen) > 0.01f || Math.abs(sondurum - 0.35f) > 0.01f) postInvalidateOnAnimation();
        }
    }

    /** Büyük yuvarlak firuze düğme, içinde yuvarlatılmış kare (durdur/bitti); basınca yaylı küçülür. */
    private static class Dugme extends View {
        private final Paint zemin = new Paint(Paint.ANTI_ALIAS_FLAG), simge = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF kare = new RectF();

        Dugme(Context c, int renk, int ust) {
            super(c);
            zemin.setColor(renk);
            simge.setColor(ust);
            setClickable(true);
        }

        @Override protected void onDraw(Canvas c) {
            float w = getWidth(), h = getHeight(), r = Math.min(w, h) / 2;
            c.drawCircle(w / 2, h / 2, r, zemin);
            float k = r * 0.38f;
            kare.set(w / 2 - k, h / 2 - k, w / 2 + k, h / 2 + k);
            c.drawRoundRect(kare, k * 0.32f, k * 0.32f, simge);
        }

        @Override public boolean onTouchEvent(MotionEvent e) {
            if (e.getActionMasked() == MotionEvent.ACTION_DOWN) animate().scaleX(0.9f).scaleY(0.9f).setDuration(120).start();
            if (e.getActionMasked() == MotionEvent.ACTION_UP || e.getActionMasked() == MotionEvent.ACTION_CANCEL)
                animate().scaleX(1f).scaleY(1f).setDuration(380).setInterpolator(new OvershootInterpolator(2f)).start();
            return super.onTouchEvent(e);
        }
    }
}
