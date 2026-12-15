// Uygulama içi beta başvurusu: form, "E-postanı kontrol et" sonucu ve doğrulama bağlantısı ekranı (sitedeki /basvuru/ ile aynı metinler).
package tr.com.tiyatrotist.kaan.ekran

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import tr.com.tiyatrotist.kaan.mantik.basvuruDenetle
import tr.com.tiyatrotist.kaan.mantik.basvuruIstegiKur
import tr.com.tiyatrotist.kaan.mantik.tas.tohumdan
import tr.com.tiyatrotist.kaan.tema.KaanLogo
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk

private const val GIZLILIK_ADRESI = "https://kaan.tiyatrotist.com.tr/tanitim/gizlilik.html#basvuru"
private const val SSS_ADRESI = "https://kaan.tiyatrotist.com.tr/tanitim/sss.html"

/** Ortak sayfa iskeleti: kaydırılır, ortalanır, üstte logo ve "Alfabe ailesinden"; altta giriş/SSS bağlantıları. */
@Composable
private fun BasvuruKart(onGeri: () -> Unit, icerik: @Composable () -> Unit) {
    val context = LocalContext.current
    val renk = LocalKaanRenk.current
    Column(
        Modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).safeDrawingPadding()
            .verticalScroll(rememberScrollState()).padding(horizontal = 24.dp, vertical = 24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Column(Modifier.widthIn(max = 512.dp).fillMaxWidth()) {
            KaanLogo(Modifier.widthIn(max = 280.dp).fillMaxWidth(0.6f), tohum = tohumdan("Kaan"), girisAnimasyonu = false)
            Text(
                "ALFABE AİLESİNDEN", fontSize = 12.sp, letterSpacing = 1.7.sp, fontWeight = FontWeight.Medium,
                color = renk.murekkep2, modifier = Modifier.padding(top = 6.dp, bottom = 20.dp),
            )
            icerik()
            Row(Modifier.padding(top = 20.dp), verticalAlignment = Alignment.CenterVertically) {
                Text("Davet kodun var mı?", fontSize = 14.sp, color = renk.murekkep2)
                TextButton(onClick = onGeri, modifier = Modifier.heightIn(min = 48.dp)) { Text("Giriş yap") }
                TextButton(onClick = { tarayicidaAc(context, SSS_ADRESI) }, modifier = Modifier.heightIn(min = 48.dp)) { Text("Sık sorulanlar") }
            }
        }
    }
}

@Composable
fun BasvuruEkrani(onGeri: () -> Unit) {
    val vm: BasvuruViewModel = viewModel()
    val durum by vm.durum.collectAsStateWithLifecycle()
    LaunchedEffect(Unit) { vm.acildi() } // her yeni açılışta temiz başlar; VM bayrağı döndürmede tekrarı engeller
    val context = LocalContext.current
    val renk = LocalKaanRenk.current
    var ad by rememberSaveable { mutableStateOf("") }
    var eposta by rememberSaveable { mutableStateOf("") }
    var neden by rememberSaveable { mutableStateOf("") }
    var riza by rememberSaveable { mutableStateOf(false) }
    var yerelHata by rememberSaveable { mutableStateOf<String?>(null) }

    BasvuruKart(onGeri) {
        val gonderilen = durum.gonderilenEposta
        if (gonderilen != null) {
            SonucBolumu(
                "E-postanı kontrol et",
                "$gonderilen adresine bir doğrulama bağlantısı gönderdik. Bağlantıya tıklayınca başvurun bize ulaşır. Birkaç dakika içinde gelmezse spam klasörüne bak.",
                hata = false,
            )
            return@BasvuruKart
        }
        Text("Kaan beta’ya başvur", style = MaterialTheme.typography.headlineSmall, modifier = Modifier.semantics { heading() })
        Text(
            "Kaan, sıfırdan Türkçe eğitilen küçük bir yapay zekâ modeli. Şu an tek bir ev sunucusunda çalıştığı için kontenjan sınırlı; başvuruları okuyup davetleri e-postayla gönderiyoruz.",
            color = renk.murekkep2, modifier = Modifier.padding(top = 6.dp, bottom = 16.dp),
        )
        Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
            OutlinedTextField(
                value = ad, onValueChange = { if (it.length <= 40) ad = it }, modifier = Modifier.fillMaxWidth(),
                label = { Text("Adın (isteğe bağlı)") }, singleLine = true,
                keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.Words),
            )
            OutlinedTextField(
                value = eposta, onValueChange = { if (it.length <= 254) { eposta = it; yerelHata = null; vm.hataSil() } },
                modifier = Modifier.fillMaxWidth(), label = { Text("E-posta adresin") }, singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email, autoCorrectEnabled = false),
            )
            OutlinedTextField(
                value = neden, onValueChange = { if (it.length <= 400) neden = it }, modifier = Modifier.fillMaxWidth(),
                label = { Text("Kaan’ı ne için kullanmak istersin? (isteğe bağlı)") },
                placeholder = { Text("Örneğin: Türkçe sohbet denemek, ödev, merak…") }, minLines = 3,
            )
            Row(verticalAlignment = Alignment.Top) {
                Checkbox(checked = riza, onCheckedChange = { riza = it; yerelHata = null })
                Column(Modifier.padding(top = 12.dp)) {
                    Text(
                        buildAnnotatedString {
                            append("Başvurum için adımın, e-posta adresimin ve notumun işlenmesini; postaların ")
                            withStyle(SpanStyle(fontWeight = FontWeight.Bold)) { append("Resend") }
                            append(" (ABD şirketi, Avrupa sunucusu) üzerinden gönderilmesini kabul ediyorum.")
                        },
                        fontSize = 14.sp, lineHeight = 21.sp, color = renk.murekkep2,
                    )
                    TextButton(onClick = { tarayicidaAc(context, GIZLILIK_ADRESI) }, modifier = Modifier.heightIn(min = 48.dp)) { Text("Ayrıntılar") }
                }
            }
            Button(
                onClick = {
                    val h = basvuruDenetle(eposta, riza)
                    yerelHata = h
                    if (h == null) vm.gonder(basvuruIstegiKur(eposta, ad, neden))
                },
                enabled = !durum.gonderiliyor, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
            ) {
                if (durum.gonderiliyor) {
                    CircularProgressIndicator(Modifier.size(18.dp), strokeWidth = 2.dp)
                    Text("Gönderiliyor…", Modifier.padding(start = 8.dp))
                } else Text("Başvur")
            }
            (yerelHata ?: durum.hata)?.let {
                Text(it, color = MaterialTheme.colorScheme.error, fontSize = 14.sp, modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite })
            }
        }
    }
}

@Composable
fun BasvuruDogrulaEkrani(jeton: String, onGeri: () -> Unit, onYeniden: () -> Unit) {
    val vm: BasvuruViewModel = viewModel()
    val d by vm.dogrulama.collectAsStateWithLifecycle()
    LaunchedEffect(jeton) { vm.dogrula(jeton) }
    BasvuruKart(onGeri) {
        when (val s = d) {
            DogrulamaDurumu.Bekliyor -> SonucBolumu("Adresin doğrulanıyor…", "Bir saniye.", hata = false, bekle = true)
            is DogrulamaDurumu.Bitti -> SonucBolumu(s.baslik, s.metin, s.hata, yeniden = if (s.hata) onYeniden else null)
        }
    }
}

@Composable
private fun SonucBolumu(baslik: String, metin: String, hata: Boolean, bekle: Boolean = false, yeniden: (() -> Unit)? = null) {
    Column(Modifier.fillMaxWidth().semantics { liveRegion = LiveRegionMode.Polite }) {
        if (bekle) CircularProgressIndicator(Modifier.padding(bottom = 12.dp).size(32.dp), strokeWidth = 3.dp)
        Text(
            baslik, style = MaterialTheme.typography.headlineSmall,
            color = if (hata) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onBackground,
            modifier = Modifier.semantics { heading() },
        )
        Text(metin, color = LocalKaanRenk.current.murekkep2, modifier = Modifier.padding(top = 6.dp))
        if (yeniden != null) TextButton(onClick = yeniden, modifier = Modifier.heightIn(min = 48.dp)) { Text("Yeniden başvur") }
    }
}
