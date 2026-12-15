# Kaan Beta Planı — kısıtlı kullanıcıya açılış (tamamen ücretsiz altyapı)

Durum: **taslak v1, 2026-10-14.** Yazan: arayüz oturumu. Sunucu/API işleri model-sistem oturumunun alanıdır; bu belge onlara giden istekleri
de içerir (`ARAYUZ_KURALLARI.md` §10). "Doğrulanmadı" işaretli bilgiler ücretsiz-plan sayfalarından henüz teyit edilmedi; yapmadan önce resmi sayfadan bakılmalı.

## 0. Hedef ve ilkeler
- **Hedef:** Davetli, sınırlı sayıda kişi (önce ~10, sonra ~30–100) Kaan'la internetten konuşabilsin; sunucumuz çökmesin, kimse haksız kullanamasın, kimsenin sohbeti sunucuda kalmasın.
- **Ücretsiz:** Ödenen tek kalem yoktur. Para gerektirebilecek tek isteğe bağlı kalem alan adıdır (aşağıda Karar 1).
- **Gizlilik (KURALLAR §6 korunur):** sohbet içeriği sunucuda saklanmaz, günlüğe yazılmaz. Sunucuda yalnızca kimlik (davet/e-posta özeti), kota sayacı, ve (kullanıcı isterse) cevap geri bildirimi tutulur.
- **Dürüstlük:** "beta", "küçük model", "yanlış bilgi verebilir" her yerde görünür. Kalite sözü verilmez.
- **Evde çalışan sunucu:** elektrik/ağ kesilebilir (12 Ekim'de kesildi, kendiliğinden toparlandı). Bu yüzden tanıtım sitesi sunucudan **bağımsız** durur; uygulama kapalıyken bile site açık kalır.

## 1. Kapasite gerçeği (planı belirleyen şey)
- Sunucu: 4 çekirdek CPU, 7,7 GB RAM, GPU yok. **Aynı anda tek üretim** (`kilit`); ≈ 8 token/sn → 120 token ≈ 15 sn.
- Kuramsal tavan: saatte ≈ 240 cevap. 30 kullanıcı × günde 25 mesaj = 750 cevap ≈ günde 3 saat saf hesaplama: **yeter**, ama tepe anlarında kuyruk oluşur.
- 5 kişi aynı anda yazarsa son kişi ≈ 75 sn bekler. Bu yüzden **kuyruk + sıra göstergesi + kota** şarttır; yoksa "meşgul" hatası ve kızgın kullanıcı olur.
- RAG (kaynaklı mod) istem uzunluğunu artırır; gerçek süre ölçülmeli (Faz 0'da).
- Büyüme sınırı: bu donanımla ~100 aktif kullanıcıdan sonrası için GPU/barındırma gerekir (ücretsiz kapsamın dışında). Beta'nın amacı bunu ölçmektir.

## 2. Mimari (ücretsiz parçalarla)
```
 Ziyaretçi ─► kaan.<alan>        (tanıtım, başvuru, gizlilik, durum)   ← ücretsiz STATİK barındırma (sunucudan bağımsız)
          └─► uygulama.<alan>    ─► Tünel ─► nginx:8751 ─► [kapı: giriş+kota+kuyruk] ─► Kaan API:8750 ─► Model
```
| Katman | Öneri | Neden | Notlar |
|---|---|---|---|
| Tanıtım sitesi | **Cloudflare Pages** veya **Firebase Hosting** (Spark) veya GitHub Pages | Ücretsiz, sunucudan bağımsız, HTTPS | Firebase Spark: Hosting ≈ 10 GB depolama/10 GB aktarım/ay (üçüncü taraf; doğrulanmadı) |
| Uygulamayı dışarı açma | **Cloudflare Tunnel** (+ alan adı) | Port açmaz (CGNAT/DHCP sorunu yok), HTTPS, DDoS/WAF, Turnstile (ücretsiz CAPTCHA) | Tünel ücretsiz; alan adının DNS'i Cloudflare'de olmalı (üçüncü taraf kaynaklar). Ücretsiz planda istek başına 100 MB sınırı vardır (bizde önemsiz) |
| Alternatif A (alan adı yok) | **zrok** ayrılmış paylaşım | Sabit adres, ücretsiz | Ücretsiz: 2 ayrılmış paylaşım, 10 GB/24 sa, uygulama içi kısıtlar (resmi sınırlar sayfasına bakılmalı); kurulu değil |
| Alternatif B (alan adı yok) | **Tailscale Funnel** | `*.ts.net` HTTPS adresi, ücretsiz kişisel plan | Sunucuda `tailscaled` kurulu ama **oturum kapalı** (daha önce 403 verdi); Funnel bant sınırı doğrulanmadı |
| Alfa için geçici | Cloudflare *quick tunnel* (`trycloudflare.com`) | Hesapsız, alan adsız | Adres her yeniden başlatmada değişir → yalnızca ilk arkadaş denemesi için |
| Kimlik | Faz 1: **davet bağlantısı**; Faz 2: **Google ile giriş** (Firebase Auth / Google Identity Services) | Davet: sıfır bağımlılık, kişisel veri yok. Google girişi: bekleme listesinden toplu davete uygun | Firebase Authentication çoğu giriş türü için ücretsiz (resmi sayfa); kullanıcı tavanları değişebilir |
| Kimlik doğrulama yeri | **Sunucudaki kapı** (API önünde) | Google kimlik jetonu (JWT) Google'ın açık anahtarlarıyla yerelde doğrulanır; bulut hizmeti gerekmez | Kota/izinli liste yerel **SQLite**'ta; bulut veritabanı gerekmez |
| Bekleme listesi | **Google Formlar → E-Tablolar** | Ücretsiz, kodsuz, Google AI Pro hesabınızla | Kişisel veri: aydınlatma metni gerekir (Bölüm 6) |
| İzleme | `/v1/saglik` + **Telegram botu** (kurulu) + UptimeRobot ücretsiz planı (doğrulanmadı) | Kapalı/kuyruk taştı/hata artışı bildirimi | İçerik günlüğü yok; yalnızca sayaçlar |
| Yedek | `rclone` → **Google Drive** (AI Pro: 5 TB ortak depolama, Nisan 2026 haberi) | İzinli liste, kotalar, model sürümü yedeği | Drive bağlantısı yarım (bekleyen iş) |

Not: Google AI Pro, bulut işlemi (Cloud Run vb.) vermez; kullanılabilir olan **Drive depolaması, Formlar/E-Tablolar, Colab/NotebookLM benzeri araçlar**dır. Sunum için bulut sunucu sağlamaz.

## 3. Fazlar
| Faz | Ne | Kim | Çıkış ölçütü |
|---|---|---|---|
| **0 Hazırlık** (1 hafta) | Gerçek hız ölçümü (RAG dahil); kapı + kuyruk + kota tasarımı; tanıtım sitesi ve uygulama durumları (sıra, kota, davet) tasarlanır; gizlilik/koşullar metinleri; kill-switch | Arayüz + sistem | Ölçülmüş saniye/cevap; kapı yerel testte çalışıyor |
| **1 Kapalı alfa** (1–2 hafta, 5–10 kişi) | Tünel (quick veya kalıcı) + **davet bağlantısı**; günlük kota 20; kuyruk 4; geri bildirim 👍/👎; her gün sayaç raporu (Telegram) | Sistem + ben | p95 kuyruk bekleme < 45 sn; hata < %2; kapanma/kurtarma denendi |
| **2 Kısıtlı beta** (30–100 kişi) | Bekleme listesi → haftalık toplu davet; **Google ile giriş**; hesap/kota ekranı; durum sayfası; sürüm notları | Sistem + ben | Haftalık davet turu; destek sorusu yönetilebilir |
| **3 Açık beta** | Ücretsiz kapsamın dışı: daha hızlı sunum (GPU/barındırma) veya daha küçük/hızlı model | Karar sonra | — |

## 4. Sunucu tarafı işler (sistem oturumuna §10 istekleri)
Şablon: *ne – neden – kullanıcıya etkisi – gizlilik etkisi*.
1. **Kapı (kimlik + kota):** API önünde ince katman (nginx `auth_request` ya da API ara katmanı). *Neden:* herkese açık uç nokta kötüye kullanılır. *Etki:* girişsiz `/v1/sohbet` reddedilir (`401 giris_gerekli`); *Gizlilik:* davet jetonu/e-posta **özeti (SHA-256)**, kota sayacı; içerik yok.
2. **Kuyruk:** `kilit` yerine FIFO sıra; akışın ilk olayı `data: {"sira": n}` (n. sıradasın), `{"sira": 0}` = başladı; en çok 6 kişilik sıra, bekleme ≤ 90 sn, aksi `503 meşgul + Retry-After`. Kullanıcı başına aynı anda 1 istek. *Etki:* "meşgul" yerine "Sırada 2. sıradasın" gösterilir (arayüz hazır olacak).
3. **Kota:** kullanıcı başına günlük N mesaj (varsayılan 25) ve istek başına `en_fazla_token ≤ 240`; aşılırsa `429 kota_doldu` + yenilenme zamanı (yanıt başlığında). `GET /v1/ben` → `{kota_kalan, kota_toplam, yenilenme}`.
4. **Hız sınırı:** nginx `limit_req` (IP başına) + Cloudflare; gövde ≤ 64 KB zaten var.
5. **`POST /v1/geri-bildirim`:** `{cevap_kimligi, puan: 1|-1, not?}`; **sohbet metni gönderilmez**, kullanıcı ayrıca "bu cevabı paylaş" derse yalnızca o cevap + sorusu. *Gizlilik:* açık rıza; silme talebi destekli.
6. **Kapatma anahtarı:** `config/beta.json` (`acik: false` → API "bakımda" döner); Telegram bildirimi.
7. **Tünel:** `cloudflared` (kullanıcı hizmeti) yalnızca `127.0.0.1:8751`'e bağlanır. LAN'a açma gerekmez (§6 ihlali yok). Sunucuda dışarı **açılmaması** gerekenler: 9090 (Cockpit, şu an tüm arayüzlerde dinliyor), 5678 (n8n), 11434 (Ollama), 22 (SSH).
8. **Sayaçlar:** içeriksiz günlük özet (istek sayısı, ortalama bekleme, hata kodları) → Telegram.
9. **Dosya:** `Cache-Control: no-cache` (eski istek, hâlâ geçerli).

## 5. Arayüz tarafı işler (bu oturum)
Hepsi API alanlarını bekleyerek **sahte API ile** tasarlanır, gerçek uçlar gelince bağlanır:
- Tanıtım sitesi + diğer sayfalar (Bölüm 7), ortak üstbilgi/altbilgi.
- Uygulamada yeni durumlar: **davet gerekli**, **sıra** (n. sıradasın + iptal), **kota** (kalan/yenilenme, dolunca nazik ekran), **bakımda**, **hesap menüsü** (e-posta/çıkış/oturum).
- 👍/👎 geri bildirim düğmeleri, "bu cevabı paylaş" onay penceresi.
- Gizlilik/koşullar/aydınlatma sayfaları (taslak; hukuki danışmanlık değildir).

## 6. Hukuk ve etik (KVKK)
E-posta toplanıyorsa **kişisel veridir**: veri sorumlusu kimdir (kişi mi şirket mi) belirlenmeli; **aydınlatma metni**, **açık rıza**, silme/erişim talebi yolu, saklama süresi yazılmalı. Plan: minimum veri (e-posta özeti + kota), sohbet içeriği yok, silme talebi 7 gün içinde. Metinler taslak olarak hazırlanır; yayından önce bir hukukçuya gösterilmesi önerilir (Karar 4).
Küçük model hatalı/uygunsuz çıktı üretebilir: "yanlış olabilir" uyarısı kalıcı; şikâyet/iletişim adresi sayfalarda; kötüye kullanım koşullarda yasak.

## 7. Site haritası (genel yapı)
`Tanıtım (kaan.<alan>)`: **Ana sayfa** · **Kaan nedir** (ilke, kısa) · **Neler yapabilir / yapamaz** (dürüst sınırlar) · **Beta'ya katıl** (başvuru + davet kodu girişi) · **SSS** · **Durum** (canlı sağlık) · **Sürüm notları** · **Gizlilik (aydınlatma)** · **Koşullar** · **İletişim** · 404.
`Uygulama (uygulama.<alan>)`: sohbet (mevcut) + giriş/davet, sıra, kota, bakımda, hesap, geri bildirim durumları.

## 8. Kararlar (sizden gerekenler — hiçbiri hemen engel değil)
1. **Alan adı:** Faz 1'de hiç gerekmez (quick tünel). Kalıcı ve güvenilir beta için küçük bir alan adı (yılda birkaç dolar; .tr uzantıları kayıt şartlarına bağlı olabilir) önerilir. *Varsayılan: Faz 1 alan adsız, Faz 2 öncesi karar.*
2. **Giriş yöntemi:** Faz 1 davet bağlantısı, Faz 2 Google girişi. *Varsayılan: bu.*
3. **Kapasite:** alfa 10 kişi / günde 8.000 token (≈ 50 cevap; 2026-10-15'te mesaj sayısından TOKEN hakkına geçildi, `products/kapi/hak.py`); beta 30–100 kişi için yeniden ayarlanır.
4. **Veri sorumlusu ve iletişim adresi** (aydınlatma metni için): kişi/şirket adı ve bir e-posta. *Metinlerde [DOLDURULACAK] olarak işaretli kalacak.*
5. **Tailscale oturumu** (Alternatif B için): isterseniz giriş yapıp Funnel'ı deneriz; zorunlu değil.

## 8b. Alan adı ve ağ gerçekleri (2026-10-15, salt okunur inceleme)
- **Alan adı:** `tiyatrotist.com.tr` kullanıcının. DNS şu an **Güzel Hosting** ad sunucularında (`ns1/ns2/ns11/ns12.guzelhosting.com`). Ana alan **GitHub Pages**'te yayınlanıyor (A kayıtları 185.199.108–111.153; `www` → `tiyatrotist.github.io`); MX ana alanın kendisi; SPF `relay.guzelhosting.com`. `kaan.tiyatrotist.com.tr` henüz yok (boş).
- **Ağ: CGNAT.** Sunucunun çıkış yolunda ikinci sıçrama `100.124.64.1` (100.64.0.0/10 = operatör NAT'ı; Türksat Kablo/TTNET). Dış IP (195.174.54.143) ortak. **Router'a port yönlendirme + DDNS çalışmaz**; yalnızca *dışarı doğru* kurulan tüneller çalışır.
- **Sonuç:** DNS'i Güzel Hosting'de kalan bir alt alanı, ücretsiz tünel sağlayıcısına doğrudan bağlamak mümkün değil (Cloudflare Tunnel DNS bölgesinin Cloudflare'de olmasını ister; alt alan tek başına devredilemez — ücretsiz planda). İki yol: (A) tüm `tiyatrotist.com.tr` DNS'ini Cloudflare'e taşı (sonra `sohbet.tiyatrotist.com.tr` = adlandırılmış tünel, Turnstile/WAF); (B) ana alana dokunma: tanıtım sitesi `kaan.tiyatrotist.com.tr` (tek CNAME → GitHub Pages, ayrı depo), uygulama geçici olarak ücretsiz tünel adresinde (zrok/Tailscale Funnel/quick tunnel), sonra A'ya geç.
- Çok seviyeli alt alanlardan (`x.kaan.tiyatrotist.com.tr`) kaçın: Cloudflare ücretsiz sertifikası tek seviyeyi kapsar.

## 8c. Karar (2026-10-15): alan adsız başlangıç + alan adını sonradan bağlama
**Karar:** alan adına dokunmadan başlanır (alan adı kullanıcının abisinde; GitHub Pages ücretsiz planda herkese açık depo ister). Tanıtım sitesi **Cloudflare Pages** (dosya yükleme; depo yok), uygulama ücretsiz tünel adresi.
- Paket: `python3 site/uret.py && python3 surum_yukselt.py && python3 site/yayin_hazirla.py [--uygulama URL] [--api URL/v1]` → `yayin/kaan-site/` + `yayin/kaan-site.zip` (≈ 275 KB; `_headers` ile güvenlik başlıkları ve `no-cache` dahil). `yayin/` git'e girmez.
- **Alan adını sonradan bağlama:**
  1. *Tanıtım sitesi* (kolay): Pages projesi → Custom domains → `kaan.tiyatrotist.com.tr` → Cloudflare'in verdiği CNAME hedefi (`<proje>.pages.dev`) → alan adı sahibi Güzel Hosting DNS'e tek kayıt ekler: `kaan  CNAME  <proje>.pages.dev`. Sertifika otomatik. (Alt alan için CNAME yeter; üçüncü taraf kaynak, Cloudflare ekranında teyit edilecek.)
  2. *Uygulama* (kalıcı adres için): adlandırılmış Cloudflare Tunnel DNS bölgesinin Cloudflare'de olmasını ister → ya tüm `tiyatrotist.com.tr` DNS'i Cloudflare'e taşınır (alan adı sahibi yapar) ya da ileride kendi alan adımız olur. Taşıma yapılmazsa uygulama tünel adresinde kalır; tanıtım sitesindeki "Sohbete git" bağlantısı adresi gizler.
  3. Alternatif (ileride): Pages Functions ile `kaan.<alan>/v1/*` isteklerini tünele vekillemek → tek adres. Sohbet içeriği Cloudflare'den geçer (tünelde de geçer); ayrıca değerlendirilir.
- Canlı durum (`--api`) için API'ye tanıtım sitesi kökeninden CORS izni gerekir (`KAAN_CORS`; §10 isteği).

## 8d. Yayın durumu (2026-10-15)
- **Cloudflare `*.pages.dev` Türkiye'den açılmıyor** (bu operatörde Pages IP'leri 172.66.x tamamen erişilemez; TLS el sıkışması bozuluyor). `kaan-a4r.pages.dev` projesi oluşturuldu ama TR kullanıcıları için işe yaramaz; ileride Cloudflare'de proxy'li özel alan adıyla değerlendirilebilir. GitHub/GitLab/Netlify/Vercel/Firebase erişilebilir.
- **Tanıtım sitesi yayında: https://tiyatrotist.com.tr/kaan/** — GitHub `Tiyatrotist/kaan` (herkese açık depo; yalnızca yayınlanmış statik dosyalar), Pages `main` / kök. Hesabın kullanıcı sitesi `tiyatrotist.com.tr`'ye bağlı olduğu için proje sitesi DNS değişikliği olmadan bu yolda açılır. CSP `<meta>` ile (GitHub özel başlık desteklemez).
- Güncelleme: `python3 site/uret.py && python3 surum_yukselt.py && python3 site/yayin_hazirla.py --duz` → `yayin/kaan-site-duz/` dosyaları GitHub "Upload files" ile yüklenir (ya da ileride git ile).
- **Uygulama tüneli (zrok):** aynı sunucudaki mevcut zrok v2 hesabıyla `kaan.shares.zrok.io` adı ayrıldı; `kaan-zrok.service` (kullanıcı servisi, parola korumalı `--basic-auth`, parola `/srv/secrets/kaan/zrok.env`). **Başlatılamadı:** zrok "429 / servis meşgul" diyor; neden: n8n'in sistem servisi `zrok-tunnel.service` 36 binden fazla kez 6 sn arayla yeniden denedi (hesap hız sınırına girdi). O servise dokunmak izin gerektiriyor (otomatik izin reddetti). Kullanıcı `zrok-tunnel`'ı durdurdu; çalışmayan eski n8n paylaşımı (`9uft7c76loj7`) silindi (ad `n8n-forge` korunuyor). Hesap hâlâ 429 veriyor (genel/özel tüm paylaşımlar) → hız sınırının kalkması bekleniyor; `kaan-zrok.service` 15 dk'da bir dener, açılışta etkin.

## 8e. Kapı ve kota — KURULDU (2026-10-15)
- **Servis:** `products/kapi/kapi.py` (FastAPI, `kaan-kapi.service`, 127.0.0.1:**8754**; 8752/8753 sistem oturumunun aday API/arayüzünde). Kendi git deposu var.
- **nginx (8751):** her `/v1/` isteği `auth_request /_kapi` ile kapıya sorulur; yalnızca `POST /v1/sohbet` oturum + kota ister. `/v1/oturum/*` (davet/çıkış, dakikada 10 deneme sınırı) ve `/v1/ben` kapıya gider. Hata gövdeleri API biçiminde: `giris_gerekli` (401), `kota_doldu` (403, `yenilenme`), `bakimda`, `hesap_askida`, `cok_deneme` (429). 8753 aday sunucusuna dokunulmadı.
- **Veritabanı:** `runtime/beta/kapi.sqlite3` (SQLite, WAL, izin 600). Tablolar: `kullanicilar`, `davetler` (kodun yalnızca SHA-256 özeti), `oturumlar` (jeton özeti, 30 gün), `kullanim` (kişi/gün mesaj sayısı), `ayarlar` (`acik`, `varsayilan_kota`=20). **Sohbet içeriği yok** (nginx gövdeyi kapıya göndermez). Yedek: `source/hatlar/yedekle.sh` 6 saatte bir tutarlı kopya alır.
- **Çerez:** `kaan_oturum`, HttpOnly + Secure + SameSite=Lax, 30 gün. Kota gün sonu İstanbul gece yarısı.
- **Yönetim:** `runtime/venv/bin/python -I products/kapi/kapi_yonet.py {davet|liste|kota|askiya-al|sil|kapat|ac}`. Kodlar `KAAN-XXXX-XXXX`, yalnızca üretildiği an görünür.
- **Arayüz:** `dist/js/oturum.js` — davet ekranı (taş logolu), `?davet=KOD` bağlantısıyla otomatik giriş, kalan hak göstergesi, ayarlarda Hesap kartı + Çıkış. Sohbet hatalarında giriş/kota ekranı.
- **Doğrulama:** curl ile uçtan uca (oturumsuz 401, yanlış kod 403, giriş + çerez, 2/2 kota sonra 403 `kota_doldu`, çıkış). Arayüz JS'i Node `--check` + içe/dışa aktarma eşleşmesiyle denetlendi; **tarayıcıda görsel test tünel gelince**.
- Bilinen: kota, istek kapıdan geçerken düşülür (üretim sonradan hata verse de sayılır). Sıra göstergesi (kaçıncı sıradasın) için API'de gerçek kuyruk gerekir — sonraki iş.
- zrok paylaşımında parola koruması kaldırıldı (koruma artık kapıda).

## 9. Riskler
| Risk | Önlem |
|---|---|
| Elektrik/ağ kesintisi | Statik site bağımsız; systemd otomatik başlatma (çalıştı); kapalıyken dürüst durum sayfası |
| Kuyruk taşması | Sıra sınırı, kota, davet temposu; ölçüm sonrası ayar |
| Kötüye kullanım | Davetli kullanıcı, kota, IP hız sınırı, Turnstile (başvuruda) |
| Model kalitesi hayal kırıklığı | Dürüst sınırlar sayfası, kalıcı uyarı, "beta" etiketi, geri bildirim |
| Ev ağı güvenliği | Yalnızca tünel + tek ana makine adı; Cockpit/n8n/Ollama/SSH dışarıya kapalı |
| Ücretsiz plan şartları değişir | Her faz öncesi resmi sayfa kontrolü; alternatif tünel hazır |

## 10. Kaynaklar (arama sonuçları; resmi sayfalarla teyit edilmeli)
- Cloudflare Tunnel (alan adı gerekliliği, ücretsiz): https://flaviocopes.com/cloudflare-tunnel/ · https://tech-insider.org/cloudflare-tunnel-setup-2026/
- Tailscale planları: https://tailscale.com/plans/
- Firebase fiyat planları: https://firebase.google.com/docs/projects/billing/firebase-pricing-plans
- zrok sınırları: https://docs.zrok.io/docs/myzrok/limits
- Google AI Pro 5 TB: https://www.techradar.com/ai-platforms-assistants/google-has-doubled-its-storage-allowance-for-its-ai-pro-plan-and-its-just-one-upped-chatgpt-heres-how-they-compare

## 8f. Alan adı: kaan.tiyatrotist.com.tr (2026-10-15)
- tiyatrotist.com.tr DNS'i Cloudflare'e taşınıyor (Free, tam kurulum; NS `elma.ns.cloudflare.com`, `leo.ns.cloudflare.com`). Kayıt/yenileme Güzel Hosting'de kalır.
- Eski kayıtların hepsi birebir kopyalandı ve **DNS only** (proxy yok) yapıldı → ana site (GitHub Pages), cPanel, DKIM/SPF, SRV aynen çalışır. `n8n` kaydı mevcut n8n-forge tüneline bakar (proxy'li).
- Kaan: Cloudflare Tüneli `kaan` → `kaan.tiyatrotist.com.tr` → nginx 127.0.0.1:8751 (`kaan-cloudflared.service`, `config/cloudflared-kaan.yml`). Ara sayfa yok, https Cloudflare'den. zrok (`kaan.shares.zrok.io`) yedek olarak açık kalır.
- Bekleyen: abinin NS değişikliği (WhatsApp ile istendi); `postiz` kaydı (eski 5.135.76.128 / CF 62.248.107.69) netleşecek; MX şu an ana alan adına (GitHub IP'leri) bakıyor → iletisim@ e-postası büyük ihtimalle ulaşmıyor, düzeltme önerildi.
- NS aktif olunca: tanıtım sitesindeki uygulama bağlantısı `kaan.tiyatrotist.com.tr`'ye çevrilir ve yayımlanır.
- **AÇILDI (2026-10-15 20:48):** .tr kaydı 18:28'de Cloudflare NS'ye geçti; bölge etkin, `https://kaan.tiyatrotist.com.tr` 1.1.1.1/8.8.8.8 üzerinden 200 (uygulama + `/v1/saglik`). Ev modemi eski cevabı bir süre önbellekte tutabilir. Tanıtım sitesi yeni adresle derlendi (`yayin/kaan-site-duz`, gizlilik metnine Cloudflare eklendi) — GitHub'a yükleme kullanıcı onayı bekliyor. E-posta (MX→GitHub sorunu) düzeltmesi Cloudflare'de kullanıcı onayı bekliyor.
- **2026-10-15 21:0x (kullanıcı onayıyla):** Tanıtım sitesi yeniden yayınlandı (GitHub `Tiyatrotist/kaan`; "Sohbete git" → kaan.tiyatrotist.com.tr, gizlilikte Cloudflare) — canlıda doğrulandı. Cloudflare DNS: MX → `mail.tiyatrotist.com.tr`, `mail` CNAME → A 5.135.76.128 (DNS only) YAPILDI. Kalan (otomatik izin denetimi durdurdu, kullanıcı panelden yapabilir): `ftp` CNAME → A 5.135.76.128; `_dmarc` TXT `v=DMARC1; p=none`; `postiz` A kaydını sil.
- **2026-10-16:** zrok kapatıldı (`kaan-zrok.service` durduruldu ve devre dışı; kullanıcı isteği). Tek giriş kapısı `https://kaan.tiyatrotist.com.tr` (Cloudflare tüneli). Gizlilik metninden zrok çıkarıldı (kaynakta; site bir sonraki yayında güncellenir). Bot koruması: Bot Fight Mode bölge genelinde çalışır ve ücretsiz planda istisna tanımaz → n8n webhook'larını bozabilir; bunun yerine AI tarayıcı engeli + giriş ucuna Cloudflare hız kuralı + başvuru formunda Turnstile önerildi (kullanıcı panelden).
- **2026-10-16 (kullanıcı isteği):** Tanıtım sitesi yeniden yayınlandı (bekleme listesi → "Beta'ya başvur", gizlilik §7 başvuru + Resend; canlıda doğrulandı). **Cloudflare koruması:** (1) özel kural "Kaan tarayici denetimi": `http.host eq "kaan.tiyatrotist.com.tr" and not starts_with(path, "/v1/")` → **Managed Challenge** (her ziyaretçi "Güvenlik doğrulaması yapılıyor" sayfasından geçer; geçen tarayıcı cf_clearance çerezini alır). `/v1/` bilerek dışarıda: fetch/SSE istekleri denetim sayfasını çözemez; API zaten oturum çerezi + nginx sınırlarıyla korunur. (2) hız kuralı "Kaan API hiz siniri": `/v1/` için IP başına 10 sn'de 40 istek → 10 sn engel. n8n alt alanı etkilenmez. Doğrulama: curl sayfaya 403 "Just a moment...", `/v1/saglik` 200; gerçek Chrome'da denetim kendiliğinden geçip sayfa açıldı. Service worker yalnız `ok` cevapları önbelleğe alır (denetim sayfası önbelleğe girmez).
