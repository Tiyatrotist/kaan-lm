// Tek etkinlik: kenardan kenara çizer; oturum durumuna göre yükleniyor / giriş / sohbet ekranını gösterir.
package tr.com.tiyatrotist.kaan

import android.content.res.Configuration
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import android.graphics.Color as AndroidRenk
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.saveable.rememberSaveableStateHolder
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import tr.com.tiyatrotist.kaan.ekran.BasvuruDogrulaEkrani
import tr.com.tiyatrotist.kaan.ekran.BasvuruEkrani
import tr.com.tiyatrotist.kaan.ekran.BasvuruViewModel
import tr.com.tiyatrotist.kaan.ekran.GezinmeViewModel
import tr.com.tiyatrotist.kaan.ekran.GirisEkrani
import tr.com.tiyatrotist.kaan.ekran.HesapViewModel
import tr.com.tiyatrotist.kaan.ekran.PaylasimlarEkrani
import tr.com.tiyatrotist.kaan.ekran.RizaPenceresi
import tr.com.tiyatrotist.kaan.ekran.Sayfa
import tr.com.tiyatrotist.kaan.ekran.SohbetEkrani
import tr.com.tiyatrotist.kaan.ekran.SohbetViewModel
import tr.com.tiyatrotist.kaan.ekran.YasEkrani
import tr.com.tiyatrotist.kaan.mantik.GelenNiyet
import tr.com.tiyatrotist.kaan.mantik.Tema
import tr.com.tiyatrotist.kaan.mantik.baglantiCoz
import tr.com.tiyatrotist.kaan.mantik.soruMetni
import tr.com.tiyatrotist.kaan.mantik.tas.tohumdan
import tr.com.tiyatrotist.kaan.tema.KaanLogo
import tr.com.tiyatrotist.kaan.tema.KaanYazi
import tr.com.tiyatrotist.kaan.tema.LocalKaanRenk
import tr.com.tiyatrotist.kaan.tema.TemaGecisiKoku
import tr.com.tiyatrotist.kaan.yonetim.YonetimEkrani
import tr.com.tiyatrotist.kaan.yonetim.YonetimViewModel

class AnaEtkinlik : ComponentActivity() {
    private val sohbetVm: SohbetViewModel by viewModels()
    private val gezinmeVm: GezinmeViewModel by viewModels()
    private val yonetimVm: YonetimViewModel by viewModels()

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        gelenNiyetiIsle()
    }

    /** Bağlantı / "Kaan'a sor" niyetini işler ve tüketir (döndürmede ikinci kez işlenmesin). PROCESS_TEXT'te sonuç döndürülmez. */
    private fun gelenNiyetiIsle() {
        val n = intent ?: return
        setIntent(Intent())
        if (n.flags and Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY != 0) return // Son Kullanılanlar'dan dönüş eski niyeti yeniden işlemesin
        // Dışa açık etkinlik: kötü niyetli ek/URI çökertmesin.
        val gelen = try {
            when (n.action) {
                Intent.ACTION_VIEW -> n.data?.takeIf { it.isHierarchical && it.scheme == "https" }?.let { u ->
                    val sorgu = listOf("davet", "dogrula").mapNotNull { a -> u.getQueryParameter(a)?.let { a to it } }.toMap()
                    baglantiCoz(u.scheme, u.host, u.path, sorgu)
                }
                Intent.ACTION_PROCESS_TEXT -> soruMetni(n.getCharSequenceExtra(Intent.EXTRA_PROCESS_TEXT))?.let { GelenNiyet.Soru(it) }
                Intent.ACTION_SEND -> if (n.type == "text/plain") soruMetni(n.getCharSequenceExtra(Intent.EXTRA_TEXT))?.let { GelenNiyet.Soru(it) } else null
                else -> null
            }
        } catch (e: RuntimeException) {
            null
        } ?: return
        when (gelen) {
            is GelenNiyet.Davet -> { gezinmeVm.koke(); sohbetVm.davetGeldi(gelen.kod) }
            is GelenNiyet.Dogrula -> gezinmeVm.ac(Sayfa.BasvuruDogrula(gelen.jeton))
            is GelenNiyet.Soru -> {
                if (sohbetVm.ekran.value.giris != false) gezinmeVm.koke() // girişsizken başvuru sayfası açıksa bozulmasın
                sohbetVm.soruGeldi(gelen.metin)
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val ayarlar = (application as KaanUygulamasi).ayarDeposu
        // Soğuk açılışta kayıtlı temayla (depo senkron hazır) aynı çubuk stili; ilk karede ikon rengi sapmasın.
        val sistemKoyu = (resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES
        kenarlar(koyuMu(ayarlar.degerler.value.tema, sistemKoyu))
        if (savedInstanceState == null) gelenNiyetiIsle()
        setContent {
            val vm = sohbetVm
            val gezinme = gezinmeVm
            val hesapVm: HesapViewModel = viewModel()
            val basvuruVm: BasvuruViewModel = viewModel()
            val yigin by gezinme.yigin.collectAsStateWithLifecycle()
            val hesap by hesapVm.durum.collectAsStateWithLifecycle()
            val sayfaDepo = rememberSaveableStateHolder() // sayfa değişince sohbet ekranının yazılmış metni vb. korunur
            val ekran by vm.ekran.collectAsStateWithLifecycle()
            val ayar by ayarlar.degerler.collectAsStateWithLifecycle()
            val koyu = koyuMu(ayar.tema, isSystemInDarkTheme())
            // Zorlanmış temada sistem çubuğu ikonları da temayla uyuşsun.
            LaunchedEffect(koyu) {
                kenarlar(koyu)
            }
            BackHandler(enabled = yigin.size > 1) { gezinme.geri() }
            // Arka plana geçiş her sayfada: dinleme/okuma kesilir, yarım cevap diske yazılır. Ekran döndürme (yapılandırma değişimi) kesmesin.
            LifecycleEventEffect(Lifecycle.Event.ON_STOP) {
                if (!isChangingConfigurations) {
                    vm.sesiIptalEt()
                    vm.arkaPlanaGecildi()
                }
            }
            // Yalnız çıkışta köke dön; soğuk açılışta (null -> false) bağlantıyla açılmış sayfa silinmesin.
            // Çıkışta bütün sayfaların kayıtlı durumu (taslak metin, açık Ayarlar...) atılır: bir sonraki hesaba sızmasın.
            var oncekiGiris by remember { mutableStateOf<Boolean?>(null) }
            LaunchedEffect(ekran.giris) {
                if (oncekiGiris == true && ekran.giris != true) {
                    gezinme.koke()
                    TUM_SAYFALAR.forEach { sayfaDepo.removeState(it) }
                }
                oncekiGiris = ekran.giris
            }
            // Yığından çıkan sayfanın kayıtlı durumu atılır (yeniden açılış temiz başlar); başvuru formu da sıfırlanır.
            var oncekiYigin by remember { mutableStateOf(yigin) }
            LaunchedEffect(yigin) {
                val kalan = yigin.map { it::class.java.name }.toSet()
                oncekiYigin.map { it::class.java.name }.filter { it !in kalan }.toSet().forEach { sayfaDepo.removeState(it) }
                if (Sayfa.Basvuru in oncekiYigin && Sayfa.Basvuru !in yigin) basvuruVm.kapandi()
                oncekiYigin = yigin
            }
            // Yaş sayfası kapanınca hesap bilgisi (yas.gerekli notu) ve hak tazelenir.
            val yasAcik = yigin.contains(Sayfa.Yas)
            var oncekiYas by remember { mutableStateOf(yasAcik) }
            LaunchedEffect(yasAcik) {
                if (oncekiYas && !yasAcik && ekran.giris == true) vm.benTazele()
                oncekiYas = yasAcik
            }
            // Yönetim sayfası yığından çıkınca (geri, çıkış) bellekteki yönetim durumu atılır; yalnız açıkken VM kurulur.
            val yonetimAcik = yigin.contains(Sayfa.Yonetim)
            var oncekiYonetim by remember { mutableStateOf(false) }
            LaunchedEffect(yonetimAcik) {
                if (oncekiYonetim && !yonetimAcik) yonetimVm.temizle()
                oncekiYonetim = yonetimAcik
            }
            LaunchedEffect(ekran.giris, ekran.sohbet.uretiyor, ekran.bekleyenSoru, ekran.bekleyenDavet) { vm.bekleyenleriIsle() }
            // Tema (KaanTema) geçiş kökünün içinde, "uygulanan" değerle kurulur.
            TemaGecisiKoku(koyu) {
                when (ekran.giris) {
                    null -> Acilis()
                    false -> when (val sayfa = yigin.last()) {
                        // Başvuru sayfaları girişsiz de açılır; geri girişe döner.
                        Sayfa.Basvuru, is Sayfa.BasvuruDogrula -> BasvuruSayfasi(sayfa, gezinme)
                        else -> GirisEkrani(ekran, onGir = vm::gir, onKodDegisti = vm::girisHatasiniSil, onBasvur = { gezinme.ac(Sayfa.Basvuru) }, onDavetTuketildi = vm::davetiTuket)
                    }
                    true -> {
                        val sayfa = yigin.last()
                        sayfaDepo.SaveableStateProvider(sayfa::class.java.name) {
                            when (sayfa) {
                            Sayfa.Paylasimlar -> PaylasimlarEkrani(onGeri = { gezinme.geri() }, onYereldenKaldir = vm::paylasimlariYereldenKaldir)
                            Sayfa.Sohbet -> SohbetEkrani(
                                ekran = ekran,
                                onGonder = { vm.gonder(it) },
                                onPanelGonder = vm::gonderPanel,
                                onPanelBosaldi = vm::panelBosaldi,
                                onDurdur = vm::durdur,
                                onYenidenUret = vm::yenidenUret,
                                onYeniSohbet = vm::yeniSohbet,
                                onSohbetSec = vm::sohbetSec,
                                onSabitle = vm::sabitle,
                                onYenidenAdlandir = vm::yenidenAdlandir,
                                onSohbetSil = vm::sohbetSil,
                                onTumSohbetleriSil = vm::tumSohbetleriSil,
                                onDuzenlemeyiBaslat = vm::duzenlemeyiBaslat,
                                onDuzenlemeyiBirak = vm::duzenlemeyiBirak,
                                onDuzenleVeGonder = vm::duzenleVeGonder,
                                onDuzenleMetniTuketildi = vm::duzenleMetniniTuket,
                                onCikis = vm::cikis,
                                ayar = ayar,
                                onAyar = ayarlar::guncelle,
                                onSahteSunucu = vm::sahteSunucuDegistir,
                                onNotuKapat = vm::notuKapat,
                                onMikrofon = vm::mikrofon,
                                onSesBitir = vm::sesiBitir,
                                onSesIptal = vm::sesiIptalEt,
                                onDikteTuketildi = vm::dikteyiTuket,
                                onSoruPaneliTuketildi = vm::soruPaneliniTuket,
                                onPaketYenile = vm::paketYenile,
                                onPaketIndir = vm::paketIndir,
                                onOkumayiSustur = vm::okumayiSustur,
                                onSesVerisiIndir = vm::sesVerisiIndir,
                                onOku = vm::oku,
                                onPaylas = vm::paylas,
                                onPaylasimiGeriAl = vm::paylasimiGeriAl,
                                onHepPaylas = { id, puan -> vm.paylasimiBekle(id, puan); hesapVm.rizaPenceresiAc() },
                                onPaylasimlariAc = { gezinme.ac(Sayfa.Paylasimlar) },
                                onYonetimAc = { gezinme.ac(Sayfa.Yonetim) },
                                onYasDogrula = { gezinme.ac(Sayfa.Yas) },
                            )
                            Sayfa.Yas -> YasEkrani(onGeri = { gezinme.geri() })
                            Sayfa.Yonetim -> YonetimEkrani(yonetimVm, onGeri = { gezinme.geri() })
                            Sayfa.Basvuru, is Sayfa.BasvuruDogrula -> BasvuruSayfasi(sayfa, gezinme)
                            }
                        }
                    }
                }
                if (ekran.giris == true && hesap.rizaPenceresi) {
                    RizaPenceresi(
                        egitimBaslangic = hesap.ben?.riza?.takeIf { it.onaylandi }?.egitim ?: false,
                        isleniyor = hesap.isleniyor,
                        hata = hesap.rizaHatasi,
                        onDevam = { d, e -> hesapVm.rizaKaydet(d, e) { vm.bekleyenPaylasimiBitir(d) } },
                        onKapat = { vm.bekleyenPaylasimiBitir(false); hesapVm.rizaPenceresiKapat() },
                    )
                }
            }
        }
    }
}

@Composable
private fun BasvuruSayfasi(sayfa: Sayfa, gezinme: GezinmeViewModel) {
    when (sayfa) {
        Sayfa.Basvuru -> BasvuruEkrani(onGeri = { gezinme.geri() })
        is Sayfa.BasvuruDogrula -> BasvuruDogrulaEkrani(
            jeton = sayfa.jeton,
            onGeri = { gezinme.geri() },
            onYeniden = { gezinme.geri(); gezinme.ac(Sayfa.Basvuru) },
        )
        else -> Unit
    }
}

/** Oturum durumu belli olana dek: taşlı logo harf harf yükselir, altında sitedeki açılış yazısı. */
@Composable
private fun Acilis() {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.background)
            .padding(horizontal = 16.dp)
            .clearAndSetSemantics {
                contentDescription = "Kaan hazırlanıyor"
                liveRegion = LiveRegionMode.Polite
            },
        verticalArrangement = Arrangement.spacedBy(18.dp, Alignment.CenterVertically),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        // sitedeki .acilis-isaret: min(80vw, 27rem)
        KaanLogo(Modifier.widthIn(max = 540.dp).fillMaxWidth(0.8f), tohum = tohumdan("Kaan"), girisAnimasyonu = true)
        Text("Kaan hazırlanıyor…", fontFamily = KaanYazi.yazi, fontSize = 18.4.sp, color = LocalKaanRenk.current.murekkep2)
    }
}

// sayfaDepo anahtarları (SaveableStateProvider ile aynı: sayfanın sınıf adı)
private val TUM_SAYFALAR = listOf(
    Sayfa.Sohbet::class, Sayfa.Paylasimlar::class, Sayfa.Basvuru::class, Sayfa.BasvuruDogrula::class, Sayfa.Yas::class, Sayfa.Yonetim::class,
).map { it.java.name }

private fun koyuMu(tema: Tema, sistemKoyu: Boolean) = when (tema) {
    Tema.SISTEM -> sistemKoyu
    Tema.ACIK -> false
    Tema.KOYU -> true
}

private fun ComponentActivity.kenarlar(koyu: Boolean) {
    enableEdgeToEdge(
        statusBarStyle = if (koyu) SystemBarStyle.dark(AndroidRenk.TRANSPARENT) else SystemBarStyle.light(AndroidRenk.TRANSPARENT, AndroidRenk.TRANSPARENT),
        navigationBarStyle = if (koyu) SystemBarStyle.dark(NAV_KOYU_ORTU) else SystemBarStyle.light(NAV_ACIK_ORTU, NAV_KOYU_ORTU),
    )
    // Sistemin zorunlu kontrast örtüsü gezinme simgelerini soluklaştırmasın; örtüyü yukarıdaki stil belirler.
    window.isNavigationBarContrastEnforced = false
}

// enableEdgeToEdge varsayılanlarıyla aynı: 3 düğmeli gezinmede yarı saydam örtü.
private val NAV_ACIK_ORTU = AndroidRenk.argb(0xe6, 0xFF, 0xFF, 0xFF)
private val NAV_KOYU_ORTU = AndroidRenk.argb(0x80, 0x1b, 0x1b, 0x1b)
