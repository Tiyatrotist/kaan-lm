// Sitenin yazı tipleri: arayüz (Red Hat Text), başlık (Red Hat Display), cevap metni (Noto Serif, değişken).
package tr.com.tiyatrotist.kaan.tema

import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import tr.com.tiyatrotist.kaan.R

@OptIn(ExperimentalTextApi::class)
object KaanYazi {
    val arayuz = FontFamily(
        Font(R.font.red_hat_text_regular, FontWeight.Normal),
        Font(R.font.red_hat_text_medium, FontWeight.Medium),
    )
    val baslik = FontFamily(
        Font(R.font.red_hat_display_medium, FontWeight.Medium),
        Font(R.font.red_hat_display_bold, FontWeight.Bold),
    )
    // minSdk 33: değişken TTF okunur; her ağırlık kendi eksen ayarıyla tanımlanır.
    val yazi = FontFamily(
        degisken(FontWeight.Normal),
        degisken(FontWeight.SemiBold),
        degisken(FontWeight.Bold),
    )

    private fun degisken(agirlik: FontWeight) = Font(
        R.font.noto_serif,
        agirlik,
        variationSettings = FontVariation.Settings(FontVariation.weight(agirlik.weight)),
    )
}
