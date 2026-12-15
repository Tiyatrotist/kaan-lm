// Yönetim > Başvurular: sayaçlar, kontenjan, başvuru kartları (onayla/reddet/sil onaylı) ve toplu onay (basvurular.js).
// Ad, e-posta ve neden başvurandan gelir: yalnız düz Text; panoya kopyalama yok, günlüğe/diske yazılmaz.
package tr.com.tiyatrotist.kaan.yonetim

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedCard
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TriStateCheckbox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.state.ToggleableState
import androidx.compose.ui.unit.dp
import java.time.ZoneId
import kotlin.math.roundToInt
import tr.com.tiyatrotist.kaan.mantik.yonetim.BASVURU_DURUMU
import tr.com.tiyatrotist.kaan.mantik.yonetim.Basvuru
import tr.com.tiyatrotist.kaan.mantik.yonetim.BasvurularYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.Kontenjan
import tr.com.tiyatrotist.kaan.mantik.yonetim.bosYer
import tr.com.tiyatrotist.kaan.mantik.yonetim.goreliZaman
import tr.com.tiyatrotist.kaan.mantik.yonetim.topluUyari
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk

@Composable
fun BasvurularSekmesi(vm: YonetimViewModel, d: BasvurularDurumu) {
    val veri = d.veri
    var onay by remember { mutableStateOf<Onay?>(null) }
    onay?.let { o -> OnayPenceresi(o, kapat = { onay = null }) }
    val renk = LocalKaanRenk.current
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        when {
            veri == null && d.yukleniyor -> item { Text("Yükleniyor…", color = renk.murekkep2) }
            veri == null -> item {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(d.hata ?: "Başvurular alınamadı.", color = MaterialTheme.colorScheme.error)
                    OutlinedButton(onClick = { vm.basvurularYukle() }, modifier = Modifier.heightIn(min = 48.dp)) { Text("Tekrar dene") }
                }
            }
            else -> {
                val bekleyen = veri.sayilar["bekliyor"] ?: 0
                val bos = bosYer(veri.kontenjan.sinir, veri.kontenjan.dolu)
                val simdi = System.currentTimeMillis() / 1000
                item { UstSayaclar(veri) }
                item { KontenjanBolumu(vm, veri.kontenjan, bekleyen, bos, d.islemde) }
                if (bekleyen > 0) item { TopluCubuk(vm, d, veri, bekleyen, bos, onayIste = { onay = it }) }
                if (veri.basvurular.isEmpty()) item { Text("Henüz başvuru yok. Başvuru sayfası: /basvuru/", color = renk.murekkep2) }
                else items(veri.basvurular, key = { it.id }) { b ->
                    BasvuruKarti(vm, b, simdi, dolu = veri.kontenjan.dolu >= veri.kontenjan.sinir, secili = b.id in d.secili, islemde = d.islemde, onayIste = { onay = it })
                }
                item {
                    Text(
                        "Doğrulanmayan başvurular 48 saatte, karar verilenler 30 gün sonra kendiliğinden silinir. Onaylanan kişiye tek kullanımlık davet kodu e-postayla gider.",
                        style = MaterialTheme.typography.bodySmall, color = renk.murekkep2,
                    )
                }
            }
        }
    }
}

// ---------------------------------------------------------------- üst sayaçlar

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun UstSayaclar(v: BasvurularYaniti) {
    val s = v.sayilar
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Cip("${s["bekliyor"] ?: 0} onay bekliyor")
            Cip("${s["dogrulanmadi"] ?: 0} doğrulanmadı")
            Cip("${s["onaylandi"] ?: 0} onaylandı", izinli = true)
            Cip("${s["reddedildi"] ?: 0} reddedildi")
            if (!v.postaHazir) Cip("e-posta gönderimi kapalı", uyari = true)
        }
        Text("Bugün gönderilen posta: ${v.postaBugun}/${v.postaSiniri}", style = MaterialTheme.typography.bodySmall, color = LocalKaanRenk.current.murekkep2)
    }
}

// ---------------------------------------------------------------- kontenjan

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun KontenjanBolumu(vm: YonetimViewModel, k: Kontenjan, bekleyen: Int, bos: Int, islemde: Boolean) {
    val renk = LocalKaanRenk.current
    val oran = minOf(1.0, k.dolu.toDouble() / maxOf(1, k.sinir))
    var metin by remember(k.sinir) { mutableStateOf(k.sinir.toString()) }
    OutlinedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Beta kontenjanı", Modifier.semantics { heading() }, style = MaterialTheme.typography.titleMedium)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("${k.dolu} / ${k.sinir} kişi", Modifier.align(Alignment.CenterVertically), style = MaterialTheme.typography.titleSmall)
                if (bos > 0) Cip("$bos boş yer", izinli = true) else Cip("kontenjan dolu", uyari = true)
            }
            Text("${k.etkin} etkin hesap + ${k.acikDavet} kullanılmamış davet · bugün ${k.bugunOnay} onay", style = MaterialTheme.typography.bodySmall, color = renk.murekkep2)
            Canvas(
                Modifier.fillMaxWidth().height(8.dp).clip(RoundedCornerShape(4.dp)).background(renk.cizgi)
                    .clearAndSetSemantics { contentDescription = "Doluluk yüzde ${(oran * 100).roundToInt()}" },
            ) {
                drawRect(if (bos > 0) renk.vurgu else renk.hata, size = Size((size.width * oran).toFloat(), size.height))
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.Top) {
                SayiAlani(metin, { metin = it }, "Kontenjan (kişi)", Modifier.weight(1f))
                OutlinedButton(onClick = { vm.kontenjanKaydet(metin) }, enabled = !islemde, modifier = Modifier.padding(top = 4.dp).heightIn(min = 48.dp)) { Text("Kaydet") }
            }
            if (bekleyen > bos && bekleyen > 0) {
                Text("$bekleyen kişi bekliyor, $bos boş yer var: hepsini almak için kontenjanı artır.", style = MaterialTheme.typography.bodySmall, color = renk.murekkep2)
            }
        }
    }
}

// ---------------------------------------------------------------- toplu onay

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun TopluCubuk(vm: YonetimViewModel, d: BasvurularDurumu, v: BasvurularYaniti, bekleyen: Int, bos: Int, onayIste: (Onay) -> Unit) {
    val renk = LocalKaanRenk.current
    val bekleyenSayisi = v.basvurular.count { it.durum == "bekliyor" }
    val n = d.secili.size
    val durum = when {
        n == 0 -> ToggleableState.Off
        n >= bekleyenSayisi -> ToggleableState.On
        else -> ToggleableState.Indeterminate
    }
    val uyari = topluUyari(n, bos)
    OutlinedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(horizontal = 12.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Row(Modifier.fillMaxWidth().heightIn(min = 48.dp), verticalAlignment = Alignment.CenterVertically) {
                TriStateCheckbox(
                    state = durum, onClick = { vm.bekleyenleriSec(durum != ToggleableState.On) }, enabled = !d.islemde,
                    modifier = Modifier.semantics { contentDescription = "Bekleyen başvuruların tümünü seç" },
                )
                Text("Bekleyenlerin tümü ($bekleyen)", style = MaterialTheme.typography.bodyMedium)
            }
            val ilerleme = d.toplu
            Button(
                onClick = {
                    val metin = "Seçilen $n kişiye tek kullanımlık davet kodu e-postayla gönderilecek. İşlem sırayla yapılır, bir hata olursa durur." +
                        if (uyari.isEmpty()) "" else "\n\n$uyari"
                    onayIste(Onay("Seçilenleri onayla", metin, "Onayla ve davet gönder", false) { vm.topluOnayla() })
                },
                enabled = !d.islemde && n > 0,
                modifier = Modifier.heightIn(min = 48.dp),
            ) { Text(if (ilerleme != null) "Gönderiliyor… ${ilerleme.sira}/${ilerleme.toplam}" else "Seçilenleri onayla ($n)") }
            if (uyari.isNotEmpty()) Text(uyari, style = MaterialTheme.typography.bodySmall, color = renk.murekkep2)
            d.topluSonuc?.let {
                Text(it, style = MaterialTheme.typography.bodySmall, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
            }
        }
    }
}

// ---------------------------------------------------------------- başvuru kartı

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun BasvuruKarti(vm: YonetimViewModel, b: Basvuru, simdi: Long, dolu: Boolean, secili: Boolean, islemde: Boolean, onayIste: (Onay) -> Unit) {
    val renk = LocalKaanRenk.current
    val kim = b.ad?.takeIf { it.isNotEmpty() } ?: b.eposta
    OutlinedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Row(verticalAlignment = Alignment.Top) {
                if (b.durum == "bekliyor") {
                    Checkbox(
                        checked = secili, onCheckedChange = { vm.basvuruSec(b.id, it) }, enabled = !islemde,
                        modifier = Modifier.semantics { contentDescription = "$kim başvurusunu seç" },
                    )
                }
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                        Text(b.ad?.takeIf { it.isNotEmpty() } ?: "Adsız", Modifier.align(Alignment.CenterVertically).semantics { heading() }, style = MaterialTheme.typography.titleMedium)
                        Cip(BASVURU_DURUMU[b.durum] ?: b.durum, uyari = b.durum == "reddedildi", izinli = b.durum == "onaylandi")
                        if (b.durum == "onaylandi") {
                            val girdi = b.davetKullanildiMi == true
                            Cip(if (girdi) "davetle giriş yaptı" else "davet henüz kullanılmadı", izinli = girdi)
                        }
                    }
                    Text(b.eposta, style = MaterialTheme.typography.bodyMedium)
                    Text(goreliZaman(b.olusturma, simdi, ZoneId.systemDefault()), style = MaterialTheme.typography.bodySmall, color = renk.murekkep2)
                }
            }
            val neden = b.neden?.takeIf { it.isNotEmpty() }
            if (neden != null) Text(neden, style = MaterialTheme.typography.bodyMedium)
            else Text("Not yazmamış.", style = MaterialTheme.typography.bodyMedium, color = renk.murekkep2)

            val hataRengi = ButtonDefaults.textButtonColors(contentColor = MaterialTheme.colorScheme.error)
            val onaylanabilir = b.durum == "bekliyor" || b.durum == "reddedildi"
            val onayDolu = onaylanabilir && dolu
            FlowRow(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                if (onaylanabilir) {
                    Button(
                        onClick = {
                            onayIste(Onay("Onayla ve davet gönder", "$kim başvurusu onaylanacak; ${b.eposta} adresine tek kullanımlık davet kodu e-postayla gönderilecek.", "Onayla ve davet gönder", false) {
                                vm.basvuruOnayla(b)
                            })
                        },
                        enabled = !islemde && !dolu,
                        modifier = Modifier.heightIn(min = 48.dp),
                    ) { Text("Onayla ve davet gönder") }
                }
                if (b.durum == "bekliyor") {
                    TextButton(
                        onClick = {
                            onayIste(Onay("Reddet", "$kim başvurusu reddedilecek. ${b.eposta} adresine e-posta gönderilmeyecek.", "Reddet", true) { vm.basvuruReddet(b, bildir = false) })
                        },
                        enabled = !islemde, modifier = Modifier.heightIn(min = 48.dp), colors = hataRengi,
                    ) { Text("Reddet") }
                    TextButton(
                        onClick = {
                            onayIste(Onay("Reddet ve bildir", "$kim başvurusu reddedilecek ve ${b.eposta} adresine nazik bir ret postası gönderilecek.", "Reddet ve bildir", true) {
                                vm.basvuruReddet(b, bildir = true)
                            })
                        },
                        enabled = !islemde, modifier = Modifier.heightIn(min = 48.dp), colors = hataRengi,
                    ) { Text("Reddet ve bildir") }
                }
                TextButton(
                    onClick = { onayIste(Onay("Başvuruyu sil", "$kim başvurusu kalıcı olarak silinir; geri alınamaz. E-posta gönderilmez.", "Sil", true) { vm.basvuruSil(b) }) },
                    enabled = !islemde, modifier = Modifier.heightIn(min = 48.dp), colors = hataRengi,
                ) { Text("Sil") }
            }
            if (onayDolu) Text("Kontenjan dolu: önce kontenjanı artır.", style = MaterialTheme.typography.bodySmall, color = renk.murekkep2)
        }
    }
}
