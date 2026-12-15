// Dairesel tema geçişi: tema değişince eski görünümün görüntüsü üstte kalır, dokunma noktasından büyüyen delikten yeni tema görünür.
package tr.com.tiyatrotist.kaan.tema

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.tween
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.ProvidableCompositionLocal
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.graphics.ClipOp
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.graphics.layer.*
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.positionInRoot
import androidx.compose.ui.graphics.rememberGraphicsLayer
import androidx.compose.ui.platform.LocalContext
import kotlinx.coroutines.CancellationException
import kotlin.math.hypot
import kotlin.math.max

/** Tema düğmesinin dokunma noktası (kök koordinatı, o pencerenin köküne göre); geçiş bunu okur, kök temizler. Yoksa ekran ortası. */
val LocalTemaGecisNoktasi: ProvidableCompositionLocal<MutableState<Offset?>> =
    staticCompositionLocalOf { mutableStateOf<Offset?>(null) }

/** Geçerli hedef tema (geçiş sürerken "uygulanan"dan önde olabilir); ayar sayfası katmanı ve seçenekler bunu okur. */
val LocalTemaHedefKoyu: ProvidableCompositionLocal<Boolean> = staticCompositionLocalOf { false }

private const val GECIS_MS = 700

/** Uygulama kökü: tüm içeriği dairesel geçişle sarar, dokunma noktası ve hedef temayı alt ağaca (pencereler dahil) sağlar. */
@Composable
fun TemaGecisiKoku(koyu: Boolean, content: @Composable () -> Unit) {
    val nokta = remember { mutableStateOf<Offset?>(null) }
    CompositionLocalProvider(LocalTemaGecisNoktasi provides nokta, LocalTemaHedefKoyu provides koyu) {
        Gecis(koyu, nokta, temizle = true, modifier = Modifier.fillMaxSize(), content = content)
    }
}

/** Ayrı pencerede (ör. ayarlar sayfası) açılan içerik için aynı geçiş; kökle birlikte açılır, noktayı kök temizler. */
@Composable
fun TemaGecisiKatmani(modifier: Modifier = Modifier, content: @Composable () -> Unit) {
    Gecis(LocalTemaHedefKoyu.current, LocalTemaGecisNoktasi.current, temizle = false, modifier = modifier, content = content)
}

/**
 * [koyu]: hedef tema. İçerik, geçiş bitene dek "uygulanan" temayla çizilir: önce eski görünüm görüntülenir,
 * sonra yeni tema uygulanır, sonra eski görüntüdeki delik büyür. Görüntü alınamazsa ya da animasyonlar kapalıysa anında geçer.
 */
@Composable
private fun Gecis(koyu: Boolean, nokta: MutableState<Offset?>, temizle: Boolean, modifier: Modifier, content: @Composable () -> Unit) {
    val context = LocalContext.current
    val kapali = remember(context) { animasyonlarKapali(context) }
    val katman = rememberGraphicsLayer()
    var uygulanan by remember { mutableStateOf(koyu) }
    var eski by remember { mutableStateOf<ImageBitmap?>(null) }
    var merkez by remember { mutableStateOf<Offset?>(null) }
    var konum by remember { mutableStateOf(Offset.Zero) } // kutunun pencere köküne göre yeri (nokta kök koordinatında)
    val ilerleme = remember { Animatable(0f) }

    LaunchedEffect(koyu) {
        if (koyu == uygulanan) return@LaunchedEffect
        val tiklanan = nokta.value // kök ve katman aynı karede okur; temizleme yalnız kökte ve sonradan
        val goruntu = if (kapali) {
            null
        } else {
            try {
                katman.toImageBitmap() // yeni tema uygulanmadan önce
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                null
            }
        }
        if (goruntu == null) {
            uygulanan = koyu
            if (temizle) nokta.value = null
            return@LaunchedEffect
        }
        ilerleme.snapTo(0f)
        merkez = tiklanan
        eski = goruntu
        uygulanan = koyu // görüntü ve yeni tema aynı karede başlar
        try {
            ilerleme.animateTo(1f, tween(GECIS_MS, easing = easeCikis))
        } finally {
            eski = null
            if (temizle) nokta.value = null
        }
    }

    KaanTema(uygulanan) {
        Box(
            modifier.onGloballyPositioned { konum = it.positionInRoot() }.drawWithContent {
                katman.record { this@drawWithContent.drawContent() }
                drawLayer(katman)
                val g = eski
                if (g != null) {
                    val m = merkez?.let { it - konum } ?: center
                    val yaricap = max(
                        max(hypot(m.x, m.y), hypot(size.width - m.x, m.y)),
                        max(hypot(m.x, size.height - m.y), hypot(size.width - m.x, size.height - m.y)),
                    )
                    val delik = Path().apply { addOval(Rect(m, ilerleme.value * yaricap)) }
                    clipPath(delik, ClipOp.Difference) { drawImage(g) }
                }
            },
        ) {
            // Scaffold/Surface dışındaki tam ekran sayfalarda renksiz Text siyaha düşmesin (koyu tema).
            CompositionLocalProvider(LocalContentColor provides MaterialTheme.colorScheme.onBackground) { content() }
        }
    }
}
