# Belge analizi: oturumlar arası sözleşme (2026-11-23, çekirdek/PM)

**kurucu'nın isteği (2026-11-23 gece):** "Kaan'a belge analiz etme özelliği kazandırmak istiyorum."

**Amaç:** Kullanıcı bir belge (PDF, Word, metin) ekler. Kaan belgenin özetini verir ve belge hakkındaki soruları belgeden alıntı yaparak cevaplar. Cevap belgede yoksa bunu açıkça söyler.

## 1. Akış ve gizlilik
```
Tarayıcı: dosya → metin (PDF: pdf.js, DOCX: mammoth, TXT/MD: doğrudan)   ← dosyanın kendisi sunucuya GİTMEZ
   → POST /v1/belge {ad, metin(ilk parça)} → {belge_id}
   → POST /v1/belge/{id}/ekle {metin} (her parça ≤ 24.000 karakter; nginx sınırı 64 KB)
   → POST /v1/belge/{id}/hazir → {parca_sayisi, karakter, ozet[], bitis}
Sohbet: POST /v1/sohbet {..., belge_id} → belgeden en ilgili pasajlar kaynak olarak modele verilir (kaynaklı mod)
Kapat: DELETE /v1/belge/{id}  (ya da 2 saat kullanılmayınca kendiliğinden silinir)
```
- **Gizlilik:**
  - Belge metni yalnız API sürecinin belleğinde durur; diske, loga ya da yedeğe yazılmaz.
  - Son kullanımdan 2 saat sonra silinir. API yeniden başlarsa da silinir; arayüz bunu "belge süresi doldu, yeniden ekle" diye gösterir.
  - Geri bildirim sistemine belge metni girmez. Yalnız soru ve cevap girer, o da kullanıcının izniyle.
- **Kimlik:**
  - `belge_id` 128 bitlik rastgele bir değerdir, tahmin edilemez.
  - İstekler `/v1/` yolundan kapının oturum denetiminden (auth_request) geçer; girişsiz kullanılamaz.
- **Sınırlar:**
  - Belge başına en fazla 300.000 karakter (~100 sayfa).
  - Bellekte en fazla 200 belge tutulur; dolarsa en eski kullanılan silinir.
  - Plan bazlı sınırlar (ücretsiz / Başlangıç / Artı) için `/v1/belge` isteklerinin kapıdan geçmesi gerekir. Bu bir nginx değişikliği, **kurucu onayı bekliyor**. O gelene kadar herkese aynı sınır uygulanır ve `X-Kaan-Plan` başlığına `/v1/belge`'de güvenilmez.

## 2. Çekirdek (bu oturum)
- **`source/rag/belge.py`:**
  - metni pasajlara bölme;
  - bellekte, süreli depo;
  - BM25 arama: Türkçe kök ve sözcük araçları `rag.metinler`'den;
  - çıkarımsal özet: belgenin en temsil edici 3–5 cümlesi, model uydurmaz.
- **`products/api/kaan_api.py`:**
  - `/v1/belge` uç noktaları;
  - `SohbetIstegi.belge_id`;
  - özet niyeti ("özetle", "ne anlatıyor") → çıkarımsal özet doğrudan döner. Soru → en ilgili 3 pasaj `SISTEM_RAG` ile modele verilir.
  - Cevapta `gorevli: "belge"` ve `kaynaklar: [{parca, sayfa?}]` döner.

## 3. Arayüz (premium oturumu; `products/arayuz/`)
- Mesaj kutusunda ataç düğmesi. Kabul edilen türler: PDF, DOCX, TXT, MD.
- pdf.js ve mammoth `dist/` altına sürümü sabitlenerek konur; CDN yok.
- Metni çıkarılamayan, yani taranmış PDF için dürüstçe şu yazılır: "Bu PDF'te okunabilir metin yok (taranmış olabilir)".
- Yükleme sırasında ilerleme gösterilir. Bitince mesaj kutusunun üstünde belge çipi durur (ad, sayfa/karakter, ×), altında ilk özet cümleleri.
- Çip varken her sohbet isteğine `belge_id` eklenir. × silme isteği gönderir.
- 410 `belge_yok` gelirse "Belgenin süresi doldu, yeniden ekle" denir.

## 4. Açık işler
- nginx: `/v1/belge` kapı üzerinden geçsin; plan sınırları ve günlük sayaç bu sayede çalışır. kurucu onayı gerekir.
- Model: Mevcut modelin belge sorularındaki başarısı ölçülecek. Zayıfsa Gemma ile "belgeye dayalı cevap" eğitim verisi üretilecek.
