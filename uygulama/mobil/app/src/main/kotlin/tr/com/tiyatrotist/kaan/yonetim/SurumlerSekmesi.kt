// Yönetim > Sürümler: sürüm başına doğruluk, yığılmış çubuk, tür ve konuşma ölçüleri tabloları, hata etiketleri ve senaryo CSV'si (yonetim.js ozetYukle).
package tr.com.tiyatrotist.kaan.yonetim

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ExpandLess
import androidx.compose.material.icons.filled.ExpandMore
import androidx.compose.material.icons.filled.ThumbDown
import androidx.compose.material.icons.filled.ThumbUp
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedCard
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import kotlin.math.roundToInt
import tr.com.tiyatrotist.kaan.mantik.yonetim.DOGAL_SIRA
import tr.com.tiyatrotist.kaan.mantik.yonetim.GercekOlcum
import tr.com.tiyatrotist.kaan.mantik.yonetim.HATA_ETIKETLERI
import tr.com.tiyatrotist.kaan.mantik.yonetim.OLCULER
import tr.com.tiyatrotist.kaan.mantik.yonetim.OlcumYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.OzetYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.SurumOzeti
import tr.com.tiyatrotist.kaan.mantik.yonetim.TestRaporu
import tr.com.tiyatrotist.kaan.mantik.yonetim.dogallikMetni
import tr.com.tiyatrotist.kaan.mantik.yonetim.olcuDegeri
import tr.com.tiyatrotist.kaan.mantik.yonetim.olcuMetni
import tr.com.tiyatrotist.kaan.mantik.yonetim.oranMetni
import tr.com.tiyatrotist.kaan.mantik.yonetim.turAdi
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk

@Composable
fun SurumlerSekmesi(vm: YonetimViewModel, d: SurumlerDurumu) {
    val renk = LocalKaanRenk.current
    val csv = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("text/csv")) { vm.csvKaydet(it) }
    val ozet = d.ozet
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        when {
            ozet == null && d.yukleniyor -> item { Text("Yükleniyor…", color = renk.murekkep2) }
            ozet == null -> item {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(d.hata ?: "Özet alınamadı.", color = MaterialTheme.colorScheme.error)
                    OutlinedButton(onClick = { vm.surumlerYukle() }, modifier = Modifier.heightIn(min = 48.dp)) { Text("Tekrar dene") }
                }
            }
            else -> icerik(ozet, d.olcum, d.csvIsliyor) { csv.launch("kaan-senaryo-adaylari.csv") }
        }
    }
}

private fun androidx.compose.foundation.lazy.LazyListScope.icerik(ozet: OzetYaniti, olcum: OlcumYaniti?, csvIsliyor: Boolean, csvIste: () -> Unit) {
    val testler = olcum?.test.orEmpty().filter { it.birlesik }
    val tekKosular = olcum?.test.orEmpty().filter { !it.birlesik }
    val gercekler = olcum?.gercek.orEmpty().associateBy { it.surum }
    val puanlar = ozet.surumler.associateBy { it.surum }
    // sürüm sırası: yeni → eski (v0.3.2 > v0.3)
    val surumler = (puanlar.keys + testler.map { it.surum }).distinct().sortedWith(DOGAL_SIRA.reversed())
    if (surumler.isEmpty()) {
        item { Text("Henüz ölçüm ya da paylaşılan cevap yok.", color = LocalKaanRenk.current.murekkep2) }
        return
    }
    items(surumler, key = { it }) { surum -> SurumKarti(surum, puanlar[surum], testler.filter { it.surum == surum }, gercekler[surum]) }
    item { EtiketKarti(ozet.etiketler, csvIsliyor, csvIste) }
    if (tekKosular.isNotEmpty()) item { TekKosular(tekKosular) }
    item {
        val not = if (olcum != null && !olcum.olcuModulu) " Çekirdeğin ölçü modülü okunamadı; konuşma ölçüleri gösterilemiyor." else ""
        Text("Doğruluk = ${ozet.formul}.$not", style = MaterialTheme.typography.bodySmall, color = LocalKaanRenk.current.murekkep2)
    }
}

@Composable
private fun AltBaslik(metin: String, yan: String? = null) {
    Column(Modifier.semantics { heading() }) {
        Text(metin, style = MaterialTheme.typography.titleSmall)
        if (yan != null) Text(yan, style = MaterialTheme.typography.bodySmall, color = LocalKaanRenk.current.murekkep2)
    }
}

// ---------------------------------------------------------------- sürüm kartı

@Composable
private fun SurumKarti(surum: String, s: SurumOzeti?, testler: List<TestRaporu>, gercek: GercekOlcum?) {
    val renk = LocalKaanRenk.current
    OutlinedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(
                if (surum == "?") "Sürümü bilinmeyen" else surum,
                Modifier.semantics { heading() }, style = MaterialTheme.typography.titleMedium,
            )
            if (s != null) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.Bottom) {
                    Text(oranMetni(s.oran), style = MaterialTheme.typography.displaySmall)
                    Text("doğruluk", Modifier.padding(bottom = 6.dp), color = renk.murekkep2)
                }
                AltBaslik("Kullanıcı cevapları (yönetici puanı)")
                YigilmisCubuk(s)
                Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Istatistik("Değerlendirilen", "${s.degerlendirilen} / ${s.toplam}")
                    Istatistik("Bekleyen", s.bekleyen.toString())
                    Istatistik("Doğallık", dogallikMetni(s.dogallikOrt))
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                        Text("Kullanıcı", style = MaterialTheme.typography.bodyMedium, color = renk.murekkep2)
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            Icon(Icons.Filled.ThumbUp, "Beğeni", Modifier.size(16.dp), tint = renk.murekkep2)
                            Text("${s.begeni} · ", style = MaterialTheme.typography.bodyMedium)
                            Icon(Icons.Filled.ThumbDown, "Beğenmeme", Modifier.size(16.dp), tint = renk.murekkep2)
                            Text("${s.begenmeme}", style = MaterialTheme.typography.bodyMedium)
                        }
                    }
                    Istatistik("İdeal cevap", s.ideal.toString())
                    Istatistik("Eğitime açık", s.egitimIzinli.toString())
                }
                if (s.turler.isNotEmpty() && (s.turler.size > 1 || s.turler[0].tur != "-")) TurTablosu(s.turler)
            } else Text("kullanıcı puanı yok", color = renk.murekkep2)
            AltBaslik("Konuşma ölçüleri", "çekirdeğin Kaan-Konuşma-Test ölçüleri; gerçek kullanım aynı yöntemle")
            OlcuTablosu(testler, gercek)
        }
    }
}

/** Doğru (tamam), kısmen (vurgu), yanlış (hata), belirsiz (cizgiGuclu); boşsa yalnız iz. */
@Composable
private fun YigilmisCubuk(s: SurumOzeti) {
    val renk = LocalKaanRenk.current
    val toplam = s.dogru + s.kismen + s.yanlis + s.degerlendirilemez
    val parcalar = listOf(s.dogru to renk.tamam, s.kismen to renk.vurgu, s.yanlis to renk.hata, s.degerlendirilemez to renk.cizgiGuclu)
    val aciklama = "${s.dogru} doğru, ${s.kismen} kısmen, ${s.yanlis} yanlış, ${s.degerlendirilemez} değerlendirilemez"
    Canvas(
        Modifier.fillMaxWidth().height(12.dp).clip(RoundedCornerShape(6.dp)).background(renk.cizgi)
            .clearAndSetSemantics { if (toplam > 0) contentDescription = aciklama },
    ) {
        if (toplam == 0) return@Canvas
        var x = 0f
        parcalar.forEach { (n, c) ->
            if (n > 0) {
                val w = size.width * n / toplam
                drawRect(c, Offset(x, 0f), Size(w, size.height))
                x += w
            }
        }
    }
}

// ---------------------------------------------------------------- tablolar

/** Yatay kaydırılan tablo; ilk sütun satır başlığıdır. Hücre = (metin, küçük alt metin). [vurgulu] sütunlar zemin alır. */
@Composable
private fun Tablo(ilk: Dp, sutun: Dp, baslik: List<Pair<String, String?>>, satirlar: List<List<Pair<String, String?>>>, vurgulu: Set<Int> = emptySet()) {
    val renk = LocalKaanRenk.current
    @Composable
    fun Satir(hucreler: List<Pair<String, String?>>, baslikSatiri: Boolean) {
        Row(Modifier.semantics(mergeDescendants = true) {}.padding(vertical = 6.dp)) {
            hucreler.forEachIndexed { i, (metin, alt) ->
                Column(Modifier.width(if (i == 0) ilk else sutun).then(if (i in vurgulu) Modifier.background(MaterialTheme.colorScheme.surfaceVariant) else Modifier).padding(horizontal = 4.dp)) {
                    Text(
                        metin, style = if (baslikSatiri) MaterialTheme.typography.labelLarge else MaterialTheme.typography.bodyMedium,
                        fontWeight = if (baslikSatiri || i == 0) FontWeight.Medium else FontWeight.Normal,
                        textAlign = if (i == 0) TextAlign.Start else TextAlign.End, modifier = Modifier.fillMaxWidth(),
                    )
                    if (alt != null) Text(alt, style = MaterialTheme.typography.labelSmall, color = renk.murekkep2, textAlign = if (i == 0) TextAlign.Start else TextAlign.End, modifier = Modifier.fillMaxWidth())
                }
            }
        }
    }
    Column(Modifier.horizontalScroll(rememberScrollState())) {
        Satir(baslik, baslikSatiri = true)
        satirlar.forEach { HorizontalDivider(Modifier.width(ilk + sutun * (baslik.size - 1))); Satir(it, baslikSatiri = false) }
    }
}

@Composable
private fun TurTablosu(turler: List<SurumOzeti>) = Tablo(
    ilk = 112.dp, sutun = 64.dp,
    baslik = listOf("Tür", "Kayıt", "Doğru", "Kısmen", "Yanlış", "Oran", "Doğal.").map { it to null },
    satirlar = turler.map { t ->
        listOf(turAdi(t.tur), t.toplam.toString(), t.dogru.toString(), t.kismen.toString(), t.yanlis.toString(), oranMetni(t.oran), dogallikMetni(t.dogallikOrt)).map { it to null }
    },
)

private class OlcuSutunu(val ad: String, val alt: String, val ozet: Map<String, kotlinx.serialization.json.JsonElement>, val gercek: Boolean = false)

/** Bir sürüm için test koşuları + gerçek kullanım aynı ölçülerle yan yana. */
@Composable
private fun OlcuTablosu(testler: List<TestRaporu>, gercek: GercekOlcum?, etiketKirp: Boolean = false) {
    val gercekOzet = gercek?.ozet // başka modülden: akıllı dönüşüm için yerel kopya
    val sutunlar = testler.map {
        OlcuSutunu(if (etiketKirp) it.etiket.removePrefix("kaan-konusma-") else it.etiket, "Konuşma-Test" + if (it.kosuSayisi > 1) " · ${it.kosuSayisi} koşu ort." else "", it.ozet)
    } + listOfNotNull(if (gercek != null && gercekOzet != null) OlcuSutunu("Gerçek kullanım", "${gercek.cevapSayisi} paylaşılan cevap", gercekOzet, gercek = true) else null)
    if (sutunlar.isEmpty()) {
        Text("Bu sürüm için konuşma ölçümü yok.", style = MaterialTheme.typography.bodySmall, color = LocalKaanRenk.current.murekkep2)
        return
    }
    Tablo(
        ilk = 120.dp, sutun = 128.dp,
        baslik = listOf("Ölçü" to null) + sutunlar.map { it.ad to it.alt },
        satirlar = OLCULER.map { o ->
            listOf(o.baslik to when (o.yon) { "az" -> "↓ iyi"; "cok" -> "↑ iyi"; else -> null }) +
                sutunlar.map { olcuMetni(olcuDegeri(it.ozet, o.ad), o.yuzde) to null }
        },
        vurgulu = sutunlar.withIndex().filter { it.value.gercek }.map { it.index + 1 }.toSet(),
    )
}

@Composable
private fun TekKosular(tekKosular: List<TestRaporu>) {
    var acik by remember { mutableStateOf(false) }
    OutlinedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(horizontal = 16.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            TextButton(onClick = { acik = !acik }, modifier = Modifier.heightIn(min = 48.dp)) {
                Text("Tek koşular (${tekKosular.size})")
                Icon(if (acik) Icons.Filled.ExpandLess else Icons.Filled.ExpandMore, contentDescription = if (acik) "Açık" else "Kapalı")
            }
            if (acik) OlcuTablosu(tekKosular, null, etiketKirp = true)
        }
    }
}

// ---------------------------------------------------------------- hata etiketleri ve CSV

@Composable
private fun EtiketKarti(etiketler: Map<String, Int>, csvIsliyor: Boolean, csvIste: () -> Unit) {
    val renk = LocalKaanRenk.current
    val enCok = maxOf(1, etiketler.values.maxOrNull() ?: 0)
    OutlinedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Hata etiketleri", Modifier.semantics { heading() }, style = MaterialTheme.typography.titleMedium)
            etiketler.entries.sortedByDescending { it.value }.forEach { (e, n) ->
                Row(
                    Modifier.fillMaxWidth().heightIn(min = 32.dp).semantics(mergeDescendants = true) {},
                    verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    Text(HATA_ETIKETLERI[e] ?: e, Modifier.width(120.dp), style = MaterialTheme.typography.bodyMedium)
                    Canvas(Modifier.weight(1f).height(8.dp).clip(RoundedCornerShape(4.dp)).background(renk.cizgi)) {
                        drawRect(renk.vurgu, size = Size(size.width * n / enCok, size.height))
                    }
                    Text(n.toString(), Modifier.width(32.dp), textAlign = TextAlign.End, style = MaterialTheme.typography.bodyMedium)
                }
            }
            OutlinedButton(onClick = csvIste, enabled = !csvIsliyor, modifier = Modifier.heightIn(min = 48.dp)) {
                Text(if (csvIsliyor) "Kaydediliyor…" else "Senaryo adaylarını kaydet (CSV)")
            }
            Text("Çekirdeğin senaryo şablonu biçiminde; Kaan-Konuşma-Test’e eklenebilir.", style = MaterialTheme.typography.bodySmall, color = renk.murekkep2)
        }
    }
}
