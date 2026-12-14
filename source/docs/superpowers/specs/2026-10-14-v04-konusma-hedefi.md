# Kaan v0.4 — Konuşma Hedefi (tasarım belgesi)

Kaynak: kullanıcı isteği (2026-10-14). Bu belge planın dayandığı "ne istiyoruz"dur.

## Hedef
v0.4, **yalnızca sohbet edebilen** bir Türkçe model olmalı: doğal, kısa, sıcak, bağlama uygun cevap veren; aynı şeyi tekrar etmeyen;
bilmediğini dürüstçe söyleyen. **Kod yazma, analiz, matematik, "bugünkü büyük asistan" yetenekleri hedef DEĞİL.**
v0.4, kullanıcılara **beta** olarak açılacak ilk modeldir (beta/KVKK/barındırma çalışması ayrı sohbette yürür).

## Sorun (bugünkü durum, v0.3)
- Her girdiye ansiklopedi/sözlük maddesi gibi cevap veriyor; sohbet cümlesine ("canım sıkıldı") tanım üretiyor.
- Tekrara düşüyor (aynı kalıbı veya cümleyi yineliyor).
- Sebep: ince ayar verisi tek turlu "X nedir/kimdir?" tanımlarıdır (Vikipedi, Vikisözlük, TDK); gerçek diyalog verisi yok.
- Ön eğitim verisi ağırlıkla ansiklopedik/haber metni; konuşma dili az.

## Kapsam içi
1. Konuşma ölçüsü (Kaan-Konuşma-Test): tekrar/döngü, çeşitlilik, bağlama uygunluk, kişilik tutarlılığı, çok tur.
2. Tekrarı kıran çözümleme (decoding) önlemleri.
3. Diyalog verisi hattı (kaynak, lisans, doğrulama) ve kişilik tanımı.
4. Niyet yönlendirme: sohbet ↔ bilgi (RAG) ↔ güncel bilgi (sabit uyarı).
5. Ön eğitim derlemesi v3 (konuşma ağırlıklı) + tokenizer v2.
6. ~300M model (v0.4), ön eğitim → sohbet SFT → RAG SFT → ölçüm → beta devri.

## Kapsam dışı
Kod/analiz/matematik yeteneği, çok modlu, araç kullanımı, 1B+ ölçek, V4.0 hedefleri (ayrı yol haritası, sonra).

## Kısıtlar
Ücretsiz hesaplama (Kaggle kotası, Modal kredisi); Kaggle şartlarına uyum (kişi başına tek hesap, anahtar paylaşımı yok);
**Claude/Gemini gibi ticari asistan çıktılarıyla eğitim yok** (kullanım şartları); yalnızca lisansı belgelenmiş veri;
sunucu CPU'lu (i5-6500, 7.7 GB RAM); tüm kullanıcıya dönük metin Türkçe.

## Başarı ölçütleri (v0.4; ilk ölçümden sonra kalibre edilir)
- Cevapların döngü oranı ≤ %2; ortalama tekrar eden 3-gram oranı ≤ %5; distinct-2 ≥ 0.80.
- 20 sohbet senaryosunda (kör, 5 puan) doğallık ≥ 3.5/5; "konuya uygun" ≥ %75.
- Kimlik/kişilik sorularında tutarlılık %100 (20 soru).
- 3 turlu 20 senaryoda bağlam tutarlılığı ≥ %70.
- Bilgi soruları RAG ile kaynaklı kalır (v0.3 seviyesinden gerilemez: Kaan-Test tanım doğruluğu ≥ v0.3).
