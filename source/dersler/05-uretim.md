# Ders 05 — Metin Üretimi

**Kod:** `cekirdek/uretim.py`

## Döngü
```
bağlam = [<s>, "Ankara", ...]
tekrarla:
    puanlar = model(bağlam)[son konum]       → 32000 sayı
    olasılık = softmax(puanlar / sıcaklık)
    token = olasılıktan bir örnek çek
    token </s> ise dur; değilse bağlama ekle
```
Model her seferinde **bir** token üretir. Bağlam `baglam_uzunlugu`'nu aşarsa baştan kırpılır.

## Seçim ayarları
| Ayar | Ne yapar | Öneri |
|---|---|---|
| `--sicaklik 0` | Her zaman en olası token (açgözlü). Tekrara düşer | Test için |
| `--sicaklik 0.7` | Temkinli, tutarlı | Bilgi soruları |
| `--sicaklik 1.0+` | Yaratıcı ama dağınık | Hikâye |
| `--top-k 50` | Yalnızca en iyi 50 aday | Saçma tokenları keser |
| `--top-p 0.95` | Olasılık toplamı %95'e ulaşana kadar en iyiler | Duruma göre uyarlanan aday sayısı |

## Komut
```bash
./source/kaan.sh uret workspaces/kaan-mini/en_iyi.pt "Türkiye'nin en büyük şehri" --ornek 3
./source/kaan.sh uret workspaces/kaan-mini/en_iyi.pt "Bir varmış bir yokmuş" --sicaklik 1.0 --uzunluk 300
```

## Alıştırmalar
1. Aynı başlangıçla `--sicaklik` 0, 0.5, 1.0, 1.5 deneyin. Farkı not edin.
2. `uretim.py`'ye **tekrar cezası** (repetition penalty) ekleyin: daha önce üretilen tokenların
   puanını 1.2'ye bölün. Küçük modellerde tekrar sorununu belirgin azaltır.
3. (İleri) KV önbelleği: şu an her adımda tüm bağlam baştan hesaplanıyor. Önceki k/v'leri
   saklayarak üretimi hızlandırmayı araştırın.
