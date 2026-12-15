// Tek sohbet mesajının görünümü: kullanıcı balonu ya da asistan cevabı (kaynaklar, notlar, eylemler dahil).
package tr.com.tiyatrotist.kaan.ekran

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.MenuBook
import androidx.compose.material.icons.automirrored.filled.OpenInNew
import androidx.compose.material.icons.automirrored.filled.VolumeUp
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.ThumbDown
import androidx.compose.material.icons.filled.ThumbUp
import androidx.compose.material.icons.outlined.Edit
import androidx.compose.material.icons.outlined.Outbox
import androidx.compose.material.icons.outlined.ThumbDown
import androidx.compose.material.icons.outlined.ThumbUp
import androidx.compose.material3.AssistChip
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import tr.com.tiyatrotist.kaan.mantik.HataTepkisi
import tr.com.tiyatrotist.kaan.mantik.Kaynak
import tr.com.tiyatrotist.kaan.mantik.MesajDurumu
import tr.com.tiyatrotist.kaan.mantik.Riza
import tr.com.tiyatrotist.kaan.mantik.geriBildirimGorunur
import tr.com.tiyatrotist.kaan.mantik.puanDegistir
import tr.com.tiyatrotist.kaan.mantik.SohbetMesaji
import tr.com.tiyatrotist.kaan.mantik.cevapNotu
import tr.com.tiyatrotist.kaan.mantik.durumYazisi
import tr.com.tiyatrotist.kaan.mantik.yenidenDenemeNotu
import tr.com.tiyatrotist.kaan.mantik.tas.KDurumu
import tr.com.tiyatrotist.kaan.mantik.tas.tohumdan
import tr.com.tiyatrotist.kaan.mantik.tepki
import tr.com.tiyatrotist.kaan.tema.KaanYazi
import tr.com.tiyatrotist.kaan.tema.KSimgesi
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk
import tr.com.tiyatrotist.kaan.tema.animasyonlarKapali
import tr.com.tiyatrotist.kaan.tema.easeCikis
import kotlinx.coroutines.delay

private val HASSAS_NIYETLER = setOf("kriz", "destek")

/** Mürekkep kuruma süresi: parça geldiği anda vurgu renginde, bu sürede ink rengine döner. */
private const val KURUMA_MS = 1150L

private fun simdiMs() = System.nanoTime() / 1_000_000

/**
 * Akan metnin parça geliş kayıtları (yalnız görünüm durumu; depoya girmez). Yalnız bu ögenin ilk
 * kompozisyonundan sonra gelen metin ıslak sayılır: diskten yüklenen ya da tamamlanmış cevap baştan kuru.
 */
private class MurekkepKaydi(private var sonUzunluk: Int) {
    /** (başlangıç ofseti, geliş ms); eskiden yeniye, kurumuş parçalar atılır. */
    val parcalar = ArrayList<Pair<Int, Long>>()

    fun guncelle(uzunluk: Int, simdi: Long) {
        if (uzunluk < sonUzunluk) parcalar.clear() else if (uzunluk > sonUzunluk) parcalar.add(sonUzunluk to simdi)
        sonUzunluk = uzunluk
        while (parcalar.isNotEmpty() && simdi - parcalar[0].second >= KURUMA_MS) parcalar.removeAt(0)
    }

    fun islak(simdi: Long) = parcalar.isNotEmpty() && simdi - parcalar.last().second < KURUMA_MS

    fun boya(metin: String, simdi: Long, vurgu: Color, murekkep: Color): AnnotatedString {
        if (!islak(simdi)) return AnnotatedString(metin)
        return buildAnnotatedString {
            append(metin)
            parcalar.forEachIndexed { i, (bas, ms) ->
                val son = if (i + 1 < parcalar.size) parcalar[i + 1].first else metin.length
                val t = ((simdi - ms) / KURUMA_MS.toFloat()).coerceIn(0f, 1f)
                if (t < 1f && bas < son && son <= metin.length) {
                    addStyle(SpanStyle(color = lerp(vurgu, murekkep, easeCikis.transform(t))), bas, son)
                }
            }
        }
    }
}

/** Cevap altı geri bildirimin dışarıdan gelenleri; null = satır çizilmez (yaş doğrulaması bekleyen hesap). */
class GeriBildirimBaglami(
    val riza: Riza,
    val onPaylas: (mesajId: Long, puan: Int?, acikOnay: Boolean) -> Unit,
    val onGeriAl: (mesajId: Long) -> Unit,
    val onHepPaylas: (mesajId: Long, puan: Int?) -> Unit,
    val gonderilenler: Set<Long> = emptySet(), // gönderimi süren cevaplar: düğmeler kilitli
)

/**
 * [sira]: sunucu kuyruğundaki yerim (yalnız son mesaj için anlamlı); [sonCevap]: bu, sohbetin son mesajı mı
 * (yeniden deneme ve eylem düğmeleri yalnız onda çıkar).
 */
@Composable
fun MesajOgesi(
    m: SohbetMesaji,
    sira: Int?,
    sonCevap: Boolean,
    okuyor: Boolean,
    okuyucuHazir: Boolean,
    onYenidenUret: () -> Unit,
    onOku: (String) -> Unit,
    onSustur: () -> Unit,
    onDuzenle: (() -> Unit)? = null, // yalnız son kullanıcı mesajında ve üretim yokken verilir
    geriSayim: GeriSayim? = null, // bu mesajda kendiliğinden yeniden deneme geri sayımı sürüyorsa
    geriBildirim: GeriBildirimBaglami? = null,
    onYasDogrula: () -> Unit,
) {
    if (m.rol == "kullanici") KullaniciBalonu(m.metin, onDuzenle) else AsistanCevabi(m, sira, sonCevap, okuyor, okuyucuHazir, onYenidenUret, onOku, onSustur, geriSayim, geriBildirim, onYasDogrula)
}

@Composable
private fun KullaniciBalonu(metin: String, onDuzenle: (() -> Unit)?) {
    Column(Modifier.fillMaxWidth(), horizontalAlignment = Alignment.End) {
        Surface(
            color = MaterialTheme.colorScheme.surfaceVariant,
            shape = RoundedCornerShape(18.dp),
            modifier = Modifier.widthIn(max = 320.dp),
        ) {
            Text(
                text = metin,
                color = MaterialTheme.colorScheme.onSurface,
                fontSize = 16.sp,
                modifier = Modifier.padding(horizontal = 16.dp, vertical = 10.dp),
            )
        }
        if (onDuzenle != null) {
            IconButton(onClick = onDuzenle) {
                Icon(Icons.Outlined.Edit, contentDescription = "Son soruyu düzenle", tint = LocalKaanRenk.current.murekkep2)
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun AsistanCevabi(
    m: SohbetMesaji,
    sira: Int?,
    sonCevap: Boolean,
    okuyor: Boolean,
    okuyucuHazir: Boolean,
    onYenidenUret: () -> Unit,
    onOku: (String) -> Unit,
    onSustur: () -> Unit,
    geriSayim: GeriSayim?,
    geriBildirim: GeriBildirimBaglami?,
    onYasDogrula: () -> Unit,
) {
    val context = LocalContext.current
    val renk = LocalKaanRenk.current
    val surerken = m.durum == MesajDurumu.BEKLIYOR || m.durum == MesajDurumu.AKIYOR
    val hassas = m.niyet in HASSAS_NIYETLER
    // Kriz/destek cevabı (tur: kural) normal cevap gibi görünür: kutu yok.
    val tur = if (hassas) null else m.tur

    // K simgesi: durum -> hareket; hata sarsıntısı 1,4 sn sonra durulur ("dinleniyor" sarsıntısızdır).
    val sarsil = m.durum == MesajDurumu.HATALI && m.hata?.kod != "dinleniyor"
    var hataGecti by remember(m.id) { mutableStateOf(sarsil) } // diskten yüklenen hatalı mesaj sarsılmaz
    LaunchedEffect(sarsil) {
        if (!sarsil) {
            hataGecti = false
        } else if (!hataGecti) {
            delay(1_400)
            hataGecti = true
        }
    }
    val kDurumu = when {
        geriSayim != null -> KDurumu.DUSUN // yeniden deneme beklerken sarsıntı yok
        m.durum == MesajDurumu.BEKLIYOR -> KDurumu.DUSUN
        m.durum == MesajDurumu.AKIYOR -> KDurumu.YAZ
        sarsil && !hataGecti -> KDurumu.HATA
        else -> KDurumu.BEKLE // TAMAM, DURDURULDU, KOPTU, kurumuş hata
    }

    // Mürekkep: parça kuruyana dek her karede yeniden çizilir, sonra kare sayımı durur.
    val kapali = remember(context) { animasyonlarKapali(context) }
    val kayit = remember(m.id) { MurekkepKaydi(m.metin.length) }
    var kare by remember { mutableIntStateOf(0) }
    val simdi = remember(kare, m.metin.length) { simdiMs() }
    if (!kapali) kayit.guncelle(m.metin.length, simdi)
    LaunchedEffect(m.metin.length, kapali) {
        if (kapali) return@LaunchedEffect
        var dondu = false
        while (kayit.islak(simdiMs())) {
            withFrameNanos { }
            kare++
            dondu = true
        }
        if (dondu) kare++ // son kare tam kuru çizilsin
    }
    val govdeMetni = if (kapali) AnnotatedString(m.metin) else kayit.boya(m.metin, simdi, renk.vurgu, MaterialTheme.colorScheme.onBackground)

    Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        if (!hassas && !surerken && m.durum != MesajDurumu.HATALI && m.gorevli == "bilig") {
            Text("Bilig kaynaklarda aradı", fontSize = 12.sp, color = renk.murekkep2)
        }

        if (m.metin.isNotEmpty()) {
            val govde: @Composable () -> Unit = {
                SelectionContainer {
                    Text(
                        text = govdeMetni, // düz metin: HTML/Markdown işlenmez
                        color = MaterialTheme.colorScheme.onBackground,
                        fontFamily = KaanYazi.yazi,
                        fontSize = 19.sp,
                        lineHeight = 33.82.sp, // 19 × 1,78 (sitedeki 1.1875rem/1.78)
                    )
                }
            }
            when (tur) {
                "kural" -> Surface(color = MaterialTheme.colorScheme.surfaceVariant, shape = RoundedCornerShape(12.dp)) {
                    Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            Icon(Icons.Filled.Info, contentDescription = null, tint = renk.murekkep2, modifier = Modifier.size(16.dp))
                            Text("Bilgilendirme", fontSize = 12.sp, color = renk.murekkep2)
                        }
                        govde()
                    }
                }
                "metin" -> Row(Modifier.height(IntrinsicSize.Min)) {
                    Box(Modifier.width(3.dp).fillMaxHeight().background(renk.cizgi))
                    Spacer(Modifier.width(12.dp))
                    govde()
                }
                else -> govde() // model, kaynak_cumlesi, sozluk ve bilinmeyen türler normal görünür
            }
        }

        if (m.kaynaklar.isNotEmpty()) KaynakSatiri(m.kaynaklar, tur)

        if (m.durum == MesajDurumu.BEKLIYOR && m.kaynakliIstendi && m.kaynaklar.isEmpty()) KaynakIskeleti(kapali)

        // Durum satırı: K simgesi + (cevap gelene dek) durum yazısı.
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            KSimgesi(kDurumu, tohumdan(m.id.toString()), Modifier.height(24.dp))
            durumYazisi(m, sira)?.let {
                Text(
                    text = it,
                    color = renk.murekkep2,
                    fontSize = 15.sp,
                    modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite },
                )
            }
        }

        when (m.durum) {
            MesajDurumu.DURDURULDU -> Not("(durduruldu)")
            MesajDurumu.KOPTU -> {
                Not("(bağlantı koptu)")
                if (sonCevap) TextButton(onClick = onYenidenUret) { Text("Yeniden dene") }
            }
            MesajDurumu.HATALI -> if (geriSayim != null) {
                GeriSayimNotu(geriSayim.hataKodu, kapali)
            } else {
                val tp = m.hata?.let { tepki(it.kod) }
                Text(
                    text = m.hata?.mesaj.orEmpty(),
                    fontSize = 14.sp,
                    color = if (tp == HataTepkisi.BILGI) renk.murekkep2 else MaterialTheme.colorScheme.error,
                )
                if (sonCevap) when (tp) {
                    HataTepkisi.KOTA -> Unit
                    HataTepkisi.YAS_DOGRULAMA -> TextButton(onClick = onYasDogrula, modifier = Modifier.heightIn(min = 48.dp)) { Text("Yaşını doğrula") }
                    else -> TextButton(onClick = onYenidenUret) { Text("Yeniden dene") }
                }
            }
            else -> Unit
        }

        cevapNotu(m)?.let { Not(it) }

        val eylemler = sonCevap && (m.durum == MesajDurumu.TAMAM || m.durum == MesajDurumu.DURDURULDU)
        val geriBildirimVar = geriBildirim != null && geriBildirimGorunur(m, null)
        if (eylemler || geriBildirimVar) {
            val pano = LocalClipboardManager.current
            FlowRow {
                if (eylemler) {
                    IconButton(onClick = { pano.setText(AnnotatedString(m.metin)) }, enabled = m.metin.isNotEmpty()) {
                        Icon(Icons.Filled.ContentCopy, contentDescription = "Kopyala", tint = renk.murekkep2)
                    }
                    // Okurken düğme "Okumayı durdur" olur; okuyucu tek olduğundan yalnız son cevapta görünür.
                    IconButton(onClick = if (okuyor) onSustur else ({ onOku(m.metin) }), enabled = okuyor || (okuyucuHazir && m.metin.isNotEmpty())) {
                        Icon(
                            if (okuyor) Icons.Filled.Stop else Icons.AutoMirrored.Filled.VolumeUp,
                            contentDescription = if (okuyor) "Okumayı durdur" else "Sesli oku",
                            tint = renk.murekkep2,
                        )
                    }
                    IconButton(onClick = onYenidenUret) {
                        Icon(Icons.Filled.Refresh, contentDescription = "Yeniden üret", tint = renk.murekkep2)
                    }
                }
                if (geriBildirimVar && geriBildirim != null) GeriBildirimDugmeleri(m, geriBildirim)
            }
        }
    }
}

private sealed interface GeriBildirimMenusu {
    data class Onay(val puan: Int?) : GeriBildirimMenusu
    data object Paylasildi : GeriBildirimMenusu
}

/** 👍/👎/paylaş (Material simgeleriyle). Paylaşılmamış ve otomatik kapalıyken dokunuş küçük bir onay menüsü açar. */
@Composable
private fun GeriBildirimDugmeleri(m: SohbetMesaji, g: GeriBildirimBaglami) {
    val renk = LocalKaanRenk.current
    val otomatik = g.riza.onaylandi && g.riza.degerlendirme
    val paylasildi = m.paylasimId != null
    val mesgul = m.id in g.gonderilenler
    var menu by remember(m.id) { mutableStateOf<GeriBildirimMenusu?>(null) }
    fun puanla(basilan: Int) {
        val yeni = puanDegistir(m.puan, basilan)
        // Rıza kapalıyken hiçbir şey açık onay menüsüne dokunulmadan gitmez (paylaşılmış cevapta bile).
        if (otomatik) g.onPaylas(m.id, yeni, false) else menu = GeriBildirimMenusu.Onay(yeni)
    }
    Box {
        Row {
            IconButton(onClick = { puanla(1) }, enabled = !mesgul) {
                Icon(
                    if (m.puan == 1) Icons.Filled.ThumbUp else Icons.Outlined.ThumbUp,
                    contentDescription = if (m.puan == 1) "Beğendin (geri al)" else "İyi cevap",
                    tint = if (m.puan == 1) renk.vurgu else renk.murekkep2,
                )
            }
            IconButton(onClick = { puanla(-1) }, enabled = !mesgul) {
                Icon(
                    if (m.puan == -1) Icons.Filled.ThumbDown else Icons.Outlined.ThumbDown,
                    contentDescription = if (m.puan == -1) "Beğenmedin (geri al)" else "Kötü cevap",
                    tint = if (m.puan == -1) renk.vurgu else renk.murekkep2,
                )
            }
            IconButton(enabled = !mesgul, onClick = {
                if (paylasildi) menu = GeriBildirimMenusu.Paylasildi
                else if (otomatik) g.onPaylas(m.id, m.puan, false)
                else menu = GeriBildirimMenusu.Onay(m.puan)
            }) {
                Icon(
                    if (paylasildi) Icons.Filled.Check else Icons.Outlined.Outbox,
                    contentDescription = if (paylasildi) "Paylaşıldı" else "Değerlendirme için paylaş",
                    tint = if (paylasildi) renk.vurgu else renk.murekkep2,
                )
            }
        }
        DropdownMenu(expanded = menu != null, onDismissRequest = { menu = null }) {
            when (val x = menu) {
                is GeriBildirimMenusu.Onay -> {
                    MenuBilgisi(
                        if ((x.puan ?: 0) > 0) "Beğendin" else if ((x.puan ?: 0) < 0) "Beğenmedin" else "Bu cevabı paylaş",
                        "Soru, cevap ve önceki birkaç mesaj Kaan ekibine gider; doğruluğu puanlanır. İstediğin zaman Ayarlar → Geri bildirim’den silebilirsin. Kişisel bilgi paylaşma.",
                    )
                    HorizontalDivider()
                    DropdownMenuItem(text = { Text("Yalnızca bu cevabı gönder") }, onClick = { menu = null; g.onPaylas(m.id, x.puan, true) })
                    DropdownMenuItem(
                        text = {
                            Column {
                                Text("Hep paylaş")
                                Text("İzin penceresini açar; izin verirsen bu ve sonraki cevaplar gider", fontSize = 12.sp, color = renk.murekkep2)
                            }
                        },
                        onClick = { menu = null; g.onHepPaylas(m.id, x.puan) },
                    )
                }
                GeriBildirimMenusu.Paylasildi -> {
                    MenuBilgisi(
                        "Bu cevap paylaşıldı",
                        if (g.riza.egitim) "Değerlendirme ve eğitim için kullanılabilir." else "Yalnızca değerlendirme için; eğitime girmez.",
                    )
                    HorizontalDivider()
                    DropdownMenuItem(
                        text = {
                            Column {
                                Text("Paylaşımı geri al", color = MaterialTheme.colorScheme.error)
                                Text("Kayıt sunucudan silinir", fontSize = 12.sp, color = renk.murekkep2)
                            }
                        },
                        onClick = { menu = null; g.onGeriAl(m.id) },
                    )
                }
                null -> Unit
            }
        }
    }
}

@Composable
private fun MenuBilgisi(ad: String, not: String) {
    Column(Modifier.widthIn(max = 280.dp).padding(horizontal = 16.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(ad, style = MaterialTheme.typography.titleSmall)
        Text(not, fontSize = 12.sp, color = LocalKaanRenk.current.murekkep2)
    }
}

/** Kaynak aranırken yer tutucu: üç çizgi, saydamlıkları yavaşça "nefes alır"; animasyonlar kapalıysa durağan. */
@Composable
private fun KaynakIskeleti(kapali: Boolean) {
    val alfa = if (kapali) 0.5f else {
        val gecis = rememberInfiniteTransition(label = "iskelet")
        gecis.animateFloat(
            initialValue = 0.25f,
            targetValue = 0.7f,
            animationSpec = infiniteRepeatable(tween(1_100), RepeatMode.Reverse),
            label = "iskeletAlfa",
        ).value
    }
    Column(
        Modifier.fillMaxWidth().clearAndSetSemantics { },
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        listOf(0.9f, 0.7f, 0.5f).forEach { oran ->
            Box(
                Modifier
                    .fillMaxWidth(oran)
                    .height(10.dp)
                    .clip(RoundedCornerShape(5.dp))
                    .background(LocalKaanRenk.current.cizgi.copy(alpha = alfa)),
            )
        }
    }
}

/** Geri sayım notu ve 4 sn'de daralan çubuk; animasyonlar kapalıysa çubuk çizilmez (not yine görünür). */
@Composable
private fun GeriSayimNotu(hataKodu: String, kapali: Boolean) {
    val renk = LocalKaanRenk.current
    Column(Modifier.semantics { liveRegion = LiveRegionMode.Polite }, verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Not(yenidenDenemeNotu(hataKodu))
        if (!kapali) {
            val kalan = remember { Animatable(1f) }
            LaunchedEffect(Unit) { kalan.animateTo(0f, tween(YENIDEN_DENEME_MS, easing = LinearEasing)) }
            LinearProgressIndicator(
                progress = { kalan.value },
                modifier = Modifier.fillMaxWidth().height(3.dp),
                color = renk.vurgu,
                trackColor = renk.cizgi,
            )
        }
    }
}

/** ViewModel'deki bekleme ile aynı süre; yalnız çubuğun daralma süresi. */
private const val YENIDEN_DENEME_MS = 4_000

@Composable
private fun Not(metin: String) {
    Text(metin, fontSize = 12.sp, color = LocalKaanRenk.current.murekkep2)
}

/** Web'deki "köken notu": cevabın kaynaktan doğrudan alındığını söyler. */
private fun kokenNotu(tur: String?): String? = when (tur) {
    "kaynak_cumlesi" -> "Kaan cevaplayamadı; cümle kaynaktan aynen alındı."
    "sozluk" -> "Anlamlar sözlükten doğrudan alındı."
    "metin" -> "Metin kaynaktan doğrudan alındı."
    else -> null
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun KaynakSatiri(tumu: List<Kaynak>, tur: String?) {
    val context = LocalContext.current
    val renk = LocalKaanRenk.current
    val liste = tumu.filter { it.baslik.isNotBlank() }.take(8) // web gibi: en fazla 8
    if (liste.isEmpty()) return
    val adlar = liste.map { it.kaynak.ifEmpty { "Kaynak" } }.distinct()
    val tekAd = adlar.singleOrNull()
    Column {
        FlowRow(
            verticalArrangement = Arrangement.Center,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Row(Modifier.heightIn(min = 48.dp), verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.AutoMirrored.Filled.MenuBook, contentDescription = null, tint = renk.murekkep2, modifier = Modifier.size(18.dp))
                Spacer(Modifier.width(6.dp))
                Text(tekAd ?: "Kaynaklar", fontSize = 13.sp, color = renk.murekkep2)
            }
            liste.forEach { k ->
                val adres = kaynakAdresi(k)
                val etiket = if (tekAd == null) "${k.kaynak.ifEmpty { "Kaynak" }} · ${k.baslik}" else k.baslik
                if (adres != null) {
                    AssistChip(
                        onClick = { tarayicidaAc(context, adres) },
                        label = { Text(etiket, maxLines = 2) },
                        trailingIcon = {
                            Icon(Icons.AutoMirrored.Filled.OpenInNew, contentDescription = null, modifier = Modifier.size(16.dp))
                        },
                    )
                } else {
                    Box(Modifier.heightIn(min = 48.dp), contentAlignment = Alignment.CenterStart) {
                        Text(etiket, fontSize = 13.sp, color = renk.murekkep2)
                    }
                }
            }
        }
        kokenNotu(tur)?.let { Not(it) }
    }
}
