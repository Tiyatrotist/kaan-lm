// Hesap tarafının durumu: oturumdaki hesap (KaanUygulamasi.ben), açık cihazlar, rıza (pencere + anahtarlar) ve paylaştıkların listesi.
package tr.com.tiyatrotist.kaan.ekran

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import tr.com.tiyatrotist.kaan.KaanUygulamasi
import tr.com.tiyatrotist.kaan.mantik.Ben
import tr.com.tiyatrotist.kaan.mantik.CihazListesi
import tr.com.tiyatrotist.kaan.mantik.PaylasimKaydi
import tr.com.tiyatrotist.kaan.mantik.Riza
import tr.com.tiyatrotist.kaan.mantik.Sonuc

data class HesapDurumu(
    val ben: Ben? = null,
    val cihazlar: CihazListesi? = null, // null = yüklenmedi ya da alınamadı (site de bölümü gizler)
    val yukleniyor: Boolean = false,
    val hata: String? = null,
    val rizaPenceresi: Boolean = false,
    val isleniyor: Boolean = false, // rıza kaydı sürüyor
    val rizaHatasi: String? = null,
    val paylasimlar: List<PaylasimKaydi>? = null, // null = yüklenmedi
    val paylasimHatasi: String? = null,
)

class HesapViewModel(uyg: Application) : AndroidViewModel(uyg) {
    private val kaan = uyg as KaanUygulamasi
    private val istemci get() = kaan.istemci // sahte sunucu değişince yenisi kurulur; önbelleğe alınmaz
    private val _durum = MutableStateFlow(HesapDurumu(ben = kaan.ben.value))
    val durum: StateFlow<HesapDurumu> = _durum.asStateFlow()

    init {
        viewModelScope.launch {
            kaan.ben.collect { b ->
                // Giriş sonrası bir kez: onaysız hesap için bu cihazda henüz sorulmadıysa rıza penceresi açılır.
                val sor = b != null && !b.riza.onaylandi && !kaan.ayarDeposu.rizaSoruldu(b.kullanici.id)
                _durum.update {
                    // Çıkışta ya da hesap değişince önceki kullanıcının listesi, hataları, penceresi bir sonrakine kalmasın.
                    if (b == null || b.kullanici.id != it.ben?.kullanici?.id) HesapDurumu(ben = b, rizaPenceresi = sor)
                    else it.copy(ben = b, rizaPenceresi = it.rizaPenceresi || sor)
                }
            }
        }
    }

    fun cihazlariYukle() {
        viewModelScope.launch { yukle() }
    }

    private suspend fun yukle() {
        _durum.update { it.copy(yukleniyor = true) }
        when (val s = istemci.cihazlar()) {
            is Sonuc.Basarili -> _durum.update { it.copy(cihazlar = s.deger, hata = null, yukleniyor = false) }
            is Sonuc.Basarisiz -> _durum.update { it.copy(cihazlar = null, hata = s.hata.mesaj, yukleniyor = false) }
        }
    }

    /** Başka cihazın oturumunu kapatır; sonuç ne olursa liste yenilenir (site gibi). */
    fun cihazCikar(id: String) {
        viewModelScope.launch {
            val hata = (istemci.cihazCikar(id) as? Sonuc.Basarisiz)?.hata?.mesaj
            yukle()
            if (hata != null) _durum.update { it.copy(hata = hata) }
        }
    }

    private suspend fun benYenile() {
        (istemci.ben() as? Sonuc.Basarili)?.let { y -> kaan.ben.update { if (it != null) y.deger.ben else null } } // çıkıştan sonra gelen yanıt eski hesabı geri getirmesin
    }

    /** Hep paylaş: pencere onaylı hesapta da açılabilir. */
    fun rizaPenceresiAc() = _durum.update { it.copy(rizaPenceresi = true, rizaHatasi = null) }

    /** Kapatılırsa hiçbir şey gönderilmez; yalnız bu hesap için "soruldu" işaretlenir. */
    fun rizaPenceresiKapat() {
        _durum.value.ben?.let { kaan.ayarDeposu.rizaSorulduYaz(it.kullanici.id) }
        _durum.update { it.copy(rizaPenceresi = false, rizaHatasi = null) }
    }

    /** Pencerede "Devam et" ve Ayarlar anahtarları: rıza gönderilir, hesap bilgisi tazelenir. */
    fun rizaKaydet(degerlendirme: Boolean, egitim: Boolean, basarinca: () -> Unit = {}) {
        if (_durum.value.isleniyor) return
        _durum.update { it.copy(isleniyor = true, rizaHatasi = null) }
        viewModelScope.launch {
            when (val s = istemci.rizaGonder(degerlendirme, egitim)) {
                is Sonuc.Basarili -> {
                    _durum.value.ben?.let { b ->
                        kaan.ayarDeposu.rizaSorulduYaz(b.kullanici.id)
                        kaan.ben.value = b.copy(riza = Riza(degerlendirme, egitim, onaylandi = true)) // yenileme gecikse de otomatik paylaşım doğru kalsın
                    }
                    _durum.update { it.copy(isleniyor = false, rizaPenceresi = false) }
                    basarinca()
                    benYenile()
                }
                is Sonuc.Basarisiz -> _durum.update { it.copy(isleniyor = false, rizaHatasi = s.hata.mesaj) }
            }
        }
    }

    fun paylasimlariYukle() {
        viewModelScope.launch {
            when (val s = istemci.paylasimlar()) {
                is Sonuc.Basarili -> _durum.update { it.copy(paylasimlar = s.deger, paylasimHatasi = null) }
                is Sonuc.Basarisiz -> _durum.update { it.copy(paylasimHatasi = s.hata.mesaj) }
            }
        }
    }

    /** [yerel]: sohbetlerdeki "paylaşıldı" işaretini kaldırır (istemci kimlikleri; null = hepsi). */
    fun paylasimSil(k: PaylasimKaydi, yerel: (Set<String>?) -> Unit) {
        viewModelScope.launch {
            when (val s = istemci.paylasimSil(k.id)) {
                is Sonuc.Basarili -> {
                    _durum.update { d -> d.copy(paylasimlar = d.paylasimlar?.filterNot { it.id == k.id }, paylasimHatasi = null) }
                    yerel(setOf(k.istemciId))
                    benYenile()
                }
                is Sonuc.Basarisiz -> _durum.update { it.copy(paylasimHatasi = s.hata.mesaj) }
            }
        }
    }

    fun tumPaylasimlariSil(yerel: (Set<String>?) -> Unit) {
        viewModelScope.launch {
            when (val s = istemci.tumPaylasimlariSil()) {
                is Sonuc.Basarili -> {
                    _durum.update { it.copy(paylasimlar = emptyList(), paylasimHatasi = null) }
                    yerel(null)
                    benYenile()
                }
                is Sonuc.Basarisiz -> _durum.update { it.copy(paylasimHatasi = s.hata.mesaj) }
            }
        }
    }
}
