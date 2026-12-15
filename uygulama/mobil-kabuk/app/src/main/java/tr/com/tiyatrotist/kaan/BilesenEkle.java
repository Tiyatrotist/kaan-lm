package tr.com.tiyatrotist.kaan;

import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.os.Bundle;

/** "Ana ekrana bileşen ekle": sistemin kendi ekleme penceresini açar (Android 8+, başlatıcı destekliyorsa) ve kapanır.
 *  Site ileride ayarlardan intent://ac#Intent;scheme=kaan-bilesen;package=…;end ile açabilir. */
public class BilesenEkle extends Activity {
    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        AppWidgetManager m = getSystemService(AppWidgetManager.class);
        if (m != null && m.isRequestPinAppWidgetSupported()) m.requestPinAppWidget(new ComponentName(this, KaanBileseni.class), null, null);
        finish();
        overridePendingTransition(0, 0);
    }
}
