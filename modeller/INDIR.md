# Model dosyaları

Ağırlıklar depoya konmaz (büyük). Hugging Face'ten indirilir ve `releases/<ad>/` klasörüne konur.

| Model | Boyut | İndir | Klasör |
|---|---|---|---|
| **Kaan-küçük v0.3.3** (109,5M parametre, önerilen) | ~420 MB | https://huggingface.co/Tiyatrotist/kaan-kucuk | `releases/guncel/` |
| **Kaan-orta v0.4 aday** (537M parametre, int8, deneme) | ~920 MB | https://huggingface.co/Tiyatrotist/kaan-orta | `releases/kaan-orta-v0.4/` |

Komutla indirmek için:

```bash
pip install -U huggingface_hub
hf download Tiyatrotist/kaan-kucuk --local-dir releases/guncel
```

Her klasörde `model.pt`, `tokenizer.model`, `tokenizer.vocab`, `komut.json` olmalı. Ayrıntılı model kartları bu klasörde ve Hugging Face sayfalarında.
