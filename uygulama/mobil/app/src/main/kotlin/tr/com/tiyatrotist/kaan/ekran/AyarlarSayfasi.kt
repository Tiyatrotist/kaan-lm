// Ayarlar sayfası: hesap (hak, cihazlar, çıkış), ses, görünüm, model bilgisi, tüm sohbetleri silme ve (debug) sahte sunucu.
package tr.com.tiyatrotist.kaan.ekran

import androidx.compose.foundation.clickable
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Slider
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.layout.boundsInRoot
import androidx.compose.ui.layout.onGloballyPositioned
import tr.com.tiyatrotist.kaan.tema.LocalTemaGecisNoktasi
import tr.com.tiyatrotist.kaan.tema.LocalTemaHedefKoyu
import tr.com.tiyatrotist.kaan.tema.TemaGecisiKatmani
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.DialogWindowProvider
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.core.view.WindowCompat
import java.text.NumberFormat
import java.time.ZoneId
import java.util.Locale
import kotlin.math.roundToInt
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import tr.com.tiyatrotist.kaan.BuildConfig
import tr.com.tiyatrotist.kaan.depo.AyarDegerleri
import androidx.compose.material3.TextButton
import tr.com.tiyatrotist.kaan.mantik.Ben
import tr.com.tiyatrotist.kaan.mantik.CevapAyari
import tr.com.tiyatrotist.kaan.mantik.Cihaz
import tr.com.tiyatrotist.kaan.mantik.sonKullanimMetni
import tr.com.tiyatrotist.kaan.mantik.Efor
import tr.com.tiyatrotist.kaan.mantik.HakBilgisi
import tr.com.tiyatrotist.kaan.mantik.Saglik
import tr.com.tiyatrotist.kaan.mantik.calismaSuresiMetni
import tr.com.tiyatrotist.kaan.mantik.efor
import tr.com.tiyatrotist.kaan.mantik.kaynakAnahtariGorunur
import tr.com.tiyatrotist.kaan.mantik.ModelBilgisi
import tr.com.tiyatrotist.kaan.mantik.OtomatikOkuma
import tr.com.tiyatrotist.kaan.mantik.Tema
import tr.com.tiyatrotist.kaan.panel.HakHalkasi
import tr.com.tiyatrotist.kaan.panel.hakOrani
import tr.com.tiyatrotist.kaan.panel.yenilenmeSaati
import tr.com.tiyatrotist.kaan.ses.OkuyucuDurumu
import tr.com.tiyatrotist.kaan.ses.PaketDurumu

private val TR = Locale.forLanguageTag("tr-TR")

private fun hizEtiketi(hiz: Float) = String.format(TR, "%.1f×", hiz)

/** Alttan açılan ayarlar sayfası; kapanış için [onKapat] sayfa animasyonu bittikten sonra çağrılır. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AyarlarSayfasi(
    ayar: AyarDegerleri,
    hak: HakBilgisi?,
    model: ModelBilgisi?,
    saglik: Saglik?,
    paket: PaketDurumu?,
    onPaketIndir: () -> Unit,
    okuyucu: OkuyucuDurumu,
    onSesVerisiIndir: () -> Unit,
    onAyar: ((AyarDegerleri) -> AyarDegerleri) -> Unit,
    onSahteSunucu: (Boolean) -> Unit,
    onTumSohbetleriSil: () -> Unit,
    onCikis: () -> Unit,
    onPaylasimlariAc: () -> Unit,
    onYonetimAc: () -> Unit,
    onKapat: () -> Unit,
) {
    val sayfa = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    val kapsam = rememberCoroutineScope()
    val hesapVm: HesapViewModel = viewModel()
    val hesap by hesapVm.durum.collectAsStateWithLifecycle()
    LaunchedEffect(Unit) { hesapVm.cihazlariYukle() } // her açılışta tazelenir (site de öyle)
    var silOnay by remember { mutableStateOf(false) }
    var cikisOnay by remember { mutableStateOf(false) }
    // Onaylar silahlı kalmasın: başka satıra dokunulunca ya da 5 sn sonra düşer.
    LaunchedEffect(silOnay) {
        if (silOnay) {
            delay(5_000)
            silOnay = false
        }
    }
    LaunchedEffect(cikisOnay) {
        if (cikisOnay) {
            delay(5_000)
            cikisOnay = false
        }
    }
    val ayarla: ((AyarDegerleri) -> AyarDegerleri) -> Unit = { silOnay = false; cikisOnay = false; onAyar(it) }

    ModalBottomSheet(onDismissRequest = onKapat, sheetState = sayfa) {
        // Sayfa kendi penceresinde açılır; gezinme çubuğu simgeleri etkinliğin ayarını almaz: açık temada koyu, koyu temada açık olur.
        val gorunum = LocalView.current
        val acikTema = MaterialTheme.colorScheme.background.luminance() > 0.5f
        SideEffect {
            (gorunum.parent as? DialogWindowProvider)?.window?.let {
                WindowCompat.getInsetsController(it, gorunum).isAppearanceLightNavigationBars = acikTema
            }
        }
        // Sayfa ayrı pencere: dairesel tema geçişi burada da çalışsın. Zemin eski görüntüye girsin diye içeriğin kendisinde çizilir.
        TemaGecisiKatmani(Modifier.fillMaxWidth()) {
        Column(
            Modifier
                .background(MaterialTheme.colorScheme.surfaceContainerLow)
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 24.dp)
                .padding(bottom = 24.dp),
            verticalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            Baslik("Hesap")
            Text(
                hesap.ben?.kullanici?.ad?.takeIf { it.isNotBlank() }?.let { "Davetli: $it" } ?: "Davetli kullanıcı",
                style = MaterialTheme.typography.titleSmall,
            )
            HakBolumu(hak)
            CihazBolumu(hesap, hesapVm::cihazCikar)
            EylemSatiri(
                etiket = if (cikisOnay) "Çıkışı onayla (sohbet de silinir)" else "Çıkış",
                hata = false,
                canliBolge = true,
            ) {
                if (cikisOnay) {
                    onCikis()
                } else {
                    silOnay = false
                    cikisOnay = true
                }
            }

            hesap.ben?.let { ben -> GeriBildirimBolumu(ben, hesap.rizaHatasi, hesapVm::rizaKaydet, onPaylasimlariAc) }
            if (hesap.ben?.kullanici?.rol == "yonetici") {
                Baslik("Yönetim")
                EylemSatiri("Yönetim paneli", hata = false, onClick = onYonetimAc)
            }

            Baslik("Ses")
            AnahtarSatiri("Konuşunca hemen gönder", ayar.hemenGonder) { v -> ayarla { it.copy(hemenGonder = v) } }
            Text("Otomatik sesli okuma", style = MaterialTheme.typography.bodyLarge, modifier = Modifier.padding(top = 8.dp))
            Column(Modifier.selectableGroup()) {
                SecenekSatiri("Sesle sorunca", ayar.otomatikOkuma == OtomatikOkuma.SESLE_SORUNCA) {
                    ayarla { it.copy(otomatikOkuma = OtomatikOkuma.SESLE_SORUNCA) }
                }
                SecenekSatiri("Her zaman", ayar.otomatikOkuma == OtomatikOkuma.HER_ZAMAN) {
                    ayarla { it.copy(otomatikOkuma = OtomatikOkuma.HER_ZAMAN) }
                }
                SecenekSatiri("Kapalı", ayar.otomatikOkuma == OtomatikOkuma.KAPALI) {
                    ayarla { it.copy(otomatikOkuma = OtomatikOkuma.KAPALI) }
                }
            }
            val hiz = ayar.okumaHizi
            Row(Modifier.fillMaxWidth().padding(top = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                Text("Okuma hızı", style = MaterialTheme.typography.bodyLarge, modifier = Modifier.weight(1f))
                Text(hizEtiketi(hiz), style = MaterialTheme.typography.bodyLarge)
            }
            Slider(
                value = hiz,
                onValueChange = { v ->
                    val yuvarlak = (v * 10).roundToInt() / 10f // 0,1 adıma yuvarla
                    if (yuvarlak != hiz) ayarla { it.copy(okumaHizi = yuvarlak) }
                },
                valueRange = 0.5f..2.0f,
                steps = 14,
                modifier = Modifier.semantics {
                    contentDescription = "Okuma hızı"
                    stateDescription = hizEtiketi(hiz)
                },
            )
            when (paket) {
                PaketDurumu.KURULU -> DegerSatiri("Ses tanıma paketi", "Kurulu")
                PaketDurumu.INDIRILEBILIR -> DegerSatiri("Ses tanıma paketi", "İndir", onClick = onPaketIndir)
                PaketDurumu.INDIRILIYOR -> DegerSatiri("Ses tanıma paketi", "İndiriliyor")
                PaketDurumu.DESTEKLENMIYOR -> DegerSatiri("Ses tanıma paketi", "Bu telefonda yok")
                null -> DegerSatiri("Ses tanıma paketi", "—")
            }
            when (okuyucu) {
                OkuyucuDurumu.HAZIRLANIYOR -> DegerSatiri("Okuma sesi", "—")
                OkuyucuDurumu.HAZIR -> DegerSatiri("Okuma sesi", "Hazır")
                OkuyucuDurumu.VERI_YOK -> DegerSatiri("Okuma sesi", "Türkçe ses verisini indir", onClick = onSesVerisiIndir)
                OkuyucuDurumu.CEVRIMDISI_SES_YOK -> DegerSatiri("Okuma sesi", "Çevrimdışı Türkçe ses yok")
            }

            Baslik("Cevap")
            CevapBolumu(ayar.cevap, model, ayarla)

            Baslik("Görünüm")
            Text("Tema", style = MaterialTheme.typography.bodyLarge)
            Column(Modifier.selectableGroup()) {
                val gecisNoktasi = LocalTemaGecisNoktasi.current
                val sistemKoyu = isSystemInDarkTheme()
                SecenekSatiri("Sistem", ayar.tema == Tema.SISTEM, gecisNoktasi, sistemKoyu) { ayarla { it.copy(tema = Tema.SISTEM) } }
                SecenekSatiri("Açık", ayar.tema == Tema.ACIK, gecisNoktasi, false) { ayarla { it.copy(tema = Tema.ACIK) } }
                SecenekSatiri("Koyu", ayar.tema == Tema.KOYU, gecisNoktasi, true) { ayarla { it.copy(tema = Tema.KOYU) } }
            }

            Baslik("Model hakkında")
            if (model == null) {
                Text("Bilgi alınamadı", style = MaterialTheme.typography.bodyMedium)
            } else {
                DegerSatiri("Ad", model.ad)
                DegerSatiri("Sürüm", model.surum.ifBlank { "—" })
                if (model.parametreSayisi > 0) {
                    val milyon = NumberFormat.getNumberInstance(TR).apply { maximumFractionDigits = 1 }.format(model.parametreSayisi / 1e6)
                    DegerSatiri("Boyut", "$milyon milyon parametre")
                }
                if (model.baglamUzunlugu > 0) DegerSatiri("Hafıza", "${NumberFormat.getIntegerInstance(TR).format(model.baglamUzunlugu)} parça")
                if (saglik != null && saglik.durum != SAGLIK_ULASILAMIYOR.durum && saglik.calismaSn > 0) DegerSatiri("Açık kalma süresi", calismaSuresiMetni(saglik.calismaSn))
                Text(
                    "${model.uyari} Hafıza dolunca en eski mesajlar unutulur.".trim(),
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(top = 4.dp),
                )
            }

            HorizontalDivider(Modifier.padding(vertical = 8.dp))
            EylemSatiri(
                etiket = if (silOnay) "Tüm sohbetleri silmeyi onayla" else "Tüm sohbetleri sil",
                hata = true,
                canliBolge = true,
            ) {
                if (silOnay) {
                    // Önce Material'in kapanış animasyonu, bitince sohbet silinir.
                    kapsam.launch { sayfa.hide() }.invokeOnCompletion {
                        onTumSohbetleriSil()
                        onKapat()
                    }
                } else {
                    cikisOnay = false
                    silOnay = true
                }
            }
            if (BuildConfig.DEBUG) {
                HorizontalDivider(Modifier.padding(vertical = 8.dp))
                AnahtarSatiri("Sahte sunucu", ayar.sahteSunucu) { silOnay = false; cikisOnay = false; onSahteSunucu(it) }
            }
        }
        }
    }
}

private fun sayiMetni(v: Float) = String.format(TR, "%.2f", v)

/** Cevap ayarları: efor ön ayarı, yaratıcılık, uzunluk, kaynaklı arama anahtarı, varsayılana dön (ayarlar.js / efor.js). */
@Composable
private fun CevapBolumu(cevap: CevapAyari, model: ModelBilgisi?, ayarla: ((AyarDegerleri) -> AyarDegerleri) -> Unit) {
    val soluk = MaterialTheme.colorScheme.onSurfaceVariant
    val secili = cevap.efor()
    Text("Cevap eforu", style = MaterialTheme.typography.bodyLarge)
    Column(Modifier.selectableGroup()) {
        Efor.entries.forEach { e ->
            SecenekSatiri(e.etiket, secili == e, altYazi = e.aciklama) {
                ayarla { it.copy(cevap = it.cevap.copy(sicaklik = null, enFazlaToken = e.token)) }
            }
        }
        if (secili == null) SecenekSatiri("Özel", true) {} // ayar hiçbir ön ayara uymuyor
    }

    val onerilen = model?.onerilen?.sicaklik ?: 0.7f
    val sicaklik = cevap.sicaklik
    val sicaklikMetni = if (sicaklik == null) "${sayiMetni(onerilen)} · önerilen" else sayiMetni(sicaklik)
    Row(Modifier.fillMaxWidth().padding(top = 8.dp).clearAndSetSemantics { }, verticalAlignment = Alignment.CenterVertically) { // kaydırıcı kendi etiketini taşır
        Text("Yaratıcılık", style = MaterialTheme.typography.bodyLarge, modifier = Modifier.weight(1f))
        Text(sicaklikMetni, style = MaterialTheme.typography.bodyLarge)
    }
    Slider(
        value = sicaklik ?: onerilen,
        onValueChange = { v ->
            val yuvarlak = (v * 20).roundToInt() / 20f // 0,05 adım; kaydırınca sabitlenir
            if (yuvarlak != sicaklik) ayarla { it.copy(cevap = it.cevap.copy(sicaklik = yuvarlak)) }
        },
        valueRange = 0f..1.5f,
        steps = 29,
        modifier = Modifier.semantics {
            contentDescription = "Yaratıcılık"
            stateDescription = sicaklikMetni
        },
    )
    Text(
        "Düşük değer daha tutarlı, yüksek değer daha dağınık cevaplar verir. 0,3–0,5 arası önerilir.",
        style = MaterialTheme.typography.bodySmall, color = soluk,
    )

    val uzunlukMetni = "${NumberFormat.getIntegerInstance(TR).format(cevap.enFazlaToken)} parça"
    Row(Modifier.fillMaxWidth().padding(top = 8.dp).clearAndSetSemantics { }, verticalAlignment = Alignment.CenterVertically) {
        Text("Cevap uzunluğu", style = MaterialTheme.typography.bodyLarge, modifier = Modifier.weight(1f))
        Text(uzunlukMetni, style = MaterialTheme.typography.bodyLarge)
    }
    Slider(
        value = cevap.enFazlaToken.toFloat(),
        onValueChange = { v ->
            val yuvarlak = (v / 10).roundToInt() * 10 // 10 adım
            if (yuvarlak != cevap.enFazlaToken) ayarla { it.copy(cevap = it.cevap.copy(enFazlaToken = yuvarlak)) }
        },
        valueRange = 20f..300f,
        steps = 27,
        modifier = Modifier.semantics {
            contentDescription = "Cevap uzunluğu"
            stateDescription = uzunlukMetni
        },
    )
    Text(
        "En fazla üretilecek parça sayısı. Uzun cevaplar daha geç gelir: yaklaşık 8 parça/sn.",
        style = MaterialTheme.typography.bodySmall, color = soluk,
    )

    if (model?.kaynakAnahtariGorunur() == true) {
        AnahtarSatiri("Kaynaklarla cevapla", cevap.kaynakli) { v -> ayarla { it.copy(cevap = it.cevap.copy(kaynakli = v)) } }
        Text(
            "Kaynaklarla cevapla: bilgi sorularında Kaan önce Vikipedi’de arar, cevabın altında kaynakları gösterir.",
            style = MaterialTheme.typography.bodySmall, color = soluk,
        )
    }
    // Site gibi: yalnız yaratıcılık ve uzunluk sıfırlanır, kaynaklı anahtarı kalır.
    TextButton(onClick = { ayarla { it.copy(cevap = CevapAyari(kaynakli = it.cevap.kaynakli)) } }, modifier = Modifier.heightIn(min = 48.dp)) {
        Text("Varsayılana dön")
    }
}

@Composable
private fun Baslik(metin: String) {
    Text(
        metin,
        style = MaterialTheme.typography.titleMedium,
        color = MaterialTheme.colorScheme.primary,
        modifier = Modifier.padding(top = 16.dp, bottom = 4.dp).semantics { heading() },
    )
}

@Composable
private fun HakBolumu(hak: HakBilgisi?) {
    if (hak == null) {
        Text("Hak bilgisi yok", style = MaterialTheme.typography.bodyMedium)
        return
    }
    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(16.dp)) {
        HakHalkasi(hak, boyut = 64.dp)
        Column {
            Text("%${(hakOrani(hak) * 100).roundToInt()} kullanıldı", style = MaterialTheme.typography.titleSmall)
            Text(
                "${NumberFormat.getIntegerInstance(TR).format(hak.tokenKalan.coerceAtLeast(0))} token kaldı",
                style = MaterialTheme.typography.bodyMedium,
            )
            Text("≈ ${hak.tahminiCevap} cevap", style = MaterialTheme.typography.bodyMedium)
            yenilenmeSaati(hak.yenilenme)?.let { Text("Yenilenme: $it", style = MaterialTheme.typography.bodyMedium) }
        }
    }
}

/** "Cihazlar (n/3)": her satırda ad ve son kullanım; bu cihaz etiketli, diğerlerinde onaylı "Çıkış yaptır". */
@Composable
private fun CihazBolumu(hesap: HesapDurumu, onCikar: (String) -> Unit) {
    val soluk = MaterialTheme.colorScheme.onSurfaceVariant
    var cikarilacak by remember { mutableStateOf<Cihaz?>(null) }
    val simdi = remember(hesap.cihazlar) { System.currentTimeMillis() / 1000 }
    hesap.cihazlar?.let { l ->
        Text(
            "Cihazlar (${l.cihazlar.size}/${l.sinir})",
            style = MaterialTheme.typography.titleSmall,
            modifier = Modifier.padding(top = 12.dp).semantics { heading() },
        )
        l.cihazlar.forEach { c ->
            Row(
                Modifier.fillMaxWidth().heightIn(min = 56.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(Modifier.weight(1f).semantics(mergeDescendants = true) {}) {
                    Text(c.cihaz, style = MaterialTheme.typography.bodyLarge) // sunucudan gelen serbest metin: düz Text
                    Text("son kullanım: ${sonKullanimMetni(c.sonKullanim, simdi, ZoneId.systemDefault())}", style = MaterialTheme.typography.bodySmall, color = soluk)
                }
                if (c.buCihaz) {
                    Text("Bu cihaz", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary, modifier = Modifier.padding(start = 12.dp))
                } else {
                    TextButton(
                        onClick = { cikarilacak = c },
                        modifier = Modifier.heightIn(min = 48.dp).semantics { contentDescription = "Çıkış yaptır: ${c.cihaz}" },
                    ) { Text("Çıkış yaptır") }
                }
            }
        }
        Text(
            if (l.kodlaGiris) {
                "Davet kodun hesabının anahtarıdır: aynı kodla en çok ${l.sinir} cihazda oturum açık kalabilir (${l.cihazlar.size}/${l.sinir}). Daha fazlasında en uzun süredir kullanılmayan cihazın oturumu kapanır. Kodunu kimseyle paylaşma."
            } else {
                "Bu hesap bir grup davetiyle açıldı; başka cihazdan girmek için yöneticiden kişisel kod iste."
            },
            style = MaterialTheme.typography.bodySmall, color = soluk,
        )
        hesap.hata?.let { Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.error) } // bölüm gizliyken (liste yok) hata da gizli
    }
    cikarilacak?.let { c ->
        AlertDialog(
            onDismissRequest = { cikarilacak = null },
            title = { Text("Bu cihazın oturumu kapatılsın mı?") },
            text = { Text(c.cihaz) },
            confirmButton = { TextButton(onClick = { cikarilacak = null; onCikar(c.id) }) { Text("Çıkış yaptır") } },
            dismissButton = { TextButton(onClick = { cikarilacak = null }) { Text("Vazgeç") } },
        )
    }
}

/** İki rıza anahtarı (onaysız hesapta ikisi de kapalı görünür) ve "Paylaştıkların (n)" satırı. */
@Composable
private fun GeriBildirimBolumu(ben: Ben, hata: String?, onRiza: (Boolean, Boolean) -> Unit, onPaylasimlariAc: () -> Unit) {
    val context = LocalContext.current
    val d = ben.riza.onaylandi && ben.riza.degerlendirme
    val e = ben.riza.onaylandi && ben.riza.egitim
    Baslik("Geri bildirim")
    RizaSatiri(
        "Cevapları değerlendirme için paylaş",
        "Açıkken her cevap; sorun ve önceki birkaç mesajla birlikte Kaan ekibine gider, doğruluğu puanlanır. Kapatırsan yalnızca senin seçtiğin cevaplar gider.",
        d,
    ) { onRiza(it, e) }
    RizaSatiri(
        "Paylaştıklarım modeli eğitmek için de kullanılabilir",
        "Kapatırsan paylaştıkların yalnızca ölçüm için kullanılır, eğitime girmez; önceki paylaşımlarından da kalkar.",
        e,
    ) { onRiza(d, it) }
    Text(
        "Telefon, adres, T.C. kimlik numarası gibi kişisel bilgileri yazma.",
        style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
    )
    TextButton(onClick = { tarayicidaAc(context, AYDINLATMA_ADRESI) }, modifier = Modifier.heightIn(min = 48.dp)) { Text("Aydınlatma metni") }
    hata?.let { Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.error) }
    EylemSatiri("Paylaştıkların (${NumberFormat.getIntegerInstance(TR).format(ben.paylasimSayisi)})", hata = false, onClick = onPaylasimlariAc)
}

/** Tüm satır dokunulabilir anahtar; Switch kendisi tıklanmaz, durumu satır bildirir. */
@Composable
private fun AnahtarSatiri(etiket: String, acik: Boolean, onDegisti: (Boolean) -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .heightIn(min = 48.dp)
            .toggleable(value = acik, role = Role.Switch, onValueChange = onDegisti),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(etiket, style = MaterialTheme.typography.bodyLarge, modifier = Modifier.weight(1f))
        Switch(checked = acik, onCheckedChange = null)
    }
}

@Composable
private fun SecenekSatiri(
    etiket: String,
    secili: Boolean,
    gecisNoktasi: MutableState<Offset?>? = null,
    sonucKoyu: Boolean? = null, // bu seçenek seçilince etkin koyu/açık değeri
    altYazi: String? = null,
    onSec: () -> Unit,
) {
    val hedefKoyu = LocalTemaHedefKoyu.current
    var merkez by remember { mutableStateOf<Offset?>(null) }
    Row(
        Modifier
            .fillMaxWidth()
            .heightIn(min = 48.dp)
            .onGloballyPositioned { merkez = it.boundsInRoot().center }
            .selectable(selected = secili, role = Role.RadioButton, onClick = {
                // Nokta yalnız görünür bir geçiş olacaksa yazılır; yoksa bayat nokta kalmasın.
                gecisNoktasi?.value = if (!secili && sonucKoyu != null && sonucKoyu != hedefKoyu) merkez else null
                onSec()
            }),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        RadioButton(selected = secili, onClick = null)
        Column(Modifier.padding(start = 16.dp)) {
            Text(etiket, style = MaterialTheme.typography.bodyLarge)
            if (altYazi != null) Text(altYazi, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

@Composable
private fun DegerSatiri(etiket: String, deger: String, onClick: (() -> Unit)? = null) {
    Row(
        Modifier
            .fillMaxWidth()
            .heightIn(min = if (onClick != null) 48.dp else 40.dp)
            .then(if (onClick != null) Modifier.clickable(role = Role.Button, onClick = onClick) else Modifier)
            .semantics(mergeDescendants = true) {},
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(etiket, style = MaterialTheme.typography.bodyLarge, modifier = Modifier.weight(1f, fill = false))
        Text(
            deger,
            style = MaterialTheme.typography.bodyLarge,
            textAlign = TextAlign.End,
            modifier = Modifier.padding(start = 12.dp), // değer sığdığı kadar yer alır, etiket kalanı kullanır
            color = if (onClick != null) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}

@Composable
private fun EylemSatiri(etiket: String, hata: Boolean, canliBolge: Boolean = false, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().heightIn(min = 48.dp).clickable(role = Role.Button, onClick = onClick),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            etiket,
            style = MaterialTheme.typography.bodyLarge,
            color = if (hata) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurface,
            modifier = if (canliBolge) Modifier.semantics { liveRegion = LiveRegionMode.Polite } else Modifier, // "Tüm sohbetleri sil" onaya dönünce duyurulur
        )
    }
}
