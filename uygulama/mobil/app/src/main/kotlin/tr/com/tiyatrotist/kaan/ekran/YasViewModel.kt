// Yaş doğrulama ekranının durumu: oturum açma, kareleri sırayla gönderme (biri bitmeden öbürü yok) ve sonuç.
package tr.com.tiyatrotist.kaan.ekran

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.takeWhile
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import tr.com.tiyatrotist.kaan.KaanUygulamasi
import tr.com.tiyatrotist.kaan.mantik.Sonuc
import tr.com.tiyatrotist.kaan.mantik.YasBaslangic
import tr.com.tiyatrotist.kaan.mantik.YasDurumu
import tr.com.tiyatrotist.kaan.mantik.kareSonrasi
import tr.com.tiyatrotist.kaan.mantik.yasBasladi
import tr.com.tiyatrotist.kaan.mantik.yasHatasi
import tr.com.tiyatrotist.kaan.mantik.yasIlerlemesi

/**
 * [ilerleme] halkanın doluluğu (0..1); [ileti] rıza ekranında gösterilen uyarı (başlatılamadı, kamera kapandı...);
 * [riza] açık rıza kutusu: akış rıza ekranına her dönüşte ve sayfadan çıkışta sıfırlanır.
 */
data class YasGorunumu(
    val durum: YasDurumu = YasDurumu.Riza,
    val ilerleme: Float = 0f,
    val ileti: String? = null,
    val riza: Boolean = false,
)

private const val BAGLANTI_KOPTU = "Bağlantı koptu. Yeniden dene."

class YasViewModel(uyg: Application) : AndroidViewModel(uyg) {
    private val kaan = uyg as KaanUygulamasi
    private val _gorunum = MutableStateFlow(YasGorunumu())
    val gorunum: StateFlow<YasGorunumu> = _gorunum.asStateFlow()
    private var baslangic: YasBaslangic? = null
    private var baslatma: Job? = null
    private var dongu: Job? = null

    fun rizaDegistir(v: Boolean) = _gorunum.update { it.copy(riza = v) }

    /** Rıza ekranına döner (sayfa çıkışı, arka plan, kamera hatası); kare döngüsü ve başlatma hemen iptal edilir, rıza kutusu temizlenir. */
    fun sifirla(ileti: String? = null) {
        dongu?.cancel()
        dongu = null
        baslatma?.cancel()
        baslangic = null
        _gorunum.value = YasGorunumu(ileti = ileti)
    }

    /** Kamera açılamadı; yalnız akış sürerken anlamlıdır (geç gelen geri çağrı rıza ekranını bozmasın). */
    fun kameraHatasi(yok: Boolean) {
        val d = _gorunum.value.durum
        if (d != YasDurumu.Basliyor && d !is YasDurumu.Adim) return
        sifirla(if (yok) "Kamera bulunamadı. Kamerası olan bir cihazdan dene." else "Kamera açılamadı. Başka bir uygulama kullanıyor olabilir.")
    }

    /** Kamera izni alındıktan sonra: oturum açar; başarılıysa ekran kamerayı açıp [kareleriBaslat]ı çağırır. */
    fun baslat() {
        if (_gorunum.value.durum == YasDurumu.Basliyor) return
        dongu?.cancel()
        _gorunum.update { YasGorunumu(YasDurumu.Basliyor, riza = it.riza) }
        baslatma = viewModelScope.launch {
            when (val s = kaan.istemci.yasBaslat()) {
                is Sonuc.Basarili ->
                    if (s.deger.adimlar.isEmpty()) {
                        sifirla("Başlatılamadı. Biraz sonra yeniden dene.")
                    } else {
                        baslangic = s.deger
                        _gorunum.update { YasGorunumu(yasBasladi(s.deger), riza = it.riza) }
                    }
                is Sonuc.Basarisiz -> sifirla(s.hata.mesaj)
            }
        }
    }

    /** Kare döngüsünü VM'de başlatır (öncekini keser); sonuç gelince ya da [sifirla]/[kareleriDurdur] ile biter. */
    fun kareleriBaslat(kareler: Flow<ByteArray>) {
        val b = baslangic ?: return
        dongu?.cancel()
        dongu = viewModelScope.launch { kareler.takeWhile { kareIsle(b, it) }.collect { } }
    }

    fun kareleriDurdur() {
        dongu?.cancel()
        dongu = null
    }

    /** true: akış sürsün. Adım durumunda değilse (sıfırlandı, bitti) hiçbir kare gönderilmez. */
    private suspend fun kareIsle(b: YasBaslangic, jpeg: ByteArray): Boolean {
        if (_gorunum.value.durum !is YasDurumu.Adim) return false
        val s = kaan.istemci.yasKare(b.oturum, jpeg)
        currentCoroutineContext().ensureActive()
        val simdiki = _gorunum.value
        if (simdiki.durum !is YasDurumu.Adim) return false // yanıt beklenirken sıfırlandıysa yazma
        when (s) {
            is Sonuc.Basarili -> {
                val yeni = kareSonrasi(simdiki.durum, b, s.deger)
                _gorunum.value = when (yeni) {
                    is YasDurumu.Adim -> simdiki.copy(durum = yeni, ilerleme = yasIlerlemesi(yeni.sira, yeni.oran, b.adimlar.size), ileti = null)
                    YasDurumu.Dogrulandi -> simdiki.copy(durum = yeni, ilerleme = 1f)
                    else -> simdiki.copy(durum = yeni)
                }
                if (yeni == YasDurumu.Dogrulandi) hesabiYenile()
                return yeni is YasDurumu.Adim
            }
            is Sonuc.Basarisiz -> {
                // Ağ kopması akışı keser; yeniden denenebilir (yeni oturum açılır).
                val d = if (s.hata.kod == "baglanti_koptu") YasDurumu.Hata(BAGLANTI_KOPTU, true) else yasHatasi(s.hata) ?: return true // tek kare kaybı akışı bozmaz
                _gorunum.value = simdiki.copy(durum = d)
                return false
            }
        }
    }

    // Ekran kapanıp döngü iptal olsa da yenileme sürsün: viewModelScope.
    private fun hesabiYenile() {
        viewModelScope.launch { (kaan.istemci.ben() as? Sonuc.Basarili)?.let { y -> kaan.ben.update { if (it != null) y.deger.ben else null } } } // çıkıştan sonra gelen yanıt eski hesabı geri getirmesin
    }
}
