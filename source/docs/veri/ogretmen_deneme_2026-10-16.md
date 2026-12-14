# Öğretmen model denemesi (Görev 6 Step 3) — 2026-10-16

Kaggle 2×T4, transformers 5.19, bitsandbytes 4-bit (nf4), tek tek üretim (toplu değil). İstem: `source/veri/ogretmen.py` (onaylı kişilik).
Görevler: A = 20 Konuşma-Test senaryosuna Kaan olarak cevap; B = 10 kategoride tam diyalog üretimi. Ham çıktılar `workspaces/ogretmen-deneme/`.

| Model (Apache-2.0) | Hız (tok/sn, tekil) | A: döngü / distinct-2 / emoji / kimlik | B: denetimi geçen | Okuyarak (Claude) |
|---|---|---|---|---|
| Qwen3.5-4B | 8.0 | 0 / 0.92 / 0 / 2/2 | 9/10 | **zayıf**: "patlıcam"→patlıcan+diyetisyen, "Bugar Dere", "internete bağlı olduğum için" (kurala aykırı), "siz" |
| Qwen3.5-9B | 9.3 | 0 / 0.89 / 0 / 2/2 | 10/10 | orta: aynı yanlış anlama, dilbilgisi hataları ("seni nasıl yardımcı olabilirim"), karanlık espri |
| **Gemma-4-12B-it** | 6.0 | 0 / 0.92 / 0 / 2/2 | 9/10 | **en iyi**: argoyu doğru anlıyor, doğal Türkçe, kimlik tam; bir yerde "nein" sızıntısı, yer yer asistan kalıbı ("nasıl yardımcı olabilirim") |
| Gemma-4-E4B-it | — | — | — | çalışmadı: aynı GPU'daki önceki model belleği boşaltmadı (betik hatası; telefon modeli, düşük öncelik) |

**Öneri:** öğretmen = Gemma-4-12B-it (kullanıcının kör puanı ≥ 3/5 ise). **Hız engeli:** tekil 6 tok/sn ile 40 bin diyalog (~10M token)
~230 GPU saati → imkânsız. Sonraki adım: toplu (batch) üretim / vLLM ile verim ölçümü; hedef ≥ 150 tok/sn. Gerekirse hedef 40 bin yerine
~10 bin yüksek kaliteli diyaloğa indirilir (insan diyaloglarıyla birlikte 110M/300M model için yeterli olabilir — ölçülecek).
Üretimde ek süzgeç: "nasıl yardımcı olabilirim" gibi asistan kalıplarının sıklığı sınırlanır; yabancı sözcük sızıntısı denetimi eklenir.
Kör puanlama: `data/degerlendirme/ogretmen_kor_puanlama.csv` (30 diyalog, model adı gizli; anahtar `workspaces/ogretmen-deneme/kor_anahtar.json`).

## Kör puanlama sonucu (kullanıcı, 2026-10-16; 30 diyalog, model adı gizli)
| Model | Ortalama | ≥ 4 alan |
|---|---|---|
| **Gemma-4-12B-it** | **4.30** | 10/10 |
| Qwen3.5-9B | 3.00 | 4/10 |
| Qwen3.5-4B | 2.95 | 1/10 |

**Karar: öğretmen model Gemma-4-12B-it** (kapı ≥ 3/5 geçildi). Görülen kusur: bir çıktının başında düşünme izi `thought` sızmış (no 24) →
üretimde baştaki "thought"/"<think>" satırları atılır; asistan kalıbı ("nasıl yardımcı olabilirim") ve yabancı sözcük ("nein") denetimi eklenecek.

## İkinci deneme (2026-10-16): toplu üretim hızı + telefon boyu modeller
**Hız (Gemma-4-12B, bnb 4-bit, tek T4, 300 token sınırı):** batch 8 → 23.6 tok/sn (≈714 diyalog/saat, 10.3 GB);
**batch 16 → 37.5 tok/sn (≈1008 diyalog/saat, 12.3 GB)**; batch 32 → bellek yetmedi. 2×T4 ≈ 2.000 diyalog/saat →
10 bin diyalog ≈ 10 GPU saati, 40 bin ≈ 40 GPU saati. Toplu üretim kaliteyi bozmadı (16/16 denetimden geçti).
**E4B / E2B (tekil 7.8 / 10.2 tok/sn):** otomatik ölçüler temiz (döngü 0, emoji 0, kimlik 2/2; B: 10/10 ve 9/10).
Okuyarak: **E4B** kısa, sıcak, kimliği tam — bazı cevaplarda 12B'den daha az asistan kalıbı; **E2B** doğru ama kuru/kısa.
Telefon/tablet (6 GB RAM): E2B rahat, E4B sınırda (Android 2–3 GB kullanır). Kör puan 2: `data/degerlendirme/ogretmen_kor_puanlama_2.csv`.

## Kör puan 2 (kullanıcı, 2026-10-16)
| Model | Ortalama | ≥ 4 |
|---|---|---|
| Gemma-4-12B (toplu, batch 16) | **4.05** | 8/10 |
| Gemma-4-E4B | **3.95** | 8/10 |
| Gemma-4-E2B | 3.45 | 6/10 |
**Karar:** üretim Kaggle'da Gemma-4-12B toplu (batch 16; toplu üretim kaliteyi korudu: 4.30 → 4.05, fark küçük). Telefon/tablet (6 GB):
E2B eşiğin (3.5) altında, E4B kaliteli ama 6 GB'ta sınırda → şimdilik ertelendi; ilk veri partisinden sonra gerekirse E4B ile cihaz denemesi.
**Üretim 1 başladı (2026-10-16 08:30):** Kaggle `kaan-diyalog-uretim-1`, 2×T4, 330 dk, 14.000 istem (ağırlıklı kategori × 120 konu × 9 üslup ×
4/6/8 satır; `veri.ogretmen.uretim_istemleri(14000, tohum=2026)`); beklenen ≈ 10 bin ham diyalog → `python -m veri.sentetik` ile süzülür.

## Pilot (2. hesap, 2026-10-16) ve süzgeç ayarı
656 ham diyalog (25 dk). İlk süzgeç %96 geçirdi ama okununca: (1) Kaan satırlarında **sistemli ek bozulması** ("kahvein", "zihniin",
"gelecektein", "olmasıın"; ilk denemedeki "nein" de aynı) — öğretmenin 4-bit hâlinin kusuru olabilir; (2) gereksiz "uzmana danış";
(3) "anlıyorum" kalıbı ~%10. Çözüm `veri/yazim.py`: web+Tatoeba+CV+Vikipedi sıklık sözlüğü (1,15 M biçim, ≥3) + kök/ek sonu
çözümlemesi + bozulma kalıbı; `veri/sentetik.py`: gereksiz_uzman kuralı. Sonuç: %85 kabul (yazım 49, gereksiz uzman 24); kimlik
kategorisi korunuyor (40). Kalan yanlış ret: nadir ama doğru biçimler ("duygulandırabiliyor") — sentetik veri bol, kabul edildi.
Uzun üretim 2: 2. hesap `kaan-diyalog-uretim-2` (tohum 2027, 13 bin istem, 330 dk).
