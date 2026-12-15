// Yönetim paneli durumu: tüm sekmeler yalnız bellekte tutulur (kalıcı depo yok); sayfa yığından çıkınca temizlenir.
package tr.com.tiyatrotist.kaan.yonetim

import android.app.Application
import android.net.Uri
import android.provider.DocumentsContract
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import tr.com.tiyatrotist.kaan.KaanUygulamasi
import tr.com.tiyatrotist.kaan.mantik.Hata
import tr.com.tiyatrotist.kaan.mantik.Sonuc
import tr.com.tiyatrotist.kaan.mantik.yonetim.Basvuru
import tr.com.tiyatrotist.kaan.mantik.yonetim.BasvurularYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.DAVET_HAK_MESAJI
import tr.com.tiyatrotist.kaan.mantik.yonetim.DAVET_KULLANIM_MESAJI
import tr.com.tiyatrotist.kaan.mantik.yonetim.DavetIstegi
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeIstegi
import tr.com.tiyatrotist.kaan.mantik.yonetim.DegerlendirmeKaydi
import tr.com.tiyatrotist.kaan.mantik.yonetim.HATA_ETIKETLERI
import tr.com.tiyatrotist.kaan.mantik.yonetim.KONTENJAN_MESAJI
import tr.com.tiyatrotist.kaan.mantik.yonetim.KULLANICI_HAK_MESAJI
import tr.com.tiyatrotist.kaan.mantik.yonetim.KullaniciDegisikligi
import tr.com.tiyatrotist.kaan.mantik.yonetim.KullanicilarYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.ListeSecenekleri
import tr.com.tiyatrotist.kaan.mantik.yonetim.OlcumYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.OzetYaniti
import tr.com.tiyatrotist.kaan.mantik.yonetim.VARSAYILAN_HAK_MESAJI
import tr.com.tiyatrotist.kaan.mantik.yonetim.YonetimKullanici
import tr.com.tiyatrotist.kaan.mantik.yonetim.degerlendirmeDenetle
import tr.com.tiyatrotist.kaan.mantik.yonetim.kaydedildiktenSonra
import tr.com.tiyatrotist.kaan.mantik.yonetim.kontenjanDegeri
import tr.com.tiyatrotist.kaan.mantik.yonetim.sayiAlani
import tr.com.tiyatrotist.kaan.mantik.yonetim.topluOzeti

/** Erişim engeli: sitenin mesajı ve geri dönüş düğmesinin yazısı. */
data class Engel(val metin: String, val dugme: String)

data class DegerlendirDurumu(
    val durum: String = "yeni", // "yeni" | "degerlendirildi" | "atlandi" | "hepsi"
    val surum: String = "", // boş = Hepsi
    val tur: String = "",
    val kayitlar: List<DegerlendirmeKaydi> = emptyList(),
    val toplam: Int = 0,
    val secenekler: ListeSecenekleri = ListeSecenekleri(),
    val yukleniyor: Boolean = false,
    val dahaYukleniyor: Boolean = false,
    val hata: String? = null,
    val dahaHatasi: String? = null,
    val secili: Long? = null,
    val ayrintiAcik: Boolean = false, // dar ekranda ayrıntı listenin yerini alır
    val kaydediyor: Boolean = false,
    val formHatasi: String? = null,
    val kaydirma: Int = 0, // kayıttan sonra yeni seçili satıra kaydırma isteği sayacı
) {
    val seciliKayit: DegerlendirmeKaydi? get() = kayitlar.find { it.id == secili }
}

/**
 * Kullanıcılar sekmesi. [kodlar] yeni davet kodlarıdır: yalnız bellekte, sekmeden/ekrandan çıkınca silinir; hiçbir yere yazılmaz.
 * [formSayaci] davet formunu başarıdan sonra sıfırlatır.
 */
data class KullanicilarDurumu(
    val veri: KullanicilarYaniti? = null,
    val yukleniyor: Boolean = false,
    val hata: String? = null,
    val islemde: Boolean = false,
    val kodlar: List<String> = emptyList(),
    val formSayaci: Int = 0,
)

/** Sürümler sekmesi: [olcum] yoksa (olcumler hatası yutulur) yalnız puan özeti gösterilir. CSV baytları hiçbir durumda tutulmaz. */
data class SurumlerDurumu(
    val ozet: OzetYaniti? = null,
    val olcum: OlcumYaniti? = null,
    val yukleniyor: Boolean = false,
    val hata: String? = null,
    val csvIsliyor: Boolean = false,
)

/** Toplu onay ilerlemesi: [sira]. kişi işleniyor, toplam [toplam]. */
data class TopluIlerleme(val sira: Int, val toplam: Int)

/**
 * Başvurular sekmesi. [secili] yalnız "bekliyor" başvuru kimlikleri (bellek); [toplu] doluysa toplu onay sürüyor,
 * [topluSonuc] son toplu onayın özet metni (sekmede kalıcı gösterilir).
 */
data class BasvurularDurumu(
    val veri: BasvurularYaniti? = null,
    val yukleniyor: Boolean = false,
    val hata: String? = null,
    val islemde: Boolean = false,
    val secili: Set<String> = emptySet(),
    val toplu: TopluIlerleme? = null,
    val topluSonuc: String? = null,
)

/** Tek seferlik ileti (Snackbar); [id] aynı metnin yeniden gösterilmesini sağlar. */
data class Ileti(val id: Int, val metin: String)

data class YonetimDurumu(
    val sekme: Int = 0,
    val engel: Engel? = null,
    val degerlendir: DegerlendirDurumu = DegerlendirDurumu(),
    val kullanicilar: KullanicilarDurumu = KullanicilarDurumu(),
    val surumler: SurumlerDurumu = SurumlerDurumu(),
    val basvurular: BasvurularDurumu = BasvurularDurumu(),
    val ileti: Ileti? = null,
)

/** Puanlama formu; kayıttan önceden doldurulur. Boş metin/seçim "yok" demektir. */
data class DegerlendirmeFormu(
    val kayitId: Long,
    val dogruluk: Int? = null,
    val dogallik: Int? = null,
    val etiketler: Set<String> = emptySet(),
    val ideal: String = "",
    val notu: String = "",
    val senaryo: String = "",
    val senaryoNotu: String = "",
) {
    companion object {
        fun kayittan(k: DegerlendirmeKaydi) = DegerlendirmeFormu(
            kayitId = k.id, dogruluk = k.dogruluk, dogallik = k.dogallik, etiketler = k.hataEtiketleri.toSet(),
            ideal = k.idealCevap.orEmpty(), notu = k.notu.orEmpty(), senaryo = k.senaryoKategori.orEmpty(), senaryoNotu = k.senaryoNotu.orEmpty(),
        )
    }
}

const val IDEAL_EN_COK = 4000
const val NOT_EN_COK = 1000
const val SENARYO_NOTU_EN_COK = 300
private const val SAYFA_BOYU = 30

class YonetimViewModel(uyg: Application) : AndroidViewModel(uyg) {
    private val kaan = uyg as KaanUygulamasi
    private val istemci get() = kaan.istemci.yonetim // sahte sunucu değişince yenisi kurulur; önbelleğe alınmaz

    private val _durum = MutableStateFlow(ilkDurum())
    val durum: StateFlow<YonetimDurumu> = _durum.asStateFlow()

    /** Seçili kaydın formu; metin alanları eşzamanlı yazılsın diye Compose durumu. */
    var form by mutableStateOf<DegerlendirmeFormu?>(null)
        private set

    private var baslandi = false
    private var listeIsi: Job? = null
    private var kaydetIsi: Job? = null
    private var kullanicilarIsi: Job? = null
    private var islemIsi: Job? = null
    private var surumlerIsi: Job? = null
    private var csvIsi: Job? = null
    private var basvurularIsi: Job? = null
    private var basvuruIsi: Job? = null
    private var topluIsi: Job? = null
    private var iletiSayaci = 0

    // Çıkışta/401'de kaan.ben null olur; bu yüzden rol burada değil, her açılışta baslat()'ta denetlenir.
    private fun ilkDurum() = YonetimDurumu()

    private fun degerlendirGuncelle(f: DegerlendirDurumu.() -> DegerlendirDurumu) = _durum.update { it.copy(degerlendir = it.degerlendir.f()) }

    /** Sayfa her açılışta: rol sitenin erisimDenetle'si gibi denetlenir (asıl yetkiyi sunucu verir), sonra liste bir kez yüklenir. */
    fun baslat() {
        if (kaan.ben.value?.kullanici?.rol != "yonetici") {
            _durum.update { it.copy(engel = YETKI_YOK) }
            return
        }
        if (baslandi) return
        baslandi = true
        listeYukle(ekle = false)
    }

    /** Sekme değişince bellekteki davet kodları silinir; Kullanıcılar açılınca liste yüklenir (varsa sessizce tazelenir). */
    fun sekmeSec(i: Int) {
        if (i == _durum.value.sekme) return
        _durum.update { it.copy(sekme = i, kullanicilar = it.kullanicilar.copy(kodlar = emptyList())) }
        if (i == 1) kullanicilarYukle(sessiz = true)
        if (i == 2) surumlerYukle(sessiz = true)
        if (i == 3) basvurularYukle(sessiz = true)
    }

    /** Sayfa yığından çıkınca ya da VM ölünce: bellekteki her şey atılır. */
    fun temizle() {
        listeIsi?.cancel()
        kaydetIsi?.cancel()
        kullanicilarIsi?.cancel()
        islemIsi?.cancel()
        surumlerIsi?.cancel()
        csvIsi?.cancel()
        basvurularIsi?.cancel()
        basvuruIsi?.cancel()
        topluIsi?.cancel() // sürüyorsa toplu onay yarıda kesilir; gönderilenler sunucuda kalır
        baslandi = false
        form = null
        _durum.value = ilkDurum()
    }

    override fun onCleared() {
        temizle()
    }

    /** Yetki hataları sayfayı engeller; mesaj döner. */
    private fun hataIsle(h: Hata): String {
        when (h.kod) {
            "yetki_yok" -> _durum.update { it.copy(engel = YETKI_YOK) }
            "giris_gerekli" -> _durum.update { it.copy(engel = Engel("Önce davet koduyla giriş yapmalısın.", "Kaan’a git")) }
        }
        return h.mesaj
    }

    // ------------------------------------------------------------ Değerlendir

    fun durumSec(d: String) {
        if (d == _durum.value.degerlendir.durum) return
        degerlendirGuncelle { copy(durum = d) }
        listeYukle(ekle = false)
    }

    fun surumSec(s: String) {
        degerlendirGuncelle { copy(surum = s) }
        listeYukle(ekle = false)
    }

    fun turSec(t: String) {
        degerlendirGuncelle { copy(tur = t) }
        listeYukle(ekle = false)
    }

    fun yenile() = listeYukle(ekle = false)

    fun dahaYukle() = listeYukle(ekle = true)

    private fun listeYukle(ekle: Boolean) {
        val d = _durum.value.degerlendir
        if (ekle && (d.yukleniyor || d.dahaYukleniyor || d.kayitlar.isEmpty())) return
        listeIsi?.cancel() // süzgeç değişince yarım kalan istek sonucu yeni listenin üstüne yazılmasın
        degerlendirGuncelle {
            if (ekle) copy(dahaYukleniyor = true, dahaHatasi = null)
            else copy(yukleniyor = true, dahaYukleniyor = false, hata = null, dahaHatasi = null)
        }
        listeIsi = viewModelScope.launch {
            val once = if (ekle) d.kayitlar.last().id else null
            when (val s = istemci.liste(d.durum, d.surum.ifEmpty { null }, d.tur.ifEmpty { null }, once, SAYFA_BOYU)) {
                is Sonuc.Basarili -> {
                    val y = s.deger
                    if (ekle) {
                        val mevcut = d.kayitlar.map { it.id }.toSet()
                        degerlendirGuncelle { copy(kayitlar = kayitlar + y.kayitlar.filter { it.id !in mevcut }, toplam = y.toplam, secenekler = y.secenekler, dahaYukleniyor = false) }
                    } else {
                        // Sürüm/tür seçeneği artık yoksa süzgeç "Hepsi"ye düşmez; sunucu zaten boş döner.
                        degerlendirGuncelle { copy(kayitlar = y.kayitlar, toplam = y.toplam, secenekler = y.secenekler, yukleniyor = false) }
                        seciliYap(y.kayitlar.firstOrNull()?.id, ac = false)
                    }
                }
                is Sonuc.Basarisiz -> {
                    val m = hataIsle(s.hata)
                    if (ekle) degerlendirGuncelle { copy(dahaYukleniyor = false, dahaHatasi = m) }
                    else {
                        degerlendirGuncelle { copy(kayitlar = emptyList(), toplam = 0, yukleniyor = false, hata = m) }
                        seciliYap(null, ac = false)
                    }
                }
            }
        }
    }

    /** Kaydı seçer, formu kayıttan doldurur; [ac] dar ekranda ayrıntıyı açar. */
    private fun seciliYap(id: Long?, ac: Boolean) {
        val k = _durum.value.degerlendir.kayitlar.find { it.id == id }
        degerlendirGuncelle { copy(secili = k?.id, ayrintiAcik = ac && k != null, formHatasi = null) }
        form = k?.let(DegerlendirmeFormu::kayittan)
    }

    fun kayitSec(id: Long) = seciliYap(id, ac = true)

    fun ayrintiKapat() = degerlendirGuncelle { copy(ayrintiAcik = false) }

    /** Dönüşüm VM içinde güncel forma uygulanır; eski bir kopya üzerinden yazma kaybı olmaz. */
    fun formDegistir(donustur: (DegerlendirmeFormu) -> DegerlendirmeFormu) {
        form = form?.let(donustur)
        if (_durum.value.degerlendir.formHatasi != null) degerlendirGuncelle { copy(formHatasi = null) }
    }

    /** Hata etiketi seçenekleri: sunucudan gelen, yoksa sitenin varsayılan listesi. */
    fun etiketSecenekleri(): List<String> = _durum.value.degerlendir.secenekler.etiketler.ifEmpty { HATA_ETIKETLERI.keys.toList() }

    fun kaydet(yeniDurum: String) {
        val d = _durum.value.degerlendir
        val k = d.seciliKayit ?: return
        val f = form?.takeIf { it.kayitId == k.id } ?: return
        if (d.kaydediyor) return
        val etiketler = etiketSecenekleri().filter { it in f.etiketler }
        val istek = DegerlendirmeIstegi(
            durum = yeniDurum, dogruluk = f.dogruluk, dogallik = f.dogallik, hataEtiketleri = etiketler,
            idealCevap = f.ideal, notu = f.notu, senaryoKategori = f.senaryo,
            senaryoNotu = if (f.senaryo.isEmpty()) null else f.senaryoNotu, // gizli not sunucuya gitmesin
        )
        degerlendirmeDenetle(istek)?.let { m -> degerlendirGuncelle { copy(formHatasi = m) }; return }
        degerlendirGuncelle { copy(kaydediyor = true, formHatasi = null) }
        kaydetIsi = viewModelScope.launch {
            when (val s = istemci.degerlendir(k.id, istek)) {
                is Sonuc.Basarili -> kaydedildi(k.id, s.deger)
                is Sonuc.Basarisiz -> {
                    val m = hataIsle(s.hata)
                    // Kullanıcı bu arada başka kayda geçtiyse hata onun formunda görünmesin.
                    degerlendirGuncelle { copy(kaydediyor = false, formHatasi = if (secili == k.id) m else formHatasi) }
                }
            }
        }
    }

    private fun kaydedildi(id: Long, guncel: DegerlendirmeKaydi) {
        val d = _durum.value.degerlendir
        val i = d.kayitlar.indexOfFirst { it.id == id }
        val (yeni, sira) = kaydedildiktenSonra(d.kayitlar, i, guncel, d.durum)
        val cikti = yeni.size < d.kayitlar.size
        degerlendirGuncelle { copy(kayitlar = yeni, toplam = if (cikti) maxOf(0, toplam - 1) else toplam, kaydediyor = false) }
        // Kullanıcı bu arada başka kayıt seçtiyse seçimine dokunulmaz.
        if (d.secili == id) {
            seciliYap(sira?.let { yeni[it].id }, ac = sira != null)
            if (sira != null) degerlendirGuncelle { copy(kaydirma = kaydirma + 1) }
        }
        // Süzgeçte kayıt kalmadı ama sunucuda daha var: sıradaki sayfayı getir.
        if (yeni.isEmpty() && _durum.value.degerlendir.toplam > 0) listeYukle(ekle = false)
    }

    // ------------------------------------------------------------ Kullanıcılar

    private fun kullGuncelle(f: KullanicilarDurumu.() -> KullanicilarDurumu) = _durum.update { it.copy(kullanicilar = it.kullanicilar.f()) }

    private fun ileti(metin: String) = _durum.update { it.copy(ileti = Ileti(++iletiSayaci, metin)) }

    fun iletiTuketildi(id: Int) = _durum.update { if (it.ileti?.id == id) it.copy(ileti = null) else it }

    /** [sessiz]: eldeki liste ekranda kalır, hata yalnız iletiyle bildirilir. */
    fun kullanicilarYukle(sessiz: Boolean = false) {
        kullanicilarIsi?.cancel()
        kullGuncelle { copy(yukleniyor = !sessiz || veri == null, hata = null) }
        kullanicilarIsi = viewModelScope.launch {
            when (val s = istemci.kullanicilar()) {
                is Sonuc.Basarili -> kullGuncelle { copy(veri = s.deger, yukleniyor = false) }
                is Sonuc.Basarisiz -> {
                    val m = hataIsle(s.hata)
                    if (_durum.value.kullanicilar.veri != null) { ileti(m); kullGuncelle { copy(yukleniyor = false) } }
                    else kullGuncelle { copy(yukleniyor = false, hata = m) }
                }
            }
        }
    }

    /**
     * Değiştirici çağrı (tüm sekmeler): başarıda sitenin iletisi + liste tazelenir; hatada sunucu mesajı, [yenileKodlari]'ndan biriyse liste tazelenir.
     * Önceki işlem sürüyorsa ([mesgul]) yeni işlem başlamaz.
     */
    private fun islemYap(
        mesgul: Boolean, ayarla: (Boolean) -> Unit, yenile: () -> Unit, basari: String,
        yenileKodlari: Set<String> = setOf("bulunamadi"), cagri: suspend () -> Sonuc<Unit>,
    ): Job? {
        if (mesgul) { ileti(MESGUL); return null }
        ayarla(true)
        return viewModelScope.launch {
            when (val s = cagri()) {
                is Sonuc.Basarili -> { ileti(basari); ayarla(false); yenile() }
                is Sonuc.Basarisiz -> {
                    ileti(hataIsle(s.hata))
                    ayarla(false)
                    if (s.hata.kod in yenileKodlari) yenile()
                }
            }
        }
    }

    private fun islem(basari: String, cagri: suspend () -> Sonuc<Unit>) {
        islemYap(_durum.value.kullanicilar.islemde, { kullGuncelle { copy(islemde = it) } }, { kullanicilarYukle(sessiz = true) }, basari, cagri = cagri)
            ?.let { islemIsi = it }
    }

    private fun YonetimKullanici.gorunenAd() = ad?.takeIf { it.isNotEmpty() } ?: "Kullanıcı"

    /** [metin] boşsa özel hak silinir (varsayılana döner). */
    fun kullaniciHak(k: YonetimKullanici, metin: String) {
        val (v, gecerli) = sayiAlani(metin, 0)
        if (!gecerli) return ileti(KULLANICI_HAK_MESAJI)
        islem("${k.gorunenAd()}: günlük hak güncellendi.") { istemci.kullaniciDegistir(k.id, KullaniciDegisikligi.hak(v)) }
    }

    fun kullaniciDurum(k: YonetimKullanici) {
        val askiya = k.durum == "etkin"
        islem(if (askiya) "Askıya alındı; oturumu kapatıldı." else "Etkinleştirildi.") {
            istemci.kullaniciDegistir(k.id, KullaniciDegisikligi.durum(if (askiya) "askida" else "etkin"))
        }
    }

    fun kullaniciRol(k: YonetimKullanici) =
        islem("Rol değişti.") { istemci.kullaniciDegistir(k.id, KullaniciDegisikligi.rol(if (k.rol == "yonetici") "kullanici" else "yonetici")) }

    fun kullaniciSil(k: YonetimKullanici) = islem("Hesap ve paylaştıkları silindi.") { istemci.kullaniciSil(k.id) }

    fun davetIptal(kodOzet: String) = islem("Davet iptal edildi.") { istemci.davetIptal(kodOzet) }

    fun varsayilanHak(metin: String) {
        val (v, gecerli) = sayiAlani(metin, 100)
        if (!gecerli || v == null) return ileti(VARSAYILAN_HAK_MESAJI)
        islem("Varsayılan hak güncellendi.") { istemci.varsayilanHak(v) }
    }

    /** Davet formu; kod yalnız [KullanicilarDurumu.kodlar]'da (bellek) tutulur. */
    fun davetOlustur(kullanim: String, hak: String, notu: String, yonetici: Boolean) {
        val (adet, adetGecerli) = sayiAlani(kullanim, 1, 20)
        if (!adetGecerli || adet == null) return ileti(DAVET_KULLANIM_MESAJI)
        val (token, tokenGecerli) = sayiAlani(hak, 1)
        if (!tokenGecerli) return ileti(DAVET_HAK_MESAJI)
        if (_durum.value.kullanicilar.islemde) return ileti(MESGUL)
        kullGuncelle { copy(islemde = true) }
        islemIsi = viewModelScope.launch {
            val istek = DavetIstegi(adet = 1, kullanim = adet, tokenGunluk = token, notu = notu.trim().ifEmpty { null }, yonetici = yonetici)
            when (val s = istemci.davetOlustur(istek)) {
                is Sonuc.Basarili -> {
                    // Kod yalnız hâlâ Kullanıcılar sekmesindeyken gösterilir; değilse iletiye ASLA konmaz.
                    if (_durum.value.sekme == 1) kullGuncelle { copy(islemde = false, kodlar = s.deger, formSayaci = formSayaci + 1) }
                    else {
                        kullGuncelle { copy(islemde = false, formSayaci = formSayaci + 1) }
                        ileti("Davet oluşturuldu ama sekmeden çıkıldığı için kod gösterilemedi; listeden iptal edip yenisini oluştur.")
                    }
                    kullanicilarYukle(sessiz = true)
                }
                is Sonuc.Basarisiz -> { ileti(hataIsle(s.hata)); kullGuncelle { copy(islemde = false) } }
            }
        }
    }

    // ------------------------------------------------------------ Sürümler

    private fun surumGuncelle(f: SurumlerDurumu.() -> SurumlerDurumu) = _durum.update { it.copy(surumler = it.surumler.f()) }

    /** Özet ve ölçümler paralel; ölçümler hata verirse yutulur (site gibi), özet hatası sekmeyi hataya düşürür. */
    fun surumlerYukle(sessiz: Boolean = false) {
        surumlerIsi?.cancel()
        surumGuncelle { copy(yukleniyor = !sessiz || ozet == null, hata = null) }
        surumlerIsi = viewModelScope.launch {
            val (ozetS, olcumS) = coroutineScope {
                val o = async { istemci.ozet() }
                val m = async { istemci.olcumler() }
                o.await() to m.await()
            }
            when (ozetS) {
                is Sonuc.Basarili -> surumGuncelle { copy(ozet = ozetS.deger, olcum = (olcumS as? Sonuc.Basarili)?.deger, yukleniyor = false) }
                is Sonuc.Basarisiz -> {
                    val m = hataIsle(ozetS.hata)
                    if (_durum.value.surumler.ozet != null) { ileti(m); surumGuncelle { copy(yukleniyor = false) } }
                    else surumGuncelle { copy(yukleniyor = false, hata = m) }
                }
            }
        }
    }

    /**
     * Kullanıcı yeri seçtikten SONRA CSV indirilir ve doğrudan yazılır; baytlar yalnız bu işlev boyunca bellekte kalır.
     * [hedef] null ise seçici iptal edilmiştir. İndirme/yazma başarısızsa boş kalan dosya silinmeye çalışılır.
     */
    fun csvKaydet(hedef: Uri?) {
        if (hedef == null) return
        if (_durum.value.surumler.csvIsliyor) return ileti(MESGUL)
        surumGuncelle { copy(csvIsliyor = true) }
        csvIsi = viewModelScope.launch {
            val sonuc = istemci.senaryoCsv()
            val mesaj = when (sonuc) {
                is Sonuc.Basarili -> if (dosyayaYaz(hedef, sonuc.deger)) "Kaydedildi." else "Kaydedilemedi."
                is Sonuc.Basarisiz -> hataIsle(sonuc.hata).ifEmpty { "Kaydedilemedi." }
            }
            if (mesaj != "Kaydedildi.") withContext(Dispatchers.IO) {
                runCatching { DocumentsContract.deleteDocument(getApplication<Application>().contentResolver, hedef) }
            }
            surumGuncelle { copy(csvIsliyor = false) }
            ileti(mesaj)
        }
    }

    private suspend fun dosyayaYaz(hedef: Uri, bayt: ByteArray): Boolean = withContext(Dispatchers.IO) {
        runCatching { getApplication<Application>().contentResolver.openOutputStream(hedef, "wt")?.use { it.write(bayt) } != null }.getOrDefault(false)
    }

    // ------------------------------------------------------------ Başvurular

    private fun basvGuncelle(f: BasvurularDurumu.() -> BasvurularDurumu) = _durum.update { it.copy(basvurular = it.basvurular.f()) }

    private fun Basvuru.kim() = ad?.takeIf { it.isNotEmpty() } ?: eposta

    private fun <T> Sonuc<T>.birim(): Sonuc<Unit> = when (this) {
        is Sonuc.Basarili -> Sonuc.Basarili(Unit)
        is Sonuc.Basarisiz -> this
    }

    /** [sessiz]: eldeki liste ekranda kalır, hata yalnız iletiyle bildirilir. Seçim, hâlâ bekleyen kimliklere daraltılır. */
    fun basvurularYukle(sessiz: Boolean = false) {
        basvurularIsi?.cancel()
        basvGuncelle { copy(yukleniyor = !sessiz || veri == null, hata = null) }
        basvurularIsi = viewModelScope.launch {
            when (val s = istemci.basvurular()) {
                is Sonuc.Basarili -> {
                    val bekleyen = s.deger.basvurular.filter { it.durum == "bekliyor" }.map { it.id }.toSet()
                    basvGuncelle { copy(veri = s.deger, yukleniyor = false, secili = secili intersect bekleyen) }
                }
                is Sonuc.Basarisiz -> {
                    val m = hataIsle(s.hata)
                    if (_durum.value.basvurular.veri != null) { ileti(m); basvGuncelle { copy(yukleniyor = false) } }
                    else basvGuncelle { copy(yukleniyor = false, hata = m) }
                }
            }
        }
    }

    private fun basvIslem(basari: String, cagri: suspend () -> Sonuc<Unit>) {
        islemYap(
            _durum.value.basvurular.islemde, { basvGuncelle { copy(islemde = it) } }, { basvurularYukle(sessiz = true) }, basari,
            yenileKodlari = setOf("bulunamadi", "gecersiz_durum", "kontenjan_dolu"), cagri = cagri,
        )?.let { basvuruIsi = it }
    }

    /** Onay penceresinden sonra çağrılır: davet kodu e-postayla gider. */
    fun basvuruOnayla(b: Basvuru) =
        basvIslem("${b.kim()}: davet kodu e-postayla gönderildi.") { istemci.basvuruKarar(b.id, "onayla", false).birim() }

    fun basvuruReddet(b: Basvuru, bildir: Boolean) = basvIslem(
        if (bildir) "${b.kim()}: reddedildi, nazik bir posta gönderildi." else "${b.kim()}: reddedildi (posta gönderilmedi).",
    ) { istemci.basvuruKarar(b.id, "reddet", bildir).birim() }

    fun basvuruSil(b: Basvuru) = basvIslem("Başvuru silindi.") { istemci.basvuruSil(b.id) }

    fun kontenjanKaydet(metin: String) {
        val n = kontenjanDegeri(metin) ?: return ileti(KONTENJAN_MESAJI)
        basvIslem("Kontenjan güncellendi.") { istemci.kontenjan(n).birim() }
    }

    fun basvuruSec(id: String, sec: Boolean) = basvGuncelle { copy(secili = if (sec) secili + id else secili - id, topluSonuc = null) }

    /** "Bekleyenlerin tümü": listedeki tüm bekleyenleri seçer ya da seçimi temizler. */
    fun bekleyenleriSec(sec: Boolean) = basvGuncelle {
        copy(secili = if (sec) veri?.basvurular.orEmpty().filter { it.durum == "bekliyor" }.map { it.id }.toSet() else emptySet(), topluSonuc = null)
    }

    /** Onay penceresinden sonra: seçilenler sırayla onaylanır, ilk hatada durur; özet hem iletide hem sekmede kalır. */
    fun topluOnayla() {
        val d = _durum.value.basvurular
        if (d.islemde) return ileti(MESGUL)
        val sira = d.veri?.basvurular.orEmpty().filter { it.id in d.secili && it.durum == "bekliyor" }
        if (sira.isEmpty()) return
        basvGuncelle { copy(islemde = true, toplu = TopluIlerleme(1, sira.size), topluSonuc = null) }
        topluIsi = viewModelScope.launch {
            var tamam = 0
            var hata: String? = null
            for ((i, b) in sira.withIndex()) {
                basvGuncelle { copy(toplu = TopluIlerleme(i + 1, sira.size)) }
                when (val s = istemci.basvuruKarar(b.id, "onayla", false)) {
                    is Sonuc.Basarili -> { tamam++; basvGuncelle { copy(secili = secili - b.id) } }
                    is Sonuc.Basarisiz -> { hata = "${b.kim()}: ${hataIsle(s.hata).ifEmpty { "gönderilemedi" }}"; break }
                }
            }
            val ozet = topluOzeti(tamam, hata)
            basvGuncelle { copy(islemde = false, toplu = null, topluSonuc = ozet) }
            ileti(ozet)
            basvurularYukle(sessiz = true)
        }
    }

    private companion object {
        const val MESGUL = "Önceki işlem sürüyor…"
        val YETKI_YOK = Engel("Bu sayfa yalnızca yöneticiler içindir.", "Sohbete dön")
    }
}
