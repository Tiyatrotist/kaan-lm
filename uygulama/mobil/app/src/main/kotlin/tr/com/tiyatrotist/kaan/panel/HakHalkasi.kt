// Hak halkası: harcanan günlük token oranını gösteren içi boş halka; dokununca ayrıntı kartı açılır.
package tr.com.tiyatrotist.kaan.panel

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import java.text.NumberFormat
import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale
import kotlin.math.roundToInt
import tr.com.tiyatrotist.kaan.mantik.HakBilgisi
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk
import tr.com.tiyatrotist.kaan.tema.kaanGecis

private val TR = Locale.forLanguageTag("tr-TR")
private val SAAT_BICIMI = DateTimeFormatter.ofPattern("HH:mm", TR)

/** `yenilenme` (ISO-8601, ofsetli) cihaz saat diliminde `HH:mm`; çözülemezse null (saat gösterilmez). */
internal fun yenilenmeSaati(yenilenme: String): String? = runCatching {
    OffsetDateTime.parse(yenilenme).atZoneSameInstant(ZoneId.systemDefault()).format(SAAT_BICIMI)
}.getOrNull()

/** Harcanan oran 0..1; kalan yoksa toplam 0 olsa bile 1. */
internal fun hakOrani(hak: HakBilgisi): Float = when {
    hak.tokenKalan <= 0 -> 1f
    hak.tokenToplam > 0 -> (hak.tokenKullanilan.toFloat() / hak.tokenToplam).coerceIn(0f, 1f)
    else -> 0f
}

/** Dolu kısım harcananı gösterir; >=%90 mercan, kalan 0 ise hata rengi. [hak] null ise hiçbir şey çizilmez. */
@Composable
fun HakHalkasi(hak: HakBilgisi?, modifier: Modifier = Modifier, boyut: Dp = 24.dp) {
    if (hak == null) return
    val renk = LocalKaanRenk.current
    val oran = hakOrani(hak)
    val yuzde = (oran * 100).roundToInt() // eşik ve kartta yazan aynı yuvarlanmış değerden
    val hedefRenk = when {
        hak.tokenKalan <= 0 -> renk.hata
        yuzde >= 90 -> renk.mercan
        else -> renk.vurgu
    }
    val dolu by animateColorAsState(hedefRenk, kaanGecis(), label = "halkaRengi")
    val sweep by animateFloatAsState(oran, kaanGecis(), label = "halkaOrani")
    val iz = renk.sinir.copy(alpha = 0.5f)
    var acik by rememberSaveable { mutableStateOf(false) }

    Box(
        modifier
            .size(maxOf(48.dp, boyut)) // dokunma hedefi
            .clip(CircleShape)
            .clickable(role = Role.Button) { acik = true }
            .semantics {
                contentDescription = "Kullanım hakkı"
                stateDescription = "%$yuzde kullanıldı"
            },
        contentAlignment = Alignment.Center,
    ) {
        Canvas(Modifier.size(boyut)) {
            val kalinlik = (boyut / 8).toPx()
            val konum = Offset(kalinlik / 2, kalinlik / 2)
            val alan = Size(size.width - kalinlik, size.height - kalinlik)
            drawArc(iz, 0f, 360f, false, konum, alan, style = Stroke(kalinlik))
            if (sweep > 0f) {
                drawArc(dolu, -90f, 360f * sweep, false, konum, alan, style = Stroke(kalinlik, cap = StrokeCap.Round))
            }
        }
        DropdownMenu(expanded = acik, onDismissRequest = { acik = false }) {
            Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("%$yuzde kullanıldı", style = MaterialTheme.typography.titleSmall)
                Text("${NumberFormat.getIntegerInstance(TR).format(hak.tokenKalan.coerceAtLeast(0))} token kaldı", style = MaterialTheme.typography.bodyMedium)
                Text("≈ ${hak.tahminiCevap} cevap", style = MaterialTheme.typography.bodyMedium)
                yenilenmeSaati(hak.yenilenme)?.let { Text("Yenilenme: $it", style = MaterialTheme.typography.bodyMedium) }
            }
        }
    }
}
