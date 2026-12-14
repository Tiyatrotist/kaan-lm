# Ders 03 — Transformer'ı Parça Parça Anlamak

**Kod:** `cekirdek/model.py` (her sınıf bu dersin bir başlığıdır)

## 1. Gömme (Embedding) — `GPT.gomme`
Her token kimliği, öğrenilebilir bir vektöre (Kaan-mini'de 256 sayı) dönüşür.
Eğitim sonunda anlamca yakın tokenların vektörleri birbirine yakın olur
("kedi" ile "köpek", "ev" ile "konut").

## 2. Dikkat (Attention) — `Dikkat`
Dil modelinin kalbi. Her token, **önceki** tokenlara bakıp "hangisi benim için önemli?" diye sorar.

Her token üç vektör üretir:
- **Sorgu (q):** "Ne arıyorum?"
- **Anahtar (k):** "Bende ne var?"
- **Değer (v):** "Seçilirsem ne veririm?"

```
puan  = q · kᵀ / √d          (her token çifti için uyum puanı)
puan  = gelecekteki tokenları -∞ yap   (nedensel maske: kopya çekmek yok!)
ağırlık = softmax(puan)
çıktı = ağırlık · v
```
Örnek: "Ali okula gitti çünkü **o** ..." — "o" tokenının sorgusu "Ali"nin anahtarıyla yüksek puan alır.

**Çok başlı (multi-head):** Vektör `bas_sayisi` dilime bölünür; her baş farklı bir ilişkiyi
izleyebilir (biri özne-yüklem uyumunu, biri ekleri, biri uzak bağlamı).

Kodda bunu `F.scaled_dot_product_attention(..., is_causal=True)` tek satırda yapıyor.
Alıştırma olarak yukarıdaki formülü kendiniz yazıp sonucu karşılaştırabilirsiniz.

## 3. RoPE — Döner Konum Kodlaması — `rope_tablosu`, `rope_uygula`
Dikkat kendi başına sırayı bilmez: "Ali Ayşe'yi gördü" ile "Ayşe Ali'yi gördü" aynı görünür.
RoPE, q ve k vektörlerinin boyut çiftlerini **konuma göre bir açıyla döndürür.**
İki vektörün iç çarpımı döndürmeden sonra yalnızca **açı farkına**, yani aralarındaki
**mesafeye** bağlı kalır. Model "3 token önceki kelime" gibi göreli konumları öğrenir.

## 4. RMSNorm — `RMSNorm`
Derin ağlarda sayılar katman katman büyüyüp küçülebilir. RMSNorm her vektörü kendi
büyüklüğüne böler, sonra öğrenilebilir bir ağırlıkla ölçekler. Sayılar kararlı kalır.

## 5. SwiGLU İleri Besleme — `SwiGLU`
Dikkat "bilgiyi toplar", ileri besleme ağı onu "işler". Bilginin çoğunun burada
depolandığı düşünülür.
```
çıktı = aşağı( silu(kapı(x)) ⊙ yukarı(x) )
```
`kapı` kolu hangi bilginin geçeceğine karar verir (kapılı birim).

## 6. Blok ve Artık Bağlantılar — `Blok`
```
x = x + Dikkat(RMSNorm(x))
x = x + SwiGLU(RMSNorm(x))
```
`x + ...` (artık bağlantı) sayesinde her katman yalnızca küçük bir *düzeltme* öğrenir;
gradyanlar derin ağda kaybolmadan geri akabilir. Kaan-mini'de 8 blok üst üste.

## 7. Çıkış ve Ağırlık Paylaşımı
Son vektör, sözlükteki 32.000 tokenın her biri için bir puana (logit) çevrilir.
Çıkış matrisi gömme matrisiyle **aynıdır** (ağırlık paylaşımı): Kaan-mini'de ~8M parametre tasarrufu.

## Parametre hesabı (Kaan-mini)
```
gömme:     32000 × 256                    = 8.19 M
blok başı: dikkat 4×256² + MLP 3×256×704  = 0.80 M   × 8 blok = 6.42 M
toplam                                   ≈ 14.6 M
```
`./source/kaan.sh bilgi` ile doğrulayın.

## Alıştırmalar
1. `Dikkat.forward` içinde `scaled_dot_product_attention` yerine formülü elle yazın
   (`torch.tril` ile maske). Testleri çalıştırın: `pytest -q source/testler`.
2. `bas_sayisi`'nı 8 yapın. Parametre sayısı değişti mi? Neden?
3. `rope_uygula`'yı kapatıp (q, k'yı döndürmeden) küçük bir deney yapın; doğrulama kaybı ne oldu?
