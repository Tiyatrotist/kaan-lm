# Geri bildirim ve cevap değerlendirme sistemi — sözleşme (taslak, 2026-10-15)

Amaç: beta test kullanıcılarının (şimdilik 1–2 kişi) sohbetlerinden, **rıza verilen** soru-cevap çiftlerini yönetici hesabıyla puanlamak
(doğruluk/doğallık/düzeltme) ve bunları modeli geliştirmek için kullanmak. Bu belge üç sohbetin iş bölümünü ve veri biçimini sabitler.
Çelişirse `ARAYUZ_KURALLARI.md` §6 + bu belge birlikte okunur; sohbet içeriği saklama kararı **yalnızca bu belgedeki rıza kurallarıyla** devreye girer.

## 1. İş bölümü (çakışmayı önler)
| Kim | Yapar | Dokunmaz |
|---|---|---|
| **Beta/kapı sohbeti** | Depolama (ayrı SQLite), rıza kaydı, yönetici rolü, uç noktalar (§4), nginx'te bu yolların gövdesini kapıya iletme, silme talebi, yedek uyumu | model/eğitim |
| **Arayüz sohbeti** | Rıza anahtarları (hesap ayarları), cevap altında "Paylaş" ve 👍/👎, **yönetici paneli** (liste, puanlama, düzeltme yazma, özet) | API/nginx/DB |
| **Model sohbeti (ben)** | Dışa aktarma ve eğitim verisine dönüştürme (`source/veri/geri_bildirim.py`), PII taraması, eğitim/ölçüm ayrımı, rapor | kapı, arayüz |

## 2. Gizlilik ve rıza (zorunlu)
- **İki ayrı, geri alınabilir izin:** (a) "Cevapları **değerlendirme** için paylaş", (b) "Paylaştıklarım **modeli eğitmek** için de kullanılabilir". (b) kapalıysa kayıt `egitim_izni=0` kalır ve **eğitime asla girmez**.
- **Varsayılan AÇIK, isteyen kapatır (kullanıcı kararı, 2026-10-15).** Ancak izinler sessizce açılmaz: ilk girişte bir **bilgilendirme
  penceresi** iki anahtarı *açık* hâlde gösterir, ne gönderildiğini ve nasıl silineceğini söyler; kullanıcı orada kapatabilir.
  Kullanıcı **"Devam et" diyene kadar hiçbir şey saklanmaz** (sunucu `riza_zamani` boşken otomatik paylaşımı reddeder). Pencere Esc ile
  kapatılırsa da hiçbir şey kaydedilmez, bir sonraki açılışta yeniden gelir. Sonrasında iki izin de *Ayarlar → Hesap*'tan istendiği an kapatılır.
  *Hukuki not:* KVKK'da önceden işaretli kutu tek başına "açık rıza" sayılmayabilir; bu yüzden kişi bilgilendirilir ve "Devam et" ile
  etkin bir onay verir, onay zamanı ve metin sürümü `riza_gecmisi`nde saklanır. Beta yalnızca davetli tanıdıklarla sınırlı kaldığı sürece
  bu yaklaşım kullanılır; geniş kitleye açılmadan önce yeniden değerlendirilir.
- Paylaşım **cevap bazlı** ya da (a) açıkken otomatik; kullanıcı her kaydı kendi listesinden **silebilir** (silme talebi en geç 7 gün; hesap silinince tümü silinir).
- Aydınlatma metni + açık rıza: veri sorumlusu, amaç (model geliştirme), saklama süresi, silme yolu yazılı olmalı. **Test kullanıcılarına (abi/arkadaş) yazılı bilgi verilir** (mesaj yeterli) ve rızaları kaydedilir.
- Veri **ayrı dosyada** (`runtime/beta/geri_bildirim.sqlite3`, izin 600), `kapi.sqlite3` ile karışmaz. **Drive/bulut yedeğine girmez**; yalnızca yerel yedek (6 saatte bir tutarlı kopya).
- Kullanıcıya görünen tanımlayıcı yok: `kullanici_ozeti` = kapı kullanıcı kimliğinin tuzlu özeti. E-posta/ad bu tabloda bulunmaz.
- Kullanıcılara "yazdığınız kişisel bilgiler (telefon, adres, T.C. no) paylaşmayın" uyarısı gösterilir; dışa aktarmada otomatik PII taraması (telefon, e-posta, 11 haneli numara) yine yapılır, şüpheliler atılır.

## 3. Veri modeli (`degerlendirme` tablosu; alan adları sabit)
| Alan | Tür | Not |
|---|---|---|
| `id`, `zaman` | int, ISO-8601 | |
| `kullanici_ozeti` | text | tuzlu özet |
| `model_surum` | text | `/v1/model` → `surum` (örn. `v0.3.2`) |
| `ayar` | json | `{"sicaklik":…, "kaynakli":bool, "tekrar_yasagi":n}` |
| `baglam` | json | cevaptan önceki en çok **6** mesaj `[{"rol","icerik"}]` |
| `soru`, `cevap` | text | son kullanıcı mesajı ve modelin cevabı |
| `tur`, `kaynaklar` | text, json | API cevabındaki `tur` ve `kaynaklar` |
| `kullanici_puani` | int \| null | +1 / -1 (👍/👎) |
| `egitim_izni` | 0/1 | rıza (b) |
| `durum` | text | `yeni` \| `degerlendirildi` \| `atlandi` |
| `dogruluk` | int \| null | **0 = yanlış, 1 = kısmen, 2 = doğru, 9 = değerlendirilemez** |
| `dogallik` | int \| null | 1–5 (Kaan-Konuşma-Test ile aynı ölçek) |
| `hata_etiketleri` | json | `uydurma, alakasiz, tekrar, anlamsiz, kimlik_hatasi, dilbilgisi, guvensiz, cok_uzun, kaynak_yok_ama_cevapladi` |
| `ideal_cevap` | text \| null | yöneticinin yazdığı **doğru/ideal** cevap (en değerli alan) |
| `not`, `degerlendiren`, `degerlendirme_zamani` | text | |

**Doğruluk oranı** (panelde sürüm × tür bazında): `(doğru + 0,5 × kısmen) / (doğru + kısmen + yanlış)`; `9` hariç. Doğallık ortalaması ayrı.

## 4. Uç noktalar (öneri; kesin biçimi kapı sohbeti belirler, alan adları §3'e uyar)
- Kullanıcı: `POST /v1/riza` (a,b), `POST /v1/paylas` (§3'teki kullanıcı alanları), `GET/DELETE /v1/paylas/...` (kendi kayıtları).
- Yönetici (rol ≠ kullanıcı, ayrı yetki): `GET /v1/yonetim/liste?durum=yeni&surum=…`, `POST /v1/yonetim/degerlendir/{id}`, `GET /v1/yonetim/ozet`.
- **Model API'si (8750) değişmez** ve sohbet içeriği saklamaz: arayüz çiftleri kendisi toplayıp kapıya yollar.

## 5. Eğitimde nasıl kullanılır (benim tarafım; dürüst beklenti)
Hacim küçük: iki test kullanıcısı, günlük 20 mesaj kotasıyla en çok ~40 çift/gün; haftalarca sürse yüzlerce çift. **Tek başına modeli yeniden eğitmeye yetmez**, ama:
1. **Hata keşfi:** gerçek kullanıcının neyi nasıl sorduğu; Kaan-Konuşma-Test'e yeni kategori/senaryo eklenir.
2. **Gerçek kullanıcı testi (kapalı küme):** puanlanmış çiftlerin %20'si (sabit karma ile) **yalnızca ölçüm** için ayrılır, eğitime girmez.
3. **Eğitim verisi (yalnız `egitim_izni=1`):** (i) `ideal_cevap` olan çiftler → SFT (insan yazımı; Görev 6'nın ≥500 insan diyaloğuna sayılır), (ii) `yanlış + ideal_cevap` → tercih çifti (seçilen/reddedilen) ileride DPO için, (iii) yüksek puanlı (doğru + doğallık ≥ 4) model cevapları düşük ağırlıkla.
   Modelin **yanlış/kötü cevabı asla** eğitim hedefi olmaz.
4. Döngü: ölç → düzelt → eğit → aday modelde (8753) dene → ölç. Her sürümün oranı panelde yan yana görünür.

## 6. Uygulanan biçim (kapı + arayüz, 2026-10-15)
Durum: **çalışıyor** (kapı `products/kapi/geri_bildirim.py`, arayüz `dist/js/geri_bildirim.js` + `dist/yonetim/`). Model API'si (8750) değişmedi.
- **Depolama:** `runtime/beta/geri_bildirim.sqlite3` (600), tablo `degerlendirme` — alan adları §3 ile birebir; ek alan `istemci_id`
  (arayüzdeki mesaj kimliği; aynı cevap ikinci kez gelirse yalnızca `kullanici_puani` güncellenir). `kullanici_ozeti` =
  HMAC-SHA256(tuz, kullanıcı kimliği)[:32]; tuz `/srv/secrets/kaan/geri_bildirim_tuz`. `kaynaklar` = `[{baslik, kaynak}]` (alıntı metni yok).
  `ayar` = `{sicaklik, top_k, top_p, tekrar_cezasi, en_fazla_token, kaynakli}` (+ `tekrar_yasagi` yalnızca sayıysa). `baglam` soruyu da içerir (son öğe).
- **Rıza:** `kapi.sqlite3` → `kullanicilar.riza_degerlendirme / riza_egitim / riza_zamani`, her değişiklik `riza_gecmisi`nde (metin sürümü `2026-10-15b` = varsayılan açık + ilk giriş penceresi; `2026-10-26` = kapalı gelir, kullanıcı kendisi açar).
  `GET /v1/ben` → `riza: {degerlendirme, egitim, onaylandi}`; `onaylandi=false` iken ikisi de `true` (varsayılan) gösterilir ama sunucu hiçbir şeyi otomatik kabul etmez.
  `egitim_izni` paylaşım anında rızadan alınır; (b) açılıp kapatılınca kullanıcının **tüm** kayıtlarında güncellenir.
  (a) kapalıyken yeni kayıt ancak `acik_onay: true` ile (kullanıcı o cevap için menüden onay verdi) kabul edilir.
- **Rol:** `kullanicilar.rol` (`kullanici|yonetici`). Yönetici yapma: `kapi_yonet.py rol <kimlik> yonetici` ya da `davet --yonetici`.
  kurucu'nın davet kodu yönetici olarak işaretli.
- **Uç noktalar (nginx :8751 → kapı :8754; dakikada 60 istek):** `POST /v1/riza {degerlendirme, egitim}` · `POST /v1/paylas` ·
  `GET /v1/paylas` (kendi kayıtları) · `DELETE /v1/paylas/{id}` · `DELETE /v1/paylas` (hepsi) · `GET /v1/yonetim/liste?durum=yeni|degerlendirildi|atlandi|hepsi&surum=&tur=(- = tür yok)&once=<id>&sinir=` ·
  `POST /v1/yonetim/degerlendir/{id} {durum, dogruluk, dogallik, hata_etiketleri, ideal_cevap, not}` · `GET /v1/yonetim/ozet` (sürüm × tür, §3 formülü).
  `GET /v1/ben` artık `kullanici.rol`, `riza`, `paylasim_sayisi` da döner.
- **Silme:** kullanıcı kayıtlarını hemen siler (7 gün beklemez); `kapi_yonet.py sil` hesapla birlikte tüm kayıtlarını siler.
- **Yedek:** `source/hatlar/yedekle.sh` → `/srv/backups/geri-bildirim/` (yalnız yerel, Drive klasörünün DIŞINDA, son 8 kopya).
- **Dışa aktarma için (model sohbeti):** veriyi salt-okunur açın (`file:...?mode=ro`); eğitime yalnız `egitim_izni=1`, ölçüme `durum='degerlendirildi'`.

## 7. Ek: senaryo adayları, otomatik ölçüler, token hakkı (tasarım, 2026-10-15)
- **Otomatik ölçü:** panel her paylaşılan cevap için çekirdeğin `source/degerlendirme/konusma.py` işlevlerini (salt-okunur içe aktarma)
  çalıştırır: `dongu_var_mi`, `tekrar_ngram_orani(…, 3)`; sürüm bazında `rapor()` ile **gerçek kullanım** ölçüleri çıkar ve
  `data/degerlendirme/raporlar/*.json` (Kaan-Konuşma-Test) ile yan yana gösterilir. Sürüm eşleşmesi: rapor anahtarı sürüm içeriyorsa o
  (ör. `yasakli_v0.3.2` → v0.3.2), yoksa model klasörü (`kaan-kucuk-v0.3` → v0.3). **Çekirdekten rica:** raporlara `surum` alanı yazılırsa tahmine gerek kalmaz.
- **Senaryo adayı:** `degerlendirme.senaryo_kategori` (10 Kaan-Konuşma-Test kategorisinden biri) + `senaryo_notu` (beklenen_not).
  `GET /v1/yonetim/senaryo-adaylari.csv` → `sablon/senaryolar_bos.csv` sütunları (`kategori,yazar=beta,k1..k4,a1..a3,beklenen_not`).
  **Kural:** `senaryo_kategori` dolu kayıtlar YALNIZCA ölçüm içindir; dışa aktarıcı bunları **eğitime almamalı** (sızıntı).
- **Günlük hak artık TOKEN:** `products/kapi/hak.py`. `POST /v1/sohbet` nginx'ten kapıya gider; kapı oturum + hak denetler, `en_fazla_token`'ı
  kalan hakka göre kırpar (`X-Kapi-Kirpildi: 1`), akışı API'ye aynen iletir, bitince yeni kullanıcı mesajı + `bitti.token_sayisi`
  kadar düşer (durdurmada akan metin sayılır). Tokenizer: `releases/guncel/tokenizer.model` (mtime değişince kendiliğinden yeniden yüklenir).
  Varsayılan 8.000 token/gün (eski 20 mesaj × 400), panelden ayarlanır. İçerik yalnızca bellekte geçer, saklanmaz.

## Avukat görüşü: yurt dışı ve yaş (2026-10-26, tasarım yazdı → çekirdek okusun)

Avukatın ham notu (WhatsApp, kullanıcı iletti): yurt dışına veri göndermek sorun olabilir; **gerçekten anonim** gönderilebiliyorsa ve KVKK
ihlali yoksa olur. **18 yaşından küçükler için veli onayı şart** (kimlik doğrulamalı e-sözleşme).

Çekirdek için bağlayıcı sonuç (dışa aktarıcı `source/veri/geri_bildirim.py` henüz yazılmadı; o yazılırken):
1. **Kaggle (ABD) = yurt dışı.** Geri bildirim kaydı Kaggle'a yalnızca **anonim** hâliyle gider: `kullanici_ozeti`, `istemci_id`, `zaman`,
   `degerlendiren`, `not` alanları hiç çıkmaz; metin alanlarında (soru, cevap, bağlam, ideal_cevap) e-posta, telefon, TC kimlik no, IBAN,
   adres/plaka kalıbı ve kişi adı şüphesi olan kayıt **atlanır** (maskeleyip göndermek değil, hiç göndermemek; küçük veri, kayıp az).
   Kalan kayıtlar yönetici puanlamasından geçmiş olmalı (`durum` değerlendirildi) — elle bakılmış olur.
2. **Yaş:** 18 yaş altı şüphesi olan (doğrulanmamış) kullanıcıların kayıtları eğitime girmez (2b). Karar bekleniyor (kullanıcı + avukat):
   avukatın ilk önerisi (kurumsallaşana kadar): veliyle **selfie doğrulaması**; tasarım akışı önerip avukata sordu. Karar gelince `kapi.sqlite3`'e yaş/veli alanı eklenir, burada yazılır.
2b. **KARAR (avukat + kullanıcı, 2026-10-27):** anonimlik yeterli (Kaggle ve altyapı). Veli onayı YOK: kapı sohbet mesajlarını süzgeçten
   geçirir, 18 altı ifadesi görünce yüz (hareketli selfie) ile yaş doğrulaması ister (`kapi/yas.py`). `kapi.sqlite3 → kullanicilar.yas_durumu`
   = NULL (süzgeç bir şey görmedi) | `gerekli` (18 altı şüphesi, doğrulanmadı) | `dogrulandi` (18+). **Dışa aktarıcı `yas_durumu='gerekli'`
   olan hesapların kayıtlarını ALMASIN** (doğrulanınca alınabilir). Kayıtlarda yalnız `kullanici_ozeti` var → `geri_bildirim.kullanici_ozeti(id)`.
3. Bugünkü durum: `degerlendirme` 153 kayıt, hepsi `egitim_izni=1` (eski, açık gelen izinle; avukat: yeniden sormaya gerek yok).
   **Hiçbiri henüz sunucudan çıkmadı**; yaş kararı netleşmeden dışa aktarma.
