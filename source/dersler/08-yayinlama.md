# Ders 08 — Yayınlama (İleri Aşama)

Bu ders bir yol haritasıdır; modeliniz anlamlı cevaplar vermeye başladığında uygulanır.

## 1. Sürüm paketi (`/srv/apps/kaan/releases/`)
```
releases/kaan-mini-v0.1/
  model.pt             # en_iyi.pt (optimizer'sız; boyutu küçük)
  tokenizer.model
  ayarlar.json         # workspaces/<deney>/ayarlar.json
  MODEL_KARTI.md       # veri kaynakları, eğitim süresi, kayıp, bilinen zayıflıklar, lisans
```
Sürüm numarası verin; asla üzerine yazmayın. Önemli sürümleri `/srv/backups/weekly/`'ye kopyalayın.

## 2. Hugging Face Hub
Modeli ve veri setini paylaşmak/saklamak için ücretsiz. `HF_TOKEN`'ı `/srv/secrets/kaan/.env`'de tutun.

## 3. Ollama ile servis etmek (sunucuda zaten kurulu)
Ollama GGUF biçimi bekler. Yol:
1. Mimarimiz Llama ile aynı parçalardan oluşur (RMSNorm, RoPE, SwiGLU, ağırlık paylaşımı).
   Ağırlık adlarını Hugging Face `LlamaForCausalLM` adlarına eşleyen bir dönüştürücü yazılır
   (`gomme → model.embed_tokens`, `dikkat.qkv → q_proj/k_proj/v_proj` bölünerek, vb.).
   **Dikkat:** RoPE'de boyut eşleme düzeni (bizde çift/tek araya geçmeli) Llama'nınkiyle
   uyumlu olacak şekilde q/k ağırlıklarının satırları yeniden sıralanmalı.
2. `llama.cpp`'nin `convert_hf_to_gguf.py` aracıyla GGUF'a çevrilir; SentencePiece
   tokenizer'ımız doğrudan desteklenir.
3. `Modelfile` içinde sohbet şablonumuz (`<|kullanici|>`, `<|asistan|>`, `<|son|>`) tanımlanır;
   `ollama create kaan -f Modelfile`.
Bu dönüştürücü bir sonraki geliştirme adımı olarak eklenecek.

## 4. Ürün (`/srv/apps/kaan/products/`)
Kaan bir API'ye kavuştuğunda sunucudaki **n8n** ile iş akışlarına bağlanabilir
(ör. Ollama HTTP API → n8n HTTP Request düğümü).
