# Ders 07 — Ücretsiz Bulut GPU'larda Eğitim

Bu sunucuda GPU yok; Kaan-küçük (110M) CPU'da aylar sürer. Aynı kod `cuda` varsa onu
**otomatik** kullanır ve GPU'da karışık hassasiyetle (fp16/bf16) çalışır.

## Ücretsiz seçenekler
> Limitler sık değişir; kullanmadan önce sağlayıcının güncel sayfasından kontrol edin.

| Sağlayıcı | Ne verir | Uygun iş |
|---|---|---|
| **Kaggle Notebooks** | Haftada ~30 saat GPU (T4×2 veya P100), ayrıca TPU; oturum başı ~9–12 saat; ücretsiz veri seti barındırma | **Ana tercih:** Kaan-küçük ön eğitimi |
| **Google Colab (ücretsiz)** | T4, kotası belirsiz, oturum kesilebilir | Kısa denemeler, ince ayar |
| **AWS SageMaker Studio Lab** | Kredi kartı yok; günlük sınırlı T4 oturumları, kalıcı depolama | Düzenli kısa eğitimler |
| **Lightning AI** | Aylık ücretsiz kredi / GPU saati | Ek kapasite |
| **Modal** | Aylık ücretsiz kredi, koddan GPU işi başlatma | Otomasyon |
| **Google TPU Research Cloud** | Başvuruyla ücretsiz TPU (araştırma) | İleri aşama, büyük model |
| **TÜBİTAK ULAKBİM TRUBA** | Türkiye'deki akademisyen/araştırmacılara ücretsiz HPC ve GPU | Yerli ve milli; üniversite bağlantısı gerekir |
| **Hugging Face Hub** | Model/veri barındırma (eğitim GPU'su değil) | Sunucu ↔ bulut arasında köprü |

## İş akışı (Kaggle örneği)
```
Sunucu (CPU)                         Kaggle (GPU)
─────────────                        ────────────
tokenizer-egit
veri-hazirla  ──► egitim.bin, dogrulama.bin, tokenizer.model, kaynak kod
                  Kaggle Dataset olarak yükle ─────►  defteri çalıştır (egit)
                                                     son.pt / en_iyi.pt üret
workspaces/kaan-kucuk/ ◄── checkpoint'i indir ◄────  Output olarak kaydet
uret / ince-ayar / sohbet
```
Ağır **veri hazırlığı** CPU'da yapılabilir (GPU gerektirmez); yalnızca eğitim buluta gider.

### Adımlar
1. Kaggle hesabı açın, telefon doğrulaması yapın (GPU için gerekli).
2. API anahtarını alın; `/srv/secrets/kaan/.env` içine yazın (`.env.ornek`'e bakın).
3. Sunucuda bir paket hazırlayın:
   ```bash
   cd /srv/apps/kaan
   mkdir -p tmp/kaggle && cp -r source/cekirdek source/kaan_cli.py tmp/kaggle/
   cp data/islenmis/*.bin data/islenmis/bilgi.json data/tokenizer/tokenizer.model tmp/kaggle/
   ```
   Bunu Kaggle'da "New Dataset" olarak yükleyin (web arayüzü veya `kaggle datasets create`).
4. `source/bulut/kaggle_egitim.ipynb` defterini Kaggle'a yükleyin, veri setini ekleyin,
   **GPU T4** seçin, çalıştırın.
5. Oturum biterse: önceki çıktıdaki `son.pt`'yi tekrar girdi olarak ekleyip devam edin.
6. Bitince `en_iyi.pt`'yi indirip sunucuda `workspaces/kaan-kucuk/` içine koyun.

## İpuçları
- T4 bf16 desteklemez → kod otomatik fp16 + GradScaler kullanır.
- Bellek hatası (`CUDA out of memory`): `toplu_boyut` yarıya, `birikim_adimi` ikiye katla.
- `kayit_araligi`'nı kısa tutun; ücretsiz oturumlar uyarısız kapanabilir.
- Kaggle'ın iki T4'ünden yalnızca biri kullanılır (çoklu GPU — DDP — ileri bir konu).
