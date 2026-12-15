// Sohbet ekranı: üst çubuk, sağlık şeridi, mesaj listesi, örnek sorular, alt panel ve kalıcı uyarı.
package tr.com.tiyatrotist.kaan.ekran

import android.Manifest
import android.app.Activity
import android.content.ComponentName
import android.content.Context
import android.content.ContextWrapper
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import android.widget.Toast
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material3.DrawerValue
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.ModalNavigationDrawer
import androidx.compose.material3.rememberDrawerState
import androidx.compose.runtime.rememberCoroutineScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.time.ZoneId
import tr.com.tiyatrotist.kaan.AnaEtkinlik
import tr.com.tiyatrotist.kaan.mantik.Riza
import tr.com.tiyatrotist.kaan.mantik.Sohbet
import tr.com.tiyatrotist.kaan.mantik.aktifSohbet
import tr.com.tiyatrotist.kaan.mantik.dosyaAdi
import tr.com.tiyatrotist.kaan.mantik.jsonMetni
import tr.com.tiyatrotist.kaan.mantik.markdownMetni
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.scrollBy
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.consumeWindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ChevronRight
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.ExpandMore
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.withFrameNanos
import androidx.compose.runtime.setValue
import androidx.compose.runtime.remember
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.input.nestedscroll.NestedScrollConnection
import androidx.compose.ui.input.nestedscroll.NestedScrollSource
import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.isTraversalGroup
import androidx.compose.ui.semantics.traversalIndex
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import tr.com.tiyatrotist.kaan.depo.AyarDegerleri
import tr.com.tiyatrotist.kaan.mantik.CevapAyari
import tr.com.tiyatrotist.kaan.mantik.Efor
import tr.com.tiyatrotist.kaan.mantik.HataTepkisi
import tr.com.tiyatrotist.kaan.mantik.kaynakAnahtariGorunur
import tr.com.tiyatrotist.kaan.mantik.SesDurumu
import tr.com.tiyatrotist.kaan.mantik.ilkHarfiBuyut
import tr.com.tiyatrotist.kaan.mantik.tepki
import tr.com.tiyatrotist.kaan.panel.AltPanel
import tr.com.tiyatrotist.kaan.panel.DinlemeSayfasi
import tr.com.tiyatrotist.kaan.panel.GIRIS_SINIRI
import tr.com.tiyatrotist.kaan.ses.OkuyucuDurumu
import tr.com.tiyatrotist.kaan.ses.PaketDurumu
import tr.com.tiyatrotist.kaan.mantik.tas.tohumdan
import tr.com.tiyatrotist.kaan.tema.KaanLogo
import tr.com.tiyatrotist.kaan.tema.KaanYazi
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk

private val ORNEK_SORULAR = listOf(
    "Sen kimsin?",
    "Merhaba!",
    "'kitap' kelimesini bir cümlede kullanır mısın?",
    "Fotosentez nedir?",
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SohbetEkrani(
    ekran: EkranDurumu,
    onGonder: (String) -> Unit,
    onPanelGonder: (String) -> Boolean,
    onPanelBosaldi: () -> Unit,
    onDurdur: () -> Unit,
    onYenidenUret: () -> Unit,
    onYeniSohbet: () -> Unit,
    onSohbetSec: (String) -> Unit,
    onSabitle: (String, Boolean) -> Unit,
    onYenidenAdlandir: (String, String) -> Unit,
    onSohbetSil: (String) -> Unit,
    onTumSohbetleriSil: () -> Unit,
    onDuzenlemeyiBaslat: () -> Unit,
    onDuzenlemeyiBirak: () -> Unit,
    onDuzenleVeGonder: (String) -> Unit,
    onDuzenleMetniTuketildi: () -> Unit,
    onCikis: () -> Unit,
    onNotuKapat: () -> Unit,
    ayar: AyarDegerleri,
    onAyar: ((AyarDegerleri) -> AyarDegerleri) -> Unit,
    onSahteSunucu: (Boolean) -> Unit,
    onMikrofon: () -> Unit,
    onSesBitir: () -> Unit,
    onSesIptal: () -> Unit,
    onDikteTuketildi: () -> Unit,
    onSoruPaneliTuketildi: () -> Unit,
    onPaketYenile: () -> Unit,
    onPaketIndir: () -> Unit,
    onOkumayiSustur: () -> Unit,
    onSesVerisiIndir: () -> Unit,
    onOku: (String) -> Unit,
    onPaylas: (Long, Int?, Boolean) -> Unit,
    onPaylasimiGeriAl: (Long) -> Unit,
    onHepPaylas: (Long, Int?) -> Unit,
    onPaylasimlariAc: () -> Unit,
    onYonetimAc: () -> Unit,
    onYasDogrula: () -> Unit,
) {
    var ayarlarAcik by rememberSaveable { mutableStateOf(false) }
    val sohbet = ekran.sohbet
    // Yaş doğrulaması bekleyen hesapta geri bildirim satırı yok; hesap bilgisi henüz yoksa satır görünür (rıza kapalı sayılır).
    val yasGerekli = ekran.ben?.yas?.gerekli == true
    val rizaDegeri = ekran.ben?.riza ?: Riza()
    val geriBildirim = remember(yasGerekli, rizaDegeri, ekran.paylasiyor) {
        if (yasGerekli) null else GeriBildirimBaglami(rizaDegeri, onPaylas, onPaylasimiGeriAl, onHepPaylas, ekran.paylasiyor)
    }
    val renk = LocalKaanRenk.current
    val context = LocalContext.current
    var metin by rememberSaveable { mutableStateOf("") }
    val dinliyor = ekran.ses !is SesDurumu.Bosta && ekran.ses !is SesDurumu.Bitti

    var izinVar by remember { mutableStateOf(izinVarMi(context)) }
    var gerekceAcik by rememberSaveable { mutableStateOf(false) }
    var izinKalici by rememberSaveable { mutableStateOf(false) } // ikinci ret: sistem artık pencere göstermez
    var izinNotuAcik by rememberSaveable { mutableStateOf(false) }
    val izinIstegi = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { verildi ->
        izinVar = verildi
        if (verildi) {
            onMikrofon()
        } else {
            val etkinlik = context.etkinlik()
            izinKalici = etkinlik != null && !etkinlik.shouldShowRequestPermissionRationale(Manifest.permission.RECORD_AUDIO)
            izinNotuAcik = izinKalici
        }
    }
    var paketYenilendi by rememberSaveable { mutableStateOf(false) }
    LifecycleEventEffect(Lifecycle.Event.ON_RESUME) {
        izinVar = izinVarMi(context) // ayarlardan dönüşte güncellenir
        if (izinVar) izinNotuAcik = false
        // Açılışta "desteklenmiyor" dönmüşse mikrofon gizli olduğundan dokunup yeniden denenemez: bir kez daha sorulur.
        if (ekran.paket == PaketDurumu.DESTEKLENMIYOR && !paketYenilendi) {
            paketYenilendi = true
            onPaketYenile()
        }
        // Ses verisi indirme ekranından dönüş: açık ayarlar sayfasındaki "Okuma sesi" satırı yenilensin (HAZIR iken yenile() dokunmaz).
        if (ayarlarAcik) onPaketYenile()
    }
    BackHandler(enabled = dinliyor) { onSesIptal() }

    // Dinleme başlarken ve biterken (✕ ya da sonuç) titreşim.
    val haptik = LocalHapticFeedback.current
    val odakYoneticisi = LocalFocusManager.current
    val klavye = LocalSoftwareKeyboardController.current
    var sayfaOnce by remember { mutableStateOf(false) }
    LaunchedEffect(dinliyor) {
        if (dinliyor) { // dinleme sayfası açılınca yazı alanı odağı ve klavye kapanır
            odakYoneticisi.clearFocus()
            klavye?.hide()
        }
        if (dinliyor != sayfaOnce) {
            haptik.performHapticFeedback(HapticFeedbackType.LongPress)
            sayfaOnce = dinliyor
        }
    }
    // Düzenleme kipi bitince panel boşalır. Sıra önemli: bu etki dikte/soru etkilerinden ÖNCE çalışmalı, yoksa aynı karede gelen metin silinir.
    var duzenleniyordu by remember { mutableStateOf(ekran.duzenleniyor) }
    LaunchedEffect(ekran.duzenleniyor) {
        if (duzenleniyordu && !ekran.duzenleniyor) metin = ""
        duzenleniyordu = ekran.duzenleniyor
    }
    // Dikte metni mevcut yazının sonuna eklenir.
    LaunchedEffect(ekran.dikte) {
        ekran.dikte?.let { d ->
            metin = (if (metin.isBlank()) ilkHarfiBuyut(d) else metin.trimEnd() + " " + d).take(GIRIS_SINIRI)
            onDikteTuketildi()
        }
    }
    // Dışarıdan gelen soru olduğu gibi konur (büyük harf düzeltmesi yok); taslak varsa altına yeni satırla.
    LaunchedEffect(ekran.soruPaneli) {
        ekran.soruPaneli?.let { d ->
            metin = (if (metin.isBlank()) d else metin.trimEnd() + "\n" + d).take(GIRIS_SINIRI)
            onSoruPaneliTuketildi()
        }
    }
    // Düzenleme: son soru panele yüklenir; kip herhangi bir yolla (vazgeç, geçiş, gönder) bitince panel boşalır.
    LaunchedEffect(ekran.duzenleMetni) {
        ekran.duzenleMetni?.let { d ->
            metin = d.take(GIRIS_SINIRI)
            onDuzenleMetniTuketildi()
        }
    }
    LaunchedEffect(ayarlarAcik) { if (ayarlarAcik) onPaketYenile() }

    // Sohbet menüsü ve çekmece ortak pencereleri / dışa aktarma.
    var adlandirId by rememberSaveable { mutableStateOf<String?>(null) }
    var silId by rememberSaveable { mutableStateOf<String?>(null) }
    val kapsam = rememberCoroutineScope()
    val cekmece = rememberDrawerState(DrawerValue.Closed)
    BackHandler(enabled = cekmece.isOpen) { kapsam.launch { cekmece.close() } }
    var aktarilanId by rememberSaveable { mutableStateOf<String?>(null) } // menü açıldığındaki sohbet; seçici dönünce onun metni yazılır
    val mdKaydet = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("text/markdown")) { uri ->
        ekran.arsiv.sohbetler.find { it.id == aktarilanId }?.let { s -> uri?.let { dosyayaYaz(kapsam, context, it, markdownMetni(s, ZoneId.systemDefault())) } }
    }
    val jsonKaydet = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/json")) { uri ->
        ekran.arsiv.sohbetler.find { it.id == aktarilanId }?.let { s -> uri?.let { dosyayaYaz(kapsam, context, it, jsonMetni(s)) } }
    }

    if (gerekceAcik) {
        AlertDialog(
            onDismissRequest = { gerekceAcik = false },
            text = { Text("Konuştuklarını yazıya dökmek için mikrofon izni gerekiyor. Ses telefonundan çıkmaz.") },
            confirmButton = { TextButton(onClick = { gerekceAcik = false; izinIstegi.launch(Manifest.permission.RECORD_AUDIO) }) { Text("Devam") } },
            dismissButton = { TextButton(onClick = { gerekceAcik = false }) { Text("Vazgeç") } },
        )
    }

    if (ayarlarAcik) {
        AyarlarSayfasi(
            ayar = ayar,
            paket = ekran.paket,
            onPaketIndir = onPaketIndir,
            okuyucu = ekran.okuyucu,
            onSesVerisiIndir = onSesVerisiIndir,
            hak = ekran.hak,
            model = ekran.model,
            saglik = ekran.saglik,
            onAyar = onAyar,
            onSahteSunucu = { ayarlarAcik = false; onSahteSunucu(it) }, // yeniden kurulumda sayfa açık kalmasın
            onTumSohbetleriSil = onTumSohbetleriSil,
            onCikis = onCikis,
            onPaylasimlariAc = { ayarlarAcik = false; onPaylasimlariAc() },
            onYonetimAc = { ayarlarAcik = false; onYonetimAc() },
            onKapat = { ayarlarAcik = false },
        )
    }

    adlandirId?.let { id ->
        val s = ekran.arsiv.sohbetler.find { it.id == id }
        if (s == null) adlandirId = null
        else AdlandirPenceresi(s.baslik, onKaydet = { onYenidenAdlandir(id, it); adlandirId = null }, onVazgec = { adlandirId = null })
    }
    silId?.let { id ->
        val s = ekran.arsiv.sohbetler.find { it.id == id }
        if (s == null) silId = null
        else SilOnayPenceresi(s.baslik, onSil = { onSohbetSil(id); silId = null }, onVazgec = { silId = null })
    }

    ModalNavigationDrawer(
        drawerState = cekmece,
        drawerContent = {
            SohbetCekmecesi(
                arsiv = ekran.arsiv,
                acik = cekmece.targetValue == DrawerValue.Open,
                onYeni = { onYeniSohbet(); kapsam.launch { cekmece.close() } },
                onSec = { onSohbetSec(it); kapsam.launch { cekmece.close() } },
                onSabitle = onSabitle,
                onAdlandir = { adlandirId = it },
                onSil = { silId = it },
            )
        },
    ) {
    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        contentWindowInsets = WindowInsets.safeDrawing,
        topBar = {
            TopAppBar(
                title = { BaslikSatiri(ekran) },
                navigationIcon = {
                    IconButton(onClick = { odakYoneticisi.clearFocus(); klavye?.hide(); kapsam.launch { cekmece.open() } }) {
                        Icon(Icons.Filled.Menu, contentDescription = "Sohbetler")
                    }
                },
                actions = {
                    val efordenSec: (Efor) -> Unit = { e -> onAyar { it.copy(cevap = it.cevap.copy(sicaklik = null, enFazlaToken = e.token)) } }
                    val dar = LocalConfiguration.current.screenWidthDp < 600 // dar ekranda çip başlığı sıkıştırmasın: ⋯ menüsüne girer
                    if (!dar) EforCipi(ayar.cevap, efordenSec)
                    Menu(
                        cevap = ayar.cevap,
                        eforMenude = dar,
                        onEfor = efordenSec,
                        sohbet = ekran.arsiv.aktifSohbet(),
                        onAyarlar = { ayarlarAcik = true },
                        onSabitle = onSabitle,
                        onAdlandir = { adlandirId = it },
                        onSil = { silId = it },
                        onPaylas = { s -> paylas(context, s, ZoneId.systemDefault()) },
                        onMarkdownKaydet = { s -> aktarilanId = s.id; mdKaydet.launch(dosyaAdi(s.baslik, "md")) },
                        onJsonKaydet = { s -> aktarilanId = s.id; jsonKaydet.launch(dosyaAdi(s.baslik, "json")) },
                    )
                },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MaterialTheme.colorScheme.background),
            )
        },
    ) { ic ->
        // Scaffold payları (ime dahil) burada uygulanır; AltPanel'in kendi imePadding'i çift saymasın.
        Column(Modifier.fillMaxSize().padding(ic).consumeWindowInsets(ic)) {
            SaglikSeridi(ekran)

            var panelYuksekligi by remember { mutableIntStateOf(0) }
            var hamPanelYuksekligi by remember { mutableIntStateOf(0) }
            // Kapanış animasyonunda yükseklik her karede değişir: yalnız sayfa kapalıyken ve yükseklik oturunca (120 ms) alınır.
            LaunchedEffect(dinliyor, hamPanelYuksekligi) {
                if (!dinliyor) {
                    delay(120)
                    panelYuksekligi = hamPanelYuksekligi
                }
            }
            val liste = rememberLazyListState()
            val son = sohbet.mesajlar.lastOrNull()
            // Yalnız kullanıcı en alttaysa (ya da yeni mesajı kendisi gönderdiyse) sona kaydırılır.
            var takip by remember(ekran.arsiv.aktif) { mutableStateOf(true) } // sohbet değişince en sona açılır
            val kaydirmaIzleyici = remember(liste) {
                object : NestedScrollConnection {
                    override fun onPostScroll(consumed: Offset, available: Offset, source: NestedScrollSource): Offset {
                        takip = !liste.canScrollForward // yalnız parmak/fling kaydırması buraya uğrar
                        return Offset.Zero
                    }
                }
            }
            var oncekiMesajSayisi by remember(ekran.arsiv.aktif) { mutableIntStateOf(sohbet.mesajlar.size) }
            // Liste alanı yüksekliği: çevrimdışı şerit ya da klavye boyutu değiştirince sondaki kullanıcı sonda kalır.
            var listeYuksekligi by remember { mutableIntStateOf(0) }
            val gonder: (String) -> Unit = { takip = true; onGonder(it) }
            val sonKullanici = sohbet.mesajlar.lastOrNull { it.rol == "kullanici" }
            val yenidenUret = { takip = true; onYenidenUret() }
            LaunchedEffect(ekran.arsiv.aktif, sohbet.mesajlar.size, son?.metin?.length, son?.durum, son?.kaynaklar?.size, panelYuksekligi, listeYuksekligi) {
                // Yeni mesaj eklendiyse (hemen gönder yolu dahil) en alta takip yeniden açılır.
                if (sohbet.mesajlar.size > oncekiMesajSayisi) takip = true
                oncekiMesajSayisi = sohbet.mesajlar.size
                if (takip && sohbet.mesajlar.isNotEmpty()) {
                    liste.scrollToItem(sohbet.mesajlar.lastIndex)
                    // Yeni alt boşluk / eylem satırı ölçülmeden kaydırılırsa son öğe panelin altında kalır: iki kare bekle.
                    repeat(2) { withFrameNanos { } }
                    liste.scrollBy(100_000f)
                }
            }

            // Panel ve dinleme sayfası listenin üstüne biner; liste yüksekliğini korur, altına hap kadar boşluk verilir.
            val panelDp = with(LocalDensity.current) { panelYuksekligi.toDp() }
            Box(Modifier.weight(1f).fillMaxWidth().onSizeChanged { listeYuksekligi = it.height }) {
                if (sohbet.mesajlar.isEmpty()) {
                    Box(Modifier.fillMaxSize().padding(bottom = panelDp)) { OrnekSorular(gonder) }
                } else {
                    LazyColumn(
                        state = liste,
                        modifier = Modifier.fillMaxSize().nestedScroll(kaydirmaIzleyici),
                        contentPadding = PaddingValues(start = 16.dp, top = 16.dp, end = 16.dp, bottom = 16.dp + panelDp),
                        verticalArrangement = Arrangement.spacedBy(20.dp),
                    ) {
                        items(sohbet.mesajlar, key = { it.id }) { m ->
                            val sonMu = m.id == son?.id
                            MesajOgesi(
                                m, sira = if (sonMu) sohbet.sira else null, sonCevap = sonMu, okuyor = ekran.okuyor,
                                geriSayim = ekran.geriSayim?.takeIf { it.mesajId == m.id },
                                geriBildirim = geriBildirim,
                                onYasDogrula = onYasDogrula,
                                okuyucuHazir = ekran.okuyucu == OkuyucuDurumu.HAZIR,
                                onYenidenUret = yenidenUret, onOku = onOku, onSustur = onOkumayiSustur,
                                onDuzenle = if (m.id == sonKullanici?.id && !sohbet.uretiyor && !ekran.duzenleniyor) onDuzenlemeyiBaslat else null,
                            )
                        }
                    }
                }
                Column(
                    Modifier
                        .align(Alignment.BottomCenter)
                        .onSizeChanged { hamPanelYuksekligi = it.height }
                        // TalkBack sırası: üst çubuk, mesajlar, uyarı, panel. Uyarı 1, panel 2; geri kalan 0.
                        .semantics { isTraversalGroup = true; traversalIndex = 2f },
                ) {
                    if (yasGerekli) YasNotu(onYasDogrula)
                    ekran.not?.let { NotSeridi(it.mesaj, tepki(it.kod) == HataTepkisi.BILGI, onNotuKapat) }
                    if (izinNotuAcik && !izinVar) IzinNotu(onKapat = { izinNotuAcik = false })
                    AltPanel(
                        metin = metin,
                        metinDegisti = { metin = it; if (it.isEmpty()) onPanelBosaldi() },
                        uretiyor = sohbet.uretiyor || ekran.geriSayim != null, // geri sayım sürerken durdur düğmesi iptal eder
                        kaynakli = ayar.cevap.kaynakli && ekran.model?.kaynakAnahtariGorunur() == true,
                        okuyor = ekran.okuyor,
                        hak = ekran.hak,
                        mikrofonVar = ekran.paket != PaketDurumu.DESTEKLENMIYOR,
                        gonder = {
                            takip = true
                            // Düzenlemede panel, akış gerçekten başlayıp kip düşünce boşalır (erken dönüşte metin kalır).
                            if (ekran.duzenleniyor) {
                                onDuzenleVeGonder(metin)
                            } else {
                                if (onPanelGonder(metin)) metin = "" // gönderim düştüyse metin panelde kalır
                            }
                        },
                        durdur = onDurdur,
                        mikrofon = {
                            onOkumayiSustur()
                            when {
                                izinVar -> onMikrofon()
                                izinKalici -> izinNotuAcik = true
                                else -> gerekceAcik = true
                            }
                        },
                        okumayiSustur = onOkumayiSustur,
                        duzenleniyor = ekran.duzenleniyor,
                        duzenlemeyiBirak = onDuzenlemeyiBirak,
                        dinlemeIcerigi = if (dinliyor) {
                            { DinlemeSayfasi(ekran.ses, iptal = onSesIptal, bitir = onSesBitir) }
                        } else {
                            null
                        },
                    )
                }
            }
            val uyari = ekran.model?.uyari ?: ekran.sonUyari
            if (uyari.isNotBlank()) {
                Text(
                    text = uyari,
                    fontSize = 12.sp,
                    color = renk.murekkep2,
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(start = 16.dp, end = 16.dp, bottom = 8.dp)
                        .semantics { traversalIndex = 1f }, // panelden önce okunur
                )
            }
        }
    }
    }
}

@Composable
private fun BaslikSatiri(ekran: EkranDurumu) {
    val renk = LocalKaanRenk.current
    val m = ekran.model
    val baslik = when {
        m == null -> "Kaan"
        m.surum.isBlank() -> m.ad
        else -> "${m.ad} · ${m.surum}"
    }
    val s = ekran.saglik
    val (nokta, aciklama) = when {
        s == null -> renk.sinir to "Kaan'ın durumu denetleniyor"
        s.durum == SAGLIK_ULASILAMIYOR.durum -> renk.sinir to "Kaan'a ulaşılamıyor"
        s.dinleniyor -> renk.mercan to "Kaan dinleniyor"
        s.durum == "hazir" -> renk.vurgu to "Kaan hazır"
        else -> renk.mercan to "Kaan yükleniyor"
    }
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(baslik, maxLines = 1, overflow = TextOverflow.Ellipsis, fontSize = 18.sp, modifier = Modifier.weight(1f, fill = false))
        Box(
            Modifier
                .padding(start = 10.dp)
                .size(8.dp)
                .clip(CircleShape)
                .background(nokta)
                .semantics { contentDescription = aciklama },
        )
    }
}

/** Sağ üst ⋯ menüsü: aktif sohbetin işlemleri (sohbet doluysa) ve Ayarlar. */
@Composable
private fun Menu(
    cevap: CevapAyari,
    eforMenude: Boolean,
    onEfor: (Efor) -> Unit,
    sohbet: Sohbet?,
    onAyarlar: () -> Unit,
    onSabitle: (String, Boolean) -> Unit,
    onAdlandir: (String) -> Unit,
    onSil: (String) -> Unit,
    onPaylas: (Sohbet) -> Unit,
    onMarkdownKaydet: (Sohbet) -> Unit,
    onJsonKaydet: (Sohbet) -> Unit,
) {
    var acik by rememberSaveable { mutableStateOf(false) }
    var eforAcik by rememberSaveable { mutableStateOf(false) }
    IconButton(onClick = { acik = true; eforAcik = false }) { Icon(Icons.Filled.MoreVert, contentDescription = "Menü") }
    DropdownMenu(expanded = acik, onDismissRequest = { acik = false }) {
        if (eforMenude) {
            // Alt menü: dokununca üç ön ayar satırı aşağı açılır.
            DropdownMenuItem(
                text = { Text("Cevap: ${cevap.eforEtiketi()}") },
                trailingIcon = { Icon(if (eforAcik) Icons.Filled.ExpandMore else Icons.Filled.ChevronRight, contentDescription = if (eforAcik) "Daralt" else "Genişlet") },
                onClick = { eforAcik = !eforAcik },
            )
            if (eforAcik) EforSatirlari(cevap) { acik = false; onEfor(it) }
            HorizontalDivider()
        }
        if (sohbet != null) {
            val dolu = sohbet.durum.mesajlar.isNotEmpty()
            val aktarilir = sohbet.durum.mesajlar.any { it.metin.isNotEmpty() }
            DropdownMenuItem(
                text = { Text(if (sohbet.sabit) "Sabitlemeyi kaldır" else "Sabitle") }, enabled = dolu,
                onClick = { acik = false; onSabitle(sohbet.id, !sohbet.sabit) },
            )
            DropdownMenuItem(text = { Text("Yeniden adlandır") }, enabled = dolu, onClick = { acik = false; onAdlandir(sohbet.id) })
            HorizontalDivider()
            DropdownMenuItem(text = { Text("Markdown olarak paylaş") }, enabled = aktarilir, onClick = { acik = false; onPaylas(sohbet) })
            DropdownMenuItem(text = { Text("Markdown dosyası olarak kaydet") }, enabled = aktarilir, onClick = { acik = false; onMarkdownKaydet(sohbet) })
            DropdownMenuItem(text = { Text("JSON dosyası olarak kaydet") }, enabled = aktarilir, onClick = { acik = false; onJsonKaydet(sohbet) })
            DropdownMenuItem(
                text = { Text("Sohbeti sil", color = MaterialTheme.colorScheme.error) }, enabled = dolu,
                onClick = { acik = false; onSil(sohbet.id) },
            )
            HorizontalDivider()
        }
        DropdownMenuItem(text = { Text("Ayarlar") }, onClick = { acik = false; onAyarlar() })
    }
}

/** Markdown metnini sistem paylaşım penceresine verir; konu = sohbet başlığı. */
private fun paylas(context: Context, s: Sohbet, bolge: ZoneId) {
    val niyet = Intent(Intent.ACTION_SEND).apply {
        type = "text/plain"
        putExtra(Intent.EXTRA_TEXT, markdownMetni(s, bolge))
        putExtra(Intent.EXTRA_SUBJECT, s.baslik)
    }
    // Kaan'ın kendisi ("Kaan'a sor" ACTION_SEND süzgeci) seçicide görünmesin.
    val secici = Intent.createChooser(niyet, null).apply {
        putExtra(Intent.EXTRA_EXCLUDE_COMPONENTS, arrayOf(ComponentName(context, AnaEtkinlik::class.java)))
    }
    try {
        context.startActivity(secici)
    } catch (e: Exception) { // ActivityNotFound, aşırı büyük metin (TransactionTooLarge) vb.
        Toast.makeText(context, "Paylaşılamadı.", Toast.LENGTH_SHORT).show()
    }
}

/** Seçilen belgeye UTF-8 yazar (IO kolunda); sonuç kısa bir iletiyle bildirilir. */
private fun dosyayaYaz(kapsam: CoroutineScope, context: Context, uri: Uri, metin: String) {
    kapsam.launch {
        val basarili = withContext(Dispatchers.IO) {
            try {
                context.contentResolver.openOutputStream(uri, "w")?.use { it.write(metin.toByteArray(Charsets.UTF_8)) } != null
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                false
            }
        }
        Toast.makeText(context, if (basarili) "Kaydedildi." else "Kaydedilemedi.", Toast.LENGTH_SHORT).show()
    }
}

/** Sunucu dinleniyor/yükleniyorsa ya da sağlık alınamıyorsa üst çubuğun altında bilgi tonunda ince şerit. */
@Composable
private fun SaglikSeridi(ekran: EkranDurumu) {
    val s = ekran.saglik ?: return
    val metin = when {
        s.durum == SAGLIK_ULASILAMIYOR.durum -> "Kaan'a ulaşılamıyor"
        s.dinleniyor -> "Kaan dinleniyor; birazdan tekrar dene."
        s.durum != "hazir" -> "Kaan yükleniyor; birazdan hazır olur." // model açılırken (nokta tek başına görmeyenlere yetmez)
        else -> return
    }
    Text(
        text = metin,
        fontSize = 13.sp,
        color = MaterialTheme.colorScheme.onSurfaceVariant,
        modifier = Modifier
            .fillMaxWidth()
            .background(MaterialTheme.colorScheme.surfaceVariant)
            .padding(horizontal = 16.dp, vertical = 6.dp)
            .semantics { liveRegion = LiveRegionMode.Polite },
    )
}

@Composable
private fun NotSeridi(mesaj: String, bilgi: Boolean, onKapat: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().padding(start = 16.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            text = mesaj,
            fontSize = 13.sp,
            color = if (bilgi) LocalKaanRenk.current.murekkep2 else MaterialTheme.colorScheme.error,
            modifier = Modifier.weight(1f).semantics { liveRegion = LiveRegionMode.Polite },
        )
        IconButton(onClick = onKapat) { Icon(Icons.Filled.Close, contentDescription = "Notu kapat") }
    }
}

@Composable
private fun OrnekSorular(onGonder: (String) -> Unit) {
    // Büyük yazıda içerik taşarsa kaydırılır; sığarsa ortalanır.
    BoxWithConstraints(Modifier.fillMaxSize()) {
        val yukseklik = maxHeight
        Column(
            Modifier.verticalScroll(rememberScrollState()).heightIn(min = yukseklik).fillMaxWidth().padding(24.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp, Alignment.CenterVertically),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            // sitedeki .bos-yazi: min(94%, 31rem)
            KaanLogo(Modifier.widthIn(max = 528.dp).fillMaxWidth(0.94f), tohum = tohumdan("Kaan"), girisAnimasyonu = true)
            Text(
                "Merhaba. Ne sormak istersin?",
                fontFamily = KaanYazi.yazi,
                fontSize = 20.sp,
                color = LocalKaanRenk.current.murekkep2,
                modifier = Modifier.padding(bottom = 14.dp),
            )
            ORNEK_SORULAR.forEach { soru ->
                OutlinedButton(onClick = { onGonder(soru) }, modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp)) { Text(soru) }
            }
        }
    }
}

private fun izinVarMi(context: Context) =
    ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED

internal tailrec fun Context.etkinlik(): Activity? = when (this) {
    is Activity -> this
    is ContextWrapper -> baseContext.etkinlik()
    else -> null
}

/** Yaş doğrulaması bekleyen hesapta panelin üstünde kapanmayan not. */
@Composable
private fun YasNotu(onDogrula: () -> Unit) {
    Column(Modifier.fillMaxWidth().padding(start = 16.dp)) {
        Text(
            text = "Devam etmeden önce kısa bir yaş doğrulaması gerekiyor.",
            fontSize = 13.sp,
            color = MaterialTheme.colorScheme.error,
            modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite },
        )
        TextButton(onClick = onDogrula, modifier = Modifier.heightIn(min = 48.dp)) { Text("Yaşını doğrula") }
    }
}

/** Kalıcı ret sonrası: not ve uygulama ayarlarına yönlendirme. Düğme alt satırda: büyük yazıda metin sıkışmasın. */
@Composable
private fun IzinNotu(onKapat: () -> Unit) {
    val context = LocalContext.current
    Column(Modifier.fillMaxWidth().padding(start = 16.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                text = "Mikrofon izni gerekli.",
                fontSize = 13.sp,
                color = MaterialTheme.colorScheme.error,
                modifier = Modifier.weight(1f).semantics { liveRegion = LiveRegionMode.Polite },
            )
            IconButton(onClick = onKapat) { Icon(Icons.Filled.Close, contentDescription = "Mikrofon notunu kapat") }
        }
        TextButton(
            onClick = {
                context.startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", context.packageName, null)))
            },
            modifier = Modifier.heightIn(min = 48.dp),
        ) { Text("Uygulama ayarlarını aç") }
    }
}
