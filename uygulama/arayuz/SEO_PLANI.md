# SEO planı: Kaan ve Alfabe arama motorlarında (2026-11-16)

Sorumlu: tasarım sohbeti (site, nginx, marka). Kullanıcının payı: hesap açma, alan adı doğrulama, dış bağlantılar.
Bu belge yaşayan plandır: her aşama bitince durum satırı güncellenir.

## 1. Bugünkü durum (denetim, 2026-11-16)

| Konu | kaan.tiyatrotist.com.tr | alfabe.tiyatrotist.com.tr |
|---|---|---|
| robots.txt | **YOK**: uygulamanın HTML'i dönüyor | var, doğru |
| sitemap.xml | **YOK**: uygulamanın HTML'i dönüyor | var (4 sayfa, tarih 2026-10-19) |
| Olmayan sayfa | **200 döner** (yumuşak 404: Google her adresi aynı sayfa sanar) | 404 sayfası var |
| Başlık/açıklama | ana sayfa başlığı yalnız "Kaan"; tanıtım sayfalarının başlıkları iyi | iyi |
| canonical, Open Graph | tanıtım sayfalarında **yok** | var |
| Yapılandırılmış veri (JSON-LD) | yok | yok |
| Adres yapısı | tanıtım hem `/sss` hem `/tanitim/sss.html`: **aynı içerik iki adreste** | temiz (`/marka`, `/iletisim`) |
| Arama motoru kaydı | Search Console / Bing / Yandex kaydı yok | yok |
| HTTPS, hız, mobil | iyi (Cloudflare, harici betik yok) | iyi |

**En büyük stratejik engel: ad çakışması.** "Kaan" aramasında Google'ı TUSAŞ'ın KAAN savaş uçağı dolduruyor; bununla
yarışmak gerçekçi değil. Hedef **tek başına "Kaan" değil**, şu sorgular:
- Marka: "Kaan yapay zeka", "Kaan yapay zekâ", "Alfabe yapay zeka", "Kaan sohbet", "Harfi harfine Türkçe"
- Konu (uzun vade): "Türkçe yapay zeka", "yerli yapay zeka", "Türkçe dil modeli", "sıfırdan Türkçe eğitilen yapay zeka",
  "Türkçe sohbet botu", "Türkçe LLM"

Gerçekçi takvim: marka sorgularında ilk sayfa, kayıttan sonra 2–6 hafta. Konu sorgularında aylar; bu sorgular içerik ve
dış bağlantıyla kazanılır, teknik düzeltmeyle değil.

## 2. Aşamalar

### Aşama 1: Teknik temel (ben, 1–2 gün)
1. Kaan alan adında gerçek `robots.txt` ve `sitemap.xml` (tanıtım sayfaları; uygulamanın sohbet ekranları haritada yok).
2. Gerçek 404: uygulamanın bildiği yollar dışında 404 durum kodu (bugün her adres 200).
3. Tek adres kuralı: tanıtım sayfaları yalnız temiz adreste (`/sss`, `/gizlilik` …); `/tanitim/*.html` → 301 yönlendirme.
   Her sayfaya `canonical`.
4. Ana sayfa başlığı "Kaan" → "Kaan — Türkçe yapay zekâ ile sohbet"; açıklama, arama sonucunda tıklatacak biçimde.
5. Open Graph + paylaşım görseli (Kaan için ayrı `og.png`, taş logolu). WhatsApp, X ve Telegram önizlemesini de düzeltir.
6. JSON-LD:
   - Alfabe: `Organization` (ad, logo, sosyal hesaplar).
   - Kaan: `WebApplication` (ücretsiz, Türkçe).
   - SSS: `FAQPage` (Google'da soru-cevap olarak açılabilir).
7. Siteler arası bağlantı: Alfabe ↔ Kaan ↔ tiyatrotist.com.tr portfolyosu birbirine bağlansın (Google ilişkiyi böyle anlar).
8. Hız denetimi (Lighthouse/Core Web Vitals), telefon ve masaüstü; sorun çıkarsa düzelt.
9. IndexNow anahtarı: yayın betiği (`surum_yukselt.py` / `uret.py`) değişen sayfaları Bing ve Yandex'e haber verir.
   İlk gönderimden önce kullanıcıya bildirilir.

### Aşama 2: Arama motorlarına kayıt (kullanıcı, ~30 dk; adım adım ben yazarım)
1. **Google Search Console**: "Alan adı" mülkü `tiyatrotist.com.tr`. Cloudflare DNS'e TXT kaydı eklenir; bu kayıt üç alt
   alan adının hepsini kapsar. Site haritaları gönderilir.
2. **Bing Webmaster Tools**: Search Console'dan içe aktarma, tek tık. Bing kaydı DuckDuckGo, Yahoo, Ecosia ve ChatGPT
   aramasını da besler.
3. **Yandex Webmaster**: Türkiye'de kullanımı az değil; doğrulama aynı DNS yöntemiyle yapılır.
4. Sonra: indeksleme raporunu birlikte okuruz; hataları ben düzeltirim.

### Aşama 3: İçerik (ben yazarım, sen onaylarsın; sürekli)
Arama motoru, insanların gerçekten sorduğu soruların cevabını sıralar. Plan:
1. **"Kaan nedir?" sayfası:** kim yaptı, neden sıfırdan Türkçe, ne yapabilir, ne yapamaz. Mevcut `sinirlar` ve `sss`
   sayfaları güçlendirilir.
2. **Ad karışıklığı cevabı:** SSS'de "Kaan, TUSAŞ'ın KAAN uçağıyla ilgili mi?" sorusu. Karışıp gelen ziyaretçiye cevap
   verir, Google'a da ayrımı anlatır.
3. **Geliştirme günlüğü → "Günlük" sayfaları:** her sürüm için bir yazı (v0.3.3, v0.4 …), ortak günlükten
   (`gelistirme-gunlugu`) derlenir. "Türkçe dil modeli nasıl eğitilir" gibi sorgulara cevap olur. Sosyal medya sohbetiyle
   aynı kaynaktan beslenir.
4. **Model kartı sayfası:** parametre sayısı, veri ilkeleri, sınırlar. Teknik okur ve "Türkçe LLM" araması için.
5. Yazar/ekip bilgisi (güven ölçütü, E-E-A-T): "kurucu, tek kişilik ekip" bugün de kişilik metninde açık.
   Kullanıcının kendi adının sayfalarda ne ölçüde geçeceği kullanıcı kararıdır (lise öğrencisi; bkz. bellek
   `kullanici-lise-ogrencisi`). Varsayılan: yalnız ad, okul ve şehir yok.

### Aşama 4: Dış bağlantılar ve tanınırlık (kullanıcı + sosyal medya sohbeti; sürekli)
Teknik SEO'nun yapamadığını bu aşama yapar: başka sitelerin bize bağlantı vermesi.
- Sosyal hesaplar (Alfabe/Kaan); profil bağlantısı siteye. JSON-LD `sameAs` bunlara bağlanır.
- Açık kaynak yayını gelince Hugging Face model sayfası + GitHub deposu (güçlü bağlantı).
- Türk teknoloji basını ve toplulukları: Webrazzi, ShiftDelete, Technopat forumu, Ekşi. Tanıtım haberi ya da yazısı.
- TÜBİTAK 2204-A gibi yarışma ve proje sayfaları; okul ve kulüp duyuruları.
- Satın alınmış bağlantı, bağlantı çiftliği, kopya içerik **yok** (Google cezası; marka ilkemize de aykırı).

### Aşama 5: Ölçüm (ben, ayda bir)
- Kaynak: Search Console (gösterim, tıklama, sorgular, indekslenen sayfalar). Google Analytics **yok**: gizlilik ve
  "yalnız kendi sunucumuz" ilkesi.
- Aylık kısa rapor: hangi sorguda kaçıncıyız, ne değişti, sıradaki iş.
- İlk hedefler (kayıttan 6 hafta sonra):
  - "Kaan yapay zeka" ve "Alfabe yapay zeka" aramalarında ilk sayfada olmak;
  - tanıtım sayfalarının hepsinin indekslenmiş olması;
  - "Türkçe yapay zeka" aramasında ilk 50'de görünmek.

### Aşama 6: Yapay zekâ aramaları (ChatGPT, Perplexity, Gemini)
- `llms.txt`: Kaan ve Alfabe'nin kısa, doğru tanımı. Yapay zekâ asistanları "Kaan nedir" sorusunu bizim
  cümlemizle cevaplar.
- Tarayıcı izni (robots.txt): **arama botlarına izin** (Googlebot, Bingbot, OAI-SearchBot, PerplexityBot). Eğitim
  botları (GPTBot, Google-Extended, CCBot) için karar aşağıda.

## 3. Kararlar
- **Hedef sorgu = marka + "yapay zeka".** Tek başına "Kaan" hedeflenmez (karar: tasarım sohbeti, 2026-11-16).
- **Tanıtım sayfalarında tek ve temiz adres.** `/tanitim/…` adresleri yönlendirilir.
- **Ölçüm yalnız Search Console ile.** Siteye izleme betiği eklenmez.
- **Eğitim botları:** şimdilik izinli. Görünürlük önce gelir: asistanlar Kaan'ı ne kadar tanırsa o kadar önerir.
  Kullanıcı istemezse tek satırla kapatılır.

## 4. Durum
- [x] Aşama 1: teknik temel (2026-11-16). Yapılanlar:
  - Kaan alan adı:
    - temiz adresler `/hakkinda /sss /sinirlar /baslat /gizlilik /kosullar /durum`; eski `/tanitim/*.html` adresleri 301;
    - gerçek 404 (tanitim/404.html, noindex);
    - robots.txt + sitemap.xml (`dist/seo/`);
    - ana sayfa başlık/açıklama/canonical;
    - tanıtımda canonical + OG + twitter + `og-kaan.png`;
    - JSON-LD: WebApplication (/hakkinda), FAQPage (/sss, 10 soru);
    - SSS'ye "TUSAŞ KAAN ile ilgili mi?" sorusu.
  - Alfabe: Organization + WebSite JSON-LD, Kaan ve portfolyo bağlantıları, sitemap tarihleri.
  - İki alan adında `/llms.txt` (dist/aile/llms.txt). Aşama 6'nın bir parçası öne alındı.
  - Kalan:
    - Cloudflare önbelleğinde eski robots.txt (HTML) bekliyor; süresi dolunca düzelir, istenirse Cloudflare'den temizlenir;
    - hız denetimi (madde 8) ve IndexNow (madde 9) kayıttan sonraya.
- [x] Aşama 2: kayıtlar (2026-11-16, kullanıcının tarayıcısından, geliştirici).
  - Google Search Console:
    - `tiyatrotist.com.tr` alan adı mülkü zaten doğruluydu; `https://kaan.tiyatrotist.com.tr/` URL mülkü eklendi ve kendiliğinden doğrulandı;
    - iki site haritası gönderildi: Kaan "Başarılı, 10 sayfa"; Alfabe ilk anda "Getirilemedi", Googlebot ile 200 dönüyor, Google yeniden dener;
    - /hakkinda ve alfabe ana sayfa için dizine ekleme istendi.
  - Bing Webmaster:
    - Google ile giriş; Search Console'dan içe aktarma (salt okuma izni) ile kaan ve tiyatrotist alındı;
    - Alfabe elle eklendi: `dist/aile/index.html` içinde `msvalidate.01` etiketi var, SİLME.
    - İki site haritası gönderildi.
  - Yandex: yapılmadı (isteğe bağlı).
- [~] Aşama 3: içerik. 2026-11-16: /gunluk (26 paylaşılabilir madde) ve /model yayında; SSS TUSAŞ sorusu, /hakkinda yazar bilgisi. Sıradaki: "Kaan nedir" derinleştirme, her sürüm için ayrı yazı
- 2026-11-19 ölçüm ve düzeltme:
  - Google'da 4 sayfa dizinde (/, /hakkinda, /sss, eski /tanitim/sss). "kaan yapay zeka" ilk 10'da yokuz (TUSAŞ KAAN haberleri); "kaan ai" ilk 10'da yokuz (Kaan AI GmbH, kaangulten.com "Kaan AI" sohbet asistanı).
  - Başlık/açıklamalara "Kaan yapay zekâ (Kaan AI)"; WebSite + WebApplication `alternateName` (Kaan AI, Kaan yapay zekâ/zeka); Alfabe Organization `brand`; SSS'ye "Kaan AI ile Kaan yapay zekâ aynı şey mi?"; /hakkinda h1 "Kaan: …".
  - IndexNow kuruldu: `indexnow.py` (anahtar dist/ ve dist/aile/, nginx alfabe konumu). İlk gönderim 200/202.
  - Search Console: /, /sss, /hakkinda için yeniden dizine ekleme istendi.
  - Sonuç: teknik taraf bitti; sıralamayı artık dış bağlantılar belirler (Aşama 4).
- [ ] Aşama 4: dış bağlantılar
- [ ] Aşama 5: ilk ölçüm raporu (kayıttan 6 hafta sonra)
- [ ] Aşama 6: llms.txt
