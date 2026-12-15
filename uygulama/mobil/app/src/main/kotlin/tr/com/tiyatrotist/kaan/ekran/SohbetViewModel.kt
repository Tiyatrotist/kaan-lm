// Sohbet ve giriş durumunun tek sahibi: oturum denetimi, akış toplama, kayıt, sağlık yoklaması.
package tr.com.tiyatrotist.kaan.ekran

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.collectLatest
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.util.UUID
import tr.com.tiyatrotist.kaan.KaanUygulamasi
import tr.com.tiyatrotist.kaan.mantik.AkisOlayi
import tr.com.tiyatrotist.kaan.mantik.Ben
import tr.com.tiyatrotist.kaan.mantik.CumleBolucu
import tr.com.tiyatrotist.kaan.mantik.Hata
import tr.com.tiyatrotist.kaan.mantik.HakBilgisi
import tr.com.tiyatrotist.kaan.mantik.HataTepkisi
import tr.com.tiyatrotist.kaan.mantik.KOPMA_HATASI
import tr.com.tiyatrotist.kaan.mantik.ModelBilgisi
import tr.com.tiyatrotist.kaan.mantik.ayniMesajiYenile
import tr.com.tiyatrotist.kaan.mantik.istegiIsaretle
import tr.com.tiyatrotist.kaan.mantik.istekKur
import tr.com.tiyatrotist.kaan.mantik.kaynakAnahtariGorunur
import tr.com.tiyatrotist.kaan.mantik.otomatikYenidenDenenir
import tr.com.tiyatrotist.kaan.mantik.Saglik
import tr.com.tiyatrotist.kaan.mantik.SohbetArsivi
import tr.com.tiyatrotist.kaan.mantik.SohbetDurumu
import tr.com.tiyatrotist.kaan.mantik.SesDurumu
import tr.com.tiyatrotist.kaan.mantik.SesHatasi
import tr.com.tiyatrotist.kaan.mantik.Sonuc
import tr.com.tiyatrotist.kaan.mantik.aktifSohbet
import tr.com.tiyatrotist.kaan.mantik.bekleyenMetniUygula
import tr.com.tiyatrotist.kaan.mantik.durdur
import tr.com.tiyatrotist.kaan.mantik.durumuGuncelle
import tr.com.tiyatrotist.kaan.mantik.gonder
import tr.com.tiyatrotist.kaan.mantik.ilkHarfiBuyut
import tr.com.tiyatrotist.kaan.mantik.istekMesajlari
import tr.com.tiyatrotist.kaan.mantik.mesaj
import tr.com.tiyatrotist.kaan.mantik.okunmali
import tr.com.tiyatrotist.kaan.mantik.olay
import tr.com.tiyatrotist.kaan.mantik.otomatikPaylasim
import tr.com.tiyatrotist.kaan.mantik.paylasimIstegi
import tr.com.tiyatrotist.kaan.mantik.paylasimYaz
import tr.com.tiyatrotist.kaan.mantik.paylasimlariTemizle
import tr.com.tiyatrotist.kaan.mantik.sabitle
import tr.com.tiyatrotist.kaan.mantik.sec
import tr.com.tiyatrotist.kaan.mantik.sil
import tr.com.tiyatrotist.kaan.mantik.sonSoruyuDuzenle
import tr.com.tiyatrotist.kaan.mantik.yenidenAdlandir
import tr.com.tiyatrotist.kaan.mantik.tepki
import tr.com.tiyatrotist.kaan.mantik.tumunuSil
import tr.com.tiyatrotist.kaan.mantik.yeniSohbet
import tr.com.tiyatrotist.kaan.mantik.yenidenUret
import tr.com.tiyatrotist.kaan.ses.Dinleyici
import tr.com.tiyatrotist.kaan.ses.Okuyucu
import tr.com.tiyatrotist.kaan.ses.OkuyucuDurumu
import tr.com.tiyatrotist.kaan.ses.PaketDurumu

/** Sağlık yoklaması başarısız olduysa `saglik` bu değeri taşır (null = henüz yoklanmadı). */
val SAGLIK_ULASILAMIYOR = Saglik(durum = "ulasilamiyor")

/** Kendiliğinden yeniden deneme geri sayımı: [mesajId] numaralı mesajın altında not + daralan çubuk çıkar. */
data class GeriSayim(val sohbetId: String, val mesajId: Long, val hataKodu: String)

data class EkranDurumu(
    val giris: Boolean?, // null = denetleniyor
    val arsiv: SohbetArsivi = SohbetArsivi(),
    val model: ModelBilgisi? = null,
    val saglik: Saglik? = null,
    val hak: HakBilgisi? = null,
    val girisHatasi: String? = null,
    val not: Hata? = null, // panelin üstünde gösterilen son hata/bilgi
    val cevrimdisi: Boolean = false,
    val girisIsleniyor: Boolean = false,
    val ses: SesDurumu = SesDurumu.Bosta,
    val paket: PaketDurumu? = null, // null = henüz sorgulanmadı
    val dikte: String? = null, // panele yazılmayı bekleyen dikte; arayüz yazınca dikteyiTuket() çağırır
    val duzenleniyor: Boolean = false, // son soru düzenleniyor: panel "Düzenleniyor" kipinde, gönder = duzenleVeGonder
    val duzenleMetni: String? = null, // panele yüklenmeyi bekleyen düzenleme metni; arayüz yükleyince duzenleMetniniTuket() çağırır
    val okuyucu: OkuyucuDurumu = OkuyucuDurumu.HAZIRLANIYOR,
    val okuyor: Boolean = false,
    val sonUyari: String = "", // model alınamadıysa son bilinen kalıcı uyarı
    val geriSayim: GeriSayim? = null,
    val ben: Ben? = null, // oturumdaki hesap (rıza, yaş); girişsizken null
    val paylasiyor: Set<Long> = emptySet(), // gönderimi süren cevap kimlikleri; düğmeleri kilitler, çift istek atılmaz
    val bekleyenDavet: String? = null, // bağlantıdan gelen davet kodu; giriş ekranı alır (girişliyse not düşer)
    val bekleyenSoru: String? = null, // "Kaan'a sor" metni; girişli ve boştayken yeni sohbette panele düşer
    val soruPaneli: String? = null, // panele ham haliyle yazılmayı bekleyen soru; arayüz yazınca soruPaneliniTuket() çağırır
) {
    /** Aktif sohbetin durumu (aktif yoksa boş); arayüz v1'deki gibi okur. */
    val sohbet: SohbetDurumu get() = arsiv.aktifSohbet()?.durum ?: SohbetDurumu()
}

class SohbetViewModel(uyg: Application) : AndroidViewModel(uyg) {
    private var cikisIsi: Job? = null
    // İstemciye bağlı açılış/giriş/hak işleri bu çatı altında koşar; sahte sunucu değişince topluca iptal edilir.
    private var oturumIsi: Job = SupervisorJob(viewModelScope.coroutineContext[Job])
    private val kaan = uyg as KaanUygulamasi
    private val dinleyici = Dinleyici(uyg)
    private val okuyucu = Okuyucu(uyg)
    private var bolucu: CumleBolucu? = null // akan cevabın cümle bölücüsü; null = bu cevap otomatik okunmaz
    private var bekleyenSesle = false // panel metni dikteden geldi; gönderilince ya da metin silinince düşer
    private val istemci get() = kaan.istemci // sahte sunucu değişince yenisi kurulur; önbelleğe alınmaz
    private val depo = kaan.arsivDeposu

    private val durum = MutableStateFlow(EkranDurumu(giris = null, sonUyari = kaan.ayarDeposu.sonUyari))
    private var uretim: Job? = null
    // Arşiv diskten yüklenene dek kaydet() susar: boş başlangıç durumu gerçek arşivin üzerine yazılmasın.
    @Volatile private var yuklendi = false
    private var uretilenSohbet: String? = null // akış başlarken yakalanan sohbet; olaylar aktif sohbet değişse de buna yazılır
    private var geriSayimIsi: Job? = null
    private val denenenler = mutableSetOf<Pair<String, Long>>() // kendiliğinden yeniden denenmiş (sohbet, mesaj); mesaj başına bir kez
    private var bekleyenPaylasim: Triple<String, Long, Int?>? = null // "Hep paylaş" dokunuşu: rıza penceresi onaylanırsa gidecek cevap
    private var sirada = false // bu akışta sıra bekledi mi (beklediyse yeniden denenmez)

    // Kayıtlar tek tüketicide sıralanır; arka arkaya gelenlerde yalnız sonuncusu yazılır.
    private val kayitKuyrugu = Channel<SohbetArsivi>(Channel.CONFLATED)

    @OptIn(ExperimentalCoroutinesApi::class)
    private val saglikAkisi = durum.map { it.giris == true }.distinctUntilChanged().flatMapLatest { girisli ->
        if (!girisli) flowOf<Saglik?>(null)
        else flow<Saglik?> {
            emit(null) // her (yeniden) toplanışta önce "henüz yoklanmadı": combine ilk cevabı beklemeden yayar
            while (true) {
                val sonuc = istemci.saglik()
                emit(
                    when (sonuc) {
                        is Sonuc.Basarili -> sonuc.deger
                        is Sonuc.Basarisiz -> SAGLIK_ULASILAMIYOR
                    },
                )
                if (sonuc is Sonuc.Basarili) modelYukle() // model açılışta alınamadıysa ağ gelince tamamla
                delay(SAGLIK_ARALIGI_MS)
            }
        }
    }

    val ekran: StateFlow<EkranDurumu> = combine(durum, saglikAkisi, dinleyici.durum, okuyucu.durum, okuyucu.okuyor) { d, s, ses, ok, oku ->
        d.copy(saglik = s, ses = ses, okuyucu = ok, okuyor = oku)
    }
        .combine(kaan.ben) { d, b -> d.copy(ben = b) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), durum.value)

    init {
        viewModelScope.launch(Dispatchers.IO) {
            for (d in kayitKuyrugu) {
                try {
                    if (d.sohbetler.isEmpty()) depo.sil() else depo.kaydet(d) // sıra tek tüketicide: silme yarışmaz
                } catch (e: java.io.IOException) { // disk dolu vb.: sohbet bellekte kalır, uygulama çökmesin
                }
            }
        }
        // Yükleme oturum işinden bağımsız: sahte sunucu değişimi iptal etse de yarım kalmaz.
        val yukleme = viewModelScope.launch(Dispatchers.IO) {
            val yuklenen = depo.yukle()
            durum.update { it.copy(arsiv = yuklenen) }
            yuklendi = true
        }
        viewModelScope.launch(oturumIsi) { yukleme.join(); oturumDenetle() }
        viewModelScope.launch { dinleyici.durum.collectLatest { sesIsle(it) } }
        viewModelScope.launch { kaan.ayarDeposu.degerler.map { it.okumaHizi }.distinctUntilChanged().collect(okuyucu::hizAyarla) }
        paketYenile()
    }

    override fun onCleared() {
        dinleyici.kapat()
        okuyucu.kapat()
    }

    /** Sustur: kuyruktakiler gibi bu cevabın gelecek cümleleri de okunmaz. */
    fun okumayiSustur() {
        bolucu = null
        okuyucu.sus()
    }

    /** Uygulama arka plana gidince: okuma kesilir, yarım cevap diske yazılır (süreç ölürse kaybolmasın). */
    fun arkaPlanaGecildi() {
        okumayiSustur()
        kaydet()
    }

    fun sesVerisiIndir() = okuyucu.veriIndir()

    /** "Sesli oku": tam metin cümlelere bölünüp sırayla okunur. */
    fun oku(metin: String) {
        okuyucu.sus()
        val b = CumleBolucu()
        b.ekle(metin).forEach(okuyucu::sirayaEkle)
        b.bitir()?.let(okuyucu::sirayaEkle)
    }

    /** Konuşma bitince metin işlenir; hata sayfada 2 sn gösterilip kapanır. collectLatest: durum değişirse bekleme düşer. */
    private suspend fun sesIsle(d: SesDurumu) {
        when (d) {
            is SesDurumu.Bitti -> {
                sesMetniIsle(d.metin)
                dinleyici.iptal()
            }
            is SesDurumu.Hatali -> {
                when (d.neden) {
                    SesHatasi.DESTEK_YOK -> durum.update { it.copy(paket = PaketDurumu.DESTEKLENMIYOR) }
                    SesHatasi.PAKET_YOK -> paketYenile()
                    else -> Unit
                }
                delay(SES_HATA_SURESI_MS)
                dinleyici.iptal()
            }
            is SesDurumu.Hazirlaniyor -> {
                delay(SES_HAZIRLIK_SURESI_MS)
                dinleyici.hazirlikZamanAsimi()
            }
            else -> Unit
        }
    }

    private fun sesMetniIsle(metin: String) {
        val s = durum.value
        // Gönderim düşerse (üretim sürüyor) metin kaybolmasın: panele dikte olarak düşer.
        if (kaan.ayarDeposu.degerler.value.hemenGonder && s.giris == true && !s.sohbet.uretiyor && !s.duzenleniyor && gonder(ilkHarfiBuyut(metin), sesle = true)) return
        bekleyenSesle = true
        durum.update { it.copy(dikte = metin) }
    }

    /** Bağlantıdan gelen davet kodu; oturum durumu belli olunca [bekleyenleriIsle] ya da giriş ekranı işler. */
    fun davetGeldi(kod: String) = durum.update { it.copy(bekleyenDavet = kod) }

    fun davetiTuket() = durum.update { it.copy(bekleyenDavet = null) }

    /** Dışarıdan seçilen/paylaşılan metin; hiçbir zaman kendiliğinden gönderilmez. */
    fun soruGeldi(metin: String) = durum.update { it.copy(bekleyenSoru = metin) }

    /** Giriş ya da üretim durumu değişince çağrılır: bekleyen soru boşta yeni sohbetin paneline düşer, girişliyken gelen davet not olur. */
    fun bekleyenleriIsle() {
        val s = durum.value
        val (panele, kalan) = bekleyenMetniUygula(s.giris == true && !s.sohbet.uretiyor, s.bekleyenSoru)
        if (panele != null) {
            yeniSohbet() // dikteyi ve notu düşürür; metin ve not ondan sonra konur
            durum.update { it.copy(bekleyenSoru = kalan, soruPaneli = panele) }
        }
        if (s.giris == true && s.bekleyenDavet != null) {
            durum.update { it.copy(bekleyenDavet = null, not = Hata("zaten_giris", "Zaten giriş yaptın.")) }
        }
    }

    fun soruPaneliniTuket() = durum.update { it.copy(soruPaneli = null) }

    fun dikteyiTuket() = durum.update { it.copy(dikte = null) }

    fun duzenleMetniniTuket() = durum.update { it.copy(duzenleMetni = null) }

    /** Panelden gönderim: dikteden gelen metin `sesle` işaretli gider. Gönderim başlamadıysa false (panel metni korur). */
    fun gonderPanel(metin: String): Boolean = gonder(metin, bekleyenSesle).also { if (it) bekleyenSesle = false }

    fun panelBosaldi() {
        bekleyenSesle = false
    }

    /** Ayarlar açılınca da çağrılır: indirilmiş olabilecek Türkçe okuma sesi yeniden aranır. */
    fun paketYenile() {
        okuyucu.yenile()
        viewModelScope.launch {
            val p = dinleyici.paketDurumu()
            durum.update { it.copy(paket = p) }
        }
    }

    /** İzin verildikten sonra çağrılır: paket durumuna göre dinlemeyi başlatır, indirme onayı ister ya da not düşer. */
    fun mikrofon() {
        okumayiSustur()
        if (durum.value.paket == PaketDurumu.KURULU) {
            dinleyici.basla()
            return
        }
        viewModelScope.launch {
            val p = dinleyici.paketDurumu()
            durum.update { it.copy(paket = p) }
            when (p) {
                PaketDurumu.KURULU -> dinleyici.basla()
                // Onayı Google kendi penceresinde (boyutuyla) alır; "indiriliyor" bildirilen ama başlamamış istek de yeniden tetiklenir.
                PaketDurumu.INDIRILEBILIR, PaketDurumu.INDIRILIYOR -> paketIndir()
                PaketDurumu.DESTEKLENMIYOR -> durum.update { it.copy(not = Hata("ses_destek", SesHatasi.DESTEK_YOK.mesaj())) }
            }
        }
    }

    fun paketIndir() {
        dinleyici.paketIndir()
        durum.update {
            it.copy(
                paket = PaketDurumu.INDIRILIYOR, // yeniden sorgu mikrofona basınca ya da Ayarlar açılınca yapılır
                not = Hata("hazir_degil", "Türkçe ses paketi indiriliyor; bitince tekrar dene."),
            )
        }
    }

    fun sesiBitir() = dinleyici.bitir()

    fun sesiIptalEt() = dinleyici.iptal()

    /** Açılış denetimi: oturum çerezi yoksa giriş, varsa `ben` + model. */
    private suspend fun oturumDenetle() {
        if (!istemci.oturumVar()) {
            durum.update { it.copy(giris = false) }
            return
        }
        durum.update { it.copy(giris = true) }
        benYenile()
        modelYukle()
    }

    /** Debug'da sahte sunucu anahtarı: istemciyi yeniden kurar, süren akışı durdurur, açılış denetimini yeniden yapar. Sohbet silinmez. */
    fun sahteSunucuDegistir(acik: Boolean) {
        if (kaan.ayarDeposu.degerler.value.sahteSunucu == acik) return
        kaan.ayarDeposu.guncelle { it.copy(sahteSunucu = acik) }
        kaan.istemciyiYenidenKur()
        bolucu = null
        okuyucu.sus()
        oturumIsi.cancel() // eski istemcinin geç sonuçları yeni duruma inmesin
        oturumIsi = SupervisorJob(viewModelScope.coroutineContext[Job])
        geriSayimiIptal()
        uretim?.cancel()
        kaan.ben.value = null
        durum.update {
            it.copy(
                arsiv = it.arsiv.uretileniDurdur(), giris = null, model = null, hak = null, not = null,
                cevrimdisi = false, girisHatasi = null, girisIsleniyor = false,
            )
        }
        kaydet()
        viewModelScope.launch(oturumIsi) { oturumDenetle() }
    }

    /** Dışarıdan (yaş sayfası kapanınca) hesap bilgisini tazeler. */
    fun benTazele() {
        viewModelScope.launch(oturumIsi) { benYenile() }
    }

    /** `ben()` ile hakkı tazeler; oturum düşmüşse girişe döner, bağlantı yoksa girişi korur. */
    private suspend fun benYenile() {
        when (val s = istemci.ben()) {
            is Sonuc.Basarili -> {
                kaan.ben.value = s.deger.ben
                durum.update { it.copy(hak = s.deger.hak, cevrimdisi = false) }
            }
            is Sonuc.Basarisiz -> when (tepki(s.hata.kod)) {
                HataTepkisi.GIRISE_DON -> {
                    kaan.ben.value = null
                    durum.update { it.copy(giris = false) }
                }
                HataTepkisi.BAGLANTI -> durum.update { it.copy(cevrimdisi = true) }
                else -> Unit
            }
        }
    }

    private suspend fun modelYukle() {
        if (durum.value.model != null) return
        (istemci.model() as? Sonuc.Basarili)?.let { m ->
            kaan.ayarDeposu.sonUyari = m.deger.uyari
            durum.update { it.copy(model = m.deger, sonUyari = m.deger.uyari) }
        }
    }

    fun gir(kod: String) {
        val temiz = kod.trim()
        if (temiz.isEmpty() || durum.value.girisIsleniyor) return
        durum.update { it.copy(girisIsleniyor = true, girisHatasi = null) }
        viewModelScope.launch(oturumIsi) {
            cikisIsi?.join() // süren çıkış, yeni girişin çerezini silmesin
            when (val s = istemci.davetleGir(temiz)) {
                is Sonuc.Basarili -> {
                    durum.update { it.copy(giris = true, hak = s.deger, girisIsleniyor = false, cevrimdisi = false, not = null) }
                    benYenile() // hesap bilgisi (rol, rıza) davet yanıtında yok
                    modelYukle()
                }
                is Sonuc.Basarisiz -> durum.update { it.copy(girisHatasi = s.hata.mesaj, girisIsleniyor = false) }
            }
        }
    }

    /** true: gönderim başladı; false: düştü (boş metin, girişsiz, üretim sürüyor) ve hiçbir şey değişmedi. */
    fun gonder(metin: String, sesle: Boolean = false): Boolean {
        if (metin.isBlank() || durum.value.giris != true || durum.value.sohbet.uretiyor || uretim?.isActive == true) return false // aynı anda tek üretim
        okuyucu.sus()
        geriSayimiIptal()
        val simdi = System.currentTimeMillis()
        if (durum.value.arsiv.aktifSohbet() == null) durum.update { it.copy(arsiv = it.arsiv.yeniSohbet(UUID.randomUUID().toString(), simdi)) }
        val id = durum.value.arsiv.aktif ?: return false
        uretilenSohbet = id
        durum.update { it.copy(arsiv = it.arsiv.durumuGuncelle(id, simdi) { s -> s.gonder(metin, sesle, simdi) }, not = null, duzenleniyor = false, duzenleMetni = null) }
        kaydet()
        akisBaslat()
        return true
    }

    /** Son kullanıcı sorusunu panele yükler ve düzenleme kipine geçer (üretim sürerken olmaz). */
    fun duzenlemeyiBaslat() {
        val s = durum.value.sohbet
        if (s.uretiyor || uretim?.isActive == true) return
        val metin = s.mesajlar.lastOrNull { it.rol == "kullanici" }?.metin ?: return
        geriSayimiIptal()
        bekleyenSesle = false
        durum.update { it.copy(duzenleniyor = true, duzenleMetni = metin) }
    }

    fun duzenlemeyiBirak() = durum.update { it.copy(duzenleniyor = false, duzenleMetni = null) }

    /** Son soruyu [metin] ile değiştirir, sonrasını siler ve cevabı yeniden başlatır (yenidenUret ile aynı yol). */
    fun duzenleVeGonder(metin: String) {
        if (durum.value.giris != true || durum.value.sohbet.uretiyor || uretim?.isActive == true) return
        val simdi = System.currentTimeMillis()
        val id = durum.value.arsiv.aktif ?: return
        val yeni = durum.value.sohbet.sonSoruyuDuzenle(metin, simdi) ?: return
        geriSayimiIptal()
        okuyucu.sus()
        bekleyenSesle = false
        uretilenSohbet = id
        durum.update { it.copy(arsiv = it.arsiv.durumuGuncelle(id, simdi) { yeni }, not = null, duzenleniyor = false, duzenleMetni = null) }
        kaydet()
        akisBaslat()
    }

    fun yenidenUret() {
        if (uretim?.isActive == true) return
        val simdi = System.currentTimeMillis()
        val id = durum.value.arsiv.aktif ?: return
        val yeni = durum.value.sohbet.yenidenUret(simdi) ?: return
        geriSayimiIptal()
        okuyucu.sus()
        uretilenSohbet = id
        durum.update { it.copy(arsiv = it.arsiv.durumuGuncelle(id, simdi) { yeni }, not = null, duzenleniyor = false, duzenleMetni = null) }
        kaydet()
        akisBaslat()
    }

    fun durdur() {
        geriSayimiIptal()
        uretim?.cancel()
        bolucu = null
        okuyucu.sus()
        durum.update { it.copy(arsiv = it.arsiv.uretileniDurdur()) }
        kaydet()
        // iptal edilen akışın sonundaki benYenile() çalışmaz; hak halkası güncel kalsın
        viewModelScope.launch(oturumIsi) { benYenile() }
    }

    /** Sohbet değişmeden önce: üretim durur, okuma susar, bekleyen dikte ve düzenleme kipi düşer. */
    private fun gecisHazirligi() {
        geriSayimiIptal()
        if (durum.value.sohbet.uretiyor || uretim?.isActive == true) durdur()
        okumayiSustur()
        dinleyici.iptal()
        bekleyenSesle = false
        durum.update { it.copy(dikte = null, duzenleniyor = false, duzenleMetni = null) }
    }

    fun yeniSohbet() {
        gecisHazirligi()
        durum.update { it.copy(arsiv = it.arsiv.yeniSohbet(UUID.randomUUID().toString(), System.currentTimeMillis()), not = null) }
        kaydet()
    }

    fun sohbetSec(id: String) {
        if (durum.value.arsiv.aktif == id) return
        gecisHazirligi()
        durum.update { it.copy(arsiv = it.arsiv.sec(id), not = null) }
        kaydet()
    }

    fun sabitle(id: String, sabit: Boolean) {
        durum.update { it.copy(arsiv = it.arsiv.sabitle(id, sabit)) }
        kaydet()
    }

    fun yenidenAdlandir(id: String, ad: String) {
        durum.update { it.copy(arsiv = it.arsiv.yenidenAdlandir(id, ad)) }
        kaydet()
    }

    fun sohbetSil(id: String) {
        // Site gibi: üretim yalnız silinen sohbete aitse durur; aktif sohbet silinirse geçiş hazırlığı da yapılır.
        if (id == durum.value.arsiv.aktif || (uretim?.isActive == true && id == uretilenSohbet)) gecisHazirligi()
        durum.update { it.copy(arsiv = it.arsiv.sil(id), not = null) }
        kaydet()
    }

    fun tumSohbetleriSil() {
        gecisHazirligi()
        uretilenSohbet = null
        durum.update { it.copy(arsiv = it.arsiv.tumunuSil(), not = null) }
        kaydet()
    }

    fun cikis() {
        bekleyenPaylasim = null
        geriSayimiIptal()
        uretim?.cancel()
        oturumIsi.children.forEach { it.cancel() } // uçuştaki ben()/hak/paylaşım işleri eski hesabı geri getirmesin
        bolucu = null
        bekleyenSesle = false
        okuyucu.sus()
        kaan.ben.value = null
        // Önce yerel durum temizlenir ve giriş kapanır; ağ isteği beklenirken yeni mesaj sohbeti geri yazamaz.
        durum.update { it.copy(giris = false, arsiv = it.arsiv.tumunuSil(), hak = null, not = null, cevrimdisi = false, duzenleniyor = false, duzenleMetni = null, bekleyenSoru = null, dikte = null, soruPaneli = null) }
        kaydet() // başka biri girerse eski sohbet görünmesin
        cikisIsi = viewModelScope.launch { istemci.cikis() }
    }

    /** Kullanıcı davet kodunu düzenlemeye başlayınca eski hata gitsin. */
    fun girisHatasiniSil() = durum.update { if (it.girisHatasi == null) it else it.copy(girisHatasi = null) }

    fun notuKapat() = durum.update { it.copy(not = null) }

    /** Aktif sohbetteki [mesajId] cevabını paylaşır / puanı günceller (aynı istemci_id ile yeniden gönderim). */
    fun paylas(mesajId: Long, puan: Int?, acikOnay: Boolean) {
        val id = durum.value.arsiv.aktif ?: return
        paylasimYap(id, mesajId, puan, acikOnay)
    }

    private fun paylasimYap(sohbetId: String, mesajId: Long, puan: Int?, acikOnay: Boolean) {
        if (kaan.ben.value?.yas?.gerekli == true) return
        val istek = paylasimIstegi(sohbetDurumu(sohbetId), mesajId, puan, durum.value.model?.surum.orEmpty(), acikOnay) ?: return
        if (mesajId in durum.value.paylasiyor) return
        durum.update { it.copy(paylasiyor = it.paylasiyor + mesajId) }
        viewModelScope.launch(oturumIsi) {
            try {
                when (val s = istemci.paylas(istek)) {
                    is Sonuc.Basarili -> {
                        mesajPaylasimiYaz(sohbetId, mesajId, s.deger.kullaniciPuani, s.deger.id)
                        benYenile() // paylaşım sayısı
                    }
                    is Sonuc.Basarisiz -> {
                        paylasimHatasi(s.hata)
                        if (s.hata.kod == "riza_yok" || s.hata.kod == "yas_dogrulama") benYenile()
                    }
                }
            } finally {
                durum.update { it.copy(paylasiyor = it.paylasiyor - mesajId) }
            }
        }
    }

    /** "Hep paylaş": rıza penceresi açılmadan önce çağrılır; pencerede "Devam et" ile izin açılırsa bu cevap gönderilir. */
    fun paylasimiBekle(mesajId: Long, puan: Int?) {
        bekleyenPaylasim = durum.value.arsiv.aktif?.let { Triple(it, mesajId, puan) }
    }

    /** Pencere kapandı ([izinAcik] = "Devam et" ile değerlendirme izni verildi). Kapatılırsa hiçbir şey gönderilmez. */
    fun bekleyenPaylasimiBitir(izinAcik: Boolean) {
        val b = bekleyenPaylasim ?: return
        bekleyenPaylasim = null
        if (izinAcik) paylasimYap(b.first, b.second, b.third, false)
    }

    /** "Paylaşımı geri al": sunucu kaydı silinir, mesajdan paylasimId ve puan kalkar. */
    fun paylasimiGeriAl(mesajId: Long) {
        val sohbetId = durum.value.arsiv.aktif ?: return
        val kayit = sohbetDurumu(sohbetId).mesajlar.find { it.id == mesajId }?.paylasimId ?: return
        viewModelScope.launch(oturumIsi) {
            when (val s = istemci.paylasimSil(kayit)) {
                is Sonuc.Basarili -> {
                    mesajPaylasimiYaz(sohbetId, mesajId, null, null)
                    benYenile()
                }
                is Sonuc.Basarisiz -> paylasimHatasi(s.hata)
            }
        }
    }

    /** Paylaştıkların ekranında silinen kayıtlar (istemci kimlikleri; null = hepsi) sohbetlerde de "paylaşılmadı" olur. */
    fun paylasimlariYereldenKaldir(istemciIdler: Set<String>?) {
        durum.update { it.copy(arsiv = it.arsiv.paylasimlariTemizle(istemciIdler)) }
        kaydet()
    }

    // Sohbet yakalanan kimlikle bulunur (kullanıcı bu sürede başka sohbete geçmiş olabilir); sıralama için güncelleme zamanı korunur.
    private fun mesajPaylasimiYaz(sohbetId: String, mesajId: Long, puan: Int?, paylasimId: Long?) {
        durum.update { d ->
            val zaman = d.arsiv.sohbetler.find { it.id == sohbetId }?.guncelleme ?: 0L
            d.copy(arsiv = d.arsiv.durumuGuncelle(sohbetId, zaman) { it.paylasimYaz(mesajId, puan, paylasimId) })
        }
        kaydet()
    }

    private fun paylasimHatasi(h: Hata) {
        if (tepki(h.kod) == HataTepkisi.GIRISE_DON) {
            kaan.ben.value = null
            durum.update { it.copy(giris = false) }
        } else {
            durum.update { it.copy(not = h) }
        }
    }

    private fun kaydet() {
        if (!yuklendi) return
        kayitKuyrugu.trySend(durum.value.arsiv)
    }

    private fun sohbetDurumu(id: String): SohbetDurumu = durum.value.arsiv.sohbetler.find { it.id == id }?.durum ?: SohbetDurumu()

    private fun SohbetArsivi.uretileniDurdur(): SohbetArsivi =
        uretilenSohbet?.let { id -> durumuGuncelle(id, System.currentTimeMillis()) { it.durdur() } } ?: this

    private fun akisBaslat() {
        val sesle = durum.value.sohbet.mesajlar.lastOrNull()?.sesle == true
        val id = uretilenSohbet ?: return
        bolucu = if (okunmali(kaan.ayarDeposu.degerler.value.otomatikOkuma, sesle)) CumleBolucu() else null
        val cevapAyari = kaan.ayarDeposu.degerler.value.cevap
        val kaynakGorunur = durum.value.model?.kaynakAnahtariGorunur() == true
        durum.update {
            it.copy(arsiv = it.arsiv.durumuGuncelle(id, System.currentTimeMillis()) { s -> s.istegiIsaretle(cevapAyari, kaynakGorunur && cevapAyari.kaynakli) })
        }
        val istek = istekKur(sohbetDurumu(id).istekMesajlari(), cevapAyari, kaynakGorunur)
        sirada = false
        uretim = viewModelScope.launch {
            try {
                istemci.sohbet(istek).collect { olayIsle(it) }
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) { // arayüz sözleşmesine göre hata olay olarak gelir; yine de akış çökmesin
                olayIsle(AkisOlayi.HataOlayi(KOPMA_HATASI))
            }
            // Bitti/hata gelmeden akış kapandıysa kopma say.
            if (sohbetDurumu(id).uretiyor) olayIsle(AkisOlayi.HataOlayi(KOPMA_HATASI))
            geriSayimBaslat(id)
            kaydet()
            // Kuyruk işleri üretimin parçası olmasın: üretim biter bitmez yeni gönderim kabul edilir.
            viewModelScope.launch(oturumIsi) {
                benYenile()
                modelYukle()
            }
        }
    }

    private fun geriSayimiIptal() {
        geriSayimIsi?.cancel()
        geriSayimIsi = null
        if (durum.value.geriSayim != null) durum.update { it.copy(geriSayim = null) }
    }

    /** `mesgul`/`hazir_degil` ile bitmiş cevabı mesaj başına bir kez, 4 sn sonra aynı soruyla kendiliğinden yeniden dener. */
    private fun geriSayimBaslat(sohbetId: String) {
        val m = sohbetDurumu(sohbetId).mesajlar.lastOrNull() ?: return
        val anahtar = sohbetId to m.id
        if (!otomatikYenidenDenenir(m, sirada) || anahtar in denenenler) return
        denenenler.add(anahtar)
        durum.update { it.copy(geriSayim = GeriSayim(sohbetId, m.id, m.hata?.kod.orEmpty())) }
        geriSayimIsi = viewModelScope.launch {
            delay(YENIDEN_DENEME_BEKLEME_MS)
            // Bu sürede kullanıcı bir şey yaptıysa iptal edilmiş olurdu; yine de mesaj hâlâ aynı hatalı mesaj mı diye bakılır.
            val yeni = sohbetDurumu(sohbetId).ayniMesajiYenile(m.id)
            if (yeni == null || durum.value.giris != true) {
                durum.update { it.copy(geriSayim = null) }
                return@launch
            }
            uretilenSohbet = sohbetId
            durum.update { it.copy(arsiv = it.arsiv.durumuGuncelle(sohbetId, System.currentTimeMillis()) { yeni }, geriSayim = null) }
            kaydet()
            akisBaslat()
        }
    }

    private fun olayIsle(o: AkisOlayi) {
        val id = uretilenSohbet ?: return
        val uretiyordu = sohbetDurumu(id).uretiyor // durdurulmuş akıştan geç gelen parça okunmasın
        if (uretiyordu && o is AkisOlayi.Sira && o.n > 0) sirada = true
        durum.update { it.copy(arsiv = it.arsiv.durumuGuncelle(id, System.currentTimeMillis()) { s -> s.olay(o) }) }
        if (uretiyordu) when (o) {
            is AkisOlayi.Parca -> bolucu?.ekle(o.metin)?.forEach(okuyucu::sirayaEkle)
            is AkisOlayi.Bitti -> {
                bolucu?.bitir()?.let(okuyucu::sirayaEkle)
                bolucu = null
                // Rıza onaylı ve değerlendirme açıksa biten cevap kendiliğinden paylaşılır (puan yok).
                if (otomatikPaylasim(kaan.ben.value)) sohbetDurumu(id).mesajlar.lastOrNull()?.let { paylasimYap(id, it.id, null, false) }
            }
            is AkisOlayi.HataOlayi -> bolucu = null
            else -> Unit
        }
        if (o !is AkisOlayi.HataOlayi) return
        when (tepki(o.hata.kod)) {
            HataTepkisi.GIRISE_DON -> {
                kaan.ben.value = null
                durum.update { it.copy(giris = false) }
            }
            // Akış hatası son asistan mesajına zaten yazıldı; `not` ikinci kez göstermesin.
            HataTepkisi.KOTA -> durum.update { it.copy(hak = it.hak?.copy(tokenKalan = 0)) }
            else -> Unit
        }
    }

    private companion object {
        const val SAGLIK_ARALIGI_MS = 10_000L
        const val YENIDEN_DENEME_BEKLEME_MS = 4_000L
        const val SES_HATA_SURESI_MS = 2_000L
        const val SES_HAZIRLIK_SURESI_MS = 8_000L
    }
}
