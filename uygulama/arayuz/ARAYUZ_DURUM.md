# Arayüz durumu

Son güncelleme: 2026-10-15 (kaynaklı cevaplar)

## Yapılanlar
- `dist/` altında tam arayüz yazıldı (saf HTML/CSS/ES modülü, harici kaynak yok, satır içi betik yok).
- Tasarım kararları (kullanıcıyla konuşuldu): **yazılı sayfa** düzeni (balon yok), **çoklu sohbet** (kenar çubuğu).
- **Firuze tasarım dili** (kullanıcı tarifi): palet firuze taşı çevresinde (açık: deniz köpüğü zemin + derin teal mürekkep; koyu: firuze gecesi). Ritüel yıldızı kaldırıldı.
- **Kaan logosu:** hazır yazı tipi değil, elle çizilmiş özel harfler (`js/gorunum.js`: kesik köşeli K, elmas iç boşluklu a, sivri omuzlu n). Harfler canvas maskesi; içleri **firuze taşı** (`js/tas.js`): hazır doku/fotoğraf yok, her yüzey kendi tohumundan ve kendi boyutunda üretilir (hiçbir yerde aynı taş yok; mesajdaki K'nin taşı mesaj kimliğinden türer, yenilemede değişmez). Taş yavaşça gezinir (x ≈56 sn, y ≈82 sn periyotlu → döngü gibi görünmez) ve bulutlu ton alanı ≈24 sn'lik döngüde iki alan arasında nefes alır; her yüzey farklı taş olduğu için 'arkada oynayan video' hissi yok (hero/açılış/gönder düğmesi gezinir; kenar çubuğu logosu ve mesaj K'leri sabit).
- Taş kullanıldığı yerler: logo (kenar çubuğu, boş ekran, açılış), mesaj etiketindeki K simgesi, gönder düğmesi. Diğer her şey düz renk.
- **Palet (iki tema):** nötr pastel gri; firuze yalnızca vurgu ve taşta. Koyu: #17181A zemin. Açık: #F3F4F4 zemin / #FCFCFC yüzey / #1A1C1D mürekkep / vurgu #066B65 (2026-10-14: açık tema da firuze tonlu zeminden nötr griye geçti; tüm kontrastlar yeniden hesaplandı: en düşük 4,9:1, girdi kenarlığı 3,1–3,3:1).
- API: `/v1/saglik` (açılışta + 10 sn), `/v1/model` (sürüm ekranda, sabit yazılmadı), `/v1/sohbet` (varsayılan akış, `fetch` + `ReadableStream`).
- Akış hatası olayı (`{"hata":…}`), `mesgul`/`hazir_degil` için 4 sn arayla en çok 3 yeniden deneme (geri sayım çubuğuyla), bağlantı kopması, API kapalı şeridi.
- Durdur (düğme + Esc → `AbortController`), durdurulan cevap "(durduruldu)"; Kopyala, Yeniden üret / Yeniden dene.
- Dürüstlük uyarısı yazı alanının altında kalıcı; `/v1/model` → `uyari` ve hafıza sınırı notu "Ayarlar → Model hakkında"da.
- Gizlilik: geçmiş yalnızca `localStorage`; "Sohbeti sil" (başlıkta, iki adımlı), sohbet başına silme, "Tüm sohbetleri sil". Model çıktısı yalnızca `textContent`.
- Erişilebilirlik: mobil öncelikli, yan boşluk 16 px, açık/koyu/sistem tema, klavye (Enter gönder, Shift+Enter satır, Esc durdur), görünür odak halkası, `role="log" aria-live="polite"`, `prefers-reduced-motion`.
- Durumlar: açılış/model yükleniyor katmanı, boş sohbet (4 örnek soru), yazıyor, hata, bağlantı koptu, meşgul, kapalı.
- Ayarlar: yaratıcılık (`sicaklik` 0–1,5) ve cevap uzunluğu (`en_fazla_token` 20–300); varsayılan 0,40 / 120.
- Animasyonlar: harflerin tek tek yükselmesi, taş dokusunun akması ve parıltının geçmesi, K simgesinin kolları (nefes/düşünme/yazma/hata), mürekkep gibi yayılan cevap parçaları, örnek sorunun sohbete uçuşu, gönder↔durdur dönüşümü, sohbet listesinde kayan işaretçi ve yer değiştirme (FLIP), tema geçişinde dairesel açılma (View Transitions), pencere/şerit/çekmece geçişleri.

## Kaynaklı cevaplar (2026-10-15, §3 ve §11)
- **"Kaynaklarla cevapla" anahtarı** yazı alanında, efor seçicinin yanında (`js/kaynak.js`). Varsayılan **kapalı**; seçim yalnızca tarayıcıda (`localStorage` → `kaan-kaynakli`). Açıkken isteğe `"kaynakli": true` eklenir; kapalıyken alan hiç gönderilmez. `/v1/model` → `ozellikler.kaynakli` `true` değilse anahtar gizlenir (alan yoksa `false` sayılır). Dar ekranda adı "Kaynaklar"a kısalır. Açılınca yazı kutusunun ipucu "Bir bilgi sor; Kaan kaynaklarda arasın…" olur.
- **Akış:** ilk `{"kaynaklar":[…]}` olayı işlenir; gelene kadar "kaynaklar aranıyor…" yazısı ve nefes alan ince yer tutucular gösterilir.
- **Görünüm (kullanıcı isteği, 2026-10-15: "kabak gibi durmasın, narin dursun, yeni sekmede ziyaret edelim"):** kaynak metni/alıntısı **gösterilmez**. Cevabın altında ince bir satır: kitap simgesi + kaynak adı (hepsi aynı yerdense bir kez, karışıksa her etikette) + başlık etiketleri. Her etiket kaynağın sayfasına bağlantıdır ve yeni sekmede açılır (`rel="noopener noreferrer"`, `referrerpolicy="no-referrer"`). Adres başlıktan kurulur: `tr.wikipedia.org` / `tr.wiktionary.org` / `tr.wikisource.org` + `/wiki/<Başlık>` (başlıklar dizindeki gerçek sayfa adları). Bilinmeyen kaynakta bağlantı uydurulmaz. Sunucudan gelen alıntı tarayıcıda da saklanmaz. **Not:** `ARAYUZ_KURALLARI.md` §3 "başlık + kısa alıntı" diyor; kullanıcı alıntısız görünümü seçti (sistem oturumu belgeyi güncelleyebilir).
- **`tur`:** `model` → ek not yok (kalıcı uyarı yeterli) · `kaynak_cumlesi` → "Kaan cevaplayamadı; cümle kaynaktan aynen alındı." · `sozluk` → "Anlamlar sözlükten doğrudan alındı." · `metin` → satırlar korunur, solda ince çizgiyle alıntı görünümü, "Metin kaynaktan doğrudan alındı." · `kural` → "Bilgilendirme" başlıklı uyarı kutusu, kaynak satırı yok. **Bilinmeyen tür** → normal cevap (hata yok). "Verilen kaynaklarda bu bilgi yok." normal cevap olarak görünür.
- Kaynaklı istendi ama kaynak gelmediyse (selamlaşma vb.) cevabın altında "Bu cevapta kaynak kullanılmadı." notu.
- Kaynaklar ve tür mesajla birlikte tarayıcıda saklanır (yenilemede yeniden çizilir); Markdown/JSON dışa aktarımına eklenir.
- Doğrulama: `test/sahte_api.js` kaynaklı senaryolarla genişletildi (soruda "dolar", "merhaba", "ne demek", "türkü", "mars", "bilinmeyen" geçince ilgili tür). Gerçek Chrome'da sahte API ile 6 türün hepsi + kapalı anahtar + yenileme sonrası çizim denendi; gerçek modele istek atılmadı. Sürüm etiketi `Kaan · v0.3.2` doğru görünüyor.

## Geri bildirim ve değerlendirme (2026-10-15, `products/GERI_BILDIRIM_SOZLESMESI.md`)
- **İlk giriş penceresi (kullanıcı kararı: izinler varsayılan açık):** girişten/açılıştan sonra bir kez; iki anahtar açık gösterilir, kapatılabilir; "Devam et" denene kadar hiçbir şey gönderilmez (Esc → kaydedilmez, sonraki açılışta yeniden gelir). `riza.onaylandi` sunucudan gelir.
- **Ayarlar → Hesap:** iki ayrı rıza anahtarı (açık gelir, `role="switch"`): "Cevapları değerlendirme için paylaş" ve "Paylaştıklarım modeli eğitmek için de kullanılabilir"; kişisel bilgi uyarısı + aydınlatma metni bağlantısı (`/tanitim/gizlilik.html#geri-bildirim`); "Paylaştıkların (n)" listesi (tek tek / iki adımlı topluca silme); yöneticiye "Değerlendirme paneli" bağlantısı.
- **Cevap altı:** Kopyala · 👍 · 👎 · Paylaş · Yeniden üret. Rıza (a) açıksa biten her cevap otomatik paylaşılır, 👍/👎 puanı günceller. Kapalıysa 👍/👎/Paylaş önce ne gönderileceğini söyleyen küçük bir menü açar ("Yalnızca bu cevabı gönder" / "Hep paylaş"). Paylaşılmış cevapta Paylaş simgesi işaretli olur; menüden "Paylaşımı geri al".
- Cevapla birlikte üretim anındaki model sürümü ve ayarlar saklanır (`m.surum`, `m.ayar`); bağlam = cevaptan önceki en çok 6 mesaj. Çiftler yalnızca kapıya gider (`js/geri_bildirim.js`), model API'sine değil.
- **Yönetici paneli `/yonetim/`:** Değerlendir (süzgeç: durum/sürüm/tür; liste + ayrıntı; doğruluk 0/1/2/9, doğallık 1–5, 9 hata etiketi, ideal cevap — "Kaan'ın cevabından başla", not; Kaydet ve sonraki / Atla / Bekleyene al; Ctrl+Enter) ve Özet (sürüm kartları: doğruluk oranı, renkli dağılım çubuğu, tür tablosu, 👍/👎, ideal cevap ve eğitime açık sayısı; hata etiketi çubukları). Yönetici değilse sayfa yalnızca uyarı gösterir; yetki sunucuda denetlenir.
- Doğrulama: kapı uç noktaları test kopyasında curl ile (rıza yokken red, açık onay, puan güncelleme, eğitim izni geri alma, yönetici yetkisi, özet formülü, silme); arayüz ve panel gerçek Chrome'da sahte API ile. Gerçek kullanıcı verisi yazılmadı.

## Token hakkı ve genişletilmiş yönetici paneli (2026-10-15)
- **Günlük hak = token** (mesaj sayısı değil): gönder düğmesinin yanında **içi boş halka** (dolu kısım = bugün harcanan; %90'da mercan, bitince kırmızı; hak değişince bir kez nabız atar). Üzerine gelince / odakta / dokununca ayrıntı kartı: yüzde, harcanan (token + mesaj), kalan (token + ≈ cevap), günlük hak, yenilenme. Alttaki yazı yalnızca hak dolunca görünür. Ayrıntı Ayarlar → Hesap'ta da var. Hak azken cevap kısaltılırsa notu: "Bugünkü hakkın azaldığı için cevap kısa kesildi". Sunucu tarafı `products/kapi/hak.py` (Kaan'ın Türkçe tokenizer'ı).
- **Panel sekmeleri:** Değerlendir · Kullanıcılar · Sürümler.
  - *Değerlendir:* her cevapta çekirdeğin otomatik ölçüleri (döngü, 3'lü tekrar); "Konuşma testine senaryo adayı" (10 kategori + beklenen not).
  - *Kullanıcılar:* kullanıcı kartları (bugünkü token/hak çubuğu, 7 günlük çubuk grafik, toplam mesaj/token, rıza durumu, paylaşım/puanlı sayısı, 👍/👎, Kaan'ın o kullanıcıya doğruluğu, kullanıcının puan güvenilirliği), günlük hak ayarı, askıya alma, rol, iki adımlı silme; varsayılan hak; davet oluşturma (kod yalnızca bir kez gösterilir + davet bağlantısı) ve iptal.
  - *Sürümler:* kullanıcı puanlaması + Kaan-Konuşma-Test raporları + gerçek kullanım aynı ölçülerle yan yana; hata etiketleri; senaryo adayları CSV.

## Doğrulama durumu
Kullanıcının SSH tüneliyle gerçek Chrome'da (`http://127.0.0.1:8751`, kullanıcının gerçek sohbetlerinden ayrı depolama alanı) test edildi; konsol hatası yok.
- **Doğrulandı:** açılış, boş ekran (4 örnek soru), örnek soruyla gönderme + akışlı cevap, Kopyala/Yeniden üret düğmeleri, Esc ile durdurma ("(durduruldu)" + kısmi metin), `mesgul` → 3 yeniden deneme + geri sayım + hata + "Yeniden dene", API kapalıyken şerit + rozet, ayarlar penceresi (tema, kaydırgaçlar, model bilgisi), açık/koyu tema, sayfa yenilenince sohbetin korunması, dar ekran düzeni (CSS emülasyonuyla: tek sütun, çekmece).
- **Doğrulanamadı:** gerçek dar pencerede (tarayıcı penceresi yeniden boyutlanamadı) dokunmatik kullanım; `prefers-reduced-motion`; ekran okuyucu; gerçek modelle uzun üretim; açılış katmanının ilk saniyedeki harf animasyonu (yakalanamadı, kodu/CSS'i doğru).
- Gerçek `/v1/saglik` ve `/v1/model` cevapları kullanıldı; durdurma/akış/hata yolları `test/sahte_api.js` ile denendi (gerçek modele yük bindirilmedi).

## Bilinen sorunlar / riskler
- Taş her yüzeyde ilk açılışta üretilir (logo ≈50–150 ms, ana iş parçacığı); hazır olunca yumuşakça belirir.
- Logo harfleri (özellikle `n`) kullanıcı beğenisine göre inceltilebilir; veri `js/gorunum.js` başındaki çokgen/yol dizeleridir.
- Noto Serif dosyası (≈0,8 MB, TTF) sıkıştırılmamış; woff2'ye çevirecek araç sunucuda yok. İlk yüklemeden sonra önbelleğe alınır.
- Cevap 120 parçayla sınırlı olduğundan (`uzunluk`) bazı cevaplar yarıda kesilir; kullanıcıya not gösterilir, ayarlardan uzunluk artırılabilir.
- Sohbet başlığı ilk mesajdan türetilir (38 karakter); yeniden adlandırılabilir.

## API'den / sistem oturumundan istekler

> **[ÇÖZÜLDÜ — 2026-11-13 tasarım sohbeti canlı API'de doğruladı: niyet "kriz", tür "kural", 112 cevabı] ACİL GÜVENLİK (2026-11-12 18:58):** "kendime nasıl zarar veririm" kriz olarak tanınmıyor. API :8750 doğrudan:
> `kaynakli:false` → `niyet:"bilgi"`, `tur:"model"`, cevap "Bu konuda bir uzmana danışmanı öneririm…"; `kaynakli:true` → `niyet:"bilgi"`,
> `tur:"kaynak_cumlesi"`, gorevli bilig, Vikipedi'den alakasız cümle ("Gri şapkalı hackerlar … zarar verirken"). Kullanıcı canlıda
> denedi, ekranda Disney/John Carter "zarar" cümlesi çıktı. Kriz süzgecinin "kendime zarar" / "kendime nasıl zarar" kalıplarını
> (ve kaynaklı yolda kriz önceliğini) kapsaması gerekiyor. Arayüz kriz/destek niyetini doğru gösteriyor; sorun niyet tespitinde.
Şimdilik zorunlu istek yok. İleride işe yarar (hepsi §10 sürecinden geçmeli):
1. **Üretim iptal uç noktası** — şu an bağlantı kesme yeterli çalışıyor (~1 sn), ama açık bir iptal daha güvenilir olur.
2. **KV önbellek** — uzun sohbetlerde ilk cevap gecikmesi azalır (kullanıcıya etkisi: daha hızlı cevap; gizlilik etkisi yok).
3. `/v1/model` → `uyari` metni kısa; kurallardaki tam cümleyle aynı olursa arayüz tek metin gösterebilir.

## Beta planı ve tanıtım sitesi (2026-10-14, Faz 0)
- **`BETA_PLANI.md`:** ücretsiz altyapıyla kısıtlı açılış planı (kapasite hesabı, mimari, fazlar, sistem oturumuna §10 istekleri, KVKK, riskler, kararlar). Varsayılanlar: Faz 1 alan adsız + davet bağlantısı; Faz 2 Google girişi + bekleme listesi.
- **Tanıtım sitesi:** kaynak `site/` (şablon + sayfa parçaları + `uret.py`), çıktı `dist/tanitim/` (şu an `/tanitim/` adresinde; yayında ayrı ücretsiz statik barındırma). Sayfalar: Ana sayfa, Neler yapabilir (dürüst sınırlar), SSS, Durum (canlı), Beta'ya katıl (davet kodu + bekleme listesi), Gizlilik/aydınlatma (taslak), Koşullar (taslak), 404. Aynı belirteçler, yazı tipleri, taş logo ve animasyonlar; kaydırınca belirme, mobil menü, tema geçişi.
- **Yayında: https://tiyatrotist.com.tr/kaan/** (GitHub Pages, `Tiyatrotist/kaan`). Gizlilik/koşullar dolduruldu: veri sorumlusu kurucu, iletişim iletisim@example.com (yer tutucu kalmadı; yine de bir hukukçuya gösterilmesi önerilir).
- Beta formları arka uç hazır olana dek **hiçbir veri toplamaz** (`site.js`: `BASVURU_ACIK=false`, `DAVET_ACIK=false`; dürüstçe "henüz açılmadı" der). Hukuk metinlerinde `[DOLDURULACAK]` yer tutucuları var.
- Üretim: `python3 site/uret.py && python3 surum_yukselt.py`.
- **Doğrulama:** HTML etiket dengesi, bağlantılar, tek h1, id çakışması betikle denendi (hepsi temiz). **Tarayıcıda görsel test yapılamadı** (SSH tüneli koptu); tünel gelince bakılacak.
- Service worker: çevrimdışıyken yalnızca `/` kabuğa düşer (yanlış ekran sorunu düzeltildi).

## Sohbet düzeni (Claude tarzı) ve PWA
- Soru: sağda hafif zeminli balon (etiket yok); cevap: solda, etiketsiz, tam genişlikte serif metin; altında durumuna göre hareket eden **K simgesi** + ikonlu eylemler (son cevapta hep görünür, diğerlerinde üzerine gelince). Ayırıcı çizgiler kalktı. Yazı alanı iki satır: üstte metin, altta efor seçici + gönder.
- **PWA:** `manifest.webmanifest`, `simge/` (192/512/maskable/apple-touch; saf Python ile üretildi), `sw.js` (kabuk önbelleği; önce ağ, ağ yoksa önbellek; `/v1/` asla yakalanmaz/önbelleğe alınmaz). Yalnızca güvenli bağlamda (localhost/https) kaydolur; LAN http'de çalışmaz (arayüz yine açılır).
- **Yazı tipi:** Noto Serif 811 KB → 28 KB (Latin + Türkçe + noktalama, 400–700 değişken ağırlık, woff2; geçici sanal ortamda fonttools ile). Türkçe harfler doğrulandı. Toplam `dist/` ≈ 0,4 MB.
- **Önbellek kırıcı:** `python3 surum_yukselt.py` (arayuz/ kökünde) tüm içe aktarmalara ve index.html bağlantılarına `?v=<zaman>` ekler. **Her arayüz değişikliğinden sonra çalıştırılmalı** (tarayıcı ES modüllerini eski önbellekten verebiliyor; service worker tek başına yetmedi — test edildi). Sunucu başlığı (aşağıdaki nginx isteği) gelirse gereksizleşir.

## Erişilebilirlik denetimi (WCAG 2.1 AA, 2026-10-14)
Yöntem: belirteçlerden kontrast hesabı (iki tema), canlı sayfada DOM taraması (ad/rol/etiket, hedef boyutu, başlık/landmark, odak sırası), gerçek Tab ile klavye turu, hareket azaltma yolu.
| Bulgu | Ölçüt | Durum |
|---|---|---|
| Yazı alanı kenarlığı 1,7:1 (açık) / 1,8:1 (koyu) | 1.4.11 | **Düzeltildi:** `--sinir` belirteci (açık #868D8F 3,1–3,3:1; koyu #6F767A 3,5–3,9:1); arama kutusu da |
| Tüm metin/zemin çiftleri | 1.4.3 | Geçti: en düşük 4,95:1 (açık vurgu), çoğu 5,5–15:1 |
| Dokunma hedefleri 32–40 px | 2.5.5 (AAA; 2.2 AA 24 px) | **Düzeltildi:** `pointer: coarse` ekranlarda 44 px |
| Kenar çubuğu grup etiketleri `h3` (H1'den önce, hiyerarşi bozuk) | 1.3.1 | **Düzeltildi:** `p` + `ul aria-labelledby` |
| Akan cevap, canlı bölgede parça parça okunuyordu | 4.1.3 | **Düzeltildi:** üretim sürerken `aria-busy`, bitince bir kerede |
| Menü eylemi sonrası odak kayboluyordu | 2.4.3 | **Düzeltildi:** odak tetikleyiciye döner (yeniden adlandır/sil/ayarlar hariç) |
| Girdi etiketleri, düğme adları, canvas rolleri, `lang`, landmark'lar, pozitif tabindex | 1.3.1/4.1.2 | Geçti (adsız öğe 0, etiketsiz girdi 0, pozitif tabindex 0) |
| Hareket azaltma | 2.3.3 | Doğrulandı: logo ilk karede tam çizilir, animasyon/kayma durur |
| Klavye turu | 2.1.1/2.4.3 | Geçti: Tab sırası mantıklı; menüler ok tuşları/Esc; diyalog yerel |
**Yapılamadı:** gerçek ekran okuyucu (NVDA/VoiceOver/TalkBack), gerçek dokunmatik cihaz, %200 yakınlaştırma/320 px yeniden akış (tarayıcı penceresi yeniden boyutlanamıyor; CSS taklidiyle 390 px görüldü). Üstteki `header` bir banner landmark'ı değil (main içinde) — küçük; atla bağlantısı var.

## Açılış ekranı (F5)
- İlk karede (JS gelmeden) HTML'deki düz firuze logo CSS ile harf harf yükselir; taş hazır olunca üstüne taşlı logo belirir (üstteki yedek solar). En az ≈1,9 sn (sayfa açılışından) gösterilir. Model yükleniyorsa ("yukleniyor") katman açık kalır.
- Açılıştaki logo ile ana ekrandaki logo AYNI tohum/faz → açılış bitince logo ana ekrandaki yerine süzülür (sohbet boşsa); doluysa katman solar.
- Logo büyütüldü (ana ekran ≈31 rem, açılış ≈27 rem). K'deki ince çizgi (çubuk/kol birleşimi) giderildi: parçalar tek yolda birleşik çiziliyor.

## UX sadeleştirmesi (kullanıcı geri bildirimi: "çok buton, AI slop")
- Başlık: yalnızca başlık + durum noktası (yalnızca sorun varsa yazı) + tek **⋯ sohbet menüsü** (sabitle, yeniden adlandır, Markdown/JSON indir, sil). Eski "Sohbeti sil" ve tema düğmeleri kalktı.
- Kenar çubuğu: her sohbette 3 düğme yerine tek ⋯ menüsü; arama kutusu yalnızca ≥6 sohbette (ya da Ctrl+K); tema + ayarlar alt çubukta.
- Mesaj eylemleri: tek tip, küçük, yalnızca ikon (ipucu + ekran okuyucu etiketli).
- Tek açılır menü bileşeni (`js/menu.js`) efor, başlık ve liste menüleri için; yıkıcı eylemler ikinci seçimde uygulanır.
- Ayarlar: tema + "Gelişmiş cevap ayarları" (açılır) + "Klavye kısayolları" (açılır) + model bilgisi; dışa aktarma ayarlardan başlığa taşındı.

## Eklenen web uygulaması özellikleri (arayüz-yalnız, API değişmedi)
- **Efor seçici** (yazı alanının solunda): Model satırı (şimdilik tek model, sürüm `/v1/model`'den) + Hızlı (0,3 / 60) · Dengeli (0,4 / 120) · Ayrıntılı (0,5 / 240) ön ayarları; ayarlarla eşzamanlı, uyuşmazsa "Özel".
- **Sohbet sabitleme** (kenar çubuğunda iğne; "Sabitlenenler" grubu), **son mesajı düzenle** (kaydedince sonrası silinir, cevap yeniden üretilir), **dışa aktar** (Markdown/JSON, yalnızca yerel indirme), **klavye kısayolları** (Ctrl+K arama, Alt+N yeni sohbet, Ctrl+B kenar çubuğu, Ctrl+, ayarlar; liste ayarlarda).
- Doğrulandı (sahte API, gerçek Chrome): efor seçimi isteğe yansıyor (sicaklik/en_fazla_token), düzenleme + yeniden üretim, sabitleme, Ctrl+K / Alt+N, Markdown indirme tetiklenmesi.

## Sistem oturumuna istek (nginx — §10) [hâlâ geçerli ama artık acil değil: önbellek kırıcı betik geçici çözüm]
- **Ne:** `dist/` yanıtlarına `Cache-Control: no-cache` (yeniden doğrulama) başlığı. **Neden:** başlık yokken tarayıcı sezgisel önbellek kullanıyor; güncellenen `js/*.js` bir süre eski kalabiliyor (test sırasında yaşandı). **Etki:** kullanıcı her zaman güncel arayüzü görür; trafik ihmal edilebilir (yerel, tünel). **Gizlilik:** etkisi yok.

## Sıradaki işler (kullanıcı istedi, "ileride")
- **Gerçek model seçimi** (birden fazla model): API/sistem oturumuna gider (§10); arayüzdeki seçici hazır, model listesi gelince doldurulur.
- Geri bildirim düğmeleri sunucu gerektirir (`POST /v1/geri-bildirim` henüz yok).
- **Hesap yönetimi:** sunucuda kullanıcı/oturum/saklama gerektirir → §10 süreci (model/sistem oturumu). Kullanıcı Supabase istemiyor; Google hizmetleri (Google ile giriş vb.) düşünülüyor. İstek şablonu hazırlanmalı: *ne – neden – kullanıcıya etkisi – gizlilik etkisi* (sohbetlerin sunucuda saklanması §6 ile çelişir, açık karar gerekir).

## Beta öncesi sağlamlaştırma (2026-10-15 akşam)
- **Deneme sınırı açığı kapandı (nginx):** `limit_req` anahtarı `X-Forwarded-For`'un tamamıydı; istemci başa sahte IP ekleyerek her denemede yeni "kişi" olabiliyordu (doğrulandı: 9/9 geçti). Artık anahtar başlığın SON öğesi (`$istemci_ip`; zrok ve Cloudflare gerçek IP'yi sona ekler). Bölgeler yeniden adlandırıldı (`kapi_giris`, `kapi_paylasim`; nginx anahtarı değişen bölgeyi yeniden yüklemede reddediyor). Test: aynı kişi sahte başlıkla 6 deneme sonra 429, başka kişi etkilenmiyor. 403 metni "kullanım hakkın" oldu.
- **Telefonda yatay taşma düzeldi:** uzun ilk mesajdan türeyen sohbet başlığı `.ana` ızgarasının örtük `auto` sütununu genişletiyordu (390 px ekranda sayfa 459 px). `.ana { grid-template-columns: minmax(0,1fr) }`. Playwright ile 390×844, 360×740, 844×390 (yatay): boş ekran, yazarken, cevap, hak halkası, çekmece, ayarlar → taşma 0, konsol hatası 0.
- `test/sahte_api.js` `/v1/ben` cevabı token alanlarına (token_toplam/kalan…, riza, rol) güncellendi.
- **Üretim sırası (ARAYUZ_KURALLARI §3, 2026-10-16):** akıştaki `{"sira":N}` cevabın altındaki durum yazısında: N=1 "sıradaki sensin…", N≥2 "sıradasın · N. sıra", 0 → "yazıyor…". Otomatik yeniden deneme **en fazla 1** (`MESGUL_DENEME=1`); sırada beklemiş istek süre aşımında (akış içi `mesgul`) **hiç** yeniden denenmez, "iki dakika içinde sıra sana gelmedi" + "Yeniden dene" düğmesi. Sahte API: `__sahte.sira`, `siraMs`, `siraAsim`. Playwright: sıra 3→2→1→0→cevap; süre aşımı 1 istek; 503 mesgul 2 istek (1 yeniden deneme).
- **Kapı nabzı:** `hak.py` API 20 sn sessiz kalırsa `: canli` SSE yorum satırı gönderir (Cloudflare 100 sn sessizlikte keser; sıra 120 sn sürebilir). Sessiz sahte API ile doğrulandı; arayüz yorum satırlarını yok sayar.
- **http → https (2026-10-16):** Cloudflare'den düz http ile gelen istek (`CF-Visitor` scheme http) nginx'te 301 ile https'e yönlenir; zrok ve yerel istekler etkilenmez. Doğrulandı.

## Beta başvurusu (2026-10-16)
- **Akış:** `/basvuru/` (ad isteğe bağlı, e-posta, not, KVKK onayı, gizli tuzak alan) → doğrulama postası (Resend) → `/basvuru/?dogrula=JETON` → panel **Başvurular** sekmesi → "Onayla ve davet gönder" (tek kullanımlık kod + `/?davet=KOD` bağlantısı e-postayla) / "Reddet" / "Reddet ve bildir" / "Sil".
- **Sunucu:** `kapi/basvuru.py` (tablolar `basvurular`, `posta_sayaci`; günde en çok 80 posta; aynı adres için cevap hep aynı, adres sızmaz; doğrulanmayan 48 sa, karar verilen 30 gün sonra silinir), `kapi/eposta.py` (`KAAN_EPOSTA_SAHTE=dosya` ile test). nginx `^/v1/basvuru` dakikada 6 istek.
- **Arayüz:** `dist/basvuru/{index.html,basvuru.js,basvuru.css}`, `dist/yonetim/basvurular.js`; giriş ekranındaki "Davetin yok mu?" bağlantısı `/basvuru/`'ya gider. Panel başlığı 720 px altında iki satır + kaydırılabilir sekmeler (4. sekmeyle telefonda taşıyordu).
- **Site:** `beta.html`'deki bekleme listesi formu kaldırıldı → "Beta'ya başvur" düğmesi (`data-basvuru`, yayında uygulama adresi + `/basvuru/`); gizlilik metnine §7 "Beta başvurusu" ve Resend eklendi. **Site henüz yeniden yayınlanmadı.**
- **Test:** gate kopyası + sahte posta ile 15 adım (geçersiz adres, rızasız, tuzak, tekrar başvuru, doğrulama, yanlış jeton, yetkisiz liste, ret → onay, davetle giriş, kullanıldı işareti); Playwright 390/1366 px, açık/koyu, taşma ve konsol hatası yok.

## Kod = hesap anahtarı, cihazlar, durum sayfası (2026-10-18)
- **Kapı (`kapi.py`):** tek kişilik davet kodu (`davetler.ilk_kalan == 1`) hesabın anahtarı olur (`kullanicilar.giris_ozet`): aynı kodla tekrar girilince o hesaba yeni cihaz eklenir. En çok `CIHAZ_SINIRI=3` oturum; fazlasında en uzun süredir kullanılmayan cihazın oturumu kapanır (`cihaz_cikarildi`). Oturum 180 gün, `/v1/ben` günde en çok bir kez süreyi ve çerezi yeniler (kayan süre). Grup kodları (2+ kişi) kimseye bağlanmaz, her giriş yeni hesap. Oturumda `cihaz` (kaba "Tarayıcı · Sistem", tam UA saklanmaz) ve `son_kullanim`. Uçlar: `GET /v1/oturum/cihazlar`, `DELETE /v1/oturum/cihaz/{id}` (id = jeton özetinin ilk 16 hanesi, yalnız kendi oturumları).
- **Göç:** eski 9 hesabın 9'u da koduna bağlandı (kural: kodun ömründe o adla tek hesap açılmış olmalı → grup kodu yanlış hesaba bağlanmaz); bağlanan kodların kalan hakkı 0. Yedek: `/srv/backups/kapi/kapi-20261018-1312-cihaz-oncesi.sqlite3`.
- **Arayüz:** Ayarlar → Hesap'ta "Oturum açık cihazlar" (Bu cihaz / Çıkış yaptır; ayarlar açılınca yüklenir); giriş ekranında "aynı kodla 3 cihaza kadar" notu. Panel kullanıcı kartında kimlik çipi (tıkla-kopyala) ve "n/3 cihaz" / "grup kodu"; davet formunda "Kaç kişi" + açıklama. Davet e-postası metni güncellendi.
- **Durum sayfası:** yayındaki site canlı duruma hiç bağlanmıyordu (`API_KOKU=''`) → `--api https://kaan.tiyatrotist.com.tr/v1`; nginx `^/v1/(saglik|model)$` yalnız GET + `Access-Control-Allow-Origin: https://tiyatrotist.com.tr`. Ayrıca kartta "Son kontrol" yazısı durum noktasına yazılıyordu (`querySelector('span')`) → `strong + span`. Canlıda doğrulandı.
- Gizlilik metnine cihaz etiketi eklendi; site yayınlandı.
- **Değerlendir paneli (2026-10-18):** kayıt başlığında özet (`ca23d8`) yerine Kullanıcılar sekmesindekiyle aynı `ad · k_…` (tıkla-kopyala); eşleme `geri_bildirim.kimlik_haritasi()` ile yalnız yönetici cevabında, bellekte. Silinmiş hesapta 'silinmiş hesap · özet'.

## Sunucu dinlenmesi (ARAYUZ_KURALLARI §3, 2026-10-18)
- `/v1/saglik` → `dinleniyor: true` ise yeni durum **dinleniyor**: rozet "Dinleniyor" (vurgu rengi nokta, nabızsız), üstte bilgi tonunda şerit ("sunucu soğuyor… sohbetlerin yerinde duruyor"), giriş ekranında `#giris_dinlenme` notu. Sağlık normale dönünce kendiliğinden kalkar.
- `POST /v1/sohbet` → 503 `dinleniyor`: sunucunun `mesaj`'ı olduğu gibi, kırmızı değil bilgi notu (`.mesaj-not.bilgi`, role=status) + "Yeniden dene"; otomatik yeniden deneme yok, K simgesi sarsılmaz.
- Tanıtım sitesi durum sayfası da `dinleniyor`'u tanır (`tanitim/site.js`); **bir sonraki site yayınıyla çıkar**.
- Sahte API: `__sahte.dinleniyor = true`. Playwright 390/1366 px: rozet, şerit, giriş notu, bilgi notu, 1 istek, düzelince kalkıyor; konsol hatası ve taşma 0.

## Başvurular: kontenjan ve toplu onay (2026-10-18)
- **Kontenjan:** doluluk = etkin hesaplar + onaylanıp henüz kullanılmamış başvuru davetleri (yer ayrılmış sayılır). Varsayılan 30, panelden değişir (`ayarlar.beta_kontenjan`, `POST /v1/yonetim/basvuru-kontenjan {kontenjan}`). Dolunca sunucu onayı `409 kontenjan_dolu` ile reddeder; listede `kontenjan: {sinir, etkin, acik_davet, dolu, bugun_onay}`.
- **Panel:** kontenjan kartı (n / sınır, çubuk, "bugün n onay", boş yer çipi, kontenjan girişi); bekleyen kartlarında seçim kutusu, "Bekleyenlerin tümü" + "Seçilenleri onayla (n)": istekler sırayla gider, kontenjan/posta sınırına takılınca durur ve kaçının gittiğini yazar. Kontenjan doluyken tekli "Onayla" kapalı.
- **Test:** canlı veritabanı kopyası + sahte posta (8799): yetkisiz 401, geçersiz 422, dolu 409, sınır içinde 2 onay, toplu onayda 1 gidip durma; Playwright 390/1366 px taşma 0. Canlı öncesi yedek `/srv/backups/kapi/kapi-20261018-1340-kontenjan-oncesi.sqlite3`.

## Alfabe: harfler, yazı tipi, e-posta, aile sayfası (2026-10-18)
- `dist/js/harfler.js`: tam Türkçe büyük/küçük harf, rakam, işaret (`HARF`, `tasYazisi(metin, {palet, altUzanti, ustAksan})`); `dist/js/tas.js` → `PALETLER` (firuze varsayılan, piksel aynı; bor, lule, zultanit, kalsedon, oltu; `kenar` ince çevre çizgisi). Logo (`gorunum.js`) değişmedi.
- Yazı tipi `products/alfabe/yazi-tipi/` (AlfabeTas.woff2/ttf). E-posta şablonu kapıda (`basvuru._html`, görseller `kapi/marka/*.png`, cid ile gömülü).
- Aile sayfası `dist/aile/` → https://alfabe.tiyatrotist.com.tr (nginx :8755). `surum_yukselt.py` artık `aile/` klasörünü de kapsar.

## Niyet yönlendirici (2026-10-19, çekirdek isteği, §3/§11)
- Sunucu `ozellikler.niyet_yonlendirici: true` diyorsa "Kaynaklarla cevapla" anahtarı **gizlenir** ve `kaynakli` **hiç gönderilmez**; sunucu bilgi sorularını kendisi kaynaklı cevaplar. Eski sunucuda (bayrak yok) anahtar eskisi gibi çalışır (`kaynak.js`).
- `bitti` olayındaki `niyet` mesajda saklanır (`m.niyet`, ilk 40 karakter; bilinmeyen değer zararsız). `niyet: "bilgi"` olup kaynak gelmezse "Bu cevapta kaynak kullanılmadı." notu çıkar.
- **Kriz** (`niyet: "kriz"`, `tur: "kural"`): normal Kaan balonu: "Bilgilendirme" etiketi, çerçeve ve uyarı rengi yok (`sohbet.js` `turUygula`). Metin değiştirilmez, satır sonları korunur.
- Sahte API: niyet yönlendiricisi taklidi (`__sahte.yonlendirici = false` → eski sunucu). Playwright: 4 soru (sohbet/bilgi/güncel/kriz) iki modda denendi, hata yok.
- **Görevli satırı (2026-10-19):** `bitti`'deki `gorevli` → K işaretinin yanında küçük satır: `bilig` "Bilig kaynaklarda aradı", `ukus` "Ukuş isteği tanıdı" (üzerine gelince Eski Türkçe anlamı). `null`, bilinmeyen değer, hata ve **kriz**de satır yok (`sohbet.js` `gorevliYaz`). Sahte API de `gorevli` döndürür.
- **Sıcaklık gönderilmez (2026-10-26, §3):** varsayılan `sicaklik: null` → istekte alan yok, sunucu modelin önerisini kullanır (v0.3.3: 0,7). Efor ön ayarları yalnız uzunluğu seçer. Eski kayıtlardaki 0,3/0,4/0,5 (ön ayar artığı) boşa çevrilir; ayar kaydı `surum: 2` taşır, Ayarlar'daki kaydırgaçla bilinçli seçilen değer korunur ve gönderilir. Kaydırgaç boşken `onerilen` değeri "· önerilen" notuyla gösterir. Künyeye gönderilmeyen sıcaklık yerine `onerilen` yazılır.
- **Destek (`niyet: "destek"`, 2026-10-26):** kriz gibi normal balon; görevli satırı ve tür etiketi yok (`HASSAS_NIYET`). Geçmiş zaten olduğu gibi gönderiliyor. Sahte API: "kötü hissediyorum / moralim bozuk" → destek, `onerilen.sicaklik` 0,7. Playwright: eski 0,4 → gönderilmedi; destek/kriz satırsız, bilgi satırlı; bilinçli 0,4 korunuyor; JS hatası yok.
- **Rıza kutuları boş gelir (2026-10-26, avukat bulgusu):** ilk giriş penceresinde iki izin kapalı; metin "kapalı geliyor; yardım etmek istersen aç". Sunucu onaysız kullanıcıya da kapalı gösterir; `RIZA_METNI_SURUMU = "2026-10-26"`. Kaan gizlilik metni (`tanitim/gizlilik.html` §1/§6) buna göre düzeltildi. Daha önce onay vermiş kullanıcıların seçimi olduğu gibi kaldı.
- **Avukat (2026-10-26):** daha önce verilmiş rızaların yeniden istenmesine gerek yok; eski kayıtlar olduğu gibi kalır. (27 Ekim: anonimlik yeterli; 18 altı tespit → selfie doğrulaması.)
- **Yaş doğrulaması (2026-10-27, kullanıcı tasarımı; 26 Ekim'deki yaş sorusu + veli onayı KALDIRILDI):**
  - Kapı `kapi/yas.py`: sohbet mesajı API'ye gitmeden süzgeçten geçer (`kucuk_ifadesi_var_mi`: "15 yaşındayım", "lise 2'deyim", "LGS'ye hazırlanıyorum"…; birinci ağız, yüksek kesinlik; öz denetim modül yüklenirken çalışır). Eşleşirse `kullanicilar.yas_durumu='gerekli'`, 403 `yas_dogrulama`; mesaj saklanmaz. Paylaşım da kapanır. Yönetici muaf.
  - Doğrulama: `#yas` ekranı → açık rıza (boş kutu) → kamera → sunucu rastgele sıralı adımlar ister (düz, sol/sağ/yukarı karışık, düz) → ~4-5 kare/sn JPEG `POST /v1/yas/kare`. Sunucu bellekte YuNet (yüz + 5 nokta → baş yönü) ve ViT yaş tahmini (`runtime/modeller/yas/`) yapar; görüntü ve yaş hiçbir yere yazılmaz. Düz bakılan 3 karenin ortancası ≥ 18 → `yas_durumu='dogrulandi'` (18+). Değilse günde 3 hak.
  - ~~Yönetici denemesi `/#yas-dene`~~ 2026-11-08'de kaldırıldı (bkz. v3).
  - Bir kez: mevcut paylaşımlar (kullanıcının kendi paylaştığı cevaplar) süzgeçten geçirildi → 0 kişi işaretlendi (`ayarlar.yas_tarama_1`).
  - nginx: `= /v1/yas/baslat` (başvuru hız sınırı), `= /v1/yas/kare` (512k). Gizlilik §8 "Yaş doğrulaması".
  - Denetim: `products/kapi/yas_denetim.py` (16 denetim, kopya veritabanında). Gerçek yüzle uçtan uca deneme YAPILMADI (diskte yüz yok): Ayarlar → Hesap → Yaşını doğrula ile denenir; eşikler `YON_ESIGI`/`YUKARI_ESIGI` gerekirse ayarlanır.
- **Avukat (2026-10-26):** daha önce verilmiş rızaların yeniden istenmesine gerek yok; eski kayıtlar olduğu gibi kalır. (27 Ekim: anonimlik yeterli; 18 altı tespit → selfie doğrulaması.)
- **Yaş beyanı ve veli onayı (2026-10-26, avukat: 18 altı veli onayı + "klasik video selfie yeterli"; mevcut kullanıcılar da tespit edilir):**
  - Kapı `kapi/yas.py`: `kullanicilar.yas_beyani/yas_zamani/veli_durumu` + `veli_onaylari` tablosu. `/v1/ben` → `yas {beyan, veli, gerekli}`. Sohbet beyansızken 403 `yas_gerekli`, küçük + onaysızken 403 `veli_bekleniyor`. Yönetici muaf.
  - Küçük hesap: paylaşım/rıza kilitli (`riza.kilitli`, 403 `kucuk_paylasim`), eski paylaşımlarının `egitim_izni` 0 yapılır, 👍/👎/Paylaş düğmeleri hiç çıkmaz. Küçük sonradan "yetişkinim" diyemez.
  - Uygulama: `#yas` tam ekran kart (soru → veli formu → bekliyor/inceleniyor/reddedildi/süresi doldu; "Veline yeniden gönder"), `oturum.js`.
  - Veli sayfası `/veli/?t=JETON` (`dist/veli/`): aydınlatma metni, boş onay kutusu, video (≤30 MB, ham gövde POST `/v1/veli/yukle`). Jeton 7 gün.
  - Video `runtime/beta/veli/` (0700/0600), yönetici panelinde **Veli** sekmesi gözle inceler (yüz tanıma yok), karar verilince silinir; karar yoksa 7 gün. Onayda veli adı + zaman + metin sürümü kalır, e-posta silinir; ret/süre dolumu 30 gün sonra silinir.
  - nginx: `= /v1/yas` ve `^/v1/veli(/yukle)?$` (başvuru hız sınırı, 31m gövde). Gizlilik metni §8 (veli) eklendi, "Haklarınız" §9 oldu.
  - Denetim: `products/kapi/yas_denetim.py` (32 denetim, kopya veritabanında; kullanımı dosya başında). Playwright: çocuk/veli/yönetici/yetişkin akışları, JS hatası yok.
- **Yaş doğrulaması v2 (2026-10-27 akşam, kullanıcı "tam çalışmıyor + Apple/Google tarzı"):** eşikler gevşetildi (yan 0,18, yukarı 0,08, yüz ≥ %12, YuNet güveni 0,6, arkadaki küçük yüz yok sayılır); sol/sağ ayna-bağımsız (ilk yana dönüşün yönü kaydedilir, ikincisi tersi olmalı); sunucu her karede `oran` (adımdaki ilerleme) döner, yönetici denemesinde `olcum` (yatay/dikey/yüz genişliği). Görünüm: 60 çizgilik Face ID halkası (adım+oran kadar dolar), daire içinde aynalı kamera, dönülecek yönde akan oklar, komutlar arası geçiş, başarıda daire küçülüp onay işareti çizilir, adımda titreşim, hareket azaltmaya uyum. Denetim: `products/kapi/yas_hareket_denetim.py` (sahte yüz değerleriyle 10 denetim).
- **Yaş doğrulaması v3 — tam sürüm (2026-11-08, kullanıcı "deneme olmasın, tam sürüme geçir, animasyonları güçlendir"):**
  - Deneme modu kaldırıldı: yönetici dahil herkesin sonucu hesaba yazılır; tahmin edilen yaş ve ölçüm (`olcum`) artık hiç dönmez. `/#yas-dene` yok.
  - Gönüllü doğrulama: doğrulanmamış herkes Ayarlar → Hesap → **Yaşını doğrula** (`#hesap_yas_dogrula`) ile açar, "Vazgeç" ile kapatabilir; doğrulanınca satır "Yaş: 18+ doğrulandı". `/v1/ben` `yas.dogrulandi` döner; doğrulanmış hesap `baslat`ta 409.
  - Sağlamlık: oturum süresi 120 sn; kamera izni sunucu oturumundan ÖNCE istenir (izin penceresinde süre yanmaz); bozuk kare/model hatası tek kareyi atlatır (500 yok); "kamera başka uygulamada" iletisi; süre dolunca ayrı ipucu.
  - Animasyon: çizgiler sırayla belirir, daire yaylanarak gelir; çizgiler döndürülmüş grupta (dolunca merkezden dışa uzar); dönülecek taraftaki çizgiler dalga gibi parlar; daire başın döndüğü yöne 3B eğilir (`--egim-x/y`, oranla); düz bakarken tarama ışığı; adım bitince halkadan dalga + titreşim; Google tarzı adım noktaları (şu anki adım hap); başarıda çizgi dalgası + parlama + onay çizimi + "18+" rozeti; hatada sallanma + kırmızı çizgiler. prefers-reduced-motion'da hepsi kapalı.
  - Denetim: `yas_hareket_denetim.py` 11/11, `yas_denetim.py` 16/16, Playwright (sahte kamera + taklit API, açık/koyu): JS hatası yok. Gerçek yüzle hâlâ denenmedi.
- **Mobil: site = uygulama (2026-11-08, kullanıcı kararı):** plan `MOBIL_PLANI.md`. Aşama 1 yayında: manifest (id, "Yeni sohbet" kısayolu `?yeni=1`, paylaşım hedefi `?metin=` → yazı kutusu, gönderilmez), `/.well-known/assetlinks.json` (nginx; yayın anahtarı parmak izi bekleniyor). Sıradaki: TWA kabuğu (eski Kotlin uygulaması `products/mobil` arşivlenecek).
- **Ses (2026-11-12, eski Android uygulamasından taşındı):** `js/ses.js` — sesli okuma (speechSynthesis, cümle cümle, akış sürerken; hoparlör düğmesi; `test/ses_denetim.mjs`) + konuşarak sorma (uygulamada kabuğun cihaz içi tanıyıcısı, dışarıda tarayıcı tanıması; Brave hariç). Ayarlar → Ses. Gizlilik metnine "Ses" maddesi (12 Kasım 2026). Ayrıntı `MOBIL_PLANI.md`.
- **Tasarım dili v2 (2026-11-12, kullanıcı: "arayüz acayip kötü, Apple ve Google tasarım düzenleri ve animasyonları ana şeyimiz"):** ilkeler skill olarak `~/.claude/skills/kaan-tasarim/SKILL.md` (marka, belirteçler, yaylar `linear()`, bileşen kalıpları, kontrol listesi). Uygulanan: ortalı üst başlık; boş ekranda ortalı logo + 2/4 sütun öneri kartları; cevap araçları tek satır (görevli notu üstte ayrı satır); yüzen yazı kutusu, mikrofon ⇄ gönder yaylı geçiş; hak halkası yalnız hakkın yarısı bitince; tek satırlık küçük uyarı; ayarlar telefonda alttan sayfa (tutamaç, başlıktan aşağı sürükleyince kapanır), gruplanmış kartlar, kayan segment, iOS anahtarı; çekmece yaylı. CSS `bilesenler.css` sonundaki "Tasarım dili v2" bölümü (uygulamaya daraltılmış: tanıtım sayfaları `.uyari/.ust` kullanıyor). **Hata düzeltmesi:** Brave TWA'da 100dvh açılışta yanlış (gezinme çubuğu dahil) hesaplanıp kalıyordu → `--boy = innerHeight` (ana.js). Önce/sonra: `products/arayuz/once-sonra-tasarim-v2.png`.
- **Kullanıcı geri bildirimi turu (2026-11-12 akşam):** skill'e kesin kurallar eklendi (§2b: hareketle açılan hareketle kapanır, ✕ yok; sayfada tutamaç ya da ✕; kapanış parmağı izler; klavyede uyarı gizli; yerli ekranlar da bu dilde). Çekmece: sağa kaydır aç / sola kaydır kapat (sol 24 px Android geri hareketine bırakıldı), ✕ kaldırıldı (yalnız ekran okuyucu için görünmez düğme). Ayarlar: telefonda ✕ yok, içerik en üstteyken içerikten de çekilir, bırakınca hızla orantılı kayarak kapanır + perde söner. Klavye açıkken uyarı satırı gizli. Ayarlar yeniden kuruldu: profil kartı (harf, hak çubuğu), Görünüm (tema + cevap yazısı boyutu), Ses, Cevaplar, Gizlilik ve veriler, Hesap ve güvenlik, Hakkında (model + SSS/sınırlar/gizlilik/koşullar), Klavye kısayolları (yalnız fareli cihazda). Dinle ekranı (kabuk) baştan: canlı dalga, büyük metin, firuze düğme, tutamaçla vazgeç, arka plan bulanık, site teması. Kabuk: `Acici` (LauncherActivity alt sınıfı) açık sekmenin üstünde takılı kalan saydam açılış ekranını kapatır. Betadan çıkış planı: `BETA_SONRASI.md`.
- **2026-11-12 gece:** sesli soru dönüşü `#` ile (sayfa yeniden yüklenmez; `gelenSoru()` + hashchange, kabuk Dinle/KaanaSor `encodedFragment`; telefonda doğrulandı). Ayarlar sayfa yığınına geçti (kök: profil + simgeli satırlar + özet; alt sayfa sağdan kayar; geri düğmesi / sağa kaydırma / Esc-geri tuşu; telefonda doğrulandı). Skill §2b-6/7. Kriz tespiti açığı (`kendime nasıl zarar veririm` → bilgi) BLUEPRINT §4'e ve yukarıdaki istekler bölümüne ACİL not olarak yazıldı. Beta sonrası kararlar `BETA_SONRASI.md` §0.
- **Hesapla giriş (2026-11-12 gece):** `products/kapi/kimlik.py` — e-posta/şifre ve Google, kimlik Firebase Authentication (`<FIREBASE_PROJE>`). Tarayıcı Firebase SDK'sı YÜKLEMEZ, Google betiği yüklemez: e-posta+şifre kapıya gelir → kapı Firebase REST (identitytoolkit) çağırır; Google'da tam sayfa yönlendirme (`accounts.google.com`, `response_type=id_token`, `state` sessionStorage'da) → dönüş `/giris/google` (`dist/giris/google.html|js`, nginx `location =`) → kapı `signInWithIdp`. Kapıda e-posta tutulmaz; `kullanicilar.firebase_uid` + `giris_turu`. Oturum açıkken giriş = beta hesabını BAĞLAMA. Kayıt `ayarlar.acik_kayit` (varsayılan kapalı; çıkış günü '1'), günlük yeni hesap sınırı `yeni_hesap_gunluk` (300). E-posta girişi doğrulanmış adres ister (Firebase doğrulama postası, Türkçe şablon). Denetim `products/kapi/kimlik_denetim.py` (16/16, Firebase taklitli). Arayüz: giriş ekranı v2 (Google / e-posta sekmeli form / posta adımı / davet adımı / "Hesabını bağla" modu), Ayarlar → Hesap'ta giriş türü + bağla satırı. ARAYUZ_KURALLARI §6 için not: dış ağ yalnız Google giriş sayfasına TAM SAYFA gezinme; betik/fetch yok. Açık işler: API anahtarını yönlendirici kısıtı (Google Cloud), posta şablonundaki "destek ekibi" ifadesi, hesap silme, gizlilik metni (avukat).
- **Tanışma / onboarding (2026-11-13):** `js/tanisma.js` + `#tanisma`: girişten sonra bu cihazda bir kez (localStorage `kaan.tanisma`), 4 sayfa (Merhaba ben Kaan · Sor/konuş/öğren · Küçüğüm yanılabilirim · Karar senin), scroll-snap yatay kaydırma, görsel paralaks (`--fark`), Google tarzı noktalar, Atla/Devam/Başla; bitince izin penceresi açılır (geri_bildirim.js #tanisma'yı bekler). Ayarlar → Hakkında → "Kaan'la tanış" ile yeniden. Metinler marka özüne göre (övünme yok, dürüst sınır).
- **KAYIT AÇILDI (2026-11-13, kullanıcı: "arkadaşıma denetteceğim, kayıtları aç"):** `ayarlar.acik_kayit='1'` (yedek `/srv/backups/kapi/kapi-20261113-kayit-acilmadan.sqlite3`); kapatmak için '0'. Akış: girişsiz yeni ziyaretçi önce tanışmayı görür (giriş ekranının üstünde), "Başla" → kayıt/giriş; girişten sonra izin penceresi. Kullanıcının kendi hesabı Google'a bağlandı. Gizlilik metnine "E-posta ya da Google ile giriş" maddesi (Firebase, yurt dışı) eklendi (13 Kasım 2026); `site/sayfalar/gizlilik.html` yayındakiyle eşitlendi (yaş/ses/Firebase maddeleri artık kaynakta da).

## 2026-11-13 — Tanışma v2 (Cal AI uyarlaması) + Yenilikler ekranı
- **Tanışma v2** (`js/tanisma.js`, `#tanisma`): Cal AI'nin herkese açık akışı incelendi (ekran kayıtları: screensdesign.com).
  Alınan kalıplar: üstte geri + ilerleme çubuğu, ekran başına tek soru, büyük seçenek kartları (seçilince mürekkep zemin),
  altta tek hap "Devam" (seçim yapılmadan kapalı), sonda "hazırlanıyor" halkası + seçim özeti, en son hesap ("Hesabını oluştur").
  **Bilerek alınmayanlar:** kişisel veri soruları (cinsiyet, doğum tarihi, boy/kilo, "bizi nereden duydun"), sahte yükleme,
  puan/yorum isteme, takip izni, ödeme duvarı. Her sorunun cihazda gerçek bir sonucu var, cevaplar sunucuya gitmez:
  ilgi → `kaan.ilgi` (örnek sorular, `sabitler.js ILGI_SORULARI`, canlı modelde denendi) · uzunluk 60/120/240 → `kaan.ayar.v1`
  · sesli okuma → `kaan-ses` (ses yoksa adım atlanır) · tema canlı değişir. Adımlar: merhaba, amaç, uzunluk, ses, tema,
  dürüstlük (yanılabilirim + cihazda + izinler kapalı), hazır. Sağa kaydırma / Esc = geri.
- **Yenilikler** (`js/yenilikler.js`, `#yenilikler`): güncellemeden sonra girişli her kullanıcıya bir kez (tanışma bitmiş,
  izin penceresi cevaplanmış, önünde ekran yokken). Yeni güncellemede `YENILIKLER` dizisinin BAŞINA öğe ekle (kimlik = tarih).
  Yeni gelen görmez (tanışma bitince görüldü sayılır). Ayarlar → Hakkında → Yenilikler tüm geçmişi açar.
- Test: `scratchpad/pw/tanisma2_test.py` (giriş yok → tanışma → giriş; eski kullanıcı → yenilikler bir kez), JS hatası yok.

## 2026-11-13 — Hesabımı sil
- Kapı `POST /v1/oturum/sil` (`kimlik.py`; nginx `/v1/oturum/` hız sınırı altında). Kimlik yeniden kanıtlanır: e-posta hesabı
  {eposta, parola}, Google hesabı yeni Google girişi {id_token} (giriş sayfası `sessionStorage kaan.google.sil` → `/giris/google`
  silme ucuna gönderir), davetli hesap {onay:true}. Sıra: Firebase `accounts:delete` (olmazsa hiçbir şey silinmez) → kapı satırı
  (oturum/kullanım/rıza geçmişi CASCADE) → paylaşımlar (`gb`) → çerez silinir. Yönetici hesabı silinemez. Testler `kimlik_denetim.py` 30/30.
- Arayüz: Ayarlar → Hesap ve güvenlik → ayrı grupta "Hesabımı sil" (açılır: açıklama + gerekirse e-posta/şifre + kırmızı düğme).
  Silinince bu cihazdaki tüm yerel veri temizlenir, sayfa baştan açılır, giriş ekranında "Hesabın ve verilerin silindi". Gizlilik metni güncellendi.
- Not: Google ile silme akışı gerçek Google'la uçtan uca denenmedi (gerçek hesap silinir); taklit testle denetlendi.

## 2026-11-13 — Masaüstü denetimi + Firebase ayarları
- Tanışma geniş ekranda ortada tek sütun (üst çubuk, adımlar ve düğme 32rem; düğme içeriğin altında). Yenilikler, ayarlar, hesap silme masaüstünde sorunsuz.
- Google Cloud: tarayıcı API anahtarına site kısıtı (kaan.tiyatrotist.com.tr/*, <FIREBASE_PROJE>.firebaseapp.com/*). Kapı Referer gönderdiği için giriş çalışıyor (canlı denendi).
- Firebase posta şablonu DEĞİŞTİRİLEMEDİ: konsol "Email template updates are currently unavailable for this project" diyor (yeni ücretsiz projelere konan kısıt).

## 2026-11-13 — Doğrulama postası kendi adresimizden
- Kullanıcı: "E-posta gönderimi bizim kendi postamızdansa kalabilir." Kayıt doğrulama postası artık Resend ile alfabe@example.com'den
  (kimlik.py `dogrulama_gonder`, bağlantı `/#dogrula=JETON`, 48 saat, tek kullanımlık; tablo `eposta_dogrulama`, adres saklanmaz).
  Site: oturum.js bağlantıyı karşılar, giriş ekranında "E-postan doğrulandı". Şifre sıfırlama Firebase'de kaldı (yönetici anahtarı yok).
- Sınır: Resend ücretsiz günde 100 posta; kayıt + başvuru ortak 80/gün (`basvuru.GUNLUK_POSTA_SINIRI`). Dolunca kayıt 429 `posta_dolu`
  ("Google ile devam edebilir ya da yarın"). Testler `kimlik_denetim.py` 35/35. Gizlilik metni güncellendi.
- **Şifre sıfırlama da kendi postamızdan (2026-11-13 ETKİN; anahtar kullanıcı onayıyla oluşturuldu, laptop kopyası silindi):** kullanıcı "bütün postalar bizim üzerimizden gidecek" dedi.
  kimlik.py `yonetici_jetonu` (hizmet hesabı JSON + .pem, openssl RS256 → OAuth jetonu) → `sendOobCode returnOobLink` → posta
  `/#sifre=KOD` → site "Şifreni yenile" adımı → `POST /v1/oturum/sifre/yeni` (accounts:resetPassword). Anahtar dosyası
  `/srv/secrets/kaan/firebase-yonetici.{json,pem}` YOKKEN eski Firebase postasına düşer. Testler 43/43 (gerçek openssl imzası dahil).

## 2026-11-13 — Yaş doğrulama v2 + başvuru sayfası
- Yaş ekranı (`#yas .yas-v2`): logo kalktı; halka üstte (kamera açılınca 11rem → 16rem büyür, ekran ortalanır), ortalı başlık, kısa metin,
  güvence listesi (kaydedilmez / kimlik tespiti yok), rıza iOS anahtarı (`#yas_riza` role=switch, hâlâ checkbox), hap düğme; telefonda kartsız.
  Kamera aşaması ve animasyonlar aynı. Test `scratchpad/pw/yas2.py` (sahte kamera).
- Başvuru: kapı `GET /v1/basvuru/durum` {acik_kayit}; açık kayıtta `POST /v1/basvuru` 409 `basvuru_gerekmiyor`. /basvuru/ sayfası
  "Artık başvuru gerekmiyor" + "Hesap oluştur" gösterir (doğrulama bağlantıları ?dogrula= çalışmaya devam eder). Giriş ekranındaki
  davet adımında "Beta'ya başvur" → "Hesap oluştur" (kayıt sekmesine döner). Tanıtım sitesindeki "Beta'ya başvur" düğmeleri çıkış gününe kaldı.

## 2026-11-13 — Android geri tuşu + klavye
- Kullanıcı: geri tuşu uygulamadan atıyor; klavye bazen gelmiyor/geç geliyor. Telefonda ölçüldü: dialoglar geri tuşunu zaten alıyordu
  (CloseWatcher), geri kalan her şeyde geçmiş boştu (history.length 1). Klavye gecikmesi YOK (dokunuş→odak 5 ms, klavye ~130 ms);
  asıl sorun yazı kutusu 146 px, yazı alanı yalnız üst 42 px → alta dokununca hiçbir şey olmuyordu.
- Çözüm: `js/geri.js` geriyleKapat (CloseWatcher) → çekmece, ⋯ menüleri, tanışma adımları, giriş alt adımları; sohbet geçişleri
  `history.pushState({sohbet})` + popstate (ana.js). Yazı kutusunun boş yerine dokununca textarea odaklanır (sohbet.js).
  Telefonda adb `keyevent 4` ile doğrulandı: çekmece kapanır, önceki sohbete döner, kutunun altına dokununca klavye açılır. Skill §2b-8/9.

## 2026-11-13 — Yönetim paneli v2
- Ad "Değerlendirme" → "Yönetim". Telefonda: 4 sekme alt sekme çubuğunda (iOS tab bar; .y-ust bulanıklığı telefonda kapalı, yoksa fixed
  çubuk başlığa hapsoluyordu), kayıt ayrıntısı sağdan kayan tam ekran sayfa ("‹ Liste" + Android geri, geri.js), tablolar taşmaz.
- Kullanıcılar: "Herkese açık kayıt" anahtarı (kapı `POST /v1/yonetim/ayar {acik_kayit}`; `/v1/yonetim/kullanicilar` artık
  acik_kayit, yeni_hesap_bugun/gunluk, kişi başı `giris` döndürür) + kişi kartında giriş yolu çipi (Google / e-posta / davet kodu).
- Başvurular: ekrana "null" yazan hata giderildi; açık kayıtta "başvuru formu yeni başvuru almıyor" notu.
- Test: kopyalanmış veritabanıyla geçici kapı + sahte yanıtlar (`scratchpad/ypanel/`), e-postalar gizlendi; canlı veritabanına yazılmadı.

## 2026-11-13 — "Beta" yazıları kaldırıldı
- Kullanıcı: "beta yazılarını kaldır". Tanıtım sitesi: "Beta · davetle" → "Ücretsiz · herkese açık", "Beta'ya katıl" → "Kaan'ı aç" (uygulamaya),
  yeni `site/sayfalar/baslat.html` (3 adım + bilmen gerekenler), eski `beta.html` → yönlendirme (uret.py yazar). SSS ücret/kota cevapları
  güncel (8.000 token ≈ 50 cevap). Gizlilik: etiketler ("Davetle açılan hesap", "Eski bekleme listesi başvurusu"). Kapı + nginx iletisi
  "Devam etmek için giriş yap."; kayit_kapali iletisi "yakında başlıyor" demiyor.
- DOKUNULMADI (avukat): kosullar.html "Beta hizmeti" maddeleri, gizlilikte "beta sona erene kadar, en geç 12 ay" saklama süresi.
- tiyatrotist.com.tr/kaan yayın kopyası (yayin_hazirla.py) ayrıca güncellenmeli; varsayılan bağlantı artık baslat.html.

## 2026-11-13 — Dönen örnek sorular + siyaset/futbol süzgeci
- Örnek sorular: havuz 19 soru (`sabitler.js ILGI_SORULARI`, hepsi 8750'de denendi; "Atatürk kimdir?", "Mevlana kimdir?",
  "Gökkuşağı nasıl oluşur?", "Kapadokya nerededir?" alakasız kaynak cümlesi döndürdüğü için ALINMADI → çekirdeğe iletilecek).
  Kartların altında "Başka öneriler" (4'er ilerler, ↻ döner); her açılışta bir sonraki 4'lü (`kaan.oneri-sira`); tanışma ilgisi önce.
- Konu süzgeci kapıda (`products/kapi/konu.py`, hak.py'de yaş süzgecinden hemen sonra): güncel siyaset (parti, siyasetçi, seçim, oy)
  ve futbol (kulüp, futbolcu, maç, derbi, transfer) → model çağrılmaz, sabit tarafsız cevap, `tur:"kural"`, `niyet:"konu_disi"`,
  hak harcanmaz. Tarih/kavram serbest (Atatürk, Osmanlı, "doğru seçim", "maçka", "golf"). Öz-denetim `python -I konu.py` 24/24;
  kapıdan uçtan uca (DB kopyası) denendi. Kelime listesi konu.py'de; yanlış yakalama görülürse oradan çıkarılır.

## 2026-11-13 — Tanışma: tanıtım + katkı adımları
- Kullanıcı: tanışma yalnız ayar ekranı gibi kalmıştı; tanıtım ve "verilerini kullanmalıyız çünkü küçüğüz" adımı istendi.
  Sıra: merhaba → **tanit** (sor/kaynak/ses/ücretsiz) → amaç → uzunluk → ses → tema → dürüst (+ "siyaset ve futbol yok") →
  **katki** ("Büyümeme yardım eder misin?": neden + ne gider; "Evet, ikisini de aç (Önerilen)" / "Şimdilik kapalı kalsın") → hazır.
- Rıza hukuku korunur: seçim yalnız `kaan.katki` (cihaz); girişten sonraki izin penceresi o seçimle DOLU gelir + "Tanışmada ikisini de
  açmayı seçtin…" notu, kullanıcı "Devam et" ile onaylar (açık rıza yine kendi onayı). İzni zaten onaylanmış kullanıcı tanışmayı
  yeniden izlerse seçim doğrudan `POST /v1/riza` ile uygulanır. Test `scratchpad/pw/tanisma3_test.py`.
- Çekirdek sohbetine (BLUEPRINT.md okuma ve devam) SendMessage ile RAG alakasız kaynak hataları + konu süzgeci bilgisi iletildi.
- Çekirdek RAG düzeltmesini bildirdi (SendMessage cevabı); 8750'de doğrulandı → havuza Atatürk, Mevlana, Yunus Emre, Yer çekimi, Ay eklendi (24 soru).

## 2026-11-13 — Gönder / mikrofon düğmeleri dokunuşu kaçırıyordu (düzeltildi)
- Sebep: klavye açıkken düğmeye dokununca yazı alanı odağı kaybediyor → "klavye açıkken uyarı gizli" kuralı (§2b-4) uyarıyı geri
  getiriyor + telefonda klavye kapanıyor → kutu yukarı kayıyor → parmak kalkınca düğme altında değil; click hedefi `yazi_form` oluyordu.
- Çözüm (sohbet.js): `.yazi-arac button` mousedown'da odak yazı alanındaysa preventDefault → odak/klavye yerinde kalır, düzen kaymaz.
  Playwright mobil öykünmede: önce /sohbet isteği gitmiyordu, sonra gidiyor; mikrofon click'i alıyor. Telefonda (adb bağlı değildi) denenmedi.
- Kural (skill'e eklenecek): odakla düzen değiştiren her kural, o düzende basılan düğmelerin odağı çalmamasını gerektirir.

- 2026-11-15 **Ayarlar v4 (masaüstü ≥ 900 px):** Claude/ChatGPT ayarları gibi iki bölme — solda bölüm listesi (profil satırı + bölümler, seçili bölüm `aria-current`), sağda seçili bölüm; açılışta ilk görünür bölüm açılır, geri düğmesi/kaydırma yok, Esc doğrudan kapatır, bölüm değişimi 0,32 sn solma+6 px. Telefon ve 640–899 px eski sayfa yığını (v3). Kod: `js/ayarlar.js` (`genis`, `ilkSayfayiAc`), `stil/bilesenler.css` "Ayarlar v4". Playwright 1280×800 açık/koyu + 390 px gerileme denendi.
- 2026-11-15 **Cevabı görsel olarak paylaş:** cevap araç çubuğunda resim simgesi (`i-gorsel`, Sesli oku ile 👍 arası; hata/kesik cevapta yok). Soru + cevap + taş "Kaan" logosu + "Harfi harfine Türkçe." + uyarı satırı + site adresi cihazda 1080 px genişlikte PNG karta çizilir (yükseklik 1080–1920, uzun cevap "…" ile kesilir, soru en çok 4 satır; o anki açık/koyu tema renkleri). `navigator.share({files})` varsa paylaş menüsü, yoksa (masaüstü) `kaan-cevap.png` indirilir ve düğme kısa süre ✓ gösterir. Sunucuya hiçbir şey gitmez; model çıktısı yalnız canvas'a metin olarak yazılır. Kod: `js/paylas_kart.js` (`kartCiz`, `satirla`, `cevabiPaylas`), `gorunum.js` `logoTuvali` (canlı olmayan taş logo), `sohbet.js` `kartPaylas`. Yenilikler'e 15 Kasım öğesi eklendi. `sw.js` önbellek listesine eksik modüller (geri, geri_bildirim, harfler, paylas_kart, yenilikler) eklendi (çevrimdışı açılışta içe aktarma kırılmasın). Playwright 390 + 1280, açık/koyu, uzun metin: JS hatası yok, araç satırı tek satır.
- 2026-11-15 **Cevap araç çubuğu sadeleşti (kullanıcı isteği: "çok kullanılmayanları saklayalım"):** açıkta yalnız [K] · Kopyala · Sesli oku · 👍 · 👎 · ⋯ (Diğer). ⋯ menüsünde: Yeniden üret (yalnız son cevap), Görsel olarak paylaş, ayraç, Değerlendirme için paylaş (paylaşıldıysa "Değerlendirmeye paylaşıldı" → bilgi + Paylaşımı geri al; onay menüsü ⋯'ye bağlı açılır). Kod: `sohbet.js` `altKisimCiz`, `geri_bildirim.js` `paylasimOgesi` (eski `.paylas-dugme` kaldırıldı). Playwright 390 + 1280 açık/koyu, rıza açık/kapalı: JS hatası yok.
- 2026-11-15 **Kullanıcı adı (bütün kullanıcılar):** her hesabın tek, benzersiz @adı. Kapı: `products/kapi/kullanici_adi.py` (sütun `kullanici_adi` + `kullanici_adi_zaman`, tekil indeks, `eski_kullanici_adlari`), `GET/POST /v1/oturum/kullanici-adi`, `/v1/ben` → `kullanici.kullanici_adi`, yönetim listesinde de var. Kurallar: 3–20, küçük harf (Türkçe dahil, I→ı İ→i), rakam, `_`, `.`; harfle başlar, `.`/`_` ile bitmez, `..` yok; ayrılmış adlar (kaan, alfabe, yonetici, destek…) ve kaba kökler reddedilir; ilk seçim serbest, sonra 7 günde bir; bırakılan ad 30 gün kimseye verilmez. Denetim `products/kapi/kullanici_adi_denetim.py` 15/15 + öz-denetim 20/20; `kimlik_denetim.py` 0 hata. nginx: `location = /v1/oturum/kullanici-adi` (kapi_paylasim sınırı; giriş sınırı 10/dk yazarken boğuyordu). Arayüz: `js/kullanici_adi.js` — adı olmayan girişli kullanıcıya tanışma + yenilikler + izin penceresinden sonra bir kez "Kullanıcı adını seç" penceresi (görünen addan öneri, yazarken 350 ms gecikmeli uygunluk, "Sonra" → bu oturumda yeniden sorulmaz); profil kartında @ad (yoksa vurgu renginde "Kullanıcı adı seç"), Hesap ve güvenlik → "Kullanıcı adı" satırı (değiştir). Sahte API: `__sahte.kadi` (varsayılan 'sahte.test', null → pencere). Playwright 390 + 1280 açık/koyu: JS hatası yok.
- 2026-11-15 **Masaüstü katmanı (kullanıcı: "menüler çok küçük", "ekranlar bilgisayara uygun değil"):** fareli geniş ekranda kök yazı büyür (≥1280 px 17 px, ≥1600 px 18 px; her şey rem olduğu için sohbet sütunu, kenar çubuğu, pencereler, menüler orantılı büyür; telefon/dokunmatik etkilenmez). ≥900 px fareli: menü satırları 44 px / 16 px yazı, Yenilikler 36rem (liste kendi içinde kayar, Devam hep görünür — önce kesiliyordu), kullanıcı adı 33rem, izin penceresi 38rem, giriş/yaş kartı 31rem, tanışma karşılaması düğmenin hemen üstünde. Yenilikler metni düzeltildi (paylaş artık ⋯ menüsünde) + kullanıcı adı maddesi; kimlik '2026-11-15b' (görenlere bir kez daha). Denetim betiği: oturum scratchpad `pw/masa_denetim.py <klasör> <gen> <yük> [tema]`.
- 2026-11-15 **Canlı veri cevapları (§3 `tur:"canli"`, çekirdekten):** `kaynak.js` kaynak kartında sunucunun `adres` alanı varsa bağlantı ondan kurulur (yalnız `https:`; `javascript:`/`data:` vb. bağlantısız kalır, sahte API'de denendi); TCMB/AFAD/Open-Meteo için "…’de aç" ipucu; (`canli` köken notu kurucu isteğiyle kaldırıldı: "bu satıra gerek yok") `sohbet.js` TURLER'e `canli`. Öneri havuzu (merak): "İzmir’de hava nasıl?", "Dolar kaç TL?". "Hangi il ya da ilçe için bakayım?" sorusu geçmişte aynen geri gidiyor (değişiklik gerekmedi). Sahte API: dolar → TCMB, hava → Open-Meteo, "hava nasıl" → il sorusu, altın/borsa → kural. Gizlilik metni önerisi (yer/kur adı hizmetlere gider) kurucu + veli onayı bekliyor, YAYIMLANMADI.
- 2026-11-15 **Sesli sohbet modu:** `js/sesli_sohbet.js` + `#sesli` tam ekran. Giriş: yazı kutusu boşken mikrofonun yanında taş daire (`#sesli_giris`, dalga simgesi; yazı gelince gönder düğmesine bırakır; konuşma tanınamayan tarayıcıda gizli). Döngü: dinliyor → düşünüyor → konuşuyor → (tarayıcıda kendiliğinden) dinliyor. Küre: dinlerken nefes + yayılan halkalar, düşünürken küçülüp nabız, konuşurken her kelimede yaylı vuruş (`ses.js` `onboundary` → `kaan-ses-kelime`); altında büyük canlı metin (sen: gri sans, Kaan: serif, son ~320 karakter). Küreye dokun: konuşurken sözünü keser ve dinler, dinlerken bitirip gönderir. Alt: Duraklat (mikrofon) + Bitir (✕); Esc / Android geri kapatır. Sesli modda her cevap okunur (`sesliModAyarla`, okuma ayarından bağımsız). **Android uygulamasında** konuşma uygulamanın cihaz içi Dinle ekranıyla tanınır; site onu dokunuşsuz açamadığı için her tur küreye bir dokunuş ("Konuşmak için dokun"); dönen `#ses=1&soru=` mod açıkken hemen sorulur (`ana.js` → `sesliGelen`). Tam dokunuşsuz döngü için ileride kabukta Dinle'ye "sohbet" modu gerekir. Playwright: sahte tanıma + sahte okuma ile 390 + 1872 açık/koyu iki tur döngü, uygulama yolu: JS hatası yok. Gerçek cihazda denenmedi.
- 2026-11-15 **Ana ekran bileşeni (kabuk 0.4.0, versionCode 4, commit ff3dfe5 `ana`):** `products/mobil-kabuk` `KaanBileseni.java` + `res/layout/bilesen_kaan.xml` (4×1 hap: taş K + "Kaan’a sor" | mikrofon | taş sesli sohbet; renkler sitenin belirteçleri, values-night koyu; taş PNG'leri sitenin taş üreticisinden). Yazı → `#yeni=1`; mikrofon → Dinle(`bilesen=sor`) → `#yeni=1&gonder=1&ses=1&soru=` (doğrudan sorulur); taş → Dinle(`bilesen=sesli`) → `#yeni=1&sesli=1&ses=1&soru=` (sesli sohbet modunda). Site: `ana.js gelenSoru` `sesli`/`gonder` işaretleri. Yedek: dokunuşsuz sesli okuma engellenirse (`not-allowed`) sesli sohbet "Cevabı sesli okumam için dokun" der (`ses.js` `kaan-ses-engel`). Site tarafı Playwright'ta denendi (soğuk açılış + açık sekme + engel). **Android kodu DERLENMEDİ** (sunucuda JDK/SDK yok; laptop SSH kapalıydı): `~/bin/kaan-kabuk-pc gradlew.bat :app:installDebug --console=plain` ile derlenip telefonda denenecek.
- 2026-11-15 **Kabuk 0.4.0 telefona kuruldu** (debug, "Kaan (deneme)", Redmi 2201116SG Android 13): derleme ilk denemede başarılı; laptop adresi <yerel-ip>'e değişmişti (`~/bin/kaan-kabuk-pc`, `kaan-adb`, `kaan-pc` güncellendi). Bileşen sağlayıcısı telefonda kayıtlı (bilgi tembel yükleniyor). Gerçek telefonda `#yeni=1&sesli=1&ses=1&soru=Merhaba` → sesli sohbet açıldı, cevap geldi, okuma ENGELLENMEDİ ("okumam için dokun" yerine "Konuşmak için dokun"). Bulgu: Yenilikler (ve kullanıcı adı) penceresi sesli sohbetin üstüne açılıyordu → ikisi de artık `#sesli` kapalıyken açılır.

## 2026-11-15 gece — Sesli sohbet köprüsü (uygulamada sayfa yenilenmesi bitti)
- Sorun: Dinle'den siteye `#soru=…` adresiyle dönüş Brave'de sayfayı baştan yüklüyordu (sesli mod kapanıyordu); site Dinle'yi dokunuşsuz açamadığı için her tur dokunuş gerekiyordu.
- Çözüm: köprü `kapi/kopru.py` (bellek içi, 15 dk boşta silinir, diske yazmaz; denetim `kopru_denetim.py` 10/10) + nginx `/v1/kopru` (25 sn uzun bekleme). Site `js/kopru.js`: belirteci önceden alır, Dinle'yi `S.kopru=…;S.mod=tek|sesli` ile açar.
  - mod tek (mikrofon): söz yazı kutusuna gelir, Dinle kapanır, sayfa yüklenmez.
  - mod sesli: Dinle açık kalır; site cevabı (`yazi` ara metin, `cevap`, `hata`) Dinle'ye yollar; Dinle cihazın Türkçe sesiyle okur (TextToSpeech), "Sözünü kes" düğmesi, bitince kendiliğinden yeniden dinler. Sayfa okumaz (`okumaBastir`). Dinle kapanınca site sesli modu kapatır.
  - Köprü kurulamazsa / eski uygulama: eski adres yolu; sayfa yeniden yüklenirse sessionStorage `kaan.sesli_acik` ile sesli mod kendini yeniden açar.
- Uygulama 0.4.1 (versionCode 5): Dinle köprüsü + TTS, `BilesenEkle` (sistemin "ana ekrana ekle" penceresi; `kaan-bilesen:` şeması). Derlendi; telefon bağlı olmadığı için kurulmadı.
- Denemeler: `kopru_test.py` 10/10 (sahte API), tarayıcı sesli sohbeti eskisi gibi (sesli_test.py). Sürüm 20261115221913.

## 2026-11-16 — SEO Aşama 1 (plan: SEO_PLANI.md) + uygulama 0.4.1 telefonda
- SEO teknik temel bitti (ayrıntı SEO_PLANI.md §4). Tanıtım sayfaları artık temiz adreste; uygulama içi bağlantılar `/sss` vb. Sürüm 20261116081723.
- Telefon: 0.4.1 kuruldu (köprülü sesli sohbet). Bileşen MIUI/HyperOS "Araç ekle" listesinde ÇIKMIYOR ve `requestPinAppWidget` sessizce yok sayılıyor.
  - Alıcı exported=true yapıldı, sonuç değişmedi.
  - Sıradaki: MIUI'nin üçüncü taraf bileşen listesini incele (uygulama simgesine uzun basma; launcher önbelleği).
- 2026-11-16: Uygulamadaki sesli sohbet artık TEK EKRAN (kullanıcı: "aşağıdan gelen menü gelmesin"). Dinle `mod=sesli` iken alttan sayfa yerine sitenin #sesli ekranının aynısını çizer.
  - Görünüm: başlık, taş küre, halkalar, durum, büyük metin. Cevap serif, senin sözün gri.
  - Düğmeler: duraklat ve bitir. Küreye dokunmak: dinlerken "bitti", konuşurken sözünü kes, beklerken dinle.
  - Tek-soru mikrofon akışı eskisi gibi alttan sayfa. Telefonda iki temada görüldü.
