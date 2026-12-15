// Kaan teması: Koyu/açık seçimine göre açık/koyu renkleri ve ek renkleri sağlar.
package tr.com.tiyatrotist.kaan.tema

import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider

@Composable
fun KaanTema(koyu: Boolean, icerik: @Composable () -> Unit) {
    CompositionLocalProvider(LocalKaanRenk provides if (koyu) KaanRenkleri.koyuEk else KaanRenkleri.acikEk) {
        MaterialTheme(
            colorScheme = if (koyu) KaanRenkleri.koyu else KaanRenkleri.acik,
            typography = KaanTipografi,
            content = icerik,
        )
    }
}
