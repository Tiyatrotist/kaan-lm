// Gezinme yığını: AnaEtkinlik en üstteki sayfayı çizer, geri tuşu yığını bir geri alır (navigation kitaplığı yok).
package tr.com.tiyatrotist.kaan.ekran

import androidx.lifecycle.ViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update

sealed interface Sayfa {
    data object Sohbet : Sayfa
    data object Paylasimlar : Sayfa
    data object Basvuru : Sayfa
    data class BasvuruDogrula(val jeton: String) : Sayfa
    data object Yas : Sayfa
    data object Yonetim : Sayfa
}

class GezinmeViewModel : ViewModel() {
    private val _yigin = MutableStateFlow<List<Sayfa>>(listOf(Sayfa.Sohbet))
    val yigin: StateFlow<List<Sayfa>> = _yigin.asStateFlow()

    /** Zaten en üstteki sayfa ikinci kez eklenmez. */
    fun ac(s: Sayfa) = _yigin.update { if (it.last() == s) it else it + s }

    /** Kök dışında bir sayfa varsa kapatır ve true döner; kökte false (geri tuşu etkinliği kapatsın). */
    fun geri(): Boolean {
        if (_yigin.value.size <= 1) return false
        _yigin.update { it.dropLast(1) }
        return true
    }

    fun koke() {
        _yigin.value = listOf(Sayfa.Sohbet)
    }
}
