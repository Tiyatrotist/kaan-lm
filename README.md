# Kaan

Türkçe için, sıfırdan Türkçe metinle eğitilmiş küçük bir dil modeli. Kendi bilgisayarında çalışır.

> Belki en zeki değiliz ama Türkçeyiz: az kelimeyle çok şey anlatırız.

Kaan, Alfabe model ailesinin ilk üyesidir. Bu depo; modelin kodunu, eğitim hattını, sohbet sunucusunu ve yerel bir sohbet sayfasını içerir.

**Durum (2026-12-14):** Proje donduruldu ve açık kaynak olarak paylaşıldı. Yeni özellik eklenmiyor, ileride yavaş bir araştırma projesi olarak sürebilir.

## 5 dakikada çalıştır
1. Python 3.10+ ve bu depo.
2. `pip install -r requirements.txt`
3. Modeli indir: `hf download Tiyatrotist/kaan-kucuk --local-dir releases/guncel` (bkz. [modeller/INDIR.md](modeller/INDIR.md)).
4. `python baslat.py`

Tarayıcı açılır: http://127.0.0.1:8751. GPU gerekmez. Küçük model CPU'da birkaç saniyede cevap verir.

## Depoda ne var
| Yol | Ne |
|---|---|
| `source/cekirdek/` | Model (GPT: RoPE + SwiGLU + RMSNorm), tokenizer, eğitim, üretim |
| `source/dersler/` | Her adımın mantığı: tokenizer, veri, transformer, eğitim, ince ayar, bulut GPU |
| `source/hatlar/`, `source/bulut/` | Eğitim betikleri, Kaggle ücretsiz GPU ile eğitim |
| `source/rag/`, `source/degerlendirme/` | Kaynaklı cevap (RAG) ve değerlendirme araçları |
| `products/api/kaan_api.py` | Sohbet sunucusu (`/v1/sohbet`, `/docs`) |
| `yerel/` | Yerel sohbet sayfası |
| `modeller/` | Model kartları ve indirme notları |
| `docs/cikarilan-dersler/` | Projede yapılan hatalar ve çıkarılan dersler |
| `uygulama/` | Web arayüzü, Android uygulaması ve kullanıcı kapısı (kişisel veriden arındırılmış) |

## Eğitim
`source/README.md` komutları adım adım anlatır (`./source/kaan.sh --help`). Veri setleri depoda yok. Kendi Türkçe metninle eğitebilirsin.

## Not
Kaan küçük bir modeldir ve yanılabilir. Önemli bilgileri başka bir kaynaktan doğrula.

## Lisans
Kod: MIT ([LICENSE](LICENSE)). Model ağırlıklarının eğitim verisi kaynakları model kartlarında yazılıdır; kullanmadan önce oku.
