# Kaan Arayüzü — Sistemle Uyum Kuralları (v1)

Bu belge, arayüzü (web UI, bot, panel) geliştiren oturumların **uyması gereken** kurallardır. Model/eğitim/sunucu tarafı
ayrı bir oturumda yönetilir; arayüz yalnızca aşağıdaki sözleşmeden konuşur. Çelişki olursa bu belge geçerlidir;
değişiklik gerekiyorsa **önce model/sistem oturumuna sorun** (bkz. §10).

## 1. Mimari (değiştirilemez)
```
Tarayıcı ──► nginx :8751 ──┬─ statik dosyalar (products/arayuz/dist)
                           └─ /v1/*  ──► Kaan API :8750 ──► Model (CPU)
```
- Arayüz modele, checkpoint'e, veriye **doğrudan erişmez**; yalnızca `/v1/...` yolunu çağırır.
- **Her zaman aynı kökene göreli yol kullanın:** `fetch('/v1/sohbet', ...)`. `127.0.0.1:8750` gibi mutlak adres YAZMAYIN
  (kullanıcının tarayıcısında `127.0.0.1` kendi bilgisayarıdır). Tek bir sabit olsun: `API_TABANI = '/v1'`. CORS gerekmez.
- **Sohbet kapı vekilinden geçer (2026-10-15):** `POST /v1/sohbet` nginx :8751 → kapı :8754 (oturum + günlük token hakkı, `en_fazla_token` kırpma) → API :8750. 8751'den test oturum ister; API'yi doğrudan 8750'den deneyin.
- Kullanıcı arayüze kendi bilgisayarından SSH tüneliyle girer: `ssh -L 8751:127.0.0.1:8751 tserver@<yerel-ip>`, sonra
  `http://localhost:8751`. (LAN'a açılması §6'daki gibi sistem oturumunun kararıdır.)
- Ayrılmış portlar: **8750** API, **8751** arayüz (nginx), **8752** ADAY API ve **8753** ADAY arayüz (sistem oturumu, aşağıdaki §11), **8754** davet kodu kapısı (`products/kapi/`, beta/kullanıcıya açma sohbeti; 8751'de `/v1/` bu kapıdan geçer), 8755–8759 ileride. Başka port açmayın; 22, 53, 5678 (n8n), 9090, 11434 (Ollama) kullanımda.

## 2. Klasör ve dokunulmazlar
- Arayüz kodu YALNIZCA `<kok>/products/arayuz/` içinde. Kendi git deposu olsun (`git init` orada).
- **Dokunmayın:** `source/`, `config/`, `data/`, `workspaces/`, `releases/`, `runtime/`, `/srv/secrets/`, `/srv/opt/containers/`
  (docker, n8n, postgres, redis), `~/.config/systemd/user/kaan-*.service` (kendi servisiniz hariç).
- `sudo` kullanmayın, sistem paketi kurmayın. Sunucuda **Node/npm yok**: derleme adımı gerektirmeyen **saf HTML/CSS/JS**
  (ES modülleri) kullanın. Kütüphane gerekiyorsa dosyayı projeye kopyalayın (**harici CDN yok**, bkz. §6).
- Sunma **hazır**: `kaan-arayuz.service` (kullanıcı systemd, nginx) `products/arayuz/dist/` klasörünü sunar ve `/v1/` yolunu
  API'ye yönlendirir (SSE için tamponlama kapalı). **Siz yalnızca `dist/` içeriğini yazın**; `nginx.conf`'a ve servise dokunmayın
  (değişiklik gerekirse §10). Dosyalar anında yansır, yeniden başlatma gerekmez. İstek günlüğü kasten tutulmaz; hata günlüğü:
  `<kok>/logs/kaan-arayuz.log`. Yer tutucu `dist/index.html`'i kendi sayfanızla değiştirin.
- Güvenlik başlığı (CSP) `default-src 'self'` olduğundan satır içi betik (`<script>…</script>`), harici kaynak ve `eval` çalışmaz:
  betikleri ayrı `.js` dosyası olarak yazın (`<script type="module" src="...">`). `style` satır içi serbest.

## 3. API sözleşmesi (v1)
Hata biçimi (tüm uç noktalar): `{"hata": {"kod": "...", "mesaj": "..."}}` — `mesaj` Türkçedir ve kullanıcıya gösterilebilir.

| Uç nokta | Amaç |
|---|---|
| `GET /v1/saglik` | `{durum: "hazir"\|"yukleniyor", mesgul: bool, surum, calisma_sn}` — açılışta ve 10 sn'de bir sorgulayın |
| `GET /v1/model` | `{ad, surum, model_klasoru, parametre_sayisi, baglam_uzunlugu, uyari, ...}` — sürümü ekranda gösterin, **sabit yazmayın**. `surum` kısa etiket (örn. `v0.3.2`, doğrudan "Kaan · v0.3.2" diye basılabilir), `model_klasoru` tam ad (örn. `kaan-kucuk-v0.3.2`, yalnızca ayrıntı/hata ayıklama için) |
| `GET /v1/modeller` | **model seçici (2026-10-16):** `{varsayilan, modeller: [{surum, model_klasoru, parametre_sayisi, onerilen, aciklama, varsayilan}]}`; yayındaki model her zaman ilk sıradadır |
| `POST /v1/sohbet` | sohbet; aşağıda |
| `POST /v1/belge` `{ad (≤120), metin}` | belge oluşturur → `{belge_id, karakter, bitis}` (`bitis` unix sn; son kullanımdan 2 saat) |
| `POST /v1/belge/{id}/ekle` `{metin}` | sonraki parça (≤ 24.000 karakter) → `{karakter}` |
| `POST /v1/belge/{id}/hazir` | dizinler → `{belge_id, parca_sayisi, karakter, ozet: [cümle…], bitis}` |
| `DELETE /v1/belge/{id}` | siler → 204 |

**Belge analizi (2026-11-23, tasarım: `products/BELGE_SOZLESMESI.md`):** Ataç düğmesini yalnız `GET /v1/saglik` → `belge: true` (ya da `/v1/model` → `ozellikler.belge`) varsa gösterin. Metni tarayıcıda çıkarın (PDF sayfalarını `\f` ile birleştirin; sayfa bilgisi kaynaklara gelir), parça parça yollayın, `hazir`'dan sonra her sohbet isteğine `"belge_id": "..."` ekleyin. Belge varken cevap: `gorevli: "belge"`, `kaynaklar: [{"parca": i, "sayfa": s|null, "metin": ilk 160 karakter}]` (`baslik`/`kaynak` YOK); "özetle / ne anlatıyor" → model çağrılmadan "Belgenin öne çıkan noktaları:\n- …"; belgede yoksa "Bu bilgi belgede geçmiyor." Hatalar: 410 `belge_yok` (belge/süre; "Belgenin süresi doldu, yeniden ekle" deyin; sohbette de), 413 `belge_cok_buyuk` (belge ≤ 300.000 karakter), 400 boş metin, 409 `belge_hazir_degil` (`hazir` çağrılmadan sohbet). `istem_token` belge pasajlarını da içerir. Belge sınırlarında `X-Kaan-Plan` kullanılmaz (bu yol kapıdan geçmiyor).

**Sunucu dinlenmesi (2026-10-16):** Sunucu aşırı ısındığında (veya ayarlanırsa gece saatlerinde) `POST /v1/sohbet` → 503 `{"hata": {"kod": "dinleniyor", "mesaj": "…"}}` döner; `mesaj`'ı olduğu gibi gösterin (hata kırmızısı değil, bilgi notu tonu), birkaç dakika sonra yeniden denenebilir. `GET /v1/saglik` → `dinleniyor: bool` (giriş ekranında "Kaan dinleniyor" göstermek için).

`POST /v1/sohbet` isteği:
```json
{"mesajlar": [{"rol": "sistem|kullanici|asistan", "icerik": "..."}],
 "sicaklik": 0.4, "top_k": 50, "top_p": 0.95, "tekrar_cezasi": 1.15, "en_fazla_token": 120, "akis": true}
```
- `mesajlar`: 1–20 adet, her `icerik` 1–2000 karakter. İlk mesaj `sistem` değilse sunucu varsayılanı ekler; **sistem mesajını
  kullanıcıya yazdırmayın/değiştirtmeyin** (varsayılanı kullanın). Sohbet geçmişini **arayüz tutar** ve her istekte gönderir;
  bağlama (`/v1/model` → `baglam_uzunlugu`; sabit yazmayın, sürümle değişir) sığmazsa sunucu en eski mesajları eler.
- **`sicaklik` artık isteğe bağlı (2026-10-16):** gönderilmezse modelin önerdiği değer kullanılır (`GET /v1/model` → `onerilen.sicaklik`; v0.3.2: 0.4, yeni sohbet modelleri v0.3.3+: 0.7). **Arayüz sicaklik GÖNDERMESİN** (sabit 0.4 yeni modelde kalıplı/tekrarlı cevap verir; ölçüldü). Elle ayar sunulacaksa varsayılanı `onerilen.sicaklik` olsun. `en_fazla_token` 1–600 (öneri 120); plana göre kırpılır: `X-Kaan-Plan` (kapı koyar; yoksa ücretsiz) ücretsiz 300, başlangıç 450, artı 600. Üretim sırası da plana göre öncelikli (60 sn bekleyen bilet 1 puan yaşlanır). Yanıta yeni alan yok (kırpmayı kapı `X-Kapi-Kirpildi` ile bildirir).
- **`model` (isteğe bağlı, 2026-10-16):** `GET /v1/modeller` listesindeki bir `surum` (örn. `"v0.3.3"`). Gönderilmezse yayındaki model
  cevaplar. Listede olmayan değer → 422 `bilinmeyen_model`. Her cevapta (ve akışın `bitti` olayında) cevabı veren sürüm `model` alanında
  döner. **Model seçici:** liste 1 öğeliyse seçiciyi GİZLEYİN; 2+ öğede gösterin (varsayılanı `varsayilan: true` olan; `aciklama` kısa
  alt yazıdır, boş olabilir). Seçimi sohbet başına saklayın; seçilen sürüm listeden kalkarsa varsayılana dönün. Her model kendi
  `onerilen.sicaklik` değerini kullanır, seçici değişince `sicaklik` göndermeyin. Sohbet sürerken model değiştirmek serbesttir.
  Not: şu an liste tek öğelidir (v0.3.3); v0.4 yayına girince v0.3.3 ek seçenek olarak kalacak.
- **`kaynakli` (isteğe bağlı; 2026-10-19'dan beri GÖNDERMEYİN — sunucu karar verir):** gönderilmezse sunucunun **niyet yönlendiricisi**
  son mesaja bakar: bilgi sorusuysa ("Fotosentez nedir?", "Ankara'nın nüfusu kaç", takip sorusu "peki kurucusu kim?") kaynaklı,
  sohbetse ("canım sıkılıyor", "sen insan mısın?") kaynaksız cevaplar. `true`/`false` gönderilirse istemci zorlar (ör. kullanıcının
  açıkça seçtiği "Kaynaklarla cevapla" anahtarı). Her cevapta (ve akışın `bitti` olayında) **`niyet`** alanı döner:
  `"sohbet" | "bilgi" | "gercek_zamanli" | "kriz" | "destek" | "bilinemez"` (`bilinemez`: cebimdeki para, başkasının anlık durumu, şans/kesin gelecek gibi bilinemeyecek sorularda model çağrılmadan sabit dürüst cevap, `tur:"kural"`; bilgi amaçlı; arayüz göstermek zorunda değil, bilinmeyen değeri yok sayın).
  **`niyet: "konu_disi"` (2026-11-13) API'den gelmez, kapı üretir** (`products/kapi/konu.py`: güncel siyaset, futbol): `tur:"kural"`,
  `gorevli:null`, `token_sayisi:0`, kota harcanmaz. 8750'ye doğrudan ölçümde görünmez; 8751/kapı üzerinden görünür.
  **`tur:"kaynak_cumlesi"` tanım sorularında (2026-11-13):** "X kimdir/nedir" + konu maddesi bulunduysa model çağrılmadan maddenin
  ilk cümlesi "Kaynaklara göre: …" ile döner (akışta tek `parca`). Uygun cümle yoksa "Verilen kaynaklarda bu bilgi yok." döner.
  **`tur:"canli"` (2026-11-15, canlı veri):** `niyet:"gercek_zamanli"` sorularında model çağrılmadan saat/tarih, hava durumu
  (Open-Meteo), döviz kuru (TCMB) ve son depremler (AFAD) şablonla döner; altın/borsa/haber hâlâ `tur:"kural"` sabit cevabıdır.
  Kaynak kartında `kaynak` `"Open-Meteo"`, `"TCMB"` ya da `"AFAD"` olabilir ve **yeni isteğe bağlı `adres` alanı** gelir (kaynağın
  sayfası; bağlantıyı bundan kurun, Viki adresi uydurmayın). Saat/tarih cevabında `kaynaklar:[]` ve `gorevli:null`, diğerlerinde
  `gorevli:"bilig"`. Yer söylenmeden hava sorulursa Kaan "Hangi il ya da ilçe için bakayım?…" diye sorar (`tur:"canli"`, kaynak yok);
  kullanıcının cevabını (ör. "İzmir") almak için **sohbet geçmişini bu soru metni dahil aynen geri gönderin** (destek sorusu gibi).
  Akış: kaynak varsa ilk olay `kaynaklar`, sonra tek `parca`, sonra `bitti`.
  **`gorevli` (2026-10-19, Alfabe):** cevabı Kaan'ın hangi görevlisi verdi; her cevapta ve akışın `bitti` olayında döner:
  `"bilig"` (kaynaklarda aradı: kaynaklı/sözlük/metin cevapları), `"ukus"` (isteği anlayıp sabit cevap verdi: güncel bilgi uyarısı,
  kriz), `null` (Kaan'ın kendisi, sohbet). Arayüz küçük bir satırla gösterebilir ("Bilig kaynaklarda aradı"). **`niyet: "kriz"` ya da `"destek"` iken
  görevli satırını GÖSTERMEYİN.** Bilinmeyen değer gelirse yok sayın (ileride `sav`, `bitig`, `kork` eklenebilir).
  **Kriz (`niyet: "kriz"`, `tur: "kural"`):** kendine zarar / yaşamak istememe ifadelerinde model çağrılmaz; sabit, sakin, **112**
  yönlendirmeli bir cevap döner. Bunu normal Kaan balonu gibi gösterin (uyarı kırmızısı, emoji, ek düğme yok); metni değiştirmeyin.
  **Destek (`niyet: "destek"`, `tur: "kural"`, 2026-10-20):** "kötü hissediyorum", "moralim bozuk" gibi belirsiz zor anlarda Kaan
  önce sorar: ne oldu, ne kadar kötü. Kullanıcının sonraki cevabı ağırsa kriz cevabı, değilse normal sohbet gelir. Bunun için
  **sohbet geçmişini (Kaan'ın soru metni dahil) aynen geri gönderin**; metni değiştirirseniz sunucu sorunun sorulduğunu anlamaz.
  Kriz gibi normal Kaan balonu.
  `true` iken: sunucu soruyla Vikipedi'de arar ve cevabı bulduğu kaynaklara dayandırır. Kaynak bulunamazsa
  model "Verilen kaynaklarda bu bilgi yok." diyebilir; **bunu hata gibi göstermeyin**, dürüst bir cevap olarak gösterin.
  `GET /v1/model` → `ozellikler.kaynakli` `false` ise bu mod kullanılamaz (gönderseniz de yok sayılır). **Şu an `true`; v0.3 ile
  hazır ve test edildi. Bilgi soruları için `kaynakli: true` göndermenizi öneririz** (kaynaksız moda göre çok daha az uydurur).
  Cevap/son olayda `tur` alanı: `"model"` (modelin kaynaktan özeti), `"kaynak_cumlesi"` (model cevaplayamadı; ilgili cümle
  kaynaktan **aynen** alındı, metin "Kaynaklara göre: …" ile başlar), `"kural"` (güncel bilgi gerektiren soruya ya da kriz ifadesine sabit cevap; model
  çağrılmaz, kaynak yoktur), `"sozluk"` (sözlük girdisinin ilk anlamları, kaynaktan doğrudan; kaynak kartı Vikisözlük), `"metin"`
  (eser/türkü/kanun metni, kaynaktan doğrudan; çok satırlı olabilir: satır sonlarını **koruyarak** düz metin basın, kaynak kartı Vikikaynak).
  Kaynak kartındaki `kaynak` değeri artık `"Vikipedi"`, `"Vikisözlük"` veya `"Vikikaynak"` olabilir; kartta kaynağın adını gösterin. `kaynak_cumlesi` ve `model` cevaplarının yanında kaynak kartlarını göstermek zorunludur; `kural`
  cevabını normal bir uyarı balonu gibi gösterin. Ayrıca ilk token ~0.5-1.5 sn'de gelir (KV önbelleği sayesinde).
  Cevapta `kaynaklar: [{"baslik": "...", "metin": "...", "kaynak": "Vikipedi"}]` döner (kaynaksız modda `[]`).
  Akışta kaynaklar **ilk olay** olarak gelir: `data: {"kaynaklar": [...]}` (token olaylarından önce). Arayüz bunları cevabın altında
  "Kaynaklar" olarak, başlık + kısa alıntıyla göstermelidir; kaynak metni **düz metin** basılır. Kaynaklı mod biraz yavaştır
  (istem uzar): ilk token ~2-5 sn gecikebilir, "kaynaklar aranıyor…" göstergesi koyun.
- `akis: false` → `{"cevap": "...", "token_sayisi": n, "istem_token": n, "sure_ms": n, "bitis_nedeni": "dur|uzunluk"}`. `istem_token` = modele giden gerçek istem uzunluğu (sistem + RAG kaynakları + geçmiş); model çağrılmayan cevaplarda (`kural`, `sozluk`, `metin`) 0. Akışta `bitti` olayında da bulunur.
- `akis: true` → `text/event-stream`; her olay `data: {"parca": "..."}`, sonda `data: {"bitti": true, "token_sayisi", "sure_ms", "bitis_nedeni"}`.
  Üretim sırasında sunucu hatası olursa akışın içinde `data: {"hata": {"kod": "uretim_hatasi", "mesaj": "..."}}` olayı gelir
  (HTTP durumu o zamana kadar 200'dür; bu olayı mutlaka işleyin). `bitis_nedeni`: `dur` (model bitirdi), `uzunluk` (token sınırı).
  **Varsayılan olarak akış kullanın.** `fetch` + `ReadableStream` ile okuyun (`EventSource` POST yapamaz).
- **Üretim sırası (2026-10-16):** CPU'da aynı anda tek cevap üretilir; istekler **ilk gelen ilk** sırayla bekler. Akışta (`akis: true`)
  sıra bekleyen istek, üretim başlamadan önce `data: {"sira": N}` olayları alır. **N = önündeki istek sayısı** (sürmekte olan üretim dahil;
  `N=1` → "sıradaki sensin", `N=2` → "önünde 1 kişi daha var"). Olay yalnızca N **değiştiğinde** gönderilir; sıra gelince bir kez
  `{"sira": 0}` gelir ve ardından normal `parca`/`bitti` olayları başlar. Hiç beklemeyen istek `sira` olayı **almaz** (arayüz bunu varsaymasın).
  Olay sırası: varsa `kaynaklar` → (beklediyse) `sira` olayları → `sira: 0` → `parca`… → `bitti`. Bekleme `BEKLEME_SN` (120 sn) aşılırsa akışın içinde
  `{"hata": {"kod": "mesgul", ...}}` gelir ve akış biter (HTTP 200 olarak başlamıştır). Beklerken bağlantı kesilirse istek sıradan düşer.
  Akışsız (`akis: false`) istek sırayı sessizce bekler; süre aşılırsa eskisi gibi HTTP 503 `mesgul` döner. Kapı bu olayları değiştirmeden iletir.
- Hata kodları: `gecersiz_istek` (422), `baglam_asildi` (422), `mesgul` (503), `hazir_degil` (503).

Performans gerçekleri (CPU, tek üretim kilidi): ≈ 8 token/sn; 120 token ≈ 15 sn. Bu yüzden:
- Gönder düğmesini cevap bitene kadar kapatın; "Kaan yazıyor…" göstergesi koyun; `sira` olayı gelirse "Sıradasın (N. sıra)" gösterin.
  `mesgul` (akış içi hata olayı ya da 503) gelirse "Kaan şu an çok yoğun" deyip **kullanıcı isterse** yeniden denesin (otomatik
  yeniden deneme sırayı arkaya atar; en fazla 1 kez).
- Kullanıcı "Durdur" derse `AbortController` ile bağlantıyı kesin: sunucu bir sonraki tokenda üretimi bırakır ve kilidi
  hemen açar (≈1 sn; test edildi). Durdurulan cevabı arayüzde "(durduruldu)" diye işaretleyin.
- Yük testi/otomatik çoklu istek **yasak** (tek CPU, paylaşımlı sunucu). Testlerde sahte (mock) API kullanın.

## 4. Dil ve yazım
- Arayüzdeki **her metin Türkçe** olmalı (hata, boş durum, düğme, ipucu). İngilizce teknik terimleri göstermeyin.
- Karakterler doğru: İ ı Ş ş Ğ ğ Ü ü Ö ö Ç ç. Büyük/küçük harf için `toLocaleUpperCase('tr-TR')` / `toLocaleLowerCase('tr-TR')`.
  Sıralama/arama `localeCompare(..., 'tr')`. Tarih ve sayılar `tr-TR` biçiminde.
- `lang="tr"`. Yazı tipi Türkçe karakterleri tam desteklemeli (yerel dosya olarak ekleyin).
- Ürün adı **Kaan**; "yapay zekâ" yazımı (şapkalı â) tutarlı kullanılsın. Üslup: sade, saygılı, kısa ("az sözle çok şey").

## 5. Dürüstlük (zorunlu)
- Kalıcı, görünür bir uyarı: **"Kaan küçük bir yapay zekâ modelidir; verdiği bilgiler yanlış olabilir. Önemli konularda
  başka kaynaklarla doğrulayın."** (`/v1/model` → `uyari` alanını kullanın). Gizlemeyin, kapatılabilir yapmayın.
- Cevapları "doğru/güvenilir/uzman" gibi sunmayın; tıbbi, hukuki, finansal danışmanlık izlenimi vermeyin.
- Model uydurabilir: cevabın yanında **"Kopyala"** ve **"Yeniden üret"** olabilir; "Kaynak" gibi olmayan şeyleri uydurmayın.

## 6. Gizlilik ve güvenlik
- Sohbet içerikleri sunucuda saklanmaz (API günlüğe içerik yazmaz). Arayüz geçmiş tutacaksa **yalnızca tarayıcıda**
  (`localStorage`), kullanıcıya görünür bir **"Sohbeti sil"** düğmesiyle. Sunucuya içerik yazan yeni bir özellik için §10.
- **Harici ağ yok:** CDN, Google Fonts, analitik, izleme, 3. parti betik yasak. Her şey `products/arayuz/` içinde.
- Model çıktısını **düz metin** olarak yazın (`textContent`); `innerHTML` ile basmayın. Markdown gerekiyorsa temizleyici
  (sanitizer) ile ve yalnızca güvenli alt kümeyle.
- İstemci tarafında anahtar/parola/sunucu yolu bulunmaz. `/srv/secrets` içeriğini okumayın.
- LAN'a açma (`KAAN_API_HOST`, CORS kökeni ekleme) **model/sistem oturumunun** kararıdır; UI bunu kendi başına açmaz.

## 7. Tasarım ve erişilebilirlik
- Mobil öncelikli, yan boşluk 16 px, yatay kaydırma yok; açık ve koyu tema (`prefers-color-scheme`) + elle seçim.
- WCAG AA kontrast; klavye ile tam kullanım (Enter gönder, Shift+Enter satır, Esc durdur); odak halkası görünür;
  ekran okuyucu için akan cevap `aria-live="polite"`; hareket azaltma (`prefers-reduced-motion`) desteklenir.
- Durumlar tasarlanmış olmalı: yükleniyor (model açılırken), boş sohbet (örnek sorular), yazıyor, hata, bağlantı koptu, meşgul.
- Örnek sorular (güvenli, Kaan'ın iyi yaptığı): "Sen kimsin?", "Merhaba!", "'kitap' kelimesini bir cümlede kullanır mısın?",
  "Fotosentez nedir?". Bilgi sorularında modelin zayıf olduğunu unutmayın.

## 8. Dosya ve kod düzeni
- Adlandırma Türkçe ve ASCII (`sohbet.js`, `gonder()`, `mesaj_listesi`); yorumlar Türkçe; her dosya başında 1–2 satır amaç.
- `products/arayuz/README.md` (çalıştırma, yapı) ve `products/arayuz/ARAYUZ_DURUM.md` (yapılanlar, bilinen sorunlar,
  API'den istekler) tutun; oturum bitince güncelleyin.
- Commit mesajları Türkçe, kısa.

## 9. Çalıştırma ve kontrol
```bash
systemctl --user status kaan-api          # API durumu (değiştirmeyin)
curl -s http://127.0.0.1:8750/v1/saglik   # {"durum":"hazir",...}  (doğrudan API; 8751 kapıdan geçer, oturum ister)
curl -s http://127.0.0.1:8750/docs        # etkileşimli API belgeleri (OpenAPI)
```
API kapalıysa arayüz bunu "Kaan şu an kapalı" diye göstermeli, hata yığını göstermemeli.

## 10. Değişiklik ve istek süreci
Şunlar için **model/sistem oturumuna** gidin (UI tek başına yapmaz): API'ye yeni uç nokta/alan, durdurma/kuyruk, sunucuda
sohbet/geri bildirim saklama, LAN/internete açma, port/servis değişikliği, model sürümü değişimi, çoklu kullanıcı/oturum.
İstek şablonu: *Ne istiyorsun – neden – kullanıcıya etkisi – gizlilik etkisi*.
Planlananlar (henüz YOK, varsaymayın): geri bildirim / cevap değerlendirme (rızalı paylaşım, yönetici paneli: tüm ayrıntı `products/GERI_BILDIRIM_SOZLESMESI.md`), çoklu kullanıcı. (Üretim iptali bağlantı kesilerek zaten çalışır;
KV önbelleği eklendi, hız ~2-5 kat arttı.)

## 11. Model sürümü değişince (sistem oturumu çıkarır, arayüz işlemez)
- Yeni model çıkınca **arayüz kodunda değişiklik gerekmez**: ad/sürüm/uyarı/bağlam uzunluğu yalnızca `GET /v1/model`'den okunur,
  ekranda sabit sürüm numarası olmaz. Sistem oturumu önce **aday** modeli ayrı portta açar (aşağıda), beğenilirse yayına alır.
- **Aday düzeni (sistem oturumuna aittir, arayüz dokunmaz):** `http://127.0.0.1:8753` aynı `dist/` sayfasını sunar, `/v1/` yolu aday
  API'ye (8752) gider; sekme başlığına `[ADAY]` eklenir (nginx `sub_filter`, bu yüzden `index.html`'de `<title>…</title>` **tek satırda
  ve tek kez** kalmalı). `nginx.conf` sistem oturumunun; arayüz oturumu yine dokunmaz.
- **İleriye dönük uyum (şimdiden uyun):**
  1. **Bilinmeyen `tur` değeri** gelirse hata verme; normal cevap balonu olarak göster (yeni türler eklenebilir).
  2. **Hız sürümle değişir.** 110M ≈ 8 token/sn; v0.4 (~300M) CPU'da ≈ 3 token/sn olabilir (120 token ≈ 40 sn). Akışı mutlaka göster,
     "Durdur" çalışsın, hız sabiti ya da "≈15 sn" gibi süre vaadi yazma.
  3. **Sunucu yeniden başlarken** `/v1/saglik` `yukleniyor` döner (300M'de açılış daha uzun): bu durumu mevcut "yükleniyor" ekranıyla göster.
  4. `ozellikler` alanı büyüyebilir; bilmediğin anahtarı yok say, `ozellikler.kaynakli` yoksa `false` say.
- **Arayüzden beklenen:** akıştaki ilk `{"kaynaklar": [...]}` olayı ve `tur` (`model|kaynak_cumlesi|kural|sozluk|metin`)
  işleme, kaynak kartları (§3). **Niyet yönlendirici sunucuda (2026-10-19, `GET /v1/model` → `ozellikler.niyet_yonlendirici: true`):**
  `kaynakli`'yı artık **göndermeyin**; sunucu bilgi sorularında kendiliğinden kaynaklı cevaplar, sohbet mesajlarında aramaz. Bu yüzden
  kaynak kartları ve "kaynaklar aranıyor…" göstergesi her mesajda gelebilir (yalnız `kaynaklar` olayı gelince gösterin). Mevcut bir
  "Kaynaklarla cevapla" anahtarı varsa kaldırılabilir ya da üç konumlu yapılabilir (otomatik = göndermeme / açık = `true` / kapalı = `false`).
