// Dış bağlantılar: adresi tarayıcıda açar; kaynak adresleri yalnız üç Türkçe viki sitesine gider.
package tr.com.tiyatrotist.kaan.ekran

import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import android.net.Uri
import tr.com.tiyatrotist.kaan.mantik.Kaynak

/** Tarayıcı yoksa sessizce vazgeçer. */
fun tarayicidaAc(context: Context, adres: String) {
    try {
        context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(adres)))
    } catch (e: ActivityNotFoundException) {
        // açılacak uygulama yok; yapılacak bir şey yok
    }
}

/** Kaynağın sayfası; bilinmeyen kaynakta null (bağlantı uydurulmaz). */
fun kaynakAdresi(k: Kaynak): String? {
    val kok = when (k.kaynak) {
        "Vikipedi" -> "https://tr.wikipedia.org/wiki/"
        "Vikisözlük" -> "https://tr.wiktionary.org/wiki/"
        "Vikikaynak" -> "https://tr.wikisource.org/wiki/"
        else -> return null
    }
    val baslik = k.baslik.trim()
    return if (baslik.isEmpty()) null else kok + Uri.encode(baslik.replace(' ', '_'))
}
