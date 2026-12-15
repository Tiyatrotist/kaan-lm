package tr.com.tiyatrotist.kaan;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.widget.RemoteViews;

/**
 * Ana ekran bileşeni: [K Kaan'a sor] [mikrofon] [taş: sesli sohbet]. Veri göstermez, yalnız üç kapı açar:
 *  - "Kaan'a sor" alanı → Kaan yeni sohbetle açılır (#yeni=1).
 *  - Mikrofon → uygulamanın Dinle ekranı hemen açılır; söylenen soru yeni sohbette doğrudan sorulur (bilesen=sor).
 *  - Taş → Dinle ekranı; söz sitenin sesli sohbet modunda sorulur, Kaan sesli cevaplar (bilesen=sesli).
 * Tasarım: sitenin yazı kutusunun küçük ikizi (renkler stil/tokenlar.css, açık/koyu sistem temasına göre values-night).
 */
public class KaanBileseni extends AppWidgetProvider {

    @Override
    public void onUpdate(Context c, AppWidgetManager yonetici, int[] kimlikler) {
        RemoteViews g = new RemoteViews(c.getPackageName(), R.layout.bilesen_kaan);
        g.setOnClickPendingIntent(R.id.bilesen_yaz, siteyiAc(c, "yeni=1", 1));
        g.setOnClickPendingIntent(R.id.bilesen_mikrofon, dinle(c, "sor", 2));
        g.setOnClickPendingIntent(R.id.bilesen_sesli, dinle(c, "sesli", 3));
        for (int k : kimlikler) yonetici.updateAppWidget(k, g);
    }

    /** Siteyi uygulamada (TWA) açar; # ile verilen bilgi açık sekmede sayfayı yeniden yüklemez. */
    private static PendingIntent siteyiAc(Context c, String parca, int istek) {
        Uri adres = Uri.parse(c.getString(R.string.site)).buildUpon().encodedFragment(parca).build();
        Intent i = new Intent(c, Acici.class).setAction(Intent.ACTION_VIEW).setData(adres)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        return PendingIntent.getActivity(c, istek, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    /** Dinle ekranı; "bilesen" ekiyle sonucun sitede nasıl kullanılacağını söyler (Dinle.gonder). Tema sistemden. */
    private static PendingIntent dinle(Context c, String bilesen, int istek) {
        Intent i = new Intent(c, Dinle.class).putExtra("bilesen", bilesen)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
        return PendingIntent.getActivity(c, istek, i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }
}
