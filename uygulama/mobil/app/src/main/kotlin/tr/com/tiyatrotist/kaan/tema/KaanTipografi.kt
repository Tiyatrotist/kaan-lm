// Material 3 varsayılan ölçüleri; display/headline/title başlık, body/label arayüz yazı tipiyle.
package tr.com.tiyatrotist.kaan.tema

import androidx.compose.material3.Typography

private val varsayilan = Typography()

val KaanTipografi = Typography(
    displayLarge = varsayilan.displayLarge.copy(fontFamily = KaanYazi.baslik),
    displayMedium = varsayilan.displayMedium.copy(fontFamily = KaanYazi.baslik),
    displaySmall = varsayilan.displaySmall.copy(fontFamily = KaanYazi.baslik),
    headlineLarge = varsayilan.headlineLarge.copy(fontFamily = KaanYazi.baslik),
    headlineMedium = varsayilan.headlineMedium.copy(fontFamily = KaanYazi.baslik),
    headlineSmall = varsayilan.headlineSmall.copy(fontFamily = KaanYazi.baslik),
    titleLarge = varsayilan.titleLarge.copy(fontFamily = KaanYazi.baslik),
    titleMedium = varsayilan.titleMedium.copy(fontFamily = KaanYazi.baslik),
    titleSmall = varsayilan.titleSmall.copy(fontFamily = KaanYazi.baslik),
    bodyLarge = varsayilan.bodyLarge.copy(fontFamily = KaanYazi.arayuz),
    bodyMedium = varsayilan.bodyMedium.copy(fontFamily = KaanYazi.arayuz),
    bodySmall = varsayilan.bodySmall.copy(fontFamily = KaanYazi.arayuz),
    labelLarge = varsayilan.labelLarge.copy(fontFamily = KaanYazi.arayuz),
    labelMedium = varsayilan.labelMedium.copy(fontFamily = KaanYazi.arayuz),
    labelSmall = varsayilan.labelSmall.copy(fontFamily = KaanYazi.arayuz),
)
