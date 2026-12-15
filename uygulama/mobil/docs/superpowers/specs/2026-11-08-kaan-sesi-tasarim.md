# Kaan'ın kendi sesi — tasarım (2026-11-08, ONAYLANDI 2026-11-08)

## Kararlar (kurucu, 2026-11-08)
| Konu | Karar |
|---|---|
| Ses kaynağı | kurucu'nın kendi kayıtları (veli izni alındı; yazılı kaydı saklanır) |
| Ton | Genç erkek, sıcak; **C-orta** seçildi (2026-11-08): perde ortancası 150→124 Hz, formant 0.94 (`source/ses/ton.py`) |
| Çalışma yeri | Telefonun içinde, çevrimdışı; sunucu değişikliği YOK. **2026-11-08:** sitenin içinde, tarayıcıda cihaz üstünde (WASM) — 7. adım |
| Klon değil, harman (kurucu, 2026-11-09) | Ses kurucu'nın birebir klonu olmayacak. kurucu'nın ~6 dk kaydı (C-orta tonunda) 39. konuşmacı olarak CV ön eğitimine katılır, konuşmacılar dengeli örneklenir. Sonra konuşmacı gömmeleri karıştırılır: kurucu + birkaç CV sesi. Hiçbir tek CV katılımcısına benzemeyecek. Oran kulak testiyle seçilir. Ayrı ince ayar yok; 1.500 cümlelik kayıt gerekmiyor. |
| Köken beyanı | "Sıfırdan" ancak gerçekten sıfırdansa denir; başkasının ağırlığı kullanılmaz |

## Lisans taraması (2026-11-08)
- Piper Türkçe sesleri (dfki, fahrettin, fettah): hepsi İngilizce **lessac**'tan ince ayar. Lessac = Blizzard 2013
  **araştırma lisansı** (ticari kullanım yok). dfki verisi ayrıca **CC-BY-NC-SA**. → ELENDİ.
- MMS-TTS Türkçe (CC-BY-NC), XTTS (CPML), F5-TTS ağırlıkları (NC) → ticari değil, ELENDİ.
- Kalan temiz yol: **gerçekten sıfırdan**. Ön eğitim Common Voice Türkçe ses (CC0, 134+ saat, 3,0 GB, çok konuşmacı),
  sonra kurucu'nın sesiyle ince ayar. Ağırlıkların hepsi bizim; "sıfırdan eğittik" doğru bir cümle olur.

## Teknik yol
- **Model:** VITS (Piper biçimi, ~20–60 MB ONNX). Girdi **harf** (Türkçe yazıldığı gibi okunur) → GPL'li espeak-ng yok.
  Sayı/kısaltma okutma için küçük bir JS metin düzenleyici (sitede, testli; eskiden Kotlin `:mantik` düşünülmüştü).
- **Eğitim kodu:** MIT sürümlü Piper eğitim kodu (rhasspy/piper arşivi) ya da Coqui TTS (MPL-2.0) VITS; GPL'li piper1-gpl değil.
- **Çalıştırıcı:** tarayıcıda sherpa-onnx WASM (Apache-2.0) ya da onnxruntime-web (MIT); VITS ONNX'i doğrudan çalıştırır.
- **Eğitim yeri (kurucu, 2026-11-08):** HEPSİ kurucu'nın laptopunda (RTX 4060 8 GB, 32 GB RAM): ön eğitim + ince ayar. Ses kaydı makineden çıkmaz; Kaggle kotası v0.4'e kalır.

## Adımlar
1. **Common Voice Türkçe sesi (kurucu + veli):** Mozilla Data Collective'de hesap ve şart kabulü; indirme bağlantısı.
   Ben: temiz konuşmacı/kayıt süzgeci (gürültü, kırpılma, süre, metin eşleşmesi).
2. **Kayıt metni (ben):** CC0 `sentence-collector.txt` (47.780 cümle) + Tatoeba'dan ~1.500 cümle; tüm Türkçe sesleri,
   soru/ünlem tonlamasını kapsasın.
3. **Kayıt aracı (Sonnet ajanı):** basit sayfa: cümle görünür, kaydet/dinle/yeniden/ileri; 22.05 kHz+ WAV.
4. **Kayıt (kurucu):** sessiz oda, hep aynı mikrofon, 1–2 saat, 30 dakikalık oturumlar.
5. **Ses işleme (ben):** perde/tını kaydırma örnekleri → kurucu seçer → tüm kayıtlara uygulanır (eğitimden önce).
6. **Eğitim:** CV ön eğitim → kurucu ince ayarı → kulak testi + yanlış okunan kelime listesi.
7. **Sitede çalıştırma (kurucu, 2026-11-08: "Ses sitenin içinde çalışsın"):** model Kotlin uygulamasında DEĞİL, sitede,
   telefonun tarayıcısında cihaz üstünde WebAssembly ile çalışır (sherpa-onnx WASM ya da onnxruntime-web). Uygulama artık
   siteyi açan ince kabuk (`products/mobil-kabuk`, plan `products/arayuz/MOBIL_PLANI.md`), yani ses uygulama + site + iPhone'da
   aynı. İlk açılışta bir kez indirilir, önbelleğe alınır. Ben: ONNX'i int8'e küçültürüm (121 MB fp32 → hedef ~30–40 MB) ve
   girdi biçimini (harf kümesi, 22.050 Hz, Türkçe küçük harf kuralı, sayı/kısaltma kuralları) `source/ses/egitim/MODEL_ARAYUZU.md`'ye
   yazarım. Site entegrasyonu ve JS metin düzenleyici: tasarım sohbeti ("Kaan arayüzü tasarımı").
8. **Lisans sayfası:** sherpa-onnx / onnxruntime-web ve Common Voice (CC0) sitenin açık kaynak lisansları sayfasında anılır.
