// Yönetim > Kullanıcılar: varsayılan günlük hak, davetler (tek seferlik kod kartı) ve kullanıcı kartları; tehlikeli eylemler onay penceresinden geçer.
package tr.com.tiyatrotist.kaan.yonetim

import android.content.ClipData
import android.content.ClipDescription
import android.content.ClipboardManager
import android.content.Context
import android.os.PersistableBundle
import android.widget.Toast
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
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
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedCard
import androidx.compose.material3.OutlinedTextField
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
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import java.text.NumberFormat
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.time.format.TextStyle
import java.util.Locale
import kotlin.math.max
import kotlin.math.roundToInt
import tr.com.tiyatrotist.kaan.mantik.yonetim.Davet
import tr.com.tiyatrotist.kaan.mantik.yonetim.GunKullanimi
import tr.com.tiyatrotist.kaan.mantik.yonetim.KartEylemi
import tr.com.tiyatrotist.kaan.mantik.yonetim.KullanicilarYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.YonetimKullanici
import tr.com.tiyatrotist.kaan.mantik.yonetim.davetBaglantisi
import tr.com.tiyatrotist.kaan.mantik.yonetim.goreliZaman
import tr.com.tiyatrotist.kaan.mantik.yonetim.kartEylemleri
import tr.com.tiyatrotist.kaan.mantik.yonetim.oranMetni
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk

private val TR = Locale.forLanguageTag("tr-TR")
private fun sayi(n: Number) = NumberFormat.getIntegerInstance(TR).format(n)

/** Onay penceresi içeriği; [tehlikeli] ise onay düğmesi hata renginde. */
internal class Onay(val baslik: String, val metin: String, val dugme: String, val tehlikeli: Boolean, val eylem: () -> Unit)

/** Panoya kopyalar; kod ve bağlantı "hassas" işaretlenir (Android ön izlemede göstermez). */
private fun panoyaKopyala(baglam: Context, etiket: String, metin: String, hassas: Boolean = false) {
    val klip = ClipData.newPlainText(etiket, metin)
    if (hassas) klip.description.extras = PersistableBundle().apply { putBoolean(ClipDescription.EXTRA_IS_SENSITIVE, true) }
    baglam.getSystemService(ClipboardManager::class.java)?.setPrimaryClip(klip)
    Toast.makeText(baglam, "Kopyalandı", Toast.LENGTH_SHORT).show()
}

/** Tehlikeli eylemlerin ortak onay penceresi (Kullanıcılar ve Başvurular). */
@Composable
internal fun OnayPenceresi(o: Onay, kapat: () -> Unit) {
    AlertDialog(
        onDismissRequest = kapat,
        title = { Text(o.baslik) },
        text = { Text(o.metin) },
        confirmButton = {
            TextButton(
                onClick = { kapat(); o.eylem() },
                modifier = Modifier.heightIn(min = 48.dp),
                colors = if (o.tehlikeli) ButtonDefaults.textButtonColors(contentColor = MaterialTheme.colorScheme.error) else ButtonDefaults.textButtonColors(),
            ) { Text(o.dugme) }
        },
        dismissButton = { TextButton(onClick = kapat, modifier = Modifier.heightIn(min = 48.dp)) { Text("Vazgeç") } },
    )
}

@Composable
fun KullanicilarSekmesi(vm: YonetimViewModel, d: KullanicilarDurumu) {
    val veri = d.veri
    var onay by remember { mutableStateOf<Onay?>(null) }
    onay?.let { o -> OnayPenceresi(o, kapat = { onay = null }) }
    val renk = LocalKaanRenk.current
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        when {
            veri == null && d.yukleniyor -> item { Text("Yükleniyor…", color = renk.murekkep2) }
            veri == null -> item {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(d.hata ?: "Kullanıcılar alınamadı.", color = MaterialTheme.colorScheme.error)
                    OutlinedButton(onClick = { vm.kullanicilarYukle() }, modifier = Modifier.heightIn(min = 48.dp)) { Text("Tekrar dene") }
                }
            }
            else -> {
                val simdi = System.currentTimeMillis() / 1000
                item { VarsayilanHak(vm, veri, d.islemde) }
                item { DavetBolumu(vm, d, veri, onayIste = { onay = it }) }
                if (veri.kullanicilar.isEmpty()) item { Text("Henüz kullanıcı yok.", color = renk.murekkep2) }
                else items(veri.kullanicilar, key = { it.id }) { k -> KullaniciKarti(vm, k, veri.varsayilanToken, simdi, d.islemde, onayIste = { onay = it }) }
            }
        }
    }
}

// ---------------------------------------------------------------- ortak parçalar

/** Yalnız rakam kabul eden sayı alanı. */
@Composable
internal fun SayiAlani(deger: String, onDeger: (String) -> Unit, etiket: String, modifier: Modifier = Modifier, ipucu: String? = null, destek: String? = null) {
    OutlinedTextField(
        value = deger,
        onValueChange = { v -> if (v.length <= 8 && v.all(Char::isDigit)) onDeger(v) },
        label = { Text(etiket) },
        placeholder = if (ipucu != null) { { Text(ipucu) } } else null,
        supportingText = if (destek != null) { { Text(destek) } } else null,
        singleLine = true,
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
        modifier = modifier.heightIn(min = 56.dp),
    )
}

@Composable
private fun Baslik(metin: String) = Text(metin, style = MaterialTheme.typography.titleMedium, modifier = Modifier.semantics { heading() })

// ---------------------------------------------------------------- varsayılan günlük hak

@Composable
private fun VarsayilanHak(vm: YonetimViewModel, veri: KullanicilarYaniti, islemde: Boolean) {
    var metin by remember(veri.varsayilanToken) { mutableStateOf(veri.varsayilanToken.toString()) }
    val cevap = (metin.toIntOrNull() ?: veri.varsayilanToken) / 140
    OutlinedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Baslik("Varsayılan günlük hak")
            SayiAlani(metin, { metin = it }, "Günlük hak (token)", Modifier.fillMaxWidth(), destek = "token (≈ ${sayi(cevap)} cevap)")
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
                if (veri.betaAcik) Cip("beta açık", izinli = true) else Cip("beta kapalı", uyari = true)
                Button(onClick = { vm.varsayilanHak(metin) }, enabled = !islemde, modifier = Modifier.heightIn(min = 48.dp)) { Text("Kaydet") }
            }
        }
    }
}

// ---------------------------------------------------------------- davetler

@Composable
private fun DavetBolumu(vm: YonetimViewModel, d: KullanicilarDurumu, veri: KullanicilarYaniti, onayIste: (Onay) -> Unit) {
    OutlinedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Baslik("Davetler")
            key(d.formSayaci) { DavetFormu(vm, veri.varsayilanToken, d.islemde) }
            if (d.kodlar.isNotEmpty()) KodKarti(d.kodlar)
            veri.davetler.forEachIndexed { i, dv ->
                if (i > 0) HorizontalDivider()
                DavetSatiri(dv, d.islemde, onayIste, vm)
            }
        }
    }
}

@Composable
private fun DavetFormu(vm: YonetimViewModel, varsayilan: Int, islemde: Boolean) {
    var notu by remember { mutableStateOf("") }
    var kullanim by remember { mutableStateOf("1") }
    var hak by remember { mutableStateOf("") }
    var yonetici by remember { mutableStateOf(false) }
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        OutlinedTextField(
            value = notu, onValueChange = { notu = it.take(60) }, label = { Text("Not") }, placeholder = { Text("Kime? (ör. abim, Ayşe)") },
            singleLine = true, modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp),
        )
        SayiAlani(kullanim, { kullanim = it }, "Kaç kişi", Modifier.fillMaxWidth())
        SayiAlani(hak, { hak = it }, "Günlük hak", Modifier.fillMaxWidth(), ipucu = "varsayılan ${sayi(varsayilan)}")
        Row(
            Modifier.fillMaxWidth().heightIn(min = 48.dp).toggleable(yonetici, role = Role.Checkbox, onValueChange = { yonetici = it }),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Checkbox(checked = yonetici, onCheckedChange = null, modifier = Modifier.padding(end = 8.dp))
            Text("Yönetici")
        }
        Text(
            "Kaç kişi = 1: kişiye özel kod, hesabın anahtarıdır; aynı kodla 3 cihaza kadar giriş yapılır. 2 ve üstü: grup kodu, her giriş ayrı hesap açar.",
            style = MaterialTheme.typography.bodySmall, color = LocalKaanRenk.current.murekkep2,
        )
        Button(onClick = { vm.davetOlustur(kullanim, hak, notu, yonetici) }, enabled = !islemde, modifier = Modifier.heightIn(min = 48.dp)) { Text("Davet oluştur") }
    }
}

/** Yeni kod(lar): yalnız bu kartta görünür; panoya yalnız dokunulunca gider. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun KodKarti(kodlar: List<String>) {
    val baglam = LocalContext.current
    Card(
        Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.secondaryContainer),
    ) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(
                "Bu kod yalnızca şimdi görünür; kopyalayıp ilet. Veritabanında yalnızca özeti tutulur. Kişiye özel kod hesabın anahtarıdır: kişi kodu saklasın.",
                style = MaterialTheme.typography.bodyMedium,
                modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite }, // kodun kendisi otomatik okunmaz
            )
            kodlar.forEach { kod ->
                Text(kod, style = MaterialTheme.typography.titleLarge, fontFamily = FontFamily.Monospace)
                FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(onClick = { panoyaKopyala(baglam, "Davet kodu", kod, hassas = true) }, modifier = Modifier.heightIn(min = 48.dp)) { Text("Kopyala") }
                    OutlinedButton(
                        onClick = { panoyaKopyala(baglam, "Davet bağlantısı", davetBaglantisi(kod), hassas = true) },
                        modifier = Modifier.heightIn(min = 48.dp),
                    ) { Text("Davet bağlantısını kopyala") }
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun DavetSatiri(dv: Davet, islemde: Boolean, onayIste: (Onay) -> Unit, vm: YonetimViewModel) {
    val tarih = Instant.ofEpochSecond(dv.olusturma).atZone(ZoneId.systemDefault()).format(DateTimeFormatter.ofPattern("d MMM", TR))
    val hak = dv.tokenGunluk?.takeIf { it != 0 }?.let { "${sayi(it)} token/gün" } ?: "varsayılan hak"
    val yer = if (dv.kalan > 0) "${dv.kalan} kişilik yer kaldı" else "kullanıldı"
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(dv.notu ?: "Notsuz", Modifier.align(Alignment.CenterVertically), style = MaterialTheme.typography.bodyLarge)
                if (dv.rol == "yonetici") Cip("yönetici")
            }
            Text("$yer · $hak · $tarih", style = MaterialTheme.typography.bodySmall, color = LocalKaanRenk.current.murekkep2)
        }
        if (dv.kalan > 0) {
            TextButton(
                onClick = {
                    onayIste(Onay("Daveti iptal et", "“${dv.notu ?: "Notsuz"}” davetinin kalan ${dv.kalan} kişilik yeri iptal edilir; kod bir daha kullanılamaz.", "Daveti iptal et", true) {
                        vm.davetIptal(dv.kodOzet)
                    })
                },
                enabled = !islemde,
                modifier = Modifier.heightIn(min = 48.dp),
                colors = ButtonDefaults.textButtonColors(contentColor = MaterialTheme.colorScheme.error),
            ) { Text("İptal") }
        }
    }
}

// ---------------------------------------------------------------- kullanıcı kartı

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun KullaniciKarti(vm: YonetimViewModel, k: YonetimKullanici, varsayilan: Int, simdi: Long, islemde: Boolean, onayIste: (Onay) -> Unit) {
    val renk = LocalKaanRenk.current
    val hak = k.hak
    val oran = if (hak.tokenToplam > 0) minOf(1.0, hak.tokenKullanilan.toDouble() / hak.tokenToplam) else 0.0
    val ad = k.ad ?: "Adsız"
    OutlinedCard(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(ad, Modifier.align(Alignment.CenterVertically).semantics { heading() }, style = MaterialTheme.typography.titleMedium)
                KimlikCipi(k.id)
                if (k.rol == "yonetici") Cip("yönetici")
                if (k.durum != "etkin") Cip("askıda", uyari = true)
                Cip(if (k.kodlaGiris) "${k.cihaz}/3 cihaz" else "${k.cihaz} cihaz · grup kodu")
            }
            Text(
                "son görülme ${goreliZaman(k.sonGorulme, simdi, ZoneId.systemDefault())} · ${sayi(k.toplamMesaj)} mesaj · ${sayi(k.toplamToken)} token toplam",
                style = MaterialTheme.typography.bodySmall, color = renk.murekkep2,
            )
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                if (k.riza.onaylandi) {
                    Cip(if (k.riza.degerlendirme) "paylaşım açık" else "paylaşım kapalı", izinli = k.riza.degerlendirme)
                    Cip(if (k.riza.egitim) "eğitim açık" else "eğitim kapalı", izinli = k.riza.egitim)
                } else Cip("izin onayı bekliyor")
            }

            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("Bugün", style = MaterialTheme.typography.labelLarge, color = renk.murekkep2)
                Text("${sayi(hak.tokenKullanilan)} / ${sayi(hak.tokenToplam)} token", style = MaterialTheme.typography.titleSmall)
                LinearProgressIndicator(
                    progress = { oran.toFloat() },
                    color = if (oran >= 0.9) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary,
                    modifier = Modifier.fillMaxWidth().clearAndSetSemantics { contentDescription = "%${(oran * 100).roundToInt()} kullanıldı" },
                )
                Text("${hak.mesajBugun} mesaj", style = MaterialTheme.typography.bodySmall, color = renk.murekkep2)
            }
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("Son 7 gün", style = MaterialTheme.typography.labelLarge, color = renk.murekkep2)
                SonYediGun(k.son7)
            }
            Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Istatistik("Paylaşım", "${sayi(k.paylasim)} (${sayi(k.degerlendirilen)} puanlı)")
                Istatistik("👍 / 👎", "${k.begeni} / ${k.begenmeme}")
                Istatistik("Kaan’ın doğruluğu", oranMetni(k.kaanDogruluk))
                Istatistik("Puan güvenilirliği", if (k.puanUyumu == null) "—" else "${oranMetni(k.puanUyumu)} (${k.puanOrnek})")
            }
            HorizontalDivider()
            Eylemler(vm, k, ad, varsayilan, islemde, onayIste)
        }
    }
}

@Composable
internal fun Istatistik(ad: String, deger: String) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(ad, style = MaterialTheme.typography.bodyMedium, color = LocalKaanRenk.current.murekkep2)
        Text(deger, style = MaterialTheme.typography.bodyMedium)
    }
}

/** Kimlik çipi: aynı adlı hesapları ayırmak için; dokununca panoya kopyalanır. */
@Composable
private fun KimlikCipi(id: String) {
    val baglam = LocalContext.current
    Box(
        Modifier.heightIn(min = 48.dp).clickable(onClickLabel = "Kimliği kopyala", role = Role.Button) { panoyaKopyala(baglam, "Kullanıcı kimliği", id) },
        contentAlignment = Alignment.Center,
    ) { Cip(id) }
}

/** Basit çubuk şeridi; en yüksek gün tam boy, en az 2dp. */
@Composable
private fun SonYediGun(gunler: List<GunKullanimi>) {
    val enCok = max(1L, gunler.maxOfOrNull { it.token } ?: 0L)
    val renk = MaterialTheme.colorScheme.primary
    val ad = { g: String -> runCatching { LocalDate.parse(g).dayOfWeek.getDisplayName(TextStyle.SHORT, TR) }.getOrDefault(g) }
    val aciklama = "Son 7 gün token: " + gunler.joinToString(", ") { "${ad(it.gun)} ${it.token}" }
    Column(Modifier.fillMaxWidth().clearAndSetSemantics { contentDescription = aciklama }) {
        Canvas(Modifier.fillMaxWidth().height(48.dp)) {
            val dilim = size.width / max(1, gunler.size)
            val gen = dilim * 0.5f
            gunler.forEachIndexed { i, g ->
                val boy = max(2.dp.toPx(), g.token.toFloat() / enCok * size.height)
                drawRect(renk, topLeft = Offset(i * dilim + (dilim - gen) / 2, size.height - boy), size = Size(gen, boy))
            }
        }
        Row(Modifier.fillMaxWidth()) {
            gunler.forEach {
                Text(ad(it.gun).take(2), Modifier.weight(1f), textAlign = TextAlign.Center, style = MaterialTheme.typography.labelSmall, color = LocalKaanRenk.current.murekkep2)
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Eylemler(vm: YonetimViewModel, k: YonetimKullanici, ad: String, varsayilan: Int, islemde: Boolean, onayIste: (Onay) -> Unit) {
    val eylemler = kartEylemleri(k)
    val kim = "$ad (${k.id})" // aynı adlı hesaplar onayda ayırt edilsin
    var hak by remember(k.id, k.ozelHak, k.hak.tokenToplam) { mutableStateOf(if (k.ozelHak) k.hak.tokenToplam.toString() else "") }
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
        SayiAlani(hak, { hak = it }, "Günlük hak (token)", Modifier.weight(1f), ipucu = "varsayılan ${sayi(varsayilan)}")
        OutlinedButton(onClick = { vm.kullaniciHak(k, hak) }, enabled = !islemde, modifier = Modifier.heightIn(min = 48.dp)) { Text("Kaydet") }
    }
    if (k.ben) Cip("Bu sensin")
    val hataRengi = ButtonDefaults.textButtonColors(contentColor = MaterialTheme.colorScheme.error)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        @Composable
        fun Dugme(yazi: String, tehlikeli: Boolean, baslik: String, metin: String, eylem: () -> Unit) = TextButton(
            onClick = { onayIste(Onay(baslik, metin, yazi, tehlikeli, eylem)) },
            enabled = !islemde,
            modifier = Modifier.heightIn(min = 48.dp),
            colors = if (tehlikeli) hataRengi else ButtonDefaults.textButtonColors(),
        ) { Text(yazi) }
        if (KartEylemi.ASKIYA_AL in eylemler) Dugme("Askıya al", true, "Askıya al", "$kim askıya alınacak, oturumu kapatılacak ve giriş yapamayacak.") { vm.kullaniciDurum(k) }
        if (KartEylemi.ETKINLESTIR in eylemler) Dugme("Etkinleştir", false, "Etkinleştir", "$kim yeniden etkinleştirilecek ve giriş yapabilecek.") { vm.kullaniciDurum(k) }
        if (KartEylemi.ROL in eylemler) {
            if (k.rol == "yonetici") Dugme("Yöneticiliği kaldır", true, "Yöneticiliği kaldır", "$kim artık yönetici olmayacak ve bu panele erişemeyecek.") { vm.kullaniciRol(k) }
            else Dugme("Yönetici yap", false, "Yönetici yap", "$kim yönetici olacak ve bu paneldeki her şeyi görüp değiştirebilecek.") { vm.kullaniciRol(k) }
        }
        if (KartEylemi.SIL in eylemler) Dugme("Hesabı sil", true, "Hesabı sil", "$kim\nHesap ve paylaştıkları kalıcı olarak silinir.") { vm.kullaniciSil(k) }
    }
}
