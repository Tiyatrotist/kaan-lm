// Yönetim > Değerlendir ayrıntısı: kayıt bilgisi, soru/cevap, otomatik ölçüler ve puanlama formu.
package tr.com.tiyatrotist.kaan.yonetim

import android.content.ClipData
import android.content.ClipboardManager
import android.widget.Toast
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.ExpandLess
import androidx.compose.material.icons.filled.ExpandMore
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.ThumbDown
import androidx.compose.material.icons.filled.ThumbUp
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.SegmentedButton
import androidx.compose.material3.SegmentedButtonDefaults
import androidx.compose.material3.SingleChoiceSegmentedButtonRow
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.unit.dp
import java.text.NumberFormat
import java.time.ZoneId
import java.util.Locale
import tr.com.tiyatrotist.kaan.mantik.Mesaj
import tr.com.tiyatrotist.kaan.mantik.paylasimZamani
import tr.com.tiyatrotist.kaan.mantik.yonetim.DOGRULUK
import tr.com.tiyatrotist.kaan.mantik.yonetim.DURUM_ETIKETI
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeKaydi
import tr.com.tiyatrotist.kaan.mantik.yonetim.HATA_ETIKETLERI
import tr.com.tiyatrotist.kaan.mantik.yonetim.SENARYO_KATEGORILERI
import tr.com.tiyatrotist.kaan.mantik.yonetim.oranMetni
import tr.com.tiyatrotist.kaan.mantik.yonetim.turAdi
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk

private const val SENARYO_NOTU_IPUCU = "Beklenen: iyi bir cevap nasıl olmalı? (bir cümle)"
private val TR = Locale.forLanguageTag("tr-TR")

@Composable
internal fun Cip(metin: String, uyari: Boolean = false, izinli: Boolean = false) {
    Surface(
        shape = RoundedCornerShape(8.dp),
        color = if (uyari) MaterialTheme.colorScheme.errorContainer else MaterialTheme.colorScheme.surfaceVariant,
    ) {
        Text(
            metin, Modifier.padding(horizontal = 8.dp, vertical = 2.dp), style = MaterialTheme.typography.labelMedium,
            color = when {
                uyari -> MaterialTheme.colorScheme.onErrorContainer
                izinli -> MaterialTheme.colorScheme.primary
                else -> MaterialTheme.colorScheme.onSurfaceVariant
            },
        )
    }
}

@Composable
private fun Baslik(metin: String) {
    Text(metin, style = MaterialTheme.typography.labelLarge, color = LocalKaanRenk.current.murekkep2, modifier = Modifier.semantics { heading() })
}

/** Kullanıcı kimliği çipi: dokununca panoya kopyalar ve kısa bir ileti gösterir. */
@Composable
private fun KisiCipi(k: DegerlendirmeKaydi) {
    val baglam = LocalContext.current
    val id = k.kullaniciId
    if (id == null) {
        Cip("silinmiş hesap · ${k.kullaniciOzeti}")
        return
    }
    Box(
        Modifier
            .heightIn(min = 48.dp)
            .clickable(onClickLabel = "Kimliği kopyala", role = Role.Button) {
                baglam.getSystemService(ClipboardManager::class.java)?.setPrimaryClip(ClipData.newPlainText("Kullanıcı kimliği", id))
                Toast.makeText(baglam, "Kopyalandı", Toast.LENGTH_SHORT).show()
            },
        contentAlignment = Alignment.Center,
    ) { Cip("${k.kullaniciAd ?: "Adsız"} · $id") }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun KayitAyrintisi(k: DegerlendirmeKaydi, form: DegerlendirmeFormu, d: DegerlendirDurumu, vm: YonetimViewModel) {
    val renk = LocalKaanRenk.current
    // Kayıt değişince kaydırma başa döner ("Kaydet ve sonraki").
    key(k.id) {
        Column(
            Modifier.fillMaxSize().imePadding().verticalScroll(rememberScrollState()).padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            val ayar = k.ayar
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text("#${k.id}", Modifier.align(Alignment.CenterVertically), style = MaterialTheme.typography.bodySmall, color = renk.murekkep2)
                Text(
                    paylasimZamani(k.zaman, ZoneId.systemDefault()), Modifier.align(Alignment.CenterVertically),
                    style = MaterialTheme.typography.bodySmall, color = renk.murekkep2,
                )
                Cip(k.modelSurum ?: "sürüm ?")
                Cip(turAdi(k.tur))
                if (ayar.kaynakli == true) Cip("kaynaklı")
                ayar.sicaklik?.let { Cip("sıcaklık ${NumberFormat.getInstance(TR).format(it)}") }
                Cip(if (k.egitimIzni) "eğitime açık" else "yalnız ölçüm", izinli = k.egitimIzni)
                if (k.kullaniciPuani == 1 || k.kullaniciPuani == -1) {
                    val iyi = k.kullaniciPuani == 1
                    Row(Modifier.align(Alignment.CenterVertically), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                        Icon(if (iyi) Icons.Filled.ThumbUp else Icons.Filled.ThumbDown, null, Modifier.size(16.dp), tint = renk.murekkep2)
                        Text(if (iyi) "beğendi" else "beğenmedi", style = MaterialTheme.typography.bodySmall, color = renk.murekkep2)
                    }
                }
                KisiCipi(k)
            }

            val onceki = k.baglam.dropLast(1) // son mesaj sorunun kendisi
            if (onceki.isNotEmpty()) OncekiMesajlar(onceki)

            Baslik("Soru")
            MetinKutusu(k.soru)
            Baslik("Kaan’ın cevabı")
            MetinKutusu(k.cevap)

            k.otomatik.tekrar3gram?.let { t ->
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Cip(if (k.otomatik.dongu == true) "döngü var" else "döngü yok", uyari = k.otomatik.dongu == true)
                    Cip("3'lü tekrar ${oranMetni(t)}", uyari = t >= 0.2)
                    Text(
                        "otomatik ölçü (Kaan-Konuşma-Test ile aynı)", Modifier.align(Alignment.CenterVertically),
                        style = MaterialTheme.typography.bodySmall, color = renk.murekkep2,
                    )
                }
            }
            if (k.kaynaklar.isNotEmpty()) {
                FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    k.kaynaklar.forEach { Cip("${it.baslik}${if (it.kaynak.isNotEmpty()) " · ${it.kaynak}" else ""}") }
                }
            }
            k.degerlendiren?.let { kim ->
                val zaman = k.degerlendirmeZamani?.let { " · " + paylasimZamani(it, ZoneId.systemDefault()) }.orEmpty()
                Text("${DURUM_ETIKETI[k.durum] ?: k.durum} · $kim$zaman", style = MaterialTheme.typography.bodySmall, color = renk.murekkep2)
            }

            Puanlama(k, form, d, vm)
        }
    }
}

/** Soru/cevap düz metin olarak basılır, uzun basınca seçilip kopyalanabilir. */
@Composable
private fun MetinKutusu(metin: String) {
    Surface(shape = RoundedCornerShape(8.dp), color = MaterialTheme.colorScheme.surfaceVariant, modifier = Modifier.fillMaxWidth()) {
        SelectionContainer { Text(metin, Modifier.padding(12.dp), style = MaterialTheme.typography.bodyLarge) }
    }
}

@Composable
private fun OncekiMesajlar(mesajlar: List<Mesaj>) {
    var acik by remember { mutableStateOf(false) }
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Row(
            Modifier
                .fillMaxWidth()
                .heightIn(min = 48.dp)
                .clickable(role = Role.Button) { acik = !acik }
                .semantics { stateDescription = if (acik) "Açık" else "Kapalı" },
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("Önceki mesajlar (${mesajlar.size})", style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f))
            Icon(if (acik) Icons.Filled.ExpandLess else Icons.Filled.ExpandMore, contentDescription = null)
        }
        if (acik) {
            mesajlar.forEach { m ->
                val kullanici = m.rol == "kullanici"
                Surface(
                    shape = RoundedCornerShape(8.dp),
                    color = if (kullanici) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.surfaceVariant,
                    modifier = Modifier.fillMaxWidth().semantics { stateDescription = if (kullanici) "Kullanıcı" else "Kaan" },
                ) {
                    SelectionContainer { Text(m.icerik, Modifier.padding(12.dp), style = MaterialTheme.typography.bodyMedium) }
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class, ExperimentalMaterial3Api::class)
@Composable
private fun Puanlama(k: DegerlendirmeKaydi, form: DegerlendirmeFormu, d: DegerlendirDurumu, vm: YonetimViewModel) {
    val renk = LocalKaanRenk.current
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Baslik("Doğruluk")
        SegmentSecimi(DOGRULUK.entries.map { it.key to it.value }, form.dogruluk) { vm.formDegistir { f -> f.copy(dogruluk = it) } }

        Baslik("Doğallık")
        Text("1 = çok yapay, 5 = insan gibi", style = MaterialTheme.typography.bodySmall, color = renk.murekkep2)
        SegmentSecimi((1..5).map { it to it.toString() }, form.dogallik) { vm.formDegistir { f -> f.copy(dogallik = it) } }

        Baslik("Hata etiketleri")
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            vm.etiketSecenekleri().forEach { e ->
                val secili = e in form.etiketler
                FilterChip(
                    selected = secili,
                    onClick = { vm.formDegistir { f -> f.copy(etiketler = if (e in f.etiketler) f.etiketler - e else f.etiketler + e) } },
                    label = { Text(HATA_ETIKETLERI[e] ?: e) },
                )
            }
        }

        Row(verticalAlignment = Alignment.CenterVertically) {
            Baslik("İdeal cevap")
            Text(" en değerli alan", style = MaterialTheme.typography.bodySmall, color = renk.murekkep2, modifier = Modifier.weight(1f))
            TextButton(onClick = { vm.formDegistir { f -> f.copy(ideal = k.cevap.take(IDEAL_EN_COK)) } }, modifier = Modifier.heightIn(min = 48.dp)) {
                Text("Kaan’ın cevabından başla")
            }
        }
        OutlinedTextField(
            value = form.ideal,
            onValueChange = { vm.formDegistir { f -> f.copy(ideal = it.take(IDEAL_EN_COK)) } },
            label = { Text("İdeal cevap") },
            placeholder = { Text("Kaan burada ne demeliydi? Doğru, doğal, kısa bir cevap yaz.") },
            minLines = 4,
            maxLines = 12,
            modifier = Modifier.fillMaxWidth(),
        )
        OutlinedTextField(
            value = form.notu,
            onValueChange = { vm.formDegistir { f -> f.copy(notu = it.take(NOT_EN_COK)) } },
            label = { Text("Not") },
            placeholder = { Text("İsteğe bağlı kısa not") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
        )

        AcilirSecim(
            "Konuşma testine senaryo adayı", form.senaryo,
            listOf("" to "Aday değil") + SENARYO_KATEGORILERI.entries.map { it.key to it.value },
            { v -> vm.formDegistir { f -> f.copy(senaryo = v) } },
            Modifier.fillMaxWidth(),
        )
        Text(
            "gerçek konuşma test kümesine önerilir; eğitime girmez",
            style = MaterialTheme.typography.bodySmall, color = renk.murekkep2,
        )
        if (form.senaryo.isNotEmpty()) {
            OutlinedTextField(
                value = form.senaryoNotu,
                onValueChange = { vm.formDegistir { f -> f.copy(senaryoNotu = it.take(SENARYO_NOTU_EN_COK)) } },
                placeholder = { Text(SENARYO_NOTU_IPUCU) },
                singleLine = true,
                modifier = Modifier.fillMaxWidth().semantics { contentDescription = SENARYO_NOTU_IPUCU },
            )
        }

        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { vm.kaydet("degerlendirildi") }, enabled = !d.kaydediyor, modifier = Modifier.heightIn(min = 48.dp)) {
                Icon(Icons.Filled.Check, null, Modifier.size(18.dp))
                Text("Kaydet ve sonraki", Modifier.padding(start = 8.dp))
            }
            OutlinedButton(onClick = { vm.kaydet("atlandi") }, enabled = !d.kaydediyor, modifier = Modifier.heightIn(min = 48.dp)) { Text("Atla") }
            if (k.durum != "yeni") {
                OutlinedButton(onClick = { vm.kaydet("yeni") }, enabled = !d.kaydediyor, modifier = Modifier.heightIn(min = 48.dp)) {
                    Icon(Icons.Filled.Refresh, null, Modifier.size(18.dp))
                    Text("Bekleyene al", Modifier.padding(start = 8.dp))
                }
            }
        }
        d.formHatasi?.let {
            Text(it, color = MaterialTheme.colorScheme.error, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
        }
    }
}

/** Tek seçimli dilim satırı; dar ekranda yatay kayar. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SegmentSecimi(secenekler: List<Pair<Int, String>>, secili: Int?, onSec: (Int) -> Unit) {
    SingleChoiceSegmentedButtonRow(Modifier.horizontalScroll(rememberScrollState())) {
        secenekler.forEachIndexed { i, (deger, ad) ->
            SegmentedButton(
                selected = secili == deger,
                onClick = { onSec(deger) },
                shape = SegmentedButtonDefaults.itemShape(i, secenekler.size),
                modifier = Modifier.heightIn(min = 48.dp),
                label = { Text(ad, maxLines = 1, softWrap = false) },
            )
        }
    }
}
