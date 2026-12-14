# Ders 02 — Veri: Modelin Okuyacağı Kütüphane

**Kod:** `cekirdek/metin.py`, `cekirdek/veri.py`

> Model, okuduğu metin kadar iyidir. Veri kalitesi, model boyutundan daha önemlidir.

## Veriyi nereye koyacağım?
`/srv/apps/kaan/data/ham/` içine:
- **`.txt`** — her dosya bir belge. Bir dosyada çok belge varsa aralarına tek başına
  `<<<BELGE>>>` satırı koyun.
- **`.jsonl`** — her satır `{"metin": "..."}` (veya `"text"`).

Alt klasörler serbest: `data/ham/vikipedi/`, `data/ham/kitaplar/` gibi.

## Ne kadar veri?
**Chinchilla kuralı:** iyi eğitim için ~20 token × parametre.
- Kaan-mini (15M) → ~300M token ≈ ~1.2 GB Türkçe düz metin
- Kaan-küçük (110M) → ~2.2 milyar token ≈ ~9 GB
CPU'da 300M tokena ulaşmak çok sürer (~6 gün); öğrenmek için 20–50M token bile yeterli.

## Türkçe veri kaynakları (lisansları kendiniz kontrol edin)
| Kaynak | Boyut | Not |
|---|---|---|
| Türkçe Vikipedi (`wikimedia/wikipedia`, `20231101.tr`) | ~600k madde | Temiz, ansiklopedik; başlangıç için ideal |
| CulturaX / OSCAR / mC4 / FineWeb-2 Türkçe bölümleri | onlarca GB | Web metni; ek temizlik gerekir |
| Açık lisanslı kitaplar, kamu belgeleri, mevzuat | değişken | Yüksek kalite, çeşitlilik |
| Kendi yazdığınız/derlediğiniz metinler | — | Kaan'ın "kişiliği" için değerli |

Örnek: Vikipedi'yi Hugging Face `datasets` ile indirip `.jsonl` olarak yazmak
(bu kodu **siz** çalıştıracaksınız; indirme birkaç GB'tır):
```python
# /srv/apps/kaan/runtime/venv/bin/python bu_dosya.py
import json
from datasets import load_dataset
ds = load_dataset("wikimedia/wikipedia", "20231101.tr", split="train", streaming=True)
with open("/srv/apps/kaan/data/ham/vikipedi.jsonl", "w", encoding="utf-8") as f:
    for i, ornek in enumerate(ds):
        f.write(json.dumps({"metin": ornek["title"] + "\n\n" + ornek["text"]}, ensure_ascii=False) + "\n")
        if i == 50_000:   # önce küçük başlayın
            break
```

## Temizlik (`metin.py`)
1. **Unicode NFC** — "ş" bazen `s` + birleşik çengel olarak iki karakterdir; tek karaktere indir.
2. **Görünmez karakterler** — sıfır genişlikli boşluk, BOM, yumuşak tire silinir.
3. **Tırnak/tire birliği** — `“ ” « »` → `"`; `– —` → `-`.
4. **Boşluk** — çoklu boşluk/boş satır sadeleşir.
5. **Büyük/küçük harf korunur!** "Ankara" ile "ankara" farklı bilgi taşır.

**Türkçe I/İ tuzağı:** Python `"IŞIK".lower()` → `"işik"` (yanlış). Bu yüzden
`turkce_kucuk()` / `turkce_buyuk()` fonksiyonlarımız var.

## Süzgeç (`kaliteli_mi`)
Şu an çok basit: en az 50 karakter ve az da olsa Türkçe harf (ç, ğ, ı, ö, ş, ü).
**SİZİN SIRANIZ:** Web verisi kullanacaksanız ekleyin: tekrar eden satırlar, çok kısa
satır oranı, rakam/simge oranı, küfür/reklam listeleri, yinelenen belgelerin silinmesi (dedup).

## `.bin` dosyası
`veri-hazirla` her belgeyi tokenlara çevirir, sonuna `</s>` (belge sonu) ekler ve hepsini
art arda **uint16** dizisi olarak yazar. Eğitim sırasında `np.memmap` dosyayı RAM'e
yüklemeden okur → 100 GB veri + 7.7 GB RAM sorun değil.
Doğrulama ayrımı belgenin içerik özetine (hash) göre yapılır: aynı belge hep aynı tarafa düşer.

```bash
./source/kaan.sh veri-hazirla        # sonuç: data/islenmis/{egitim,dogrulama}.bin, bilgi.json
```

## Alıştırmalar
1. 5–10 bin Vikipedi maddesi indirip tokenizer + veri hazırlığını yapın. `bilgi.json`'daki token sayısı kaç?
2. `kaliteli_mi`'ye bir kural ekleyin (ör. "belgenin %30'undan fazlası rakamsa atla"). Token sayısı ne kadar değişti?
3. `veri.py` içindeki `belgeleri_oku`'ya `.csv` desteği ekleyin.
