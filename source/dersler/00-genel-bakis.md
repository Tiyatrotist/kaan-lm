# Ders 00 — Genel Bakış ve Yol Haritası

## Ne yapıyoruz?
Sıfırdan, tamamen Türkçe bir **dil modeli** (LLM) ailesi kuruyoruz. İlk üyemiz **Kaan**.
Bir dil modelinin yaptığı tek şey şudur:

> Bir metin parçasına bakıp **bir sonraki parçanın ne olacağını tahmin etmek.**

"Türkiye'nin başkenti" → model "Ankara" der. Bunu milyarlarca kez, farklı metinlerde
yaparak dilbilgisini, bilgiyi ve bir miktar akıl yürütmeyi *dolaylı yoldan* öğrenir.

## Boru hattı (pipeline)

```
 data/ham/*.txt, *.jsonl        (1) SİZ toplarsınız
        │  metin.py: temizle
        ▼
 tokenizer-egit ──► data/tokenizer/tokenizer.model     Ders 01
        │
 veri-hazirla   ──► data/islenmis/egitim.bin            Ders 02
        │
 egit           ──► workspaces/kaan-mini/en_iyi.pt      Ders 03-04  (ÖN EĞİTİM)
        │
 uret           ──► "Ankara ..." metni devam ettirir   Ders 05
        │
 data/sohbet/*.jsonl            (2) SİZ yazarsınız
        │
 ince-ayar      ──► workspaces/kaan-mini-sohbet/       Ders 06     (SOHBET)
        │
 sohbet         ──► Siz: ... / Kaan: ...
```

## Klasörler (`/srv/apps/kaan/`)
| Klasör | İçerik |
|---|---|
| `source/` | Kod (git deposu). `cekirdek/` tüm modellerin ortak paketi |
| `config/` | YAML ayarlar: `kaan-mini.yaml` (CPU), `kaan-kucuk.yaml` (GPU), `kaan-mini-sohbet.yaml` |
| `data/` | `ham/`, `islenmis/`, `tokenizer/`, `sohbet/` |
| `workspaces/` | Deney çıktıları: `son.pt` (devam için), `en_iyi.pt`, `metrikler.jsonl` |
| `logs/` | Her komutun günlüğü |
| `releases/` | Yayınlanmaya hazır sürümler (Ders 08) |
| `runtime/venv` | Python ortamı |
| `/srv/secrets/kaan/` | Token'lar (HF, Kaggle) — git dışı |

## Çok-model (şirket) yapısı
`cekirdek` paketi modelden bağımsızdır. İkinci bir model kurmak için:
1. `/srv/apps/model2/` klasörünü aynı şablonla açın.
2. Ayar dosyasında `model_adi: model2` ve farklı boyut/veri.
3. İsterseniz aynı tokenizer'ı paylaşın (`tokenizer_klasor: /srv/apps/kaan/data/tokenizer`).
Şirket adı belli olunca `cekirdek` kendi klasörüne taşınır.

## Gerçekçi beklenti
| Model | Parametre | Nerede | Ne bekleriz |
|---|---|---|---|
| Kaan-mini | ~15M | Bu sunucu (CPU, ~600 token/sn) | Türkçe *gibi* cümleler, ek uyumu, ama bilgi zayıf |
| Kaan-küçük | ~110M | Kaggle/Colab GPU | GPT-2 düzeyi akıcılık; basit sohbet (ince ayarla) |

Mottomuz için not: Türkçe eklemeli bir dil olduğundan iyi bir Türkçe tokenizer, aynı
anlamı **daha az tokenla** taşır → aynı bağlam penceresine daha çok anlam sığar.

## İlk komutlar
```bash
cd /srv/apps/kaan
./source/kaan.sh --help
./source/kaan.sh bilgi
```

## Alıştırma
1. `config/kaan-mini.yaml` dosyasını açın; her satırın yorumunu okuyun.
2. `gizli_boyut` değerini 384 yapıp `bilgi` komutunu çalıştırın. Parametre sayısı nasıl değişti? Geri alın.
