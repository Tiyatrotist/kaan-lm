# MASTER PROMPT: Portfolyoya "Kaan yapay zekâ" projesini ekle (tiyatrotist.com.tr, GitHub Pages)

Sen bir web geliştiricisisin. kurucu'nin portfolyo sitesine Kaan projesini ekleyeceksin. Site adresi
https://tiyatrotist.com.tr; GitHub Pages'te yayınlanıyor. Bu işin asıl amacı arama motorları: portfolyodan
kaan.tiyatrotist.com.tr'ye **"Kaan yapay zekâ"** yazılı bağlantılar verilecek, böylece Google Kaan'ı tanıyacak.
Kod Next.js ile yazılmış ve statik dışa aktarılıyor (`_next/` klasörü, `/tr/` ve `/en/` dilleri).

---

## 1. DEĞİŞMEZ KURALLAR

1. **Önce oku, sonra yaz.** Depoyu incele ve mevcut projelerin nasıl tanımlandığını bul. Örnek alınacak proje:
   `/tr/projects/edith/`. Tanımlar bir veri dosyasında, bir içerik klasöründe (md/mdx) ya da bir bileşende olabilir.
   Kaan'ı **aynı yapıyla** ekle. Yeni kütüphane, yeni bileşen ya da yeni tasarım ekleme.
2. **Ayrı dalda çalış:** `kaan-projesi`. `main`'e push etme, yayına alma. İş bitince farkı (diff) ve derleme sonucunu
   göster. Push ve yayın, kurucu "onay" dedikten sonra yapılır.
3. **Yalnız aşağıdaki metinleri kullan.** Bilgi, sayı, sürüm ya da tarih ekleme. Kaan **açık kaynak değildir**: proje
   kartına "OPEN SOURCE / AÇIK KAYNAK" etiketi koyma. GitHub deposu bağlantısı verme, çünkü yok.
4. **Kaan sayfasında kurucu'nın yaşı, okulu, şehri yazmaz.** Sitenin başka sayfalarına dokunma; yalnız aşağıdaki
   listedeki yerleri değiştir.
5. Gizli anahtar, token ya da şifre yazma. Derleme için ücretli servis ekleme.
6. Emoji kullanma. Türkçe metinde "sen" hitabı kullan ve abartı yapma ("devrim", "en iyi", "ChatGPT rakibi" yok).

---

## 2. YAPILACAKLAR

1. **Projeler listesi (TR ve EN):** Kaan'ı **ilk sıraya**, "ÖNE ÇIKAN" işaretiyle ekle. Diğer kartlar nasıl yazılıyorsa
   kartı da öyle yaz (ad, sürüm, kısa açıklama, etiketler).
2. **Proje sayfası:** `/tr/projects/kaan/` ve `/en/projects/kaan/`. Gövdeyi aşağıdaki metinlerden oluştur. Sayfada şu
   bağlantılar normal `<a href>` olsun: `rel="nofollow"` olmasın, bağlantı yalnız JavaScript'le açılmasın.
   - **Ana bağlantı:** metni "Kaan yapay zekâ", adresi https://kaan.tiyatrotist.com.tr/
   - **İkincil bağlantılar:** "Kaan nedir?" (https://kaan.tiyatrotist.com.tr/hakkinda), "Model kartı"
     (https://kaan.tiyatrotist.com.tr/model), "Geliştirme günlüğü" (https://kaan.tiyatrotist.com.tr/gunluk),
     "Alfabe" (https://alfabe.tiyatrotist.com.tr/)
   - **Düğme:** sitenin "PROJEYİ İNCELE" ya da benzer düğme biçimiyle "Kaan'ı dene →" (EN: "Try Kaan →"), adresi
     https://kaan.tiyatrotist.com.tr/
3. **Ana sayfa:** "[ ÖNE ÇIKAN SİSTEM ]" bölümü tek bir projeyi gösteriyorsa ona dokunma. Yanına Kaan için kısa bir
   satır ya da kart eklenebiliyorsa ekle (metin: "Kaan yapay zekâ: Türkçe metinlerle sıfırdan eğitilen sohbet modeli.").
   Ekleyemiyorsan kurucu'ya sor; tasarımı bozma.
4. **Yapılandırılmış veri (JSON-LD):** Proje sayfasına ekle. Site JSON-LD'yi nasıl üretiyorsa öyle ekle; başka bir
   şekilde koyamıyorsan `<script type="application/ld+json">` kullan.
   ```json
   {"@context":"https://schema.org","@type":"SoftwareApplication","name":"Kaan","alternateName":["Kaan AI","Kaan yapay zekâ"],
    "url":"https://kaan.tiyatrotist.com.tr/","applicationCategory":"UtilitiesApplication","operatingSystem":"Web",
    "inLanguage":"tr","isAccessibleForFree":true,"offers":{"@type":"Offer","price":"0","priceCurrency":"TRY"},
    "creator":{"@type":"Person","name":"kurucu","url":"https://tiyatrotist.com.tr/"},
    "publisher":{"@type":"Organization","name":"Alfabe","url":"https://alfabe.tiyatrotist.com.tr/"}}
   ```
   Sitede bir `Person` JSON-LD'si varsa `sameAs` alanına şu adresleri de ekle: https://kaan.tiyatrotist.com.tr/ ve
   https://alfabe.tiyatrotist.com.tr/.
5. **Sayfanın başlık bilgileri:**
   - TR başlık: "Kaan yapay zekâ — Türkçe sıfırdan eğitilen dil modeli | TIYATROTIST"
   - EN başlık: "Kaan AI — a Turkish language model trained from scratch | TIYATROTIST"
   - Açıklama, canonical ve hreflang: diğer proje sayfaları nasıl üretiyorsa öyle olsun.
   - Sitenin `keywords` listesine "Kaan yapay zekâ" ve "Kaan AI" ekle.
6. **Site haritası, RSS ve komut paleti:** Bunlar otomatik üretiliyorsa derlemeden sonra yeni sayfaların içinde
   olduğunu kontrol et. Elle tutuluyorsa ekle. Komut paletinde (⌘K) proje araması varsa Kaan da çıksın.
7. **Bulunan hata:** `<head>` içinde `google-site-verification` değeri `4Q_G-sample-verification`. Bu sahte bir yer
   tutucu; alan adı zaten DNS ile doğrulandı. Satırı **sil** ve diff'te ayrıca belirt.

---

## 3. METİNLER (olduğu gibi kullan)

**Kart (TR)**
- Ad: Kaan
- Sürüm: beta
- Kısa açıklama: "Türkçe metinlerle sıfırdan eğitilen, ücretsiz yapay zekâ sohbet modeli (Kaan yapay zekâ)."
- Etiketler: #YAPAY ZEKÂ #DİL MODELİ #TÜRKÇE #PYTHON

**Card (EN)**
- Name: Kaan
- Version: beta
- Short: "Kaan AI: a small Turkish language model and chat app, trained from scratch. Free beta."
- Tags: #AI #LANGUAGE MODEL #TURKISH #PYTHON

**Proje sayfası (TR)**
> **Kaan yapay zekâ**
>
> Kaan, Türkçe metinlerle sıfırdan eğittiğim küçük bir dil modeli ve onun sohbet uygulaması. Yabancı bir modelin
> Türkçeleştirilmiş hâli değil: sözlüğü, verisi ve eğitimi baştan Türkçe için hazırlandı. Alfabe adını verdiğim Türkçe
> yapay zekâ ailesinin ilk üyesi.
>
> Yaklaşık 110 milyon parametreli, küçük bir model. Bu yüzden her şeyi bilmez ve yanılabilir; bunu her ekranda açıkça
> yazar. Beta aşamasında, herkese açık ve ücretsiz. Google hesabınla ya da e-postayla hesap açıp hemen deneyebilirsin.
>
> Sohbetler yalnız kendi tarayıcında saklanır; sunucu mesajları günlüğe yazmaz.
>
> Modeli, eğitim hattını, arayüzü ve sunucuyu tek başıma geliştiriyorum. Nasıl ilerlediğini geliştirme günlüğünde
> yazıyorum.
>
> [Kaan'ı dene →] · Kaan nedir? · Model kartı · Geliştirme günlüğü · Alfabe

**Project page (EN)**
> **Kaan AI**
>
> Kaan is a small language model I trained from scratch on Turkish text, together with its chat app. It is not a
> translated or fine-tuned foreign model: its tokenizer, data and training were built for Turkish from the start. It is
> the first member of Alfabe, a family of Turkish AI models.
>
> At about 110 million parameters it is small, so it does not know everything and can be wrong; the app says so on
> every screen. It is a free public beta; sign in with Google or e-mail. The chat interface is in Turkish.
>
> Conversations are stored only in your own browser; the server does not log messages.
>
> I build the model, the training pipeline, the interface and the server on my own.
>
> [Try Kaan →] · What is Kaan? · Model card · Dev log · Alfabe

---

## 4. KONTROL (göstermeden önce)

1. Sitenin derleme komutunu çalıştır (`package.json` → `build`). Derleme hatasız bitmeli.
2. Çıktıda `tr/projects/kaan/index.html` ve `en/projects/kaan/index.html` dosyaları olmalı. Bu dosyaların HTML'inde
   (JavaScript çalışmadan) şunlar görünmeli: "Kaan yapay zekâ" metni ve `href="https://kaan.tiyatrotist.com.tr/"`.
3. JSON-LD bir JSON doğrulayıcıdan geçmeli.
4. Projeler listesinde Kaan ilk sırada olmalı. Diğer projelerin sırası ve içeriği değişmemiş olmalı.
5. Telefon genişliğinde (390 px) sayfa yan kaydırma yapmamalı.
6. `google-site-verification` yer tutucusu gitmiş olmalı.

## 5. RAPOR

kurucu'ya şunları ver:
- değişen dosyaların listesi;
- diff özeti;
- derleme çıktısının son satırları;
- yeni sayfaların yerel önizleme adresi;
- tek bir soru: "Push edip yayına alayım mı?"

Onay gelince push et ve GitHub Pages yayınını bekle. Ardından canlıda https://tiyatrotist.com.tr/tr/projects/kaan/
sayfasının 200 döndüğünü ve bağlantıların çalıştığını kontrol et, sonucu bildir.
