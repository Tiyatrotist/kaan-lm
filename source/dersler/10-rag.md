# Ders 10 — RAG: Modele Ezber Yerine Okuma Öğretmek

**Kod:** `rag/metinler.py`, `rag/indeks_kur.py`, `rag/ara.py`, `rag/komut_sablonu.py`, `rag/sft_veri.py`, `products/api/kaan_api.py`

## Sorun
110M parametreli model bilgiyi ağırlıklarında **güvenilir tutamaz**: dili ve cümle türünü bilir, yıl/ülke/kurucu gibi ayrıntıları uydurur
(bkz. v0.2 değerlendirmesi). Daha büyük model veya daha çok veri yardımcı olur ama kalıcı çözüm değildir.

## Fikir: RAG (Retrieval-Augmented Generation)
Bilgiyi modelin *içinde* değil, *yanında* taşıyalım: soru gelince önce **arama**, sonra bulunan metni modele **okutup** cevaplat.
```
soru ──► arama (Vikipedi, SQLite FTS5) ──► en iyi 3 pasaj ──► "Kaynak 1.. Soru:.." ──► Kaan ──► cevap + kaynaklar
```
Her şey yerel ve ücretsizdir: SQLite'ın dahili FTS5 motoru, GPU gerekmez.

## Parçalar
1. **Dizin** (`indeks_kur.py`): ~458 bin madde, ~955 bin pasaj (en çok 6/madde, ~750 karakter). Giriş paragrafı her zaman eklenir
   (tanım cümlesini taşır). Her pasajın "önem" puanı = madde uzunluğu.
2. **Türkçe için kök kesme** (`metinler.py`): "Galatasaray'ın", "Galatasaraylılar" gibi biçimler aranan kelimeyle birebir eşleşmez.
   Kelimeleri ilk 5 harfe indirgemek (hem dizinde hem sorguda) ekleri büyük ölçüde ortadan kaldırır. Basit ama etkili bir yöntemdir.
3. **Arama** (`ara.py`): (a) sorudaki en uzun tam başlık eşleşmesi → o maddenin giriş pasajı; (b) BM25 (kelime ağırlıklı benzerlik,
   başlık sütunu 8 kat önemli); (c) sonuçlar `−bm25 + 2.5·log10(madde uzunluğu)` ile yeniden sıralanır, çünkü büyük maddeler
   ("Galatasaray SK") küçük yan maddelerden ("Galatasaray yüzme şubesi") çoğunlukla daha doğrudur.
4. **Komut şablonu** (`komut_sablonu.py`): model "Kaynak 1 (Başlık): …  Soru: …" biçimini ancak **bu biçimle eğitilirse** tanır.
   Eğitim ve API aynı fonksiyonu kullanır.
5. **RAG ince ayarı** (`sft_veri.py`): ~48 bin örnek; kaynakları gerçek aramayla bulunur. Doğru madde bulunamazsa hedef cevap
   "Verilen kaynaklarda bu bilgi yok." Böylece model uydurmak yerine **bilmediğini söylemeyi** öğrenir.
6. **KV önbelleği** (`model.py: cikarim`): komut uzayınca (~500 token) her token için tüm bağlamı yeniden hesaplamak çok yavaştır
   (1.8 sn/token). Önceki tokenların key/value'leri saklanıp yalnızca yeni token işlenir; sonuç **aynıdır** (testle doğrulandı).

## Dikkat ettiğimiz tuzaklar
- **Etiket gürültüsü:** İlk veri sürümünde doğru kaynak bağlamda *varken* parantez farkı yüzünden "bilgi yok" etiketlenmişti.
  Model bilgi varken "bilmiyorum" demeyi öğrenirdi. Karşılaştırmayı parantezsiz/normalize yapıp belirsizleri atladık.
- **Alaka ≠ doğruluk:** Arama yanlış maddeyi getirirse model yanlış maddeyi güvenle özetler. Bu yüzden kaynaklar her zaman
  kullanıcıya gösterilir.

## Alıştırmalar
1. `ara.py "sorunuz"` ile on soru deneyin. Hangi soru türlerinde arama yanılıyor?
2. `ONEM_AGIRLIGI` değerini 0 ve 5 yapıp "Galatasaray ne zaman kuruldu?" sonucunu karşılaştırın.
3. `KOK_UZUNLUGU` 4 ve 6 olsun; dizini yeniden kurmadan neden sonuç değişmez? (İpucu: dizin köklerle yazıldı.)
