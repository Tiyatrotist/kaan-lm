> **YERİNE GEÇİLDİ (2026-10-14):** Kapsam v0.4 ve yalnızca konuşma olarak daralmıştır; güncel plan `source/docs/superpowers/plans/2026-10-14-v04-konusma-plani.md`. Bu belge, ölçek bütçesi (§1) ve V4.0 fikirleri için referans olarak kalır.

# Kaan Yol Haritası: v0.3.x → v4.0

> Bu belge yaşayan bir plandır. Her sürüm bitince "Durum" sütunu güncellenir. Hedefimiz: **v4.0'da bugünkü yapay zekâ
> asistanlarına yakın, akıcı, çok turlu, kaynak gösteren, Türkçe-öncelikli bir Kaan.** Aşağıda hem *ne* yapacağımızı hem
> *neden* öyle yapacağımızı açıkladım; çünkü hedef dürüst bir fiziğe çarpıyor.

---

## 1. Dürüst başlangıç: fizik ve bütçe

Bir dil modelinin kalitesi üç şeyin çarpımıdır: **model boyutu (parametre)**, **gördüğü veri (token)** ve **hesaplama** (≈ 6 × parametre × token FLOP).
Bugünkü asistanlar milyarlarca parametre ve on trilyonlarca token ile, binlerce GPU'da eğitiliyor. Bizim ölçtüğümüz gerçek hızla
(Kaggle 2×T4, 109.5M model → 27.500 token/sn ≈ 18 TFLOPs) **ücretsiz kotayla** (haftada ~30 GPU saati) sıfırdan eğitim bütçesi:

| Model | Hedef veri (20× param) | GPU saati | Süre (30 sa/hafta, tek hesap) | Not |
|---|---|---|---|---|
| 110M (şimdi) | 2.2 mr token | 22 | 0.7 hafta | ✅ yaptık |
| **300M** | 6 mr | 166 | **5.5 hafta** | ✅ gerçekçi (v0.4) |
| **500M** | 10 mr | 461 | **15 hafta** | ⚠️ ancak ek hesaplama kaynağıyla |
| 1B | 20 mr | 1.845 | 61 hafta | ❌ ücretsiz kotayla değil |
| 3B / 7B | 60 / 140 mr | 16.600 / 90.000 | 10+ yıl | ❌ |

**Sonuç:** Ücretsiz kotayla *sıfırdan* eğitilen Kaan **300–500M** civarında tavan yapar. Bu, "akıcı ve kaynaklı bir Türkçe asistan"
için yeterli olabilir ama bugünkü büyük asistanların akıl yürütme, kod, matematik ve genel bilgi seviyesine **ulaşamaz**.
"V4.0 bomba olsun" hedefi için bu yüzden **iki iz** gerekiyor (aşağıda).

Bir de **sunum (serving) sınırı** var: sunucumuz CPU'lu (i5-6500, 7.7 GB RAM). 110M ≈ 8 token/sn, 300M ≈ 3 token/sn, int4'e küçültülmüş
1B ≈ 3–5, 3B ≈ 1–2 token/sn; 7B pratikte olmaz. Büyük modeller için ayrı bir sunum çözümü (GPU, barındırma desteği) gerekecek.

---

## 2. İki iz stratejisi

**İz A — "Kaan Soyu" (sıfırdan, yerli):** Kendi tokenizer'ımız, kendi mimarimiz, kendi eğitimimiz. Değeri: tam kontrol, öğrenme,
"tamamen Türkçe ve yerli" kimlik. Tavanı: 300–500M. v0.x → v1.x bu izden gider.

> **2026-10-19 (Alfabe kararı, `products/ALFABE_AILESI.md`):** İz B ile yapılan model **Alfabe ailesine giremez** (aile sözü: sıfırdan Türkçe).
> Denenirse aile dışı deney olarak kalır; "Kaan"/Alfabe adı ve taş harfler kullanılmaz ("Kaan-Usta" adı değişecek).

**İz B — "Kaan-Usta" (açık modelden ince ayar):** Lisansı uygun (ör. Apache-2.0 gibi açık) **önceden eğitilmiş, çok dilli bir modeli**
(1–4B) alır, Türkçe veri + talimat verisi + RAG ile **Türkçe asistana** dönüştürürüz (LoRA/QLoRA; Kaggle T4×2'de saatler içinde
yapılır, ücretsizdir). Değeri: bugünkü asistanlara en yakın konuşma yeteneği, akıl yürütme ve kod. Bedeli: temel model yabancıdır
(bunu dürüstçe belirtiriz: "Kaan, X açık modeli üzerine Türkçe uzmanlaşmış"), ve sunum için daha güçlü donanım ister.
*(Hangi taban model olacağı, v0.4 sonrası o günün seçeneklerine, lisansına ve Türkçe başarısına bakılarak seçilir; şimdi isim vermiyorum.)*

**Öneri:** İkisini birlikte yürütmek. İz A bizi öğretir, sistem altyapısını (veri, değerlendirme, RAG, sunum) olgunlaştırır ve
beta'ya çıkacak ilk modeli verir. İz B, V4.0'ın "bomba" niteliğini taşır ve İz A'nın tüm altyapısını (veri, RAG, değerlendirme) yeniden kullanır.

---

## 3. Sürüm basamakları

### v0.3.x — Altyapıyı olgunlaştırma (şimdi, ~4–6 hafta)
Amaç: 110M modelle **ölçülebilir, dayanıklı ve kaynaklı** bir sistem kurmak. Ölçmeden ilerlemek körlemesine yürümektir.

| Sürüm | Ne | Neden / nasıl | Bitti ölçütü |
|---|---|---|---|
| **0.3.1** | RAG'e Vikisözlük + Vikikaynak ekle (*sürüyor*) | "Ne demek?" soruları sözlükten, türkü/şiir/kanun soruları Vikikaynak'tan cevaplansın; pasajlara kaynak etiketi + soru türüne göre yönlendirme | "göz ne demek", türkü sözü, kanun maddesi soruları kaynaklı doğru |
| **0.3.2** | **Kaan-Test** değerlendirme paketi | ~300 soruluk sabit test: bilgi, sohbet, dil bilgisi, kaynak kullanımı, güvenlik, "bilmiyorum" doğruluğu. Her sürüm aynı testten geçer; otomatik karşılaştırma raporu | Sürümler arası sayısal tablo; regresyon alarmı |
| **0.3.3** | Çok turlu sohbet ve talimat çeşitliliği | Takip soruları ("peki ne zaman kuruldu?"), özetle/yeniden yaz/listele gibi görevler. SFT verisini çeşitlendirme (lisansı uygun açık veri + kendi üretimimiz) | Kaan-Test çok-tur bölümü ≥ hedef |
| **0.3.4** | **Veri kalitesi v3** | OGM Materyal, PDF'ler, FineWeb'den çok daha fazlası; **tekilleştirme (dedup)** ve küçük bir model ile **kalite puanlama**. v0.4'ün 6–8 mr tokenlık derlemesini hazırlar | Temiz ≥ 8 mr token, belgelenmiş lisans tablosu |
| **0.3.5** | Dağıtık eğitim altyapısı | Kaggle **TPU portu** (aynı kotada çok daha hızlı olabilir), arkadaşların *kendi hesaplarında* çalıştırdığı hazır defter, **Hugging Face Hub'ı merkezi checkpoint deposu** yapma, Modal entegrasyonu, kota yöneticisi | 300M için fiili GPU/TPU saat planı |
| **0.3.6** | Sunum ve hız | int8/int4 küçültme (quantization), GGUF/Ollama çıktısı, KV önbelleği zaten var | 300M için ≥ 5 token/sn hedefi CPU'da |

### v0.4 — Bilimsel sıçrama ve **beta'ya çıkan ilk model** (~8–10 hafta)
Amaç: **model ölçeğini bir seviye atlatmak** (110M → ~300M) ve ilk kullanıcılara beta olarak açmak.
- **Tokenizer v2** (bir kez, v0.4'te): daha iyi Türkçe kapsama; sayı/kod/temel matematik sembolleri. *Tokenizer değişince her şey yeniden eğitilir, bu yüzden v0.4'ün başında bir kez yapılır.*
- **~300M mimari**, bağlam 2048, ~6–8 mr token (≈ 5–7 hafta Kaggle kotası; TPU/ek kaynakla kısalır).
- **Eğitim sonrası:** SFT (talimat + sohbet) → RAG ince ayarı (v0.3 tarifiyle) → değerlendirme (Kaan-Test).
- **Beta hazırlığı** *(ayrı sohbette yürütülecek)*: kullanım koşulları, **KVKK uyumu** (açık rıza, saklama/silme politikası), hız sınırları, kötüye kullanım koruması, geri bildirim düğmesi, izleme.
- **Karar kapısı:** v0.4 sonunda İz B'nin (Kaan-Usta) hangi taban modelle başlayacağına karar verilir.
- **Bitti ölçütü:** Kaan-Test'te v0.3.x'e göre belirgin artış; RAG'li modda tanım ve kısa olgu sorularında doğruluk ≥ %85 (tanımlı örneklemle); beta için güvenlik/KVKK kontrol listesi tamam.

### v0.5 – v0.9 — Beta'dan öğrenme (~3–4 ay)
- **Gerçek kullanıcı geri bildirimi** (rızalı) → tercih verisi → **DPO** (doğrudan tercih optimizasyonu: iki cevap arasından iyisini sevdirme; RLHF'nin daha ucuz ve kararlı akrabası).
- **Güvenlik ve dürüstlük:** zararlı isteği reddetme, bilmediğini söyleme, kaynak göstermeyi zorunlu kılma.
- **Araç kullanımı v1:** hesap makinesi, tarih/saat, Vikipedi araması (RAG zaten var); model araca *karar vererek* başvurur.
- **İz B başlangıcı:** Kaan-Usta ilk prototip (taban model + Türkçe QLoRA + RAG).
- **İyileştirmeler:** daha fazla veri, uzun bağlam, sistem kararlılığı.

### v1.0 — Kararlı Türkçe asistan (~v0.9'dan 2–3 ay sonra)
İz A'nın olgun hâli: 300–500M, **kaynaklı, dürüst, çok turlu**, hızlı. Kapsamlı belgeler, sürekli değerlendirme, dış kullanıcılar.
Burada dürüst beklenti: *GPT-2 orta–büyük ölçeğinin üzerinde, RAG sayesinde olgusal olarak güvenilir, ama akıl yürütmede sınırlı.*

### v2.0 — "Kaan-Usta": bugünkü asistanlara yaklaşma (İz B)
Açık taban model (1–4B) + Türkçe uzmanlaşma: **talimat takibi, çok tur, temel kod/matematik, daha iyi akıl yürütme**. RAG ve araçlar aynen devam.
Sunum: int4 + güçlü sunum donanımı (bkz. §5).

### v3.0 — Araçlar, uzun bağlam, olgunluk
Gelişmiş araç kullanımı (arama, dosya/PDF okuma, hesap), uzun belge işleme, daha iyi tercih hizalaması (DPO + gerekirse küçük ölçekli pekiştirmeli öğrenme),
çok modlu denemeler (ses/görsel; ayrı değerlendirme).

### v4.0 — "Bomba": bugünkü yapay zekâlarla boy ölçüşme
Tanım (ölçülebilir olmalı, "his" değil): **Kaan-Test + Türkçe açık kıyaslamalar** üzerinde, aynı boyuttaki en iyi açık Türkçe modellerin **eşiğinde veya üstünde**;
kör insan değerlendirmesinde aynı sınıf (3–4B) bir açık modele karşı kazanma/berabere kalma oranı ≥ %50; **kaynaklı** cevap, **çok tur**, **araç kullanımı**,
**dürüst "bilmiyorum"** ve **düşük zararlı çıktı**. *"Dev ticari asistanlarla eşit"* iddiasında bulunmayacağız; boyut sınıfında en iyisi ve **Türkçede en güvenilir/kaynaklı** olmayı hedefleyeceğiz.

---

## 4. Kavramlar (kısa sözlük)
- **Ölçekleme yasaları:** Kalite, parametre ve veriyle öngörülebilir artar (Chinchilla: ~20 token/parametre iyi bir denge). Küçük modeller daha çok veriyle *aşırı eğitilirse* (60–100×) aynı boyutta daha iyi olur, ama hesaplama artar.
- **Tokenizer:** Metni parçalara böler. Türkçe eklemeli olduğundan iyi bir tokenizer aynı anlamı daha az tokenla taşır; bu da daha uzun bağlam ve daha ucuz eğitim demek.
- **Ön eğitim:** "Sonraki parçayı tahmin et" ile dil ve bilgi öğrenme (en pahalı aşama). **SFT:** soru-cevap örnekleriyle konuşmayı öğretme. **DPO/RLHF:** insan tercihleriyle "iyi cevabı" sevdirme.
- **RAG:** Bilgiyi modelin içinde değil yanında taşıma (arama + okuma). Küçük modelin uydurmasını azaltmanın en ucuz yolu.
- **LoRA/QLoRA:** Büyük bir modelin tamamını eğitmek yerine küçük "ek katmanlar" eğitme; ücretsiz GPU'da 1–4B model uyarlamayı mümkün kılar.
- **Quantization (int8/int4):** Ağırlıkları küçük sayılarla saklayıp belleği/hızı iyileştirme; sunucuda büyük model çalıştırmanın anahtarı.
- **Damıtma (distillation):** Güçlü bir modelin çıktılarından küçük modeli eğitme. *Lisans ve kullanım şartlarına bağlıdır;* ticari asistanların çıktılarıyla rakip model eğitmek çoğu servisin şartlarına aykırıdır (bunu yapmıyoruz). Lisansı açık modellerden damıtma serbest olabilir; her seferinde kontrol edilir.

---

## 5. Sunum (kullanıcılara açma) gerçeği
| Model | CPU sunucuda (şimdi) | Gerekli |
|---|---|---|
| 110M–300M | rahat (3–8 token/sn) | mevcut sunucu yeter; beta için yeterli |
| 1B (int4) | yavaş (3–5 token/sn) | çok kullanıcılı beta için GPU/ek sunucu |
| 3–4B (int4) | çok yavaş (1–2 token/sn) | GPU sunucu veya barındırma desteği |
| 7B+ | olmaz | GPU zorunlu |
Beta ve sonrası için **barındırma/maliyet planı** ayrı bir iş akışıdır (ayrı sohbet): ücretsiz barındırma katmanları, topluluk/üniversite desteği, hibe başvuruları.

---

## 6. Kararlar ve sizin payınız
1. **İz B'yi (açık taban model) kabul ediyor musunuz?** "Tamamen yerli sıfırdan" ilkesiyle bir denge noktası; karar v0.4 sonunda, ama erken fikir planı keskinleştirir.
2. **Ek hesaplama kaynakları:** (a) Google **TPU Research Cloud** başvurusu (siz), (b) arkadaşların *kendi hesaplarında* çalıştırdığı eğitim parçaları (hesap/anahtar paylaşımı olmadan), (c) varsa üniversite/TÜBİTAK imkânları.
3. **PDF ve OGM Materyal** kaynakları (lisans kontrolüyle) → v0.3.4.
4. **Hukuki:** TDK ve Belleten verileri için yayın öncesi hukuki görüş; beta öncesi **KVKK** metinleri.
5. **Beta kapsamı:** kapalı beta (davetli) ile başlamak, rızalı geri bildirim toplamak.

## 7. Riskler
- **Beklenti riski:** v1.0 "büyük asistan" gibi davranmaz; RAG ve dürüstlük farkı yaratır. Beta'da bunu açıkça söylemek şart.
- **Veri/lisans riski:** Her kaynağın lisansı tabloda tutulur; belirsizler yayın dışı kalır.
- **Hesaplama riski:** Kaggle kotası/şartları değişebilir; tek sağlayıcıya bağımlı kalmamak için checkpoint'ler merkezi depoda ve her aşama devam ettirilebilir.
- **Tek kişi/tek sunucu riski:** Yedekleme (Drive/HF) ve belgeleme (dersler, bu harita) bu yüzden önceliklidir.

## 8. Şu an (durum)
v0.3 yayında: Vikipedi RAG'li, kaynak gösteren 110M model; KV önbelleği; Kaggle yönetici sistemi; arayüz API'si. **Sürüyor:** v0.3.1 (Vikisözlük + Vikikaynak dizini).
**Sıradaki 3 adım:** (1) v0.3.1'i test edip yayınla, (2) Kaan-Test paketini yaz (0.3.2), (3) OGM/PDF kaynak envanterini çıkar (0.3.4).
