// Gemini tarzı alt panel: yüzen hap, çok satırlı giriş, sağ düğme geçişi, üst çipler ve dinleme sayfasına büyüme yapısı.
package tr.com.tiyatrotist.kaan.panel

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.BoundsTransform
import androidx.compose.animation.ExperimentalSharedTransitionApi
import androidx.compose.animation.SharedTransitionLayout
import androidx.compose.animation.SharedTransitionScope
import androidx.compose.animation.SizeTransform
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.animateContentSize
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.FilledIconButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.IconButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.minimumInteractiveComponentSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import tr.com.tiyatrotist.kaan.mantik.HakBilgisi
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk
import tr.com.tiyatrotist.kaan.tema.kaanGecis

const val GIRIS_SINIRI = 2000
private const val EN_FAZLA_SATIR = 6
private val PANEL_SEKLI = RoundedCornerShape(28.dp)
private val CIP_SEKLI = RoundedCornerShape(16.dp)

private enum class SagDugmeDurumu { MIKROFON, GONDER, DURDUR }

/**
 * Sakin/Yazma/Üretiyor/Okuyor durumlarının tek sahibi. [dinlemeIcerigi] null değilse hap ekranın %60'ına büyüyen
 * dinleme sayfasına dönüşür (paylaşılan sınırlar); içeriği M4 doldurur.
 */
@OptIn(ExperimentalSharedTransitionApi::class)
@Composable
fun AltPanel(
    metin: String,
    metinDegisti: (String) -> Unit,
    uretiyor: Boolean,
    kaynakli: Boolean,
    okuyor: Boolean,
    hak: HakBilgisi?,
    mikrofonVar: Boolean,
    gonder: () -> Unit,
    durdur: () -> Unit,
    mikrofon: () -> Unit,
    okumayiSustur: () -> Unit,
    duzenleniyor: Boolean,
    duzenlemeyiBirak: () -> Unit,
    dinlemeIcerigi: (@Composable () -> Unit)?,
    modifier: Modifier = Modifier,
) {
    val solma = kaanGecis<Float>()
    val boyut = kaanGecis<IntSize>()
    val sinirlar = kaanGecis<Rect>()
    // Kapanış animasyonunda içerik null'a düşse de son içerik çizilebilsin diye saklanır.
    val sonIcerik = remember { arrayOfNulls<@Composable () -> Unit>(1) }
    if (dinlemeIcerigi != null) sonIcerik[0] = dinlemeIcerigi

    SharedTransitionLayout(modifier.fillMaxWidth().imePadding().navigationBarsPadding().padding(bottom = 8.dp)) {
        AnimatedContent(
            targetState = dinlemeIcerigi != null,
            transitionSpec = { fadeIn(solma) togetherWith fadeOut(solma) using SizeTransform(clip = false) { _, _ -> boyut } },
            label = "panelSayfasi",
        ) { dinliyor ->
            val sinir = Modifier.sharedBounds(
                sharedContentState = rememberSharedContentState("altPanel"),
                animatedVisibilityScope = this,
                boundsTransform = BoundsTransform { _, _ -> sinirlar },
                resizeMode = SharedTransitionScope.ResizeMode.RemeasureToBounds,
            )
            if (dinliyor) {
                SayfaKabugu(sinir, dinlemeIcerigi ?: sonIcerik[0])
            } else {
                Hap(sinir, metin, metinDegisti, uretiyor, kaynakli, okuyor, hak, mikrofonVar, gonder, durdur, mikrofon, okumayiSustur, duzenleniyor, duzenlemeyiBirak)
            }
        }
    }
}

@Composable
private fun Hap(
    sinir: Modifier,
    metin: String,
    metinDegisti: (String) -> Unit,
    uretiyor: Boolean,
    kaynakli: Boolean,
    okuyor: Boolean,
    hak: HakBilgisi?,
    mikrofonVar: Boolean,
    gonder: () -> Unit,
    durdur: () -> Unit,
    mikrofon: () -> Unit,
    okumayiSustur: () -> Unit,
    duzenleniyor: Boolean,
    duzenlemeyiBirak: () -> Unit,
) {
    val renk = LocalKaanRenk.current
    val ipucu = if (kaynakli) "Bir bilgi sor; Kaan kaynaklarda arasın…" else "Kaan'a sor"
    val odak = remember { FocusRequester() }
    val klavye = LocalSoftwareKeyboardController.current
    val boyut = kaanGecis<IntSize>()
    val solma = kaanGecis<Float>()
    val kayma = kaanGecis<IntOffset>()
    val girer = slideInVertically(kayma) { it } + fadeIn(solma)
    val cikar = slideOutVertically(kayma) { it } + fadeOut(solma)

    Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp)) {
        AnimatedVisibility(visible = okuyor, enter = girer, exit = cikar) {
            Surface(
                onClick = okumayiSustur,
                modifier = Modifier.padding(bottom = 8.dp).minimumInteractiveComponentSize(),
                shape = CIP_SEKLI,
                color = MaterialTheme.colorScheme.surfaceVariant,
                contentColor = MaterialTheme.colorScheme.onSurfaceVariant,
            ) {
                Row(Modifier.padding(horizontal = 14.dp, vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text("Okuyor", style = MaterialTheme.typography.labelLarge)
                    Spacer(Modifier.width(6.dp))
                    Icon(Icons.Filled.Stop, contentDescription = "Okumayı durdur", modifier = Modifier.size(16.dp))
                }
            }
        }
        AnimatedVisibility(visible = duzenleniyor, enter = girer, exit = cikar) {
            Surface(
                modifier = Modifier.padding(bottom = 8.dp),
                shape = CIP_SEKLI,
                color = MaterialTheme.colorScheme.surfaceVariant,
                contentColor = MaterialTheme.colorScheme.onSurfaceVariant,
            ) {
                Row(Modifier.padding(start = 14.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text("Düzenleniyor", style = MaterialTheme.typography.labelLarge, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
                    TextButton(onClick = duzenlemeyiBirak, modifier = Modifier.heightIn(min = 48.dp)) { Text("Vazgeç") }
                }
            }
        }
        Surface(
            modifier = sinir.fillMaxWidth(), // animateContentSize Row'da: Surface'e konursa 3 dp gölgeyi keser
            shape = PANEL_SEKLI,
            color = MaterialTheme.colorScheme.surface,
            shadowElevation = 3.dp,
            border = BorderStroke(1.dp, renk.vurgu),
        ) {
            Row(
                Modifier
                    .animateContentSize(boyut)
                    // Sağ düğmeler dokunuşu kendileri tükettiği için buraya yalnız hapın boş yerleri düşer.
                    .pointerInput(Unit) { detectTapGestures { odak.requestFocus(); klavye?.show() } }
                    .padding(start = 20.dp, end = 4.dp, top = 4.dp, bottom = 4.dp),
                verticalAlignment = Alignment.Bottom,
            ) {
                BasicTextField(
                    value = metin,
                    onValueChange = { metinDegisti(it.take(GIRIS_SINIRI)) },
                    modifier = Modifier
                        .weight(1f)
                        .padding(vertical = 12.dp)
                        .focusRequester(odak)
                        .semantics { if (metin.isEmpty()) contentDescription = ipucu }, // yazılıyken TalkBack yazılan metni okusun
                    textStyle = MaterialTheme.typography.bodyLarge.copy(color = MaterialTheme.colorScheme.onSurface),
                    cursorBrush = SolidColor(renk.vurgu),
                    keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Sentences),
                    minLines = 1,
                    maxLines = EN_FAZLA_SATIR,
                    decorationBox = { alan ->
                        Box {
                            if (metin.isEmpty()) {
                                Text(ipucu, style = MaterialTheme.typography.bodyLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            alan()
                        }
                    },
                )
                HakHalkasi(hak)
                SagDugme(uretiyor, metin.isNotBlank(), mikrofonVar, duzenleniyor, gonder, durdur, mikrofon)
            }
        }
    }
}

/** Sağ düğme: mikrofon, gönder oku ve durdur arasında ölçek + solma ile geçer. */
@Composable
private fun SagDugme(uretiyor: Boolean, metinVar: Boolean, mikrofonVar: Boolean, duzenleniyor: Boolean, gonder: () -> Unit, durdur: () -> Unit, mikrofon: () -> Unit) {
    val renk = LocalKaanRenk.current
    val solma = kaanGecis<Float>()
    val hedef = when {
        uretiyor -> SagDugmeDurumu.DURDUR
        metinVar || !mikrofonVar -> SagDugmeDurumu.GONDER // mikrofon yokken boş metinde pasif gönder oku
        else -> SagDugmeDurumu.MIKROFON
    }
    val zemin by animateColorAsState(if (metinVar || hedef == SagDugmeDurumu.DURDUR) renk.vurgu else renk.cizgi, kaanGecis(), label = "dugmeZemini")
    val oge by animateColorAsState(if (metinVar || hedef == SagDugmeDurumu.DURDUR) renk.vurguUstu else renk.sinir, kaanGecis(), label = "dugmeOgesi")
    val renkler = IconButtonDefaults.filledIconButtonColors(
        containerColor = zemin,
        contentColor = oge,
        disabledContainerColor = zemin,
        disabledContentColor = oge,
    )
    AnimatedContent(
        targetState = hedef,
        modifier = Modifier.size(48.dp),
        transitionSpec = {
            (fadeIn(solma) + scaleIn(solma, initialScale = 0.6f)) togetherWith (fadeOut(solma) + scaleOut(solma, targetScale = 0.6f))
        },
        contentAlignment = Alignment.Center,
        label = "sagDugme",
    ) { d ->
        when (d) {
            SagDugmeDurumu.MIKROFON ->
                IconButton(onClick = mikrofon) { Icon(Icons.Filled.Mic, contentDescription = "Sesle yaz", tint = renk.vurgu) }
            SagDugmeDurumu.GONDER ->
                FilledIconButton(onClick = gonder, enabled = metinVar, colors = renkler) {
                    Icon(Icons.AutoMirrored.Filled.Send, contentDescription = if (duzenleniyor) "Kaydet ve gönder" else "Gönder")
                }
            SagDugmeDurumu.DURDUR ->
                FilledIconButton(onClick = durdur, colors = renkler) { Icon(Icons.Filled.Stop, contentDescription = "Durdur") }
        }
    }
}

/** Hapın büyüdüğü sayfa kabuğu; ekranın %60'ı yüksekliğinde, içeriği [icerik] (DinlemeSayfasi) doldurur. */
@Composable
private fun SayfaKabugu(sinir: Modifier, icerik: (@Composable () -> Unit)?) {
    val yukseklik = LocalConfiguration.current.screenHeightDp.dp * 0.6f
    Surface(
        modifier = Modifier.padding(horizontal = 16.dp).then(sinir).fillMaxWidth().height(yukseklik),
        shape = PANEL_SEKLI,
        color = MaterialTheme.colorScheme.surface,
        shadowElevation = 3.dp,
        border = BorderStroke(1.dp, LocalKaanRenk.current.vurgu),
    ) {
        icerik?.invoke()
    }
}
