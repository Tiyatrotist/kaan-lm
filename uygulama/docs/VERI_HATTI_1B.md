# Kaan-1B veri hattı (2026-12-06)

Amaç: 1B ön eğitimi için **25 milyar token** temiz Türkçe metni hazırlamak. Bu ilk aşama; 1 trilyon toplama hedefi
`VERI_IHTIYACI.md` dosyasında.

## Kararlar
- **Kaynak:** FineWeb-2 Türkçe (30 dosya, ~135 GB, ODC-By). Tahminen ~60 milyar token. Dosyalar diske indirilmez,
  Hugging Face'ten parça parça (row group) okunur. Disk %93 dolu.
- **Süzgeçler:**
  - v3 derlemesinin temizleme kuralları (`derleme_v3.temizle`): menü, telif ve spam satırları; kısa ya da Türkçe olmayan belgeler.
  - Kişisel veri izi taşıyan belgeler atılır: e-posta, telefon, uzun sayılar.
  - Değerlendirme sorularıyla örtüşen belgeler atılır (8 kelimelik parçalar). Ölçüm setleri eğitime girmez.
  - Belleten ve TDK kullanılmaz.
- **Tokenizer:** Kaan'ın 48k tokenizer'ı (`data/tokenizer_v2`). Değişmedi; 1B modeli önce Türkçe ağırlıklı olacak.
  İngilizce ve kod eklenince tokenizer kararı yeniden konuşulur.
- **Çıktı:** 250 milyon tokenlık parçalar (uint16, ~500 MB) ve %1 doğrulama.
  Her parça Drive'a (`gdrive:kaan-yedek/veri/hat_1b/`) yüklenir, md5 tutunca yerelden silinir.
  Yerelde aynı anda en fazla ~1–2 GB tutulur.
- **Saklama yeri:** şimdilik Drive. Eğitim yeri netleşince (Modal, TRC ya da Kaggle) oraya taşınır.
  Hugging Face tokeni gelirse gizli HF veri seti daha iyi bir ara durak olur.
- **Sunucu:** iş `agir.sh` ile çalışır: en fazla 3 çekirdek ve 3 GB bellek, gece ve sıcakta dondurulur. Kullanıcılar etkilenmez.
- **Kaldığı yerden sürer:** `manifest.jsonl` hangi dosyanın hangi parçasında kalındığını tutar.

## Sonraki adımlar
1. HPLT 2.0 Türkçe: önce FineWeb-2'ye karşı tekrar eleme ölçülür; gerçekten yeni ne kadar metin var, ona bakılır.
2. Küçük, temiz kaynaklar (Vikipedi, Vikikaynak, kurucu'nın bulacakları) 2–4 kez tekrarla eklenir.
3. Kod ve matematik payı. Bu, tokenizer kararına bağlı.

## kurucu'nın getirdiği kaynaklar (2026-12-07, Drive Kaan-veri-gelen/baglantilar.txt)
| Veri seti | Ne | Lisans | Boyut | Karar |
|---|---|---|---|---|
| WhiteAngelss/Turkce-Duygu-Analizi-Dataset | Gerçek ürün/film yorumları + duygu etiketi | apache-2.0 | 490k satır, ~15M token | **Al.** Gündelik Türkçe; 1B "ek kaynaklar" parçasına girer. Etiketler ayrıca küçük bir duygu ölçüsü olur (eğitime girmeyen %5 ayrılır). |
| ytu-ce-cosmos/turkce-kitap | Kitap kapağı görseli + soru-cevap (başlık, yazar, tema) | yazılmamış | 108k satır, kısa | **1B'ye alma.** Metin çok kısa, cevaplar görsele bağlı; Ceren (görsel) için not. Cevapların nasıl üretildiği yazmıyor. |
| ayberkgezer/Hastalik-Semptonlari-Turkce | Hastalık → belirti listesi | mit | 602 satır | **Alma.** İngilizceden kötü çeviri ("bezeli cilt döküntüleri"); sağlık bilgisi yanlış öğretme riski, boyutu önemsiz. |
| ayberkgezer/Hastalik-Aciklama-Turkce | Hastalık açıklaması + öneri | mit | 270 satır | **Alma.** Aynı neden. |
| barevreni/turkce-okunus-sozlugu | Yabancı kelimelerin okunuşu | cc-by-4.0 | 165 satır | **Ses için sakla.** Ses donduruldu; açılınca TTS okunuş sözlüğüne. |
Not: 1B hedefi 25 milyar token; bu beşi toplam ~%0,1. Asıl fark FineWeb-2 (hat çalışıyor), BellaTurca ve HPLT'den gelir.
