# Kaan — Türkçe Dil Modeli

> Belki en zeki değiliz ama Türkçeyiz: az kelimeyle çok şey anlatırız.

Sıfırdan, tamamen Türkçe eğitilen dil modeli ailesinin (Kaan, Ceren...) ilk üyesi.
Altyapı hazır; **veri setleri ve eğitim sizde.** Her adımın mantığı `dersler/` içinde.

## Hızlı başlangıç
```bash
cd /srv/apps/kaan
./source/kaan.sh --help                 # tüm komutlar
./source/kaan.sh bilgi                  # model boyutu
# 1) data/ham/ içine Türkçe metin koyun (dersler/02-veri.md)
./source/kaan.sh tokenizer-egit
./source/kaan.sh tokenizer-incele "Gelemeyeceklermiş."
./source/kaan.sh veri-hazirla
nohup ./source/kaan.sh egit > logs/nohup.log 2>&1 &
./source/kaan.sh uret workspaces/kaan-mini/en_iyi.pt "Bir varmış bir yokmuş"
# 2) data/sohbet/ içine sohbet örnekleri yazın (dersler/06-ince-ayar.md)
./source/kaan.sh --ayar config/kaan-mini-sohbet.yaml ince-ayar --temel workspaces/kaan-mini/en_iyi.pt
./source/kaan.sh --ayar config/kaan-mini-sohbet.yaml sohbet workspaces/kaan-mini-sohbet/en_iyi.pt
```

## Dersler
| # | Konu | Kod |
|---|---|---|
| [00](dersler/00-genel-bakis.md) | Genel bakış, yol haritası | — |
| [01](dersler/01-tokenizer.md) | Türkçe tokenizer | `cekirdek/tokenizer.py` |
| [02](dersler/02-veri.md) | Veri toplama ve temizleme | `cekirdek/metin.py`, `veri.py` |
| [03](dersler/03-transformer.md) | Transformer mimarisi | `cekirdek/model.py` |
| [04](dersler/04-egitim.md) | Eğitim | `cekirdek/egitim.py` |
| [05](dersler/05-uretim.md) | Metin üretimi | `cekirdek/uretim.py` |
| [06](dersler/06-ince-ayar.md) | İnce ayar / sohbet | `cekirdek/ince_ayar.py` |
| [07](dersler/07-bulut-gpu.md) | Ücretsiz bulut GPU | `bulut/kaggle_egitim.ipynb` |
| [08](dersler/08-yayinlama.md) | Yayınlama, Ollama | — |

## Yapı
```
/srv/apps/kaan/
  source/      bu depo (cekirdek/, kaan_cli.py, dersler/, testler/, bulut/)
  config/      kaan-mini.yaml (CPU) · kaan-kucuk.yaml (GPU) · kaan-mini-sohbet.yaml
  data/        ham/ · islenmis/ · tokenizer/ · sohbet/
  workspaces/  deney çıktıları (son.pt, en_iyi.pt, metrikler.jsonl)
  logs/  releases/  products/  runtime/venv  tmp/
/srv/secrets/kaan/   .env (HF/Kaggle token) — git dışı
```

## Test
```bash
/srv/apps/kaan/runtime/venv/bin/python -m pytest -q /srv/apps/kaan/source/testler
```
