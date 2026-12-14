# v0.4 genişletme kararları (2026-10-16)

Ek spec: `2026-10-14-v04-konusma-hedefi.md`'nin üstüne. Kullanıcının 2026-10-16'daki üç hedefi:
1. **Parametre sayısını 5'e katlamak** (110M → ~540M).
2. **"Makemore"**: verilen örneklerden (ör. isimler) yeni ve benzerlerini üretebilmek.
3. **Eğitim üzerine eğitim**: aşamalı, çok turlu eğitimle konuşma kalitesini katlamak.

Ek olarak: v0.3.3 (ilk konuşabilen sürüm, kör puan 3.10) **model seçicide kalır**; v0.4 yayına girince ikisi birlikte sunulur.
Kilometre taşı arşivinde (`arsiv/kilometre-tasi/kaan-kucuk-v0.3.3`) saklanıyor; açık kaynak yayın kararı ileride.

## 1. Boyut: Kaan-orta 537M (`config/kaan-orta-540m.yaml`)

| | v0.3 (Kaan-küçük) | **v0.4 (Kaan-orta)** |
|---|---|---|
| katman × gizli boyut | 12 × 768 | **24 × 1280** (20 baş, baş boyutu 64) |
| parametre | 109.5M | **537M (×4.9)** |
| sözlük / bağlam | 32k / 1024 | 48k (tokenizer v2) / 2048 |
| ağırlık dosyası (fp32 / int8) | 0.44 / 0.11 GB | 2.1 / 0.54 GB |

**Hesap bütçesi (tahmin; prova koşusu kesinleştirir):** 110M ön eğitimi 2×T4'te saniyede ~26 bin token işledi (≈20 TFLOP/sn etkin).
537M token başına ~5 kat iş ister → **~4–5 bin token/sn**. Aktivasyon kaydı (T4 belleğine sığmak için) ~%25 yavaşlatır.
- İdeal veri (parametre başına ~20 token): ~10.7 milyar token → ~600 oturum-saati → iki hesapla (haftada 60 saat) **~10 hafta**.
- **Karar:** önce **~6.8 milyar token** (26.000 adım × 262 bin token) → ~6–7 hafta. Kayıp hâlâ düşüyorsa aynı modelle devam edilir
  (eğitim üzerine eğitim, §3-A). 300M'e göre daha az doymuş ama daha büyük kapasiteli bir model; sunum hızı için int8 şart.
- **Neden 300M değil:** kullanıcı hedefi 5 kat; hesap iki hesapla buna yetiyor. Bedeli: süre (~2 hafta fazla) ve CPU'da yavaş cevap.

**Ölçüldü (prova 2, 2026-10-16):** 2×T4'te **4.574 token/sn**, GPU belleği 12.1 / 14.6 GB (8 bit Adam + aktivasyon kaydı, toplu 4). 6.8 milyar token ≈ 410 oturum-saati ≈ **7 hafta**.

**Sunum (sunucu CPU'su, i5-6500):** fp32'de tahmini ~4 token/sn; int8 küçültme ile hedef ≥ 3 token/sn ve ilk token ≤ 3 sn (Görev 13).
`kaan-api` servisinin bellek sınırı (2 GB) iki model birlikte (537M int8 + v0.3.3) için **3 GB'a** çıkarılmalı.

**Riskler:** oturum başına 9 saat sınırı → her oturum sonunda ~6.5 GB'lık `son.pt` (ağırlık + Adam durumu) sonraki oturuma devredilir
(mevcut `yonetici.py` zinciri); iki hesap sırayla çalışır (aynı anda değil). Kaggle şartları değişirse süre uzar.

## 2. "Makemore" → **Benzerini üret** becerisi

Kullanıcı sohbet içinde örnek verir, Kaan benzerlerini üretir. İki tür:
- **Genişletme (gerçek öğeler):** "elma, armut, kiraz gibi 5 meyve daha say" → listede olmayan gerçek meyveler.
- **Uydurma (yeni öğeler):** "Ayşe, Elif, Zeynep gibi ama var olmayan 10 kız ismi uydur", "Kara Kedi Kafe gibi 5 kafe adı öner",
  "bu köy adlarına benzeyen yeni adlar" → var olmayan ama türe uyan öğeler (Karpathy'nin *makemore*'unun yaptığı iş).

**Veri (öğretmen gerekmez, lisansı temiz):**
- Listeler: Vikisözlük kategorileri (CC BY-SA: kişi adları, hayvanlar, meyveler, renkler, meslekler…), Vikipedi liste maddeleri
  (il/ilçe/köy adları, nehirler, dağlar), kendi sıklık sözlüğümüz (`data/sozluk/kelime_sikligi.txt`, kafiye/ek örüntüleri).
- Genişletme örnekleri: listeden k öğe girdi, listede kalan farklı m öğe hedef (kendi kendine denetimli).
- **Uydurma örnekleri:** her liste için CPU'da dakikalar içinde eğitilen **küçük harf düzeyi model** (gerçek bir makemore) yeni adlar
  üretir; gerçek listede olanlar atılır → hedef olarak kullanılır. Böylece "uydurma" öğeler gerçekten yeni ve türe uygun olur.
- Az sayıda serbest istek (kafe/kedi/takım adı önerisi) Gemma-4-12B-it ile (Apache-2.0) üretilir, aynı süzgeçten geçer.

**Ölçü (`degerlendirme/benzerini.py`):** biçim (istenen sayıda öğe), yenilik (girdide yok; uydurmada gerçek listede de yok),
türe uygunluk (harf modelinin olasılığı / kategori üyeliği), tekrar yok. Kapı v0.4 için: biçim ≥ %90, yenilik ≥ %90, uygunluk ≥ %70.

**Önce 110M'de kanıt:** veri ve ölçü hazır olunca v0.3.3 üzerine ~20 dakikalık bir ince ayar denenir (v0.3.4 adayı). Tarif orada
işe yararsa v0.4 SFT karışımına %15 oranında girer. Konuşma becerisini düşürmemeli (Konuşma-Test ve kör puan karşılaştırılır).

## 3. Eğitim üzerine eğitim (aşamalı eğitim)

| Aşama | Ne | Veri | Kapı |
|---|---|---|---|
| A. Ön eğitim | 537M sıfırdan | derleme v3: FineWeb-2 + Vikipedi + kitap + diyalog (~6.8 mr token) | doğrulama kaybı v0.3'ün (3.27) ≥ 0.3 altı |
| B. Tavlama | son ~%10'da öğrenme oranı sıfıra iner, veri yüksek kaliteye kayar | diyalog, Vikipedi, Vikikaynak, Tatoeba/Common Voice | konuşma verisinde kayıp düşüşü |
| C. SFT-1 | sohbet + kaynaklı cevap + benzerini üret + tanım | %50 / %20 / %15 / %15 | Konuşma-Test kapısı |
| D. Seçme-eleme turları (2–3) | model her istem için 4 cevap üretir → otomatik süzgeç (döngü, kimlik, yazım, trol) + **Gemma-4-12B hakem puanı** → en iyi cevaplarla yeniden ince ayar | kendi cevapları + beta geri bildirimi (yalnız `egitim_izni=1`, yönetici ideal cevabı) | her turda kör puan artmalı; artmazsa dur |
| E. (v0.4.x, isteğe bağlı) | tercih eğitimi (DPO): aynı istemde en iyi/en kötü cevap çiftleri | D'nin yan ürünü | — |

Her aşama sonunda Konuşma-Test + 20 senaryoluk kör puan; geriletmeyen aşama tutulur, gerileten geri alınır.
v0.3'ün ağırlıkları büyütülerek **kullanılmaz** (tokenizer v2 farklı); v0.4 sıfırdan, ama v0.3'te kanıtlanan tarifle.

## 4. Takvim (tahmini)

| Hafta | İş |
|---|---|
| 0–1 | prova (hız/bellek), niyet yönlendirici (Görev 8), benzerini üret verisi + 110M denemesi, derleme v3 (FineWeb-2), tokenizer v2 |
| 2–8 | ön eğitim A (iki hesap sırayla, haftada ~60 saat) |
| 8–10 | tavlama B, SFT C, seçme-eleme D, ölçüm, model seçiciye ekleme, beta |

Kota çakışması: ön eğitim süresince iki hesabın GPU kotası ona ayrılır; öğretmen (Gemma) üretimleri ön eğitimden ÖNCE bitirilir
ve seçme-eleme hakemliği (D) ön eğitimden sonraya kalır.

## 5. Konu genişletmesi: matematik, fizik, kimya, tarih (kullanıcı önerisi, 2026-10-18)

**Hedef:** Kaan bu konularda sohbet içinde **anlatabilsin** (kavram, neden-sonuç, örnek); olgular kaynaklı moddan, kesin hesap
bir araçtan gelsin. 537M bir model ders kitabı ezberleyemez ve uzun hesapta güvenilmez; tasarım bunu kabul eder.

| Konu | 537M'den gerçekçi beklenti | Nasıl |
|---|---|---|
| **Matematik** | kavram anlatımı iyi; ≤3 basamaklı dört işlem, kesir, yüzde, basit denklem ve kısa problemlerde adım adım çözüm makul; uzun hesap zayıf | program ile üretilen, cevabı **kesin doğru** adım adım veri (sınırsız, lisans sorunu yok) + **hesap aracı** |
| **Fizik / Kimya** | kavram ve günlük hayat açıklaması ("gökyüzü neden mavi") iyi; formül türetme/çok adımlı problem zayıf | ders kitabı metni (ön eğitim) + "konu anlatımı" diyalogları (SFT) |
| **Tarih** | anlatım iyi; **tarih/isim gibi olgularda uydurma riski** | olgular kaynaklı moddan (Vikipedi/Vikikaynak, niyet yönlendirici `bilgi`); Türkiye tarihi ağırlıklı |

**Veri (lisansı temiz olanlar):**
- Ön eğitim (Görev 9): **MEB / OGM Materyal kitapları** (asıl kaynak; kullanıcı PDF olarak iletir, kullanım izni kullanıcı beyanıyla,
  2026-10-18); **üniversite açık ders malzemeleri** (Ankara Ü., Atatürk Ü., TÜBA; CC BY-NC-SA → `lisans: nc` etiketli); Vikipedi'nin
  bilim/tarih maddelerine ek ağırlık; **Vikikitap** (CC BY-SA); program üretimi matematik metinleri. Hedef pay: derlemenin ~%8'i.
  **Tarih: Türkiye tarihi ağırlıklı** (kullanıcı kararı 2026-10-18). OpenStax çevirisi plandan ÇIKARILDI (veri kuralı: makine çevirisi yok).
- SFT (Görev 13): "konu anlatımı" diyalogları (öğretmen Gemma, MEB/OGM metinlerine dayanarak: anlat, örnek ver, yanlış anlamayı
  düzelt, seviyeye göre sadeleştir) + matematik adım adım çözümler; karışımın %10–15'i.

**Hesap aracı (v0.4.x, ama tokenizer kararı ŞİMDİ):** model `<|hesap|>12*37<|/hesap|>` üretir, API ifadeyi güvenli biçimde (yalnız
sayı ve işleç, `eval` yok) hesaplayıp sonucu yerine koyar; model ardından cevabı sürdürür. Bu iki özel token **tokenizer v2'ye şimdiden**
eklenir (sonradan eklemek tokenizer'ı ve ön eğitimi bozar). Tokenizer sayıları zaten rakam rakam bölüyor (`split_digits=True`), bu
aritmetik öğrenimi için doğru seçim.

**Ölçü (`degerlendirme/bilgi_testi`):** matematik 300 soru (program üretimi, kesin cevap); fizik, kimya, tarih 50'şer soru (Vikipedi'den,
insan kontrollü). Kapı v0.4: ≤3 basamaklı dört işlem ≥ %80 (araçsız), kavram soruları kaynaklı modda ≥ %70 doğru; konuşma ölçüleri
gerilemez (konu verisi Kaan'ı ansiklopedik konuşmaya geri itmemeli — v0.3'ün asıl sorunu buydu).

## 6. Sonrası: v0.4.5 — "yarı tokenizerli eğitim modeli" (kullanıcının fikri, 2026-10-18)

Kullanıcı, v0.4.5'te Kaan'ı **söyleneni anlayıp üzerinde düşünecek** biçime getirecek, kendi adlandırmasıyla **"yarı tokenizerli
eğitim modeli"** adında yeni bir eğitim yöntemi geliştirmeyi planlıyor. Ayrıntıları kullanıcı anlatacak; tasarım o zaman yapılır.
v0.4'te bunun yolunu kapatmamak için: tokenizer v2 ve model kodu modüler kalır (gömme katmanı değiştirilebilir), ham metin
derlemesi (tokenlaştırılmamış) saklanır. İlgili bilinen çalışmalar (karşılaştırma için): bayt/karakter düzeyinde modeller (ByT5),
dinamik parça birleştiren modeller (Byte Latent Transformer), "düşünme" adımları (ara akıl yürütme ile eğitim).
