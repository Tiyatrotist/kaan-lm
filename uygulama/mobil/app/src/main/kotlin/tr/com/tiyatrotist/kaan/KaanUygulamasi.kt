// Application: istemci ve depoları tek örnek olarak tutar (elle bağımlılık enjeksiyonu).
package tr.com.tiyatrotist.kaan

import android.app.Application
import kotlinx.coroutines.flow.MutableStateFlow
import tr.com.tiyatrotist.kaan.ag.KaanIstemci
import tr.com.tiyatrotist.kaan.ag.OkHttpKaanIstemci
import tr.com.tiyatrotist.kaan.ag.sahteIstemci
import tr.com.tiyatrotist.kaan.depo.AyarDeposu
import tr.com.tiyatrotist.kaan.depo.ArsivDeposu
import tr.com.tiyatrotist.kaan.mantik.Ben

class KaanUygulamasi : Application() {
    val ayarDeposu: AyarDeposu by lazy { AyarDeposu(this) }
    val arsivDeposu: ArsivDeposu by lazy { ArsivDeposu(this) }

    /** Oturumdaki hesap (rol, rıza, yaş); SohbetViewModel.benYenile yazar, çıkışta null. Diğer ekranlar buradan okur. */
    val ben = MutableStateFlow<Ben?>(null)

    @Volatile private var mevcutIstemci: KaanIstemci? = null

    /** Sahte sunucu ayarına göre seçilen tekil istemci; ViewModel her çağrıda buradan okur. */
    val istemci: KaanIstemci
        get() = mevcutIstemci ?: synchronized(this) { mevcutIstemci ?: kur().also { mevcutIstemci = it } }

    /** Sahte sunucu anahtarı değişince çağrılır; bir sonraki `istemci` okuması yenisini alır. */
    fun istemciyiYenidenKur() {
        synchronized(this) { mevcutIstemci = kur() }
    }

    private fun kur(): KaanIstemci =
        if (BuildConfig.DEBUG && ayarDeposu.degerler.value.sahteSunucu) sahteIstemci() ?: OkHttpKaanIstemci(this)
        else OkHttpKaanIstemci(this)
}
