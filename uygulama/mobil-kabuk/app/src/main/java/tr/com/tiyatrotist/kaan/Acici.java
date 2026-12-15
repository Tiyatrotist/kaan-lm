package tr.com.tiyatrotist.kaan;

import android.app.ActivityManager;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;

import com.google.androidbrowserhelper.trusted.LauncherActivity;

/**
 * Uygulamanın girişi (LauncherActivity'nin kendisi). Kaan sekmesi zaten açıkken yeni adresle açılınca (Kaan'a sor, dinlemeden
 * dönüş, bağlantı) Brave sekmeyi öne getirmiyor; saydam LauncherActivity sekmenin ÜSTÜNDE kalıp bütün dokunuşları yutuyordu.
 * Görevde altta bir sekme varken bu ekran hâlâ en üstte ve odaktaysa kendini kapatır; soğuk açılışta (görevde tek etkinlik,
 * açılış ekranı sürerken) dokunulmaz.
 */
public class Acici extends LauncherActivity {
    private final Handler el = new Handler(Looper.getMainLooper());
    private int deneme;

    private final Runnable bak = new Runnable() {
        @Override public void run() {
            if (isFinishing() || isDestroyed()) return;
            if (hasWindowFocus() && ustteVeAltindaSekmeVar()) { finish(); overridePendingTransition(0, 0); return; }
            if (++deneme < 10) el.postDelayed(this, 400);
        }
    };

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        el.postDelayed(bak, 700);
    }

    @Override
    protected void onDestroy() {
        el.removeCallbacks(bak);
        super.onDestroy();
    }

    private boolean ustteVeAltindaSekmeVar() {
        ActivityManager am = getSystemService(ActivityManager.class);
        for (ActivityManager.AppTask g : am.getAppTasks()) {
            ActivityManager.RecentTaskInfo b = g.getTaskInfo();
            if (b.id == getTaskId()) return b.numActivities >= 2 && b.topActivity != null && b.topActivity.getClassName().equals(getClass().getName());
        }
        return false;
    }
}
