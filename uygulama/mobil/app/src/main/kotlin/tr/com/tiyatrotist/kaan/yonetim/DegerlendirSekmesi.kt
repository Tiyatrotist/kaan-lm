// Yönetim > Değerlendir: süzgeçler, kayıt listesi ve ayrıntı (geniş ekranda iki bölme, dar ekranda ayrıntı listenin yerini alır).
package tr.com.tiyatrotist.kaan.yonetim

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.ThumbDown
import androidx.compose.material.icons.filled.ThumbUp
import androidx.compose.material3.Button
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExposedDropdownMenuBox
import androidx.compose.material3.ExposedDropdownMenuDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.MenuAnchorType
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Text
import androidx.compose.material3.VerticalDivider
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import java.text.NumberFormat
import java.time.ZoneId
import java.util.Locale
import tr.com.tiyatrotist.kaan.mantik.paylasimZamani
import tr.com.tiyatrotist.kaan.mantik.yonetim.DOGRULUK
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeKaydi
import tr.com.tiyatrotist.kaan.mantik.yonetim.turAdi
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk

private const val GENIS_ESIK_DP = 840 // iki bölmeli yerleşim
private val TR = Locale.forLanguageTag("tr-TR")
private val DURUMLAR = listOf("yeni" to "Bekleyen", "degerlendirildi" to "Değerlendirilen", "atlandi" to "Atlanan", "hepsi" to "Hepsi")

@Composable
fun DegerlendirSekmesi(vm: YonetimViewModel, d: DegerlendirDurumu) {
    val genis = LocalConfiguration.current.screenWidthDp >= GENIS_ESIK_DP
    // Liste durumu burada tutulur: dar ekranda ayrıntıdan dönünce kaydırma yeri korunur.
    val listeDurumu = rememberLazyListState()
    LaunchedEffect(d.kaydirma) {
        val i = d.kayitlar.indexOfFirst { it.id == d.secili }
        if (d.kaydirma == 0 || i < 0) return@LaunchedEffect
        // Başlık öğesi 0. sıradadır. Dar ekranda liste çizilmiyorken de çalışsın diye istek bekletilir.
        if (genis) listeDurumu.animateScrollToItem(i + 1) else listeDurumu.requestScrollToItem(i + 1)
    }
    if (genis) {
        Row(Modifier.fillMaxSize()) {
            Box(Modifier.weight(0.4f).fillMaxHeight()) { KayitListesi(vm, d, listeDurumu, genis = true) }
            VerticalDivider()
            Box(Modifier.weight(0.6f).fillMaxHeight()) { AyrintiBolmesi(vm, d, geriGoster = false) }
        }
    } else if (d.ayrintiAcik && d.seciliKayit != null) {
        BackHandler { vm.ayrintiKapat() }
        AyrintiBolmesi(vm, d, geriGoster = true)
    } else {
        KayitListesi(vm, d, listeDurumu, genis = false)
    }
}

@Composable
private fun AyrintiBolmesi(vm: YonetimViewModel, d: DegerlendirDurumu, geriGoster: Boolean) {
    val k = if (d.yukleniyor) null else d.seciliKayit // liste yenilenirken eski kayıt gösterilmez
    val form = vm.form?.takeIf { it.kayitId == k?.id }
    Column(Modifier.fillMaxSize()) {
        if (geriGoster) {
            Row(Modifier.fillMaxWidth().padding(horizontal = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = vm::ayrintiKapat) { Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Kayıtlara dön") }
                Text("Kayıtlar", style = MaterialTheme.typography.titleMedium)
            }
        }
        if (k == null || form == null) {
            Text("Soldan bir kayıt seç.", modifier = Modifier.padding(16.dp), color = LocalKaanRenk.current.murekkep2)
        } else {
            KayitAyrintisi(k, form, d, vm)
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun KayitListesi(vm: YonetimViewModel, d: DegerlendirDurumu, listeDurumu: LazyListState, genis: Boolean) {
    val renk = LocalKaanRenk.current
    LazyColumn(Modifier.fillMaxSize(), state = listeDurumu) {
        item { Suzgec(vm, d) }
        when {
            d.yukleniyor -> item { Text("Yükleniyor…", Modifier.padding(16.dp), color = renk.murekkep2) }
            d.hata != null -> item {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(d.hata, color = MaterialTheme.colorScheme.error)
                    OutlinedButton(onClick = vm::yenile, modifier = Modifier.heightIn(min = 48.dp)) { Text("Tekrar dene") }
                }
            }
            d.kayitlar.isEmpty() -> item {
                Text(
                    if (d.durum == "yeni") "Bekleyen kayıt yok. Hepsi değerlendirilmiş." else "Bu süzgeçte kayıt yok.",
                    Modifier.padding(16.dp), color = renk.murekkep2,
                )
            }
            else -> {
                items(d.kayitlar, key = { it.id }) { k ->
                    KayitSatiri(k, secili = genis && k.id == d.secili, onClick = { vm.kayitSec(k.id) })
                    HorizontalDivider()
                }
                item {
                    Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        d.dahaHatasi?.let { Text(it, color = MaterialTheme.colorScheme.error) }
                        if (d.kayitlar.size < d.toplam) {
                            OutlinedButton(onClick = vm::dahaYukle, enabled = !d.dahaYukleniyor, modifier = Modifier.heightIn(min = 48.dp)) {
                                Text(if (d.dahaYukleniyor) "Yükleniyor…" else "Daha fazla yükle")
                            }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun Suzgec(vm: YonetimViewModel, d: DegerlendirDurumu) {
    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Durum", style = MaterialTheme.typography.labelLarge, color = LocalKaanRenk.current.murekkep2, modifier = Modifier.semantics { heading() })
        // Dar ekranda dört dilim sığmaz: yatay kayar, dilimler eşit genişlikte kalır.
        SingleChoiceSegmentedButtonRow(Modifier.horizontalScroll(rememberScrollState())) {
            DURUMLAR.forEachIndexed { i, (deger, ad) ->
                SegmentedButton(
                    selected = d.durum == deger,
                    onClick = { vm.durumSec(deger) },
                    shape = SegmentedButtonDefaults.itemShape(i, DURUMLAR.size),
                    modifier = Modifier.heightIn(min = 48.dp),
                    label = { Text(ad, maxLines = 1, softWrap = false) },
                )
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            AcilirSecim("Sürüm", d.surum, listOf("" to "Hepsi") + d.secenekler.surumler.map { it to it }, vm::surumSec, Modifier.weight(1f))
            AcilirSecim("Tür", d.tur, listOf("" to "Hepsi") + d.secenekler.turler.map { it to turAdi(it) }, vm::turSec, Modifier.weight(1f))
        }
        if (!d.yukleniyor && d.hata == null) {
            Text(
                "${NumberFormat.getIntegerInstance(TR).format(d.toplam)} kayıt",
                style = MaterialTheme.typography.bodyMedium, color = LocalKaanRenk.current.murekkep2,
                modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite },
            )
        }
    }
}

/** Salt okunur açılır menü; [secenekler] (değer, görünen ad) çiftleridir. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun AcilirSecim(etiket: String, secili: String, secenekler: List<Pair<String, String>>, onSec: (String) -> Unit, modifier: Modifier = Modifier) {
    var acik by remember { mutableStateOf(false) }
    val ad = secenekler.find { it.first == secili }?.second ?: secili
    ExposedDropdownMenuBox(expanded = acik, onExpandedChange = { acik = it }, modifier = modifier) {
        OutlinedTextField(
            value = ad,
            onValueChange = {},
            readOnly = true,
            singleLine = true,
            label = { Text(etiket) },
            trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(expanded = acik) },
            modifier = Modifier.menuAnchor(MenuAnchorType.PrimaryNotEditable).fillMaxWidth().heightIn(min = 56.dp),
        )
        ExposedDropdownMenu(expanded = acik, onDismissRequest = { acik = false }) {
            secenekler.forEach { (deger, adi) ->
                DropdownMenuItem(text = { Text(adi) }, onClick = { onSec(deger); acik = false }, modifier = Modifier.heightIn(min = 48.dp))
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun KayitSatiri(k: DegerlendirmeKaydi, secili: Boolean, onClick: () -> Unit) {
    val renk = LocalKaanRenk.current
    Column(
        Modifier
            .fillMaxWidth()
            .background(if (secili) MaterialTheme.colorScheme.secondaryContainer else Color.Transparent)
            .semantics { selected = secili }
            .clickable(role = Role.Button, onClick = onClick)
            .heightIn(min = 48.dp)
            .padding(horizontal = 16.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Text(k.soru, maxLines = 3, overflow = TextOverflow.Ellipsis, style = MaterialTheme.typography.bodyLarge) // düz metin
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Cip(k.modelSurum ?: "?")
            Cip(turAdi(k.tur))
            when (k.kullaniciPuani) {
                1 -> Icon(Icons.Filled.ThumbUp, "Kullanıcı beğendi", Modifier.size(18.dp).align(Alignment.CenterVertically), tint = renk.murekkep2)
                -1 -> Icon(Icons.Filled.ThumbDown, "Kullanıcı beğenmedi", Modifier.size(18.dp).align(Alignment.CenterVertically), tint = renk.murekkep2)
            }
            if (k.otomatik.dongu == true) Cip("döngü", uyari = true)
            if (k.senaryoKategori != null) Cip("senaryo")
            if (k.durum != "yeni") DurumNoktasi(k)
            Text(
                paylasimZamani(k.zaman, ZoneId.systemDefault()),
                style = MaterialTheme.typography.bodySmall, color = renk.murekkep2,
                modifier = Modifier.align(Alignment.CenterVertically),
            )
        }
    }
}

/** Sitedeki renkli nokta; renk tek başına anlam taşımasın diye yanında yazısı var. */
@Composable
private fun DurumNoktasi(k: DegerlendirmeKaydi) {
    val (metin, renk) = when {
        k.durum == "degerlendirildi" -> (DOGRULUK[k.dogruluk] ?: "Değerlendirildi") to when (k.dogruluk) {
            2 -> MaterialTheme.colorScheme.primary
            1 -> MaterialTheme.colorScheme.tertiary
            0 -> MaterialTheme.colorScheme.error
            else -> LocalKaanRenk.current.murekkep2
        }
        else -> "Atlandı" to LocalKaanRenk.current.murekkep2
    }
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        Box(Modifier.size(8.dp).clip(CircleShape).background(renk))
        Text(metin, style = MaterialTheme.typography.bodySmall, color = LocalKaanRenk.current.murekkep2)
    }
}
