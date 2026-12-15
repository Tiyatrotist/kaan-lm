package tr.com.tiyatrotist.kaan;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;


/** "Kaan'a sor": seçili/paylaşılan metni sitenin ?soru= adresiyle açar. Site metni yazı kutusuna koyar, kullanıcı onaylamadan göndermez. */
public class KaanaSor extends Activity {
    private static final int EN_FAZLA = 2000;   // sitedeki yazı kutusunun sınırı

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Intent gelen = getIntent();
        CharSequence metin = Intent.ACTION_PROCESS_TEXT.equals(gelen.getAction())
                ? gelen.getCharSequenceExtra(Intent.EXTRA_PROCESS_TEXT)
                : gelen.getCharSequenceExtra(Intent.EXTRA_TEXT);
        Uri.Builder adres = Uri.parse(getString(R.string.site)).buildUpon();
        if (metin != null) {
            String s = metin.toString().trim();
            if (s.length() > EN_FAZLA) s = s.substring(0, EN_FAZLA);
            if (!s.isEmpty()) adres.encodedFragment("soru=" + Uri.encode(s));   // # ile: açık sekme yeniden yüklenmez
        }
        startActivity(new Intent(this, Acici.class)
                .setAction(Intent.ACTION_VIEW)
                .setData(adres.build())
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP));
        finish();
    }
}
