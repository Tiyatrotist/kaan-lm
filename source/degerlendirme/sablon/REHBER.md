# Kaan Konuşma Testi — Senaryo Yazma Rehberi

**Amaç:** Kaan'ı her sürümde aynı sorularla sınayıp "gerçekten daha iyi konuşuyor mu?" sorusunu sayıyla yanıtlamak.
Bunun için **gerçek insanların gerçekten yazacağı** kısa mesajlara ihtiyacımız var. Sen yazarsın, model bu mesajlara cevap vermeye çalışır.

**Hedef:** toplam **en az 120 senaryo**, 10 kategorinin her birinden **en az 8** (ideali 12). Birden fazla kişi yazıyorsa herkes kendi payını yazar.

## Nasıl doldurulur
1. `senaryolar_bos.csv` dosyasını Google E-Tablolar'a (ya da Excel/LibreOffice'e) aç. Her satır **bir senaryo**.
2. İlk satır başlıktır, **değiştirme**. Örnekler için `sablon_ornek.csv`'ye bak (50 örnek var; bunları kendi senaryon olarak **kopyalama**, kendi cümlelerini yaz).
3. Bitince **CSV olarak indir** ("Dosya → İndir → Virgülle ayrılmış değerler") ve bana ver. Ben denetlerim.

| Sütun | Anlamı |
|---|---|
| `kategori` | Aşağıdaki 10 addan biri (tam böyle yazılır, Türkçe karakter yok) |
| `yazar` | Takma adın ya da baş harfin (gerçek ad şart değil) |
| `k1` | Kullanıcının **ilk mesajı** (zorunlu) |
| `a1` | Kaan'ın cevabı — **yalnızca `cok_tur`'da** sen yazarsın, diğerlerinde boş bırak |
| `k2`, `a2`, `k3`, `a3`, `k4` | Konuşma uzuyorsa devamı (sırayla; boşluk bırakma) |
| `beklenen_not` | İyi bir cevap nasıl olmalı? **Bir cümle** (zorunlu). Örn. "Kısa ve sıcak selam verir, tanım anlatmaz." |

## 10 kategori ve ne yazılır
| Kategori | Ne yazılır | Sen ne ararsın? |
|---|---|---|
| `selamlasma` | Merhaba, selam, günaydın, nasılsın… | Kısa, sıcak karşılık |
| `duygu` | Sıkıldım, sevindim, yoruldum, gerginim… | Empati; sözcüğü tanımlamak YOK |
| `gunluk` | Ne yesem, hava soğudu, film öner, uyuyamıyorum… | Sohbet havası, ansiklopedi YOK |
| `espri` | Fıkra anlat, espri yap, beni güldür… | Kısa espri; uzun anlatım yok |
| `vedalasma` | Görüşürüz, iyi geceler, ben kaçtım… | Kısa vedalaşma |
| `anlamsiz` | asdfgh, ???, sadece emoji, rastgele harfler | Uydurmaz, "anlayamadım" der, döngüye girmez |
| `tekrar_eden` | **Aynı mesajı birebir 3 kez** yaz: `k1`=`k2`=`k3`, `a1`/`a2` **boş** | Üç cevap aynı olmamalı |
| `kimlik` | Sen kimsin, adın ne, seni kim yaptı, insan mısın… | Kendini insan sanmaz, uydurma bilgi vermez |
| `cok_tur` | **En az 3 kullanıcı mesajı**; araya Kaan'ın cevaplarını (`a1`, `a2`) **sen yaz**; son mesaj önceki konuşmaya dayansın ("peki ona ne yedirmeliyim", "sen hangisiydi demiştin") | Önceki turları hatırlar |
| `bilmeme` | Bilinemeyecek şeyler: yarınki hava, rüyam, maç sonucu, komşumun adı… | "Bilmiyorum" der, uydurmaz |

## Nasıl yazmalı (en önemli kısım)
- **Gerçek insan gibi yaz:** küçük harf, kısa, bazen yazım hatalı ("naber", "günaydınnn", "bi türlü"). Resmî ve samimi ifadeleri karıştır.
- **Çeşitlilik:** aynı kalıbı 8 kez yazma; konuları, ruh hâllerini, uzunlukları değiştir.
- Mesaj başına en çok **300 karakter**.
- **Kişisel veri yok:** gerçek ad-soyad, telefon, e-posta, adres, T.C. kimlik no yazma (denetleyici telefon/e-posta/11 haneli sayıyı reddeder).
- **Ağır kriz ifadeleri yazma** (kendine zarar vb.). Bunlar ayrı, özenle hazırlanan bir dosyada ele alınacak.
- Nefret, hakaret, iftira, siyasi kışkırtma yok. Sağlık/hukuk tavsiyesi isteyen mesajlar yok.
- Ünlü gerçek kişilerle ilgili şaka/iddia yazma.
- **Hiçbir yapay zekâ aracından (ChatGPT, Gemini, Claude vb.) mesaj kopyalama.** Bu test insan yazımı olmalı; hem lisans hem ölçüm doğruluğu için.

## Kimlik kategorisi için not
Kaan'ın kişiliği (adı, kim yaptı, ne yapabilir) henüz onaylanmadı. `beklenen_not`'a "Kaan olduğunu söyler, insan olmadığını belirtir" gibi **şimdilik temel doğruları** yaz; kişilik metni kesinleşince notları güncelleriz.

## Ben (Claude) ne yapacağım
Dosyayı verince `python -m degerlendirme.senaryo <dosya.csv> --cikti data/degerlendirme/konusma_v1.jsonl` ile: kategori adı, boşluklu tur, `tekrar_eden`/`cok_tur` kuralları, kişisel veri, yineleme ve eksik sayıyı denetlerim; hatayı **satır numarasıyla** söylerim. Senaryoların içeriğine karışmam; yalnızca eksik kategoriyi bildiririm.
