// Taş yüzeyi: doku üretimi (arka planda) + önbellek, şekil maskesi (clipPath) ve 12 fps nefes; KaanLogo/KSimgesi de buradan yararlanır.
package tr.com.tiyatrotist.kaan.tema

import android.graphics.Bitmap
import android.util.LruCache
import androidx.compose.foundation.layout.Box
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.Stable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.IntSize
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.withContext
import tr.com.tiyatrotist.kaan.mantik.tas.tasUret
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.roundToInt

private val dokuOnbellegi = LruCache<String, List<ImageBitmap>>(24)

/** Doku boyutu: bileşenin piksel boyutu, en çok 2× yoğunluk ve uzun kenarda 512 px. */
internal fun dokuBoyutu(piksel: IntSize, yogunluk: Float): IntSize {
    if (piksel.width < 2 || piksel.height < 2) return IntSize.Zero
    val k = minOf(1f, 2f / yogunluk, 512f / max(piksel.width, piksel.height))
    return IntSize(max(1, (piksel.width * k).roundToInt()), max(1, (piksel.height * k).roundToInt()))
}

/** Aynı tohum aynı faz: logo ile ana ekrandaki logo birebir aynı nefes alır. */
internal fun tasFazi(tohum: Int): Double = (Integer.toUnsignedLong(tohum) % 6283L) / 1000.0

/** Taş dokularını (adet kadar ton alanı) Default'ta üretir; hazır olana kadar null. Boyut değişince eski doku sürer. */
@Composable
internal fun tasDokulari(tohum: Int, piksel: IntSize, adet: Int): List<ImageBitmap>? {
    val b = dokuBoyutu(piksel, LocalDensity.current.density)
    val dokular by produceState<List<ImageBitmap>?>(null, tohum, b, adet) {
        if (b == IntSize.Zero) return@produceState
        val anahtar = "$tohum:${b.width}×${b.height}:$adet"
        dokuOnbellegi.get(anahtar)?.let { value = it; return@produceState }
        delay(120) // boyut hâlâ değişiyorsa (iptal edilir) boşuna üretme
        value = withContext(Dispatchers.Default) {
            tasUret(tohum, b.width, b.height, b.height.toFloat(), adet).map {
                Bitmap.createBitmap(it, b.width, b.height, Bitmap.Config.ARGB_8888).asImageBitmap()
            }.also { dokuOnbellegi.put(anahtar, it) } // bileşen ayrılsa bile biten doku önbellekte kalır
        }
    }
    return dokular
}

/** Kare zamanı (ms, kare saatinden) ve etkinleşme anı; `zaman` okuyan çizim kare başına yenilenir. */
@Stable
internal class KareSaati {
    var zaman by mutableLongStateOf(0L)
    var bas by mutableLongStateOf(0L)
}

/** aktifken kareleri sayar: etkinleşmeden sonraki ilk hizliMs boyunca her kare, sonra ~12 fps. anahtar değişince baştan başlar. */
@Composable
internal fun kareSaati(aktif: Boolean, hizliMs: Long = 0L, anahtar: Any? = null): KareSaati {
    val saat = remember { KareSaati() }
    LaunchedEffect(aktif, anahtar) {
        if (!aktif) return@LaunchedEffect
        saat.zaman = saat.bas // ilk kareye kadar geçen süre 0 sayılır
        val bas = androidx.compose.runtime.withFrameMillis { it }
        saat.bas = bas
        saat.zaman = bas
        while (true) {
            val t = androidx.compose.runtime.withFrameMillis { it }
            saat.zaman = t
            if (t - bas >= hizliMs) delay(83)
        }
    }
    return saat
}

/** Dokuları çizim alanına gerer; ikinci doku varsa nefes alfası ile bindirir. alfa: harf girişi için genel saydamlık. */
internal fun DrawScope.tasBoya(dokular: List<ImageBitmap>, faz: Double, zaman: Long, alfa: Float = 1f) {
    val hedef = IntSize(size.width.roundToInt(), size.height.roundToInt())
    drawImage(dokular[0], dstSize = hedef, alpha = alfa)
    if (dokular.size > 1) {
        val a = (0.5 - 0.5 * cos(zaman / 3800.0 + faz)).toFloat()
        drawImage(dokular[1], dstSize = hedef, alpha = a * alfa)
    }
}

/**
 * Taş dolgulu yüzey. sekil: bileşenin piksel koordinatlarında maske yolu (null = tüm dikdörtgen).
 * canli: animasyonlar açıksa taş yavaşça nefes alır. Doku hazır olana kadar düz vurgu rengi.
 */
@Composable
fun TasYuzey(tohum: Int, sekil: Path?, modifier: Modifier = Modifier, canli: Boolean = false) {
    val context = LocalContext.current
    val kapali = remember(context) { animasyonlarKapali(context) }
    var boyut by remember { mutableStateOf(IntSize.Zero) }
    val nefes = canli && !kapali
    val dokular = tasDokulari(tohum, boyut, if (nefes) 2 else 1)
    val saat = kareSaati(aktif = nefes && dokular != null)
    val faz = remember(tohum) { tasFazi(tohum) }
    val vurgu = LocalKaanRenk.current.vurgu
    Box(
        modifier
            .onSizeChanged { boyut = it }
            .drawBehind {
                fun DrawScope.boya() {
                    if (dokular == null) drawRect(vurgu) else tasBoya(dokular, faz, saat.zaman)
                }
                if (sekil != null) clipPath(sekil) { boya() } else boya()
            },
    )
}
