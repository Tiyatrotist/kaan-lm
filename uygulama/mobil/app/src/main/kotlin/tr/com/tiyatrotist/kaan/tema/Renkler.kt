// Kaan renk paleti (web tokenlar.css ile aynı): açık/koyu ColorScheme ve ek renkler.
package tr.com.tiyatrotist.kaan.tema

import androidx.compose.material3.ColorScheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

/** ColorScheme'de karşılığı olmayan ek renkler; `LocalKaanRenk.current` ile okunur. */
@Immutable
class KaanEkRenkleri(
    val murekkep2: Color,
    val cizgi: Color,
    val sinir: Color,
    val mercan: Color,
    val vurgu: Color,
    val vurguUstu: Color,
    val hata: Color,
    val tamam: Color,
    val cizgiGuclu: Color,
)

object KaanRenkleri {
    private val acikZemin = Color(0xFFF3F4F4)
    private val acikYuzey = Color(0xFFFCFCFC)
    private val acikYuzey2 = Color(0xFFE7E9E9)
    private val acikMurekkep = Color(0xFF1A1C1D)
    private val acikMurekkep2 = Color(0xFF586062)
    private val acikCizgi = Color(0xFFDADDDD)
    private val acikSinir = Color(0xFF868D8F)
    private val acikVurgu = Color(0xFF066B65)
    private val acikVurguUstu = Color(0xFFF0FFFD)
    private val acikMercan = Color(0xFFE4572E)
    private val acikHata = Color(0xFFB3361A)
    private val acikTamam = Color(0xFF1F8A5B)
    private val acikCizgiGuclu = Color(0xFFBEC3C4)

    private val koyuZemin = Color(0xFF17181A)
    private val koyuYuzey = Color(0xFF1F2123)
    private val koyuYuzey2 = Color(0xFF292C2E)
    private val koyuMurekkep = Color(0xFFECEFEF)
    private val koyuMurekkep2 = Color(0xFFA2A8AB)
    private val koyuCizgi = Color(0xFF2D3032)
    private val koyuSinir = Color(0xFF6F767A)
    private val koyuVurgu = Color(0xFF4FD0BF)
    private val koyuVurguUstu = Color(0xFF06201D)
    private val koyuMercan = Color(0xFFFF7A55)
    private val koyuHata = Color(0xFFFF8F6D)
    private val koyuTamam = Color(0xFF5CCB8A)
    private val koyuCizgiGuclu = Color(0xFF404447)

    val acik: ColorScheme = lightColorScheme(
        primary = acikVurgu,
        onPrimary = acikVurguUstu,
        primaryContainer = acikYuzey2,
        onPrimaryContainer = acikMurekkep,
        inversePrimary = koyuVurgu,
        secondary = acikVurgu,
        onSecondary = acikVurguUstu,
        secondaryContainer = acikYuzey2,
        onSecondaryContainer = acikMurekkep,
        tertiary = acikMercan,
        onTertiary = Color.White,
        tertiaryContainer = acikYuzey2,
        onTertiaryContainer = acikMurekkep,
        background = acikZemin,
        onBackground = acikMurekkep,
        surface = acikYuzey,
        onSurface = acikMurekkep,
        surfaceVariant = acikYuzey2,
        onSurfaceVariant = acikMurekkep2,
        surfaceTint = acikVurgu,
        inverseSurface = acikMurekkep,
        inverseOnSurface = acikZemin,
        scrim = Color.Black,
        surfaceDim = acikYuzey2,
        surfaceBright = acikYuzey,
        surfaceContainerLowest = acikYuzey,
        surfaceContainerLow = acikYuzey,
        surfaceContainer = acikYuzey,
        surfaceContainerHigh = acikYuzey2,
        surfaceContainerHighest = acikYuzey2,
        outline = acikSinir,
        outlineVariant = acikCizgi,
        error = acikHata,
        onError = Color.White,
        errorContainer = acikYuzey2,
        onErrorContainer = acikHata,
    )

    val koyu: ColorScheme = darkColorScheme(
        primary = koyuVurgu,
        onPrimary = koyuVurguUstu,
        primaryContainer = koyuYuzey2,
        onPrimaryContainer = koyuMurekkep,
        inversePrimary = acikVurgu,
        secondary = koyuVurgu,
        onSecondary = koyuVurguUstu,
        secondaryContainer = koyuYuzey2,
        onSecondaryContainer = koyuMurekkep,
        tertiary = koyuMercan,
        onTertiary = koyuZemin,
        tertiaryContainer = koyuYuzey2,
        onTertiaryContainer = koyuMurekkep,
        background = koyuZemin,
        onBackground = koyuMurekkep,
        surface = koyuYuzey,
        onSurface = koyuMurekkep,
        surfaceVariant = koyuYuzey2,
        onSurfaceVariant = koyuMurekkep2,
        surfaceTint = koyuVurgu,
        inverseSurface = koyuMurekkep,
        inverseOnSurface = koyuZemin,
        scrim = Color.Black,
        surfaceDim = koyuZemin,
        surfaceBright = koyuYuzey2,
        surfaceContainerLowest = koyuYuzey,
        surfaceContainerLow = koyuYuzey,
        surfaceContainer = koyuYuzey,
        surfaceContainerHigh = koyuYuzey2,
        surfaceContainerHighest = koyuYuzey2,
        outline = koyuSinir,
        outlineVariant = koyuCizgi,
        error = koyuHata,
        onError = koyuZemin,
        errorContainer = koyuYuzey2,
        onErrorContainer = koyuHata,
    )

    val acikEk = KaanEkRenkleri(
        murekkep2 = acikMurekkep2,
        cizgi = acikCizgi,
        sinir = acikSinir,
        mercan = acikMercan,
        vurgu = acikVurgu,
        vurguUstu = acikVurguUstu,
        hata = acikHata,
        tamam = acikTamam,
        cizgiGuclu = acikCizgiGuclu,
    )

    val koyuEk = KaanEkRenkleri(
        murekkep2 = koyuMurekkep2,
        cizgi = koyuCizgi,
        sinir = koyuSinir,
        mercan = koyuMercan,
        vurgu = koyuVurgu,
        vurguUstu = koyuVurguUstu,
        hata = koyuHata,
        tamam = koyuTamam,
        cizgiGuclu = koyuCizgiGuclu,
    )
}

/** Geçerli temanın ek renkleri; `KaanTema` içinde sağlanır. */
val LocalKaanRenk = staticCompositionLocalOf { KaanRenkleri.acikEk }
