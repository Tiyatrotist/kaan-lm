# Model seçici ve efor (kurucu'nın tasarımı, 2026-11-29)

## Panel
- Temel şekil: kurucu'nın çizimi `products/tasarim/model_secici_cizim.png` — arayüz buna benzemeli (dış kap içinde alt alta hap kartlar, en altta kap içinde efor hapı + sağda tutamaç, kesikli çizgi).
- Tek pencere: üstte modeller alt alta (her biri büyük, tıklanabilir kart), en altta **efor** sürgüsü.
- Kart: model adı + tek satır açıklama (uzun açıklama yok). Plana kapalı model kartında küçük "Artı" etiketi; tıklayınca abonelik sayfası.
- "Sıfırdan" ifadesi yalnız sıfırdan eğitilen Kaan kartında olabilir; hazır tabanlı model (çalışma adı KaanQ, adı değişebilir) kartında olmaz, taban adı yazılmaz. Model kendini "Kaan" olarak tanıtır.

## Efor
- Sürgü kaydırılarak artar, **3–4 durağa** oturur (ör. Hızlı / Dengeli / Derin / En derin). Klavye (oklar) ve ekran okuyucu desteği.
- **Kesikli çizgiler plan sınırlarıdır:** Başlangıç ve Artı'nın çıkabileceği en yüksek durak. Ücretsiz kullanıcı çizgiyi görür, ötesi kilitli (tıklayınca abonelik sayfası).
- Eforun anlamı modele göre:
  - Düşünen modellerde (ileride): düşünme bütçesi.
  - Düşünmeyen modellerde (şimdiki Kaan, KaanQ): en fazla cevap uzunluğu, RAG'in okuduğu kaynak sayısı, en yüksek duraklarda 2–3 cevap üretip en iyisini seçme.
- Yüksek efor günlük token hakkından daha çok düşer (hak sistemiyle bağlı).

## Açık işler
- API: istekte `model` ve `efor` alanı; kapı plana göre izin verilen en yüksek eforu ve modeli denetler (istemciye güvenilmez).
- KaanQ servisi: llama.cpp + LoRA (sunucuda ölçüldü: 4,4 GB RAM, ~8 token/sn), RAG ve niyet yönlendiricisiyle bağlanacak.
- Durak sayısı (3 mü 4 mü) ve her durağın kesin değerleri ölçümle belirlenecek.
