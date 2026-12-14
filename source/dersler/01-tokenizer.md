# Ders 01 — Tokenizer: Türkçeyi Parçalara Ayırmak

**Kod:** `cekirdek/tokenizer.py`

## Neden gerekli?
Model harf ya da kelime görmez; **sayı** görür. Tokenizer metni parçalara (token) bölüp
her parçaya bir kimlik numarası verir.

Üç seçenek:
| Yöntem | "gelemeyeceklermiş" | Sorun |
|---|---|---|
| Kelime | 1 token | Türkçede milyonlarca kelime biçimi var → sözlük patlar |
| Harf | 17 token | Diziler çok uzar, model yavaş öğrenir |
| **Alt-kelime** | `▁gel` `emeyecek` `ler` `miş` | ✓ Denge — biz bunu kullanıyoruz |

## Türkçe neden özel?
Türkçe **eklemeli** (agglutinative) bir dildir: kök + ek + ek + ek...
`ev → evler → evlerimiz → evlerimizden → evlerimizdenmiş`
İngilizce verilerle eğitilmiş tokenizer'lar bu ekleri tanımaz, kelimeyi anlamsız
parçalara böler. **Kendi Türkçe verimizle eğittiğimiz tokenizer ekleri kendiliğinden
keşfeder**, çünkü "ler", "miş", "den" gibi parçalar Türkçe metinde çok sık geçer.

## Unigram algoritması (SentencePiece)
1. Metindeki çok sayıda olası alt-dizgiyle büyük bir aday sözlük başlat.
2. Her parçaya bir olasılık ver; metni en olası şekilde bölen parçalamayı bul.
3. Çıkarıldığında toplam olasılığı en az düşüren parçaları sil.
4. Sözlük hedef boyuta (`sozluk_boyutu: 32000`) inene kadar tekrarla.

## Ayarlarımız ve nedenleri (`tokenizer_egit`)
- `character_coverage=1.0` — Türk alfabesindeki hiçbir harf dışarıda kalmasın.
- `byte_fallback=True` — Hiç görülmemiş bir karakter (emoji, Çince) gelirse baytlarına
  böl; `<unk>` (bilinmeyen) üretme.
- `split_digits=True` — `1923` → `1 9 2 3`. Model sayıları rakam rakam öğrenir; aritmetik için daha iyi.
- `normalization_rule_name="identity"` — Temizliği `metin.py` yapıyor; SentencePiece'in
  NFKC normalizasyonu bazı karakterleri istemeden değiştirebilir.
- Özel tokenlar `<|sistem|> <|kullanici|> <|asistan|> <|son|>` — sohbet biçimi için (Ders 06).
- Sabit kimlikler: `<pad>=0, <unk>=1, <s>=2, </s>=3`.

## Sözlük boyutu seçimi
- Küçük (8k): diziler uzun, model küçük.
- Büyük (64k): diziler kısa ama gömme matrisi büyür; küçük modelde parametrelerin çoğu buraya gider.
- **32k**: Türkçe için iyi bir başlangıç. Tüm Kaan boyları aynı tokenizer'ı paylaşır.

## Komutlar
```bash
cd /srv/apps/kaan
./source/kaan.sh tokenizer-egit                      # data/ham içinden öğrenir
./source/kaan.sh tokenizer-incele "Gelemeyeceklermiş, öyle mi?"
```
`tokenizer-incele` size **kelime başına token** oranını verir. Bu, mottomuzun ölçüsüdür:
iyi bir Türkçe tokenizer için ~1.3–1.6 civarı beklenir. İngilizce odaklı tokenizer'larda Türkçe 2.5+ olabilir.

## Alıştırmalar
1. Tokenizer'ı eğittikten sonra 10 farklı uzun Türkçe kelimeyi inceleyin. Hangi ekleri ayrı parça olarak yakalamış?
2. `data/tokenizer/tokenizer.vocab` dosyasını açın; en sık parçalar başta. Kaç tanesi Türkçe ek?
3. `sozluk_boyutu`'nu 16000 yapıp yeniden eğitin, aynı cümlenin token sayısını karşılaştırın.
   (Sonra 32000'e geri dönün ve yeniden eğitin — model ayarıyla tutarlı olmalı.)
