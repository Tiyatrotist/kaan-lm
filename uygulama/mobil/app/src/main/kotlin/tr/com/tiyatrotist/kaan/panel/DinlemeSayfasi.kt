// Dinleme sayfasının içeriği: "Dinliyorum…", canlı metin (sözcükler solarak yükselir), ses çubukları, İptal / Bitir.
package tr.com.tiyatrotist.kaan.panel

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.focusable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Close
import androidx.compose.material3.FilledIconButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.IconButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.lerp
import androidx.compose.ui.unit.sp
import tr.com.tiyatrotist.kaan.mantik.SesDurumu
import tr.com.tiyatrotist.kaan.mantik.mesaj
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk
import tr.com.tiyatrotist.kaan.tema.animasyonlarKapali
import tr.com.tiyatrotist.kaan.tema.kaanGecis

// Çubukların sesle oynama oranı: ortadaki en hareketli.
private val CUBUK_ORANLARI = floatArrayOf(0.55f, 0.85f, 1f, 0.85f, 0.55f)

@Composable
fun DinlemeSayfasi(durum: SesDurumu, iptal: () -> Unit, bitir: () -> Unit) {
    val renk = LocalKaanRenk.current
    val hata = durum as? SesDurumu.Hatali
    val metin = when (durum) {
        is SesDurumu.Dinliyor -> durum.araMetin
        is SesDurumu.Cozuluyor -> durum.araMetin
        else -> ""
    }
    val duzey = (durum as? SesDurumu.Dinliyor)?.duzey ?: 0f
    // Sayfa açılınca ekran okuyucu odağı başlığa gelsin ("Dinliyorum…" okunur); başlık metni değişince (Hazırlanıyor… -> Dinliyorum…) liveRegion duyurur; canlı tanıma metni duyurulmaz.
    val baslikOdagi = remember { FocusRequester() }
    LaunchedEffect(Unit) { runCatching { baslikOdagi.requestFocus() } }

    Column(Modifier.fillMaxSize().padding(24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Text(
            when {
                hata != null -> hata.neden.mesaj()
                durum is SesDurumu.Hazirlaniyor -> "Hazırlanıyor…"
                else -> "Dinliyorum…"
            },
            style = MaterialTheme.typography.titleMedium,
            color = if (hata != null) MaterialTheme.colorScheme.onSurface else renk.vurgu,
            modifier = Modifier.focusRequester(baslikOdagi).focusable().semantics { liveRegion = LiveRegionMode.Polite },
        )
        Box(Modifier.weight(1f).fillMaxWidth().padding(vertical = 16.dp)) {
            if (hata == null) CanliMetin(metin)
        }
        Cubuklar(duzey)
        Row(
            Modifier.fillMaxWidth().padding(top = 16.dp),
            horizontalArrangement = Arrangement.Center,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = iptal, modifier = Modifier.size(56.dp)) {
                Icon(Icons.Filled.Close, contentDescription = "İptal")
            }
            Box(Modifier.width(48.dp))
            FilledIconButton(
                onClick = bitir,
                enabled = durum is SesDurumu.Dinliyor,
                modifier = Modifier.size(56.dp),
                colors = IconButtonDefaults.filledIconButtonColors(containerColor = renk.vurgu, contentColor = renk.vurguUstu),
            ) {
                Icon(Icons.Filled.Check, contentDescription = "Bitir")
            }
        }
    }
}

/** Sözcükler dizinle anahtarlanır: kısmi sonuç eski sözcüğü düzeltse animasyon tekrarlanmaz, yalnız yeni gelen solarak yükselir. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun CanliMetin(metin: String) {
    val sozcukler = remember(metin) { metin.split(' ').filter { it.isNotEmpty() } }
    val kaydirma = rememberScrollState()
    LaunchedEffect(sozcukler.size, kaydirma.maxValue) { kaydirma.scrollTo(kaydirma.maxValue) }
    // Kısa metin dikeyde ortalanır; uzayınca Column kutuya sığıp kaydırılır.
    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        Column(Modifier.verticalScroll(kaydirma)) {
            FlowRow(
                // Ekran okuyucu için tek düğüm: sözcükler tek tek durak olmasın.
                Modifier.fillMaxWidth().clearAndSetSemantics { contentDescription = metin },
                horizontalArrangement = Arrangement.spacedBy(6.dp, Alignment.CenterHorizontally),
                verticalArrangement = Arrangement.spacedBy(4.dp),
            ) {
                sozcukler.forEachIndexed { i, s ->
                    key(i) { YeniSozcuk(s) }
                }
            }
        }
    }
}

@Composable
private fun YeniSozcuk(sozcuk: String) {
    var gorundu by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) { gorundu = true }
    val ilerleme by animateFloatAsState(if (gorundu) 1f else 0f, kaanGecis(), label = "sozcuk")
    Text(
        sozcuk,
        fontSize = 22.sp,
        color = MaterialTheme.colorScheme.onSurface,
        modifier = Modifier.graphicsLayer {
            alpha = ilerleme.coerceIn(0f, 1f)
            translationY = (1f - ilerleme) * 8.dp.toPx()
        },
    )
}

/** Ses düzeyine göre yükselen 5 çubuk; sistem animasyonları kapalıysa sabit kalır. Ekran okuyucudan gizlidir. */
@Composable
private fun Cubuklar(duzey: Float) {
    val renk = LocalKaanRenk.current
    val context = LocalContext.current
    val kapali = remember(context) { animasyonlarKapali(context) }
    Row(
        Modifier.height(56.dp).clearAndSetSemantics {},
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        CUBUK_ORANLARI.forEach { oran ->
            val hedef = if (kapali) 0.3f else (duzey * oran)
            val oge by animateFloatAsState(hedef, kaanGecis(), label = "cubuk")
            Box(
                Modifier
                    .width(8.dp)
                    .height(lerp(8.dp, 56.dp, oge.coerceIn(0f, 1f)))
                    .clip(RoundedCornerShape(4.dp))
                    .background(renk.vurgu),
            )
        }
    }
}
