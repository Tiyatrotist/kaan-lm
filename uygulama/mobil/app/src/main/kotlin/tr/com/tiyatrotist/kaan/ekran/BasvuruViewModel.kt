// Başvuru formunun gönderim durumu ve doğrulama bağlantısının sonucu; ekran dönse de yeniden istek atılmaz.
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
import tr.com.tiyatrotist.kaan.mantik.BasvuruIstegi
import tr.com.tiyatrotist.kaan.mantik.Sonuc

data class BasvuruDurumu(
    val gonderiliyor: Boolean = false,
    val hata: String? = null,
    val gonderilenEposta: String? = null, // dolu = form yerine "E-postanı kontrol et" gösterilir
)

/** [hata] true ise başlık "Bağlantı çalışmadı" ve "Yeniden başvur" sunulur. */
sealed interface DogrulamaDurumu {
    data object Bekliyor : DogrulamaDurumu
    data class Bitti(val baslik: String, val metin: String, val hata: Boolean) : DogrulamaDurumu
}

class BasvuruViewModel(uyg: Application) : AndroidViewModel(uyg) {
    private val kaan = uyg as KaanUygulamasi
    private val _durum = MutableStateFlow(BasvuruDurumu())
    val durum: StateFlow<BasvuruDurumu> = _durum.asStateFlow()
    private val _dogrulama = MutableStateFlow<DogrulamaDurumu>(DogrulamaDurumu.Bekliyor)
    val dogrulama: StateFlow<DogrulamaDurumu> = _dogrulama.asStateFlow()
    private var dogrulananJeton: String? = null

    private var sifirlandi = false // bu açılış için form sıfırlandı mı (ekran dönünce yeniden sıfırlanmasın)

    /** Sayfa açılınca ekran çağırır; açılış başına bir kez sıfırlar (VM ekran dönmesinden sağ çıkar, çağrı tekrarlanabilir). */
    fun acildi() {
        if (sifirlandi) return
        sifirlandi = true
        _durum.value = BasvuruDurumu()
    }

    /** Sayfa yığından çıkınca (AnaEtkinlik): sonraki açılış yeniden sıfırlanır, yarım kalan gönderim sonucu kalmaz. */
    fun kapandi() {
        sifirlandi = false
        _durum.value = BasvuruDurumu()
    }

    fun gonder(i: BasvuruIstegi) {
        if (_durum.value.gonderiliyor) return
        _durum.value = BasvuruDurumu(gonderiliyor = true)
        viewModelScope.launch {
            when (val s = kaan.istemci.basvur(i)) {
                is Sonuc.Basarili -> _durum.value = BasvuruDurumu(gonderilenEposta = i.eposta)
                is Sonuc.Basarisiz -> _durum.value = BasvuruDurumu(hata = s.hata.mesaj)
            }
        }
    }

    fun hataSil() = _durum.update { it.copy(hata = null) }

    /** Aynı jeton için bir kez doğrular; dönüş ya da yeniden çizimde sonuç korunur. */
    fun dogrula(jeton: String) {
        if (dogrulananJeton == jeton) return
        dogrulananJeton = jeton
        _dogrulama.value = DogrulamaDurumu.Bekliyor
        viewModelScope.launch {
            _dogrulama.value = when (val s = kaan.istemci.basvuruDogrula(jeton)) {
                is Sonuc.Basarili ->
                    if (s.deger == "onaylandi") DogrulamaDurumu.Bitti(
                        "Başvurun zaten onaylandı",
                        "Davet kodun e-postana gönderildi. Postadaki “Kaan’ı aç” düğmesiyle giriş yapabilirsin.",
                        hata = false,
                    ) else DogrulamaDurumu.Bitti(
                        "Başvurun alındı",
                        "Adresin doğrulandı. Başvurunu okuyup kontenjan açıldıkça davet kodunu e-postana göndereceğiz. Teşekkürler!",
                        hata = false,
                    )
                is Sonuc.Basarisiz -> DogrulamaDurumu.Bitti("Bağlantı çalışmadı", s.hata.mesaj, hata = true)
            }
        }
    }
}
