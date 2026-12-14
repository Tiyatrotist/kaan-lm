# Ders 06 — İnce Ayar: Kaan'a Sohbet Etmeyi Öğretmek

**Kod:** `cekirdek/ince_ayar.py`, ayarlar: `config/kaan-mini-sohbet.yaml`

## Neden gerekli?
Ön eğitimli model bir **metin tamamlayıcıdır**. "Türkiye'nin başkenti neresidir?" yazarsanız
cevap yerine "Türkiye'nin en kalabalık şehri neresidir?" diye devam edebilir — çünkü
internette sorular çoğu zaman listeler halinde geçer. İnce ayarla ona **bir rol** öğretiriz.

## Sohbet şablonu
```
<s><|sistem|>Sen Kaan'sın...<|son|><|kullanici|>Başkent neresi?<|son|><|asistan|>Ankara.<|son|>
```
Kayıp **yalnızca asistan kısmında** hesaplanır (diğer konumlar `-100` = yok say).
Böylece model soru yazmayı değil, **cevap vermeyi** öğrenir. `<|son|>` öğrenildiği için
model cevabını bitirip susmayı da öğrenir.

## Veri seti — bu kısım tamamen sizin
`data/sohbet/*.jsonl`, her satır bir sohbet:
```json
{"mesajlar": [{"rol": "sistem", "icerik": "Sen Kaan'sın. Kısa, öz ve doğru Türkçe cevap verirsin."}, {"rol": "kullanici", "icerik": "Fotosentez nedir?"}, {"rol": "asistan", "icerik": "Bitkilerin güneş ışığıyla su ve karbondioksitten besin ve oksijen üretmesidir."}]}
```
Çok turlu sohbet için `kullanici`/`asistan` mesajlarını sırayla eklemeye devam edin.

### İyi bir sohbet veri seti için ilkeler
1. **Kalite > nicelik.** 1.000 özenli örnek, 50.000 dağınık örnekten iyidir.
2. **Mottomuz: kısa ve öz.** Kaan'ın cevaplarını Türkçenin gücünü gösterecek şekilde
   yoğun yazın. Model, cevap *üslubunu* buradan öğrenir.
3. **Çeşitlilik:** bilgi, tanım, özet, çeviri değil Türkçe yeniden yazma, hesap, öneri,
   "bilmiyorum" demeyi öğreten örnekler.
4. **Kimlik:** "Sen kimsin?" → "Ben Kaan, Türkçe bir yapay zekâ modeliyim." gibi örnekler.
5. **Tutarlı sistem mesajı** — sohbet sırasında aynısını `--sistem` ile verin.
6. Uzunluk `baglam_uzunlugu`'nu (Kaan-mini'de 256 token) aşmasın; aşan kısım kesilir.

## Komutlar
```bash
cd /srv/apps/kaan
./source/kaan.sh --ayar config/kaan-mini-sohbet.yaml ince-ayar --temel workspaces/kaan-mini/en_iyi.pt
./source/kaan.sh --ayar config/kaan-mini-sohbet.yaml sohbet workspaces/kaan-mini-sohbet/en_iyi.pt \
    --sistem "Sen Kaan'sın. Kısa, öz ve doğru Türkçe cevap verirsin." --sicaklik 0.7
```
Not: Öğrenme oranı ön eğitimden ~10 kat düşüktür; yüksek olursa model ön eğitimde
öğrendiklerini unutur ("felaket unutma").

## İleride: hazır modele ince ayar (LoRA)
Planımızın ikinci ayağı: aynı sohbet veri setiyle büyük açık bir modele LoRA ince ayarı.
Veri biçimimiz buna da uygun; bu modül ileride `cekirdek/` altına eklenecek.

## Alıştırmalar
1. 50 sohbetlik ilk veri setinizi elle yazın; ince ayar yapın; Kaan'la konuşun.
2. Aynı soruyu ince ayarlı ve ayarsız (`uret` ile) modele sorun; farkı gözleyin.
3. `testler/test_duman.py::test_sohbet_etiketleri` testini okuyun: hangi tokenların öğrenildiğini nasıl doğruluyor?
