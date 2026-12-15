# Kullanım limiti ve model seçimi — tasarım notu (taslak, kurucu onayı bekliyor)

Kaynak: kurucu, 2026-11-30: "model seçiminde V.04 herkese açık olsun, V.3.3 gibi modelleri de seçebilelim; artık Claude, ChatGPT gibi mesaj bazlı değil kullanım limiti bazlı çalışacağız."

## 1. Ölçümler (2026-11-30)
**Kapı veritabanı** (yalnız toplu sayılar; 24 kullanıcı, 63 kullanıcı-gün, 16 Eki–30 Kas):
- Bugünkü sayım yalnız son kullanıcı mesajını ve cevabı içeriyor. Mesaj başına medyan 19 token (p90 32).
- Kullanıcı-gün başına: medyan 6 mesaj, p90 19, en fazla 39.
- Kullanıcı-hafta başına (bugünkü sayımla): medyan 173 token, p90 783, en fazla 3.095.
- Kişiye özel günlük hak: 3 kullanıcı, her biri 20.100.
- KaanQ: 3 kullanıcı-gün, 28 mesaj.

**Doğrudan API ölçümü** (aynı geçmişli soru, efor 3):

| Model | İstem token | Cevap token | Süre |
|---|---|---|---|
| v0.3.3 | 125 | 10 | 0,85 sn |
| v0.4 | 119 | 13 | 1,97 sn |
| KaanQ | 262 | 109 | 21,4 sn |

- **İstem ile cevap maliyeti:** İstem tokenı cevap tokenından yaklaşık 10 kat ucuz. v0.3.3'te istem tokenı ~3,6 ms, cevap tokenı ~40 ms sürüyor.
- **Modellerin göreli maliyeti:** Token başına süre oranı v0.3.3 : v0.4 : KaanQ ≈ 1 : 2,4 : 9. Mesaj başına v0.4 ~2 sn, KaanQ ~21 sn. KaanQ ayrıca tek üretim yuvasını kapatıyor.
- **Tokenizer farkı:** KaanQ'nun tokenizer'ı aynı metni yaklaşık 2 kat token sayıyor.
- **Kaynak cümlesi cevapları:** Model üretmediği için bu cevaplarda istem ve cevap 0 dönüyor; neredeyse bedava.

## 2. Birim (öneri)
**kullanım = (cevap_token + istem_token / 4) × model çarpanı**
- **İstem ¼ ağırlıkta:** Ölçülen maliyet farkı (~10×) bunu gösteriyor. İstem tam sayılırsa uzun sohbet cezalandırılır: 30 mesajlık bir v0.4 sohbeti ~20.000 birim eder. ¼ ile ~6.000 birim eder.
- **Belge ve RAG:** Bunların pasajları istemde zaten var, ayrı kural gerekmiyor.
- **Ücretsiz cevaplar:** Konu süzgeci ve kaynak cümlesi cevapları 0 sayılıyor (bugünkü gibi).

**Çarpanlar:**
- v0.3.3 ×1
- v0.4 ×3 (ölçülen 2,4; yuvarlak ve biraz pay)
- KaanQ **×10**. PM önerisi ×6'ydı. Mesaj başına süre oranı ~11×; ×6 KaanQ'yu yarı fiyatına bırakır.

## 3. Sınırlar (planlar.py'ye)
| Plan | 5 saatlik pencere | Haftalık tavan |
|---|---|---|
| Ücretsiz | 8.000 | 40.000 |
| Başlangıç | 24.000 | 120.000 |
| Artı | 60.000 | 300.000 |

**Kalibrasyon:**
- **Tipik v0.4 sohbeti:** Ortadaki bir mesaj ~(12 + 200/4) × 3 ≈ 190 birim. 30 mesajlık sohbet ≈ 5.900 birim, yani ücretsiz pencereye takılmıyor (~40 mesaj sığıyor).
- **En kötü ücretsiz durum:** Efor 2'de her cevap 160 tokenı doldurursa mesaj başına ~660 birim düşer, pencereye ~12 mesaj sığar. Kaan'ın cevapları pratikte kısa: ölçülen 10–13 token.
- **Haftalık:** Bugünkü en yoğun kullanıcı haftada 3.095 token kullanmış; yeni birimle bu ≈ 27.000 eder ve ücretsiz haftalık tavanın altında kalıyor.
- **KaanQ (ücretsiz):** Mesaj başına ~(110 + 260/4) × 10 ≈ 1.750 birim, yani 5 saatte ~4 mesaj. Bu mesajlar Kaan payından da düşüyor. Bu zaten "çok sınırlı"; **kaanq_gunluk_mesaj sayacını kaldırmayı öneriyorum**.
- **Kişiye özel hak:** token_gunluk / 8.000 oranı limit çarpanı olur. Bugünkü 20.100 → ×2,5, yani yaklaşık Başlangıç düzeyi.

## 4. Pencere kuralları
- **5 saat:** Pencere, önceki pencere bittikten sonraki ilk mesajla başlar ve 5 saat sonra sıfırlanır.
- **Hafta:** Aynı mantıkla, ilk kullanımdan 7 gün sonra sıfırlanır. Böylece "X gün sonra yenilenir" diye net bir tarih söylenebilir.
- **Cevap kısaltma:** Kalan pay azsa cevap kısalır (bugünkü davranış). Kapı, istemi kendi tokenizer'ıyla tahmin edip en_fazla_token'ı kalan paya göre kırpar.
- **Sınırdaki mesaj:** "Kullanım sınırına ulaştın; 2 sa 10 dk sonra yenilenir." Altında tek satır plan önerisi, ısrar yok.

## 5. Model seçimi
- Seçenekler:
  - **Kaan 0.4:** varsayılan, bütün planlar, :8756. Kapalıysa sessizce :8750'ye düşer.
  - **Kaan 0.3.3:** "daha hızlı", :8750.
  - **KaanQ:** :8758.
- Eski "kaan" kimliği 0.4'e gider. erken_erisim artık 0.4'ün kapısı değil.
- Kart metinleri:
  - Kaan 0.4: "Sıfırdan eğitilen Türkçe modelimiz"
  - Kaan 0.3.3: "Önceki sürüm, daha hızlı"
  - KaanQ: değişmez; "sıfırdan" yok, taban adı yok.
- **422 dersi:** `model` alanı kapıda gövdeden çıkarılır, API'ye hiç gitmez. Arayüz varsayılan modelde alanı göndermez.

## 6. Veri ve göç
- **Yeni tablo** `kullanim_olay(kullanici_id, zaman, model, birim)`: Mesaj metni yok, yalnız sayı. 8 günden eski satırlar silinir. Ayrıca `pencere(kullanici_id, tur, baslangic)`.
- **Eski tablolar:** `kullanim` (günlük) ve `kaanq_kullanim` silinmez, okunur kalır. Yönetim paneli eski günlük sayıları göstermeye devam eder. Geçiş anında herkes boş pencereyle başlar (kayıp yok).
- **API tarafı:** Değişiklik gerekmiyor; istem_token ve token_sayisi zaten dönüyor (akışta bitti olayında).

## 7. Arayüz
- **Kullanım çubukları:** Ayarlar'da ve model seçicinin altında ince iki çubuk:
  - "Bu pencere: %40 · 2 sa 10 dk sonra yenilenir"
  - "Bu hafta: %12"
- **Uyarı:** %80'de tek seferlik, sakin bir uyarı.
- **Plan kartları:** "Günlük 8.000 token" yerine "Ücretsiz kullanım", "3 kat kullanım", "7,5 kat kullanım". Sayılar /v1/abonelik/durum'dan gelir.

## 8. Açık sorular (kurucu)
1. İstem ¼ ağırlık mı, yoksa PM'in önerdiği gibi tam mı sayılsın? Tam sayılırsa sınırlar ~3 kat büyütülmeli.
2. KaanQ çarpanı ×10 mu (ölçüme uygun), yoksa ×6 mı (daha cömert)?
3. Haftalık pencere sabit 7 gün mü (öneri), yoksa kayan 7 gün mü?
