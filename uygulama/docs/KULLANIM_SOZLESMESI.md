# Kullanım limiti — kapı ↔ arayüz sözleşmesi (2026-11-30)

Tasarım ve gerekçe: `products/KULLANIM_LIMITI.md`. kurucu onayladı; istem ¼, KaanQ ×10, haftalık pencere sabit 7 gün.

## Sabitler (`source/premium/planlar.py`)
- `Plan.pencere_sinir` (5 saat) ve `Plan.hafta_sinir` (7 gün):
  - ücretsiz 8.000 / 40.000
  - baslangic 24.000 / 120.000
  - arti 60.000 / 300.000
- `PENCERE_SN = 5*3600`, `HAFTA_SN = 7*86400`.
- `MODELLER`, sıra = arayüzdeki sıra:

| kimlik | ad | açıklama | çarpan | adres |
|---|---|---|---|---|
| `kaan` | Kaan 0.4 | Sıfırdan eğitilen Türkçe modelimiz | 3 | 8756, kapalıysa 8750'ye düşer (o istek ×1) |
| `kaan-0.3.3` | Kaan 0.3.3 | Önceki sürüm, daha hızlı | 1 | 8750 |
| `kaanq-1` | KaanQ | Daha akıcı sohbet; kullanımı daha hızlı harcar | 10 | 8758 |

  Adresler kapıda env ile: KAAN_ARTI_API_ADRESI (8756), KAAN_API_ADRESI (8750), KAAN_KAANQ_API_ADRESI (8758). Çarpan, isteğin GERÇEKTEN gittiği servise göre uygulanır.
- `gunluk_token` ve `kaanq_gunluk_mesaj` alanları kalkar. `erken_erisim` kalır ama yönlendirmeyi artık etkilemez. `en_fazla_efor`, `en_fazla_cevap_token` ve `EFOR` aynen kalır; API bunları okuyor, API'yi bozma.
- "sıfırdan" yalnız Kaan açıklamasında geçer. KaanQ'da geçmez; taban model adı hiçbir yerde yazılmaz.

## Birim
`birim = ceil((cevap_token + istem_token / 4) × çarpan)`
- Tokenlar API cevabından alınır (akışlıda bitti olayından, akışsızda gövdeden: `token_sayisi`, `istem_token`).
- API bu değerleri vermezse yedek sayım: kapı tokenizer'ı ile cevap metni + son kullanıcı mesajı.
- Konu süzgeci ve yaş süzgeci cevapları ile API'nin 0/0 döndüğü cevaplar (kaynak cümlesi): birim 0.

## Pencereler (kişi başına)
- **5 saatlik pencere:** Etkin pencere yoksa (hiç yok ya da başlangıç + 5 saat geçmiş), birimi 0'dan büyük olan ilk istekte yeni pencere başlar (başlangıç = o an). Kullanılan = pencere başlangıcından beri gelen olayların birim toplamı.
- **Hafta:** Aynı mantık, 7 gün.
- **Kişiye özel çarpan:** Sınırlar `kisi_carpani` ile çarpılır.
  - Kişiye özel `token_gunluk` varsa çarpan = token_gunluk / 8000.
  - Yoksa ve plan ücretsizse çarpan = ayarlar.varsayilan_token / 8000 (panel ayarı).
  - Yoksa ve ücretli plansa çarpan = 1.
- **Yeni tablolar** (`CREATE TABLE IF NOT EXISTS`):
  - `kullanim_olay(kullanici_id, zaman INTEGER, model TEXT, birim INTEGER)`: 8 günden eskisi yazarken silinir. İçinde mesaj metni yok.
  - `kullanim_pencere(kullanici_id, tur TEXT CHECK (tur IN ('pencere','hafta')), baslangic INTEGER, PRIMARY KEY(kullanici_id, tur))`
- **Eski tablolar:** `kullanim` (günlük) yazılmaya devam eder (yönetim istatistiği için). `kaanq_kullanim` okunur kalır, artık yazılmaz. Hiçbir tablo silinmez.

## İstek öncesi (`/v1/sohbet`)
1. `kalan = min(pencere_sinir×kc − pencere_kullanilan, hafta_sinir×kc − hafta_kullanilan)`
2. Tahmini istem = kapı tokenizer'ı ile tüm `mesajlar` metni. `tavan_cevap = floor(kalan / çarpan − tahmini_istem / 4)`. Çarpan, seçili modelin ilk adresine göre alınır.
3. `tavan_cevap < 20` ise **403**:
   ```
   {"hata": {"kod": "kota_doldu",
             "mesaj": "Kullanım sınırına ulaştın; 2 sa 10 dk sonra yenilenir.",
             "yenilenme": "<ISO>", "tur": "pencere"|"hafta", "plan": "<plan>"}}
   ```
   - Hafta dolu ve daha geç yenileniyorsa `tur: "hafta"` ve mesajda "3 gün sonra" gibi bir süre olur.
   - Mesaj sabit ve dürüst; plan önerisini arayüz ekler.
4. `tavan_cevap` istenen cevap uzunluğundan (efor tokenı ya da istemcinin `en_fazla_token`'ı) küçükse `en_fazla_token = tavan_cevap` ve `X-Kapi-Kirpildi: 1`. Efor 120'ye kırpılmaz; bugünkü mantık korunur.
5. `model` alanı gövdeden ÇIKARILIR, API'ye asla gitmez. Bilinmeyen ya da eksik değer `kaan` sayılır.

## `kullanim` nesnesi
Hem `/v1/ben`'e hem `/v1/abonelik/modeller`'e eklenir:
```json
"kullanim": {
  "pencere": {"kullanilan": 3200, "sinir": 8000, "yuzde": 40, "yenilenme": "2026-11-30T17:10:00+03:00"},
  "hafta":   {"kullanilan": 4800, "sinir": 40000, "yuzde": 12, "yenilenme": "2026-12-06T12:00:00+03:00"}
}
```
- Pencere etkin değilse `kullanilan` 0 ve `yenilenme` null olur ("ilk mesajla başlar").
- `/v1/ben`'deki ESKİ alanlar (`token_toplam`, `token_kalan`, `token_kullanilan`, `tahmini_cevap`, `yenilenme`, `mesaj_bugun`) KALIR, böylece eski önbellekli istemciler ve yönetim paneli bozulmaz:
  - token_toplam = pencere sınırı
  - token_kalan = pencere kalanı
  - token_kullanilan = pencere kullanılanı
  - yenilenme = pencere yenilenmesi, yoksa şimdi + 5 saat

## `/v1/abonelik/modeller`
```json
{"plan": "...", "modeller": [{"kimlik", "ad", "aciklama", "acik": true, "carpan"}],
 "efor": {...aynen...}, "kullanim": {...}}
```
- Üç model de herkese açık (`acik: true`).
- `gunluk` ve `kalan` artık null.

## `/v1/abonelik/durum`
- Her planın `ozellikler` listesinde `pencere_sinir` ve `hafta_sinir` gelir (`gunluk_token` ve `kaanq_gunluk_mesaj` yok).
- Arayüz plan kartında bunları kullanım diline çevirir: ücretsizin katı olarak "Ücretsiz kullanım", "3 kat kullanım", "7,5 kat kullanım".

## Geriye uyum (canlı dersi)
- **Arayüz `dist/` DOĞRUDAN CANLIDIR.** Arayüz, eski kapıyla (yeniden başlatılmadan önceki) bugünkü gibi çalışmalı.
  - `kullanim` alanı yoksa çubuklar görünmez, eski "bugünkü hak" gösterimi sürer.
  - Model listesi uçtan ne gelirse o gösterilir.
  - `kaan-0.3.3` kimliği yalnız uç onu listelerse seçilebilir.
  - `kaanq_doldu` işleyişi silinmez, olduğu gibi kalır.
- İstek gövdesinde `model` yalnız varsayılan (`kaan`) değilse gönderilir. Bu kural aynen kalır.
