# Model dosyaları

Ağırlıklar depoya konmaz (büyük). Ayrı indirilir ve `releases/<ad>/` klasörüne açılır.

| Model | Boyut | Klasör | Dosyalar |
|---|---|---|---|
| **Kaan-küçük v0.3.3** (109,5M parametre, sıfırdan Türkçe) | ~420 MB | `releases/guncel/` | `model.pt`, `tokenizer.model`, `tokenizer.vocab`, `komut.json` |
| **Kaan-orta v0.4 aday** (537M parametre, int8) | ~920 MB | `releases/kaan-orta-v0.4/` | `model.pt`, `komut.json` (+ `tokenizer_v2`) |

İndirme bağlantıları yayınlandığında bu tabloya eklenecek. Her modelin ayrıntılı kartı bu klasörde.
