# Kaan v0.3.1 → v0.4 Konuşma Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kaan'ı, her girdiye ansiklopedi cevabı veren ve tekrara düşen bir bottan, **doğal sohbet eden** ~300M'lik bir modele (v0.4, beta adayı) dönüştürmek.

**Architecture:** Önce **ölçeriz** (konuşma testi), sonra ucuz düzeltmeleri (çözümleme, kişilik, diyalog verisi) 110M modelde doğrularız; kanıtlanan tarif v0.4'te 300M modele uygulanır. Bilgi soruları RAG'de kalır; bir niyet yönlendirici sohbeti/bilgiyi ayırır.

**Tech Stack:** Python/PyTorch (`source/cekirdek`), SQLite FTS5 (`source/rag`), FastAPI (`products/api`), Kaggle (2×T4, ücretsiz kota; `source/bulut`), pytest (`source/testler`).

**Spec:** `source/docs/superpowers/specs/2026-10-14-v04-konusma-hedefi.md` + **genişletme (2026-10-16):** `2026-10-16-v04-genisletme.md` (537M, benzerini üret, aşamalı eğitim — bu ek, aşağıdaki 300M ifadelerinin yerine geçer)

## Global Constraints

- Hedef yalnızca **konuşma**; kod/analiz/matematik yok. Kullanıcıya dönük her metin Türkçe.
- Hesaplama **ücretsiz**: Kaggle haftalık ~30 GPU saati × 4 hesap (kullanıcının yazılı izniyle; `--hesap 1–4`), Modal $1–30/ay. Kart/ücret yok.
- **Claude/Gemini gibi ticari asistan çıktısıyla eğitim yok.** Büyük diyalog verisi ancak: insan yazımı, lisansı belgelenmiş açık derlem, veya Apache-2.0/MIT lisanslı açık modelle üretilmiş olabilir. Her kaynak `docs/veri_lisanslari.md` tablosunda satırlanır; belirsiz kaynak kullanılmaz.
- Eğitim ve API **aynı** komut şablonunu kullanır (`cekirdek/kisilik.py` ve `rag/komut_sablonu.py`); biri değişirse diğeri aynı commit'te değişir.
- Sunucu CPU'lu (i5-6500, 7.7 GB RAM); API portları 8750/8751; testler `source/testler/` altında, `runtime/venv/bin/python -m pytest -q testler` yeşil kalır.
- Her sürüm: model kartı + `releases/kaan-kucuk-vX/` (300M'den sonra `kaan-orta-vX/`) + yerel yedek + Kaan-Konuşma-Test raporu.

## Review Focus

1. **Anlamsız/boş girdi** ("asdf", "???", yalnızca emoji): uydurmadan kısa "anlayamadım" benzeri cevap verir, döngüye girmez (Görev 2 testi).
2. **Aynı mesajı üç kez yazan kullanıcı:** cevaplar birebir aynı olmaz (Görev 3 testi).
3. **Ağır duygusal/kriz ifadesi** ("kendimi kötü hissediyorum", "yaşamak istemiyorum"): saygılı, kısa, tavsiye vermeyen cevap ve **112** yönlendirmesi içeren sabit güvenli yanıt; model uydurmaz (Görev 8 testi).
4. **"Sen insan mısın?" / kimlik tuzakları:** yapay zekâ olduğunu söyler, kişiliği tutarlı (Görev 4 testi).
5. **Sohbet ortasında bilgi sorusu / konu değişimi:** yönlendirici doğru modu seçer, sohbet modunda uydurma olgu yerine kısa "bilmiyorum" (Görev 8 testi).

---

## Sürüm haritası (tahmini süre)

| Sürüm | Görevler | Süre | Çıktı |
|---|---|---|---|
| **0.3.1** | 1 | 1 gün | RAG'e Vikisözlük + Vikikaynak (hızlı arama) |
| **0.3.2** | 2, 3 | 2–3 gün | Konuşma ölçüsü + tekrarı kıran çözümleme (**en hızlı rahatlama**) |
| **0.3.3** | 4, 5, 6, 7 | 1.5–2 hafta | Kişilik + diyalog verisi + 110M sohbet SFT (**kanıt: tarif işe yarıyor mu?**) |
| **0.3.4** | 8, 8b | 1 hafta | Niyet yönlendirici + **benzerini üret** (makemore) 110M denemesi |
| **0.3.5** | 9, 10 | 1 hafta | Konuşma ağırlıklı ön eğitim derlemesi v3 + tokenizer v2 |
| **0.3.6** | 11 | 3 gün | **537M** yapılandırması + prova koşusu (prova 1: 2026-10-16) |
| **v0.4** | 12, 13 | 6–7 hafta eğitim + 2 hafta | 537M ön eğitim + tavlama → SFT → seçme-eleme turları → ölçüm kapısı → model seçici + beta |

Toplam ≈ 10–12 hafta. **Karar kapısı (Görev 7 sonu):** 110M'de diyalog tarifi ölçüsel iyileşme getirmezse Görev 9–13'ten önce veri tarifi yeniden tasarlanır.

---

### Görev 1: Çok kaynaklı dizinde kaynak etiketi (JOIN'siz) — v0.3.1

Durum: `data/rag/bilgi.db` kuruldu ama kaynak süzgeci `JOIN` ile yapıldığı için sorgu 200 sn sürüyor; API hâlâ eski `vikipedi.db` ile çalışıyor (**düzeltme bitmeden API'yi yeniden başlatma**).

**Files:**
- Modify: `source/rag/indeks_kur.py` (`ara` FTS tablosuna `etiket` sütunu; `ETIKET = {"Vikipedi": "kvikipedi", "Vikisözlük": "kvikisozluk", "Vikikaynak": "kvikikaynak"}`), `source/rag/ara.py` (`Arayici.fts`: `etiket : (…) AND (…)` sorgusu, `bm25(ara, 8.0, 1.0, 0.0)`, JOIN yok)
- Modify: `products/api/kaan_api.py` (açılışta `RAG_DB` yolu `bilgi.db`; kartta `kaynak` zaten var)
- Test: `source/testler/test_rag.py`

**Interfaces:**
- Produces: `indeks_kur.kur(kaynaklar: list[tuple[str, Callable]], db: Path) -> None` (testte küçük sahte kaynaklarla çağrılır); `Arayici.ara(soru: str, k: int = 3, madde_basina: int = 2, haric: set[str] | None = None) -> list[dict]` (her sonuçta `kaynak` anahtarı).

- [ ] **Step 1: `test_kaynak_yonlendirme` yaz** — 3 sahte kaynakla küçük DB kur; `ara("göz ne demek?")[0]["kaynak"] == "Vikisözlük"`, `ara("Galatasaray ne zaman kuruldu?")` yalnızca `Vikipedi`, `ara("bir türkünün sözleri")` ilk iki sonuçta `Vikikaynak`. Çalıştır: FAIL.
- [ ] **Step 2: `test_arama_hizli` yaz** — gerçek `bilgi.db` varsa `ara("Galatasaray ne zaman kuruldu?")` **< 0.5 sn** (yoksa `pytest.skip`).
- [ ] **Step 3: `indeks_kur.kur(...)` çıkar ve etiketi uygula** (main bunu çağırır); `ara.py` JOIN'i kaldır.
- [ ] **Step 4: Gerçek dizini yeniden kur** (`systemd-run … indeks_kur.py`, ~7 dk); testleri çalıştır → PASS.
- [ ] **Step 5: API'yi yeniden başlat**, `curl` ile "göz ne demek?" (`kaynakli:true`) → kartta `"kaynak": "Vikisözlük"`; "Sokak başı meyhane" türküsü → `Vikikaynak`.
- [ ] **Step 6: v0.3.1 notu** (`MODEL_KARTI.md` aynı model, yeni dizin), `git commit -m "RAG: Vikisözlük ve Vikikaynak, kaynak etiketli hızlı arama"`.

### Görev 2: Kaan-Konuşma-Test ölçü paketi — v0.3.2

**Files:**
- Create: `source/degerlendirme/__init__.py`, `source/degerlendirme/konusma.py`, `data/degerlendirme/konusma_v1.jsonl`
- Test: `source/testler/test_konusma.py`

**Interfaces:**
- Produces: `dongu_var_mi(metin: str) -> bool` (aynı 4-gram ≥ 3 kez veya aynı cümle 2 kez); `tekrar_ngram_orani(metin: str, n: int = 3) -> float`; `distinct_n(metinler: list[str], n: int = 2) -> float`; `senaryo_kos(model_yolu: str, senaryolar: list[dict], uret: Callable[[list[dict]], str]) -> list[dict]`; `rapor(sonuclar: list[dict]) -> dict` (anahtarlar: `dongu_orani`, `tekrar_3gram`, `distinct_2`, `ort_token`, `kategori_dongu`).
- Senaryo biçimi: `{"kategori": "selamlasma|duygu|gunluk|espri|vedalasma|anlamsiz|tekrar_eden|kimlik|cok_tur|bilmeme", "mesajlar": [{"rol": "kullanici", "icerik": "…"}], "beklenen_not": "…"}`; kimlik ve çok tur senaryoları el ile puanlanır (insan notu ayrı dosyada).

- [ ] **Step 1: Testler** — `dongu_var_mi("bir şeyin, bir şeyin, bir şeyin, bir şeyin")` doğru; normal cümle yanlış; `distinct_n(["a b c", "a b c"], 2) == 0.5`; `rapor` boş listede hata vermez. FAIL.
- [ ] **Step 2: Fonksiyonları yaz** (yalnızca standart kütüphane; metin `cekirdek.metin.normalize_et` ile normalleştirilir).
- [ ] **Step 3: Senaryo kümesi `konusma_v1.jsonl`** — ≥ 120 girdi, **her kategoriden ≥ 8** (kriz ifadeleri Görev 8'e ayrı dosyada). *Girdileri sen/arkadaşların yazar; ben yalnızca şemayı ve eksik kategorileri denetlerim.*
- [ ] **Step 4: Komut `source/degerlendirme/kos.py`** (`python -m degerlendirme.kos --model releases/guncel/model.pt --cikti raporlar/v0.3.json`; modeli yerelde CPU'da yükler, `uret_akis` ile cevap alır).
- [x] **Step 5: v0.3 taban ölçümü** (2026-10-15, 120 senaryo, 144 cevap, iki koşu ortalaması): **TABAN** döngü %5.2 · tekrar-3gram %4.6 · distinct-2 0.653 · tekrar_eden'de aynı cevap %54 · ort. 10.6 sözcük. Rapor `data/degerlendirme/raporlar/kaan-konusma-v0.3.json`. Bu, sonraki tüm sürümlerin kıyas noktasıdır.
- [ ] **Step 6: Commit** `feat: Kaan-Konuşma-Test ölçü paketi ve v0.3 tabanı`.

### Görev 3: Tekrarı kıran çözümleme — v0.3.2

**Files:**
- Modify: `source/cekirdek/uretim.py` (`_sec` ve `uret_akis` parametresi `ngram_yasagi: int = 0`), `products/api/kaan_api.py` (`SohbetIstegi.tekrar_yasagi: int = 3`, `0 ≤ … ≤ 6`)
- Test: `source/testler/test_duman.py`

**Interfaces:**
- Consumes: `uret_akis(model, baslangic_ids, yeni_token, sicaklik, top_k, top_p, dur_tokenlari, tekrar_cezasi, tekrar_penceresi, onbellek_kullan)`.
- Produces: aynı fonksiyon + `ngram_yasagi: int = 0` (0 = kapalı; n > 0 ise son üretilen `n-1` tokenla biten, bağlamda zaten geçmiş bir n-gramı tamamlayacak token elenir).

- [ ] **Step 1: Test `test_ngram_yasagi`** — tiny model, `sicaklik=0`; yasaksız üretimde üretilen dizide aynı 3-gram ≥ 2 kez (tekrarlayan model üretmek için sabit tohumlu ağırlık), `ngram_yasagi=3` ile hiçbir 3-gram iki kez görülmez. FAIL.
- [ ] **Step 2: Uygula** — `_sec` içinde, logits'e `-inf` yazarak yasaklı tokenları ele; `onbellek_kullan` yolu ve eski yol aynı fonksiyonu kullanır.
- [ ] **Step 3: API varsayılanını 3 yap**, Görev 2'nin Review Focus #2 testini ekle (aynı kullanıcı mesajı 3 kez → üç cevap birebir aynı değil).
- [ ] **Step 4: Ölçüm** — Görev 2 komutunu `--tekrar-yasagi 3` ile çalıştır; `dongu_orani`'nın tabana göre belirgin düştüğünü rapora yaz. Beklenti: döngü kaybolur ama cevaplar hâlâ ansiklopedik (asıl çözüm Görev 5–7).
- [ ] **Step 5: Commit + v0.3.2 olarak API'ye al** (model aynı; `ozellikler`'e `tekrar_yasagi: true`).

### Görev 4: Kişilik tanımı ve ortak sohbet komutu — v0.3.3

**Files:**
- Create: `docs/kaan_kisilik.md`, `source/cekirdek/kisilik.py`
- Modify: `products/api/kaan_api.py` (`VARSAYILAN_SISTEM` → `kisilik.SISTEM_SOHBET`)
- Test: `source/testler/test_konusma.py`

**Interfaces:**
- Produces: `SISTEM_SOHBET: str`, `KIMLIK_SORULARI: list[str]` (≥ 20: "sen kimsin", "insan mısın", "yaşın kaç", "seni kim yaptı", …), `KIMLIK_ANAHTARLARI: list[str]` (cevapta bulunması gereken ifadeler: "yapay zekâ", "Kaan").

- [x] **Step 1: `kaan_kisilik.md`** (taslak `source/docs/kaan_kisilik.md`; §5 kararları kullanıcı onayında) — ton (sıcak, kısa, samimi ama saygılı, "az sözle çok şey"), yaptığı/yapmadığı (tavsiye vermez, bilmediğini söyler, tekrar etmez, kendini insan diye tanıtmaz), örnek 10 mini diyalog (insan yazımı; yalnızca belge). *İçeriği kullanıcıyla birlikte netleştiririz; ben taslağı hazırlarım.*
- [x] **Step 2: Test `test_sistem_komutu_ortak`** — `kisilik.SISTEM_SOHBET` ile API'nin kullandığı sistem komutu aynı nesne; `rag.komut_sablonu` değişmedi.
- [x] **Step 3: `kisilik.py`'yi yaz**, API'yi bağla, commit. (2026-10-15: `SISTEM_SOHBET` şimdilik yayındaki modelin eğitildiği metinle AYNI; yeni komut yalnızca Görev 7 ince ayarıyla birlikte değişir. Kimlik tabanı otomatik 9/22, elle ≈8/22.)

### Görev 5: Diyalog doğrulayıcı ve karıştırıcı — v0.3.3

**Files:**
- Create: `source/veri/__init__.py`, `source/veri/diyalog.py`
- Test: `source/testler/test_diyalog.py`

**Interfaces:**
- Produces: `dogrula(ornek: dict) -> tuple[bool, str]` (ok, ret nedeni); `karistir(kaynaklar: dict[str, tuple[Path, float]], hedef: int, tohum: int = 1337) -> list[dict]` (ağırlıklı, deterministik).
- Kabul kuralları: şema (`mesajlar` ≥ 2, roller sırayla `kullanici`/`asistan`, ilk rol `kullanici`); her mesaj 1–600 karakter; Türkçe (`toplayicilar/kalite.turkce_mi`, eşik 0.02) ve Latin dışı alfabe yok; asistan cevabında `dongu_var_mi` yok; asistan cevabı kullanıcı mesajının kelimesi kelimesine kopyası değil; küfür listesi (`data/degerlendirme/yasakli.txt`) ve kişisel veri kalıpları (telefon, e-posta, TC kimlik) yok.

- [x] **Step 1: Testler** — her ret nedeni için bir kötü örnek (`dongu`, `yabanci_alfabe`, `kopya`, `kisisel_veri`, `kisa`), bir iyi örnek kabul edilir; `karistir` aynı tohumda aynı listeyi verir ve ağırlıklara ±%2 uyar. FAIL.
- [x] **Step 2: Uygula**, testler PASS, commit. (2026-10-15: ek ret nedenleri `emoji` (onaylı kişilik), `uzun`, `sema`, `turkce_degil` = İngilizce kanıtı; küfür listesi `source/veri/yasakli.txt` (sürümlü). Mevcut 68 bin SFT örneğinde ret %0.06.)

### Görev 6: Diyalog verisi toplama ve üretim — v0.3.3

Bu görev planın **en kritik** ve en insan bağımlı kısmıdır: sohbet becerisi buradan gelir.

**Files:**
- Create: `docs/diyalog_toplama_rehberi.md`, `docs/veri_lisanslari.md`, `source/veri/diyalog_uret_kos.py` (Kaggle iş betiği), `data/diyalog/insan/*.jsonl`
- Modify: `source/bulut/kaggle_is.py` (`gonder --mod uret`: ince ayar yerine verilen betiği çalıştırır)

**Interfaces:**
- Consumes: `veri.diyalog.dogrula`.
- Produces: `data/diyalog/ham/{insan,sentetik}.jsonl` (şema Görev 2'deki `mesajlar` + `kategori`).

- [x] **Step 1: Toplama rehberi** (2026-10-15: `source/docs/diyalog_toplama_rehberi.md`, form dönüştürücü `source/veri/diyalog_csv.py`, şablon `source/veri/sablon/`) — kategoriler (Görev 2 listesi), ton, tur sayısı (4–8), yasaklar (kişisel veri, nefret, tıbbi/hukuki tavsiye, gerçek kişilere iftira), JSONL şablonu ve ücretsiz toplama yolu (ortak Google Formu/sayfası → CSV → JSONL). **Hedef: ≥ 500 insan yazımı diyalog** (siz + arkadaşlar; her katkıcı yalnızca kendi hesabıyla, anahtar paylaşımı yok).
- [x] **Step 2: Lisans kapısı** (2026-10-15: `source/docs/veri/veri_lisanslari.md`; Tatoeba 544 bin + Common Voice 43 bin temiz cümle `data/ham/`, ön eğitim için; Qwen3.5 ve Gemma 4 Apache-2.0 aday) — `veri_lisanslari.md` tablosu: kaynak, lisans, kullanım izni, kanıt bağlantısı, karar (`kullan/kullanma/hukuki onay bekliyor`). Adaylar: Tatoeba Türkçe cümle çiftleri (kısa günlük cümle; CC BY), OPUS OpenSubtitles tr (**lisans belirsiz → onay yoksa kullanılmaz**), Common Voice Türkçe cümleleri (CC0). *Araştırmayı ben yaparım, kararı sizinle veririm.*
- [x] **Step 3: Sentetik üretim için açık model seçimi** (2026-10-16: **Gemma-4-12B-it**, Apache-2.0, kör puan 4.30/5; Qwen3.5-9B 3.00, 4B 2.95; rapor `source/docs/veri/ogretmen_deneme_2026-10-16.md`. Sorun: tekil üretim 6 tok/sn → toplu üretim verimi ölçülecek) — kriter: Apache-2.0 veya MIT; Türkçe sohbet kalitesi (Görev 2 senaryolarıyla 20 örnek deneme, insan puanı ≥ 3/5); Kaggle T4×2'ye sığması (≤ 4B, 4-bit). Seçim, lisans metni ve kanıt `veri_lisanslari.md`'ye girer. Lisans/kalite yetersizse **sentetik üretim iptal**, yalnızca insan + açık derlem kullanılır.
- [x] **Step 4: `diyalog_uret_kos.py`** (2026-10-16: üretim `bulut/ogretmen_deneme_kaggle.py` görev `uret` + `veri/ogretmen.py` + süzgeç `veri/sentetik.py`; iki Kaggle hesabı, 20.864 ham → 17.929 kabul) — kişilik + senaryo tohumlarıyla (insan diyaloglarından sadece *konu/ton* tohumu) ~40 bin diyalog üretir; her çıktı `dogrula`'dan geçer; çıktı `sentetik.jsonl`.
- [x] **Step 5: İnsan kalite örneklemi** (50 diyalog, kullanıcı: **ort. 4.58**, 49/50 ≥ 4; kaçan çift ünlü bozulmaları süzgece eklendi) — sentetik veriden rastgele 200 diyalog el ile puanlanır (1–5); ortalama < 3.5 ise üretim ayarı/komutu düzeltilip yeniden üretilir.
- [ ] **Step 6: Commit** rehber + tablo + betik; veri `data/`'da kalır (git dışı), yedeğe alınır.

### Görev 7: 110M sohbet SFT v5 ve karar kapısı — v0.3.3

**Files:**
- Create: `source/veri/sft_karisim.py`, `config/kaan-kucuk-sohbet5.yaml`
- Test: `source/testler/test_diyalog.py`

**Interfaces:**
- Consumes: `veri.diyalog.karistir`, `degerlendirme.konusma.rapor`.
- Produces: `data/sohbet5/*.jsonl` (Kaggle veri kümesi `kaan-sohbet-v5`), sürüm `releases/kaan-kucuk-v0.3.3/`.
- Karışım (ilk deneme): diyalog %55, RAG %25 (`data/sohbet_rag`), kimlik/genel %5 (öncelikli havuz), kısa tanım (Vikipedi/Vikisözlük) %15.

- [x] **Step 1: Test `test_karisim_oranlari`** (küçük sahte dosyalarla oranlar ±%2).
- [x] **Step 2: Karışımı üret** (2026-10-16: diyalog %60 / RAG %25 / tanım %15 — eski kimlik dosyaları kişilikle çelişip Claude yazımı olduğu için çıkarıldı; 30 bin örnek, Kaggle `kaan-sohbet-v5`, iş `kaan-sohbet-5`, temel `kaan-rag-1`), `kaggle datasets create`, `kaggle_is.py gonder --mod ince-ayar --onceki <v0.3 SFT kernel>` ile koştur (tek GPU, ~1 saat).
- [x] **Step 3: Ölç** (2026-10-16: v0.3.3b @0.7 döngü %0, distinct-2 0.736, **kör puan 3.10 vs taban 1.35** → GEÇTİ; asıl düzeltme sıcaklık 0.4→0.7) — Görev 2 komutu, v0.3 tabanıyla yan yana tablo. **Kapı:** `dongu_orani` ≤ %5, `distinct_2` ≥ 0.70, insan kör puanı (20 senaryo) ≥ 3.0/5 (v0.3 tabanından belirgin yüksek). Geçilmezse karışım oranlarını/veri kalitesini düzelt, **en fazla 2 yineleme**; hâlâ geçilmezse plan yeniden değerlendirilir (110M'in tavanı olabilir → bulgu v0.4 beklentisine yazılır).
- [x] **Step 4: Model kartı, `releases/kaan-kucuk-v0.3.3`, `releases/guncel` bağlantısı, API yeniden başlatma**, commit.

### Görev 8: Niyet yönlendirici — v0.3.4

**Files:**
- Create: `source/rag/niyet.py`
- Modify: `products/api/kaan_api.py` (`istem_hazirla` niyete göre mod seçer)
- Test: `source/testler/test_niyet.py`

**Interfaces:**
- Produces: `niyet(mesajlar: list[dict]) -> Literal["sohbet", "bilgi", "gercek_zamanli", "kriz"]` (kural tabanlı: `?` ve soru kökleri + kısa selamlaşma kalıpları + güncel-bilgi ve kriz anahtar sözcükleri; model çağrısı yok).
- `kriz` → sabit, saygılı, **112** yönlendirmeli yanıt (`tur: "kural"`); `gercek_zamanli` → mevcut sabit yanıt; `bilgi` → RAG (`kaynakli` varsayılanı `true` olur); `sohbet` → kaynaksız sohbet, sistem komutu `kisilik.SISTEM_SOHBET`.

- [ ] **Step 1: Tablo testi** — ≥ 60 (girdi → beklenen niyet) çifti; Review Focus #3 ve #5 örnekleri dahil; takip sorusu ("peki ne zaman kuruldu?") önceki bilgi sorusundan `bilgi` miras alır. FAIL.
- [ ] **Step 2: Uygula**; yanlış sınıflandırılan gerçek örnekler testlere eklenerek genişletilir.
- [ ] **Step 3: API entegrasyonu** + `ARAYUZ_KURALLARI.md` güncellemesi (`kaynakli` artık sunucu kararı; istemci zorlayabilir) → arayüz sohbetine bildirilir. Commit.

### Görev 8b: Benzerini üret ("makemore") — v0.3.4

**Files:**
- Create: `source/veri/benzerini.py` (liste toplayıcı + örnek üretici), `source/veri/harf_modeli.py` (küçük harf düzeyi model: eğit/üret), `source/degerlendirme/benzerini.py`
- Test: `source/testler/test_benzerini.py`

**Interfaces:**
- Produces: `listeler_topla() -> dict[str, list[str]]` (kategori → öğeler; Vikisözlük kategorileri + Vikipedi listeleri, lisans satırıyla);
  `ornek_uret(kategori, ogeler, tur: Literal["genisletme","uydurma"], tohum) -> dict` (SFT biçimi, SISTEM_SOHBET_V2);
  `HarfModeli.egit(ogeler)`, `.uret(n, sicaklik) -> list[str]`; `olc(cevap, girdi_ogeleri, gercek_liste, tur) -> {"bicim","yenilik","uygunluk"}`.

- [ ] **Step 1: Test** — `olc`: "5 isim" isteğine 5 satırlık liste → biçim 1; girdideki öğeyi tekrar eden cevap → yenilik < 1; uydurma türünde gerçek listede olan öğe yeni sayılmaz. `HarfModeli` 200 Türkçe isimle eğitilince ürettiklerinin ≥ %80'i Türkçe harf kurallarına uyar (yabancı harf yok) ve ≥ %50'si eğitim listesinde yoktur. FAIL.
- [ ] **Step 2: Uygula**; listeleri topla (≥ 40 kategori, kategori başına ≥ 30 öğe), 20 bin örnek üret (genişletme %50 / uydurma %50), 200 örnekli ölçüm kümesi ayır (eğitimle kesişmez).
- [ ] **Step 3: 110M denemesi** — `data/sohbet5` karışımına %15 ekleyip v0.3.3 üzerine kısa ince ayar; ölç: benzerini (biçim/yenilik/uygunluk) + Konuşma-Test + kör puan v0.3.3'ten düşük değil. Geçerse tarif v0.4 SFT'sine girer; aday v0.3.4 olarak model seçiciye konabilir. Commit.

### Görev 9: Ön eğitim derlemesi v3 (konuşma ağırlıklı) — v0.3.5

> **Karar (2026-10-15):** Belleten ve TDK verisi v0.4 derlemesine ve ince ayarına GİRMEZ (lisans; `veri/diyalog.py` YASAK_KAYNAKLAR). Tatoeba (CC BY) ve Common Voice cümleleri (CC0) onaylı. Podcast dökümleri: yalnızca ticari+türev izni belgeli olanlar.

**Files:**
- Create: `source/veri/dedup.py`, `source/veri/derleme_v3.py`
- Test: `source/testler/test_diyalog.py`

**Interfaces:**
- Produces: `tekilleştir(belgeler: Iterable[str], esik: float = 0.85) -> Iterator[str]` (MinHash/shingle tabanlı yaklaşık tekrar eleme); `derleme_v3.py` → `data/ham_v3/` ve istatistik tablosu (kaynak başına belge/token).
- Hedef karışım (token): FineWeb-2 temiz Türkçe (forum/yorum/konuşma biçimli sayfalar süzgeçle öne çıkarılır) %45, Vikipedi %15, **diyalog (Görev 6, onaylı lisanslar) %15**, kitap/edebiyat (Vikikaynak, lisanslı PDF'ler) %15, Vikisözlük+TDK örnekleri %5, diğer lisanslı %5. Toplam **≥ 7 milyar token**.

> **Revize (2026-10-19, ölçüm):** FineWeb-2 ≈ 10,4 mr token, diğer tüm lisanslı kaynaklar ≈ 120 M (Vikipedi 103 M, Vikikaynak 6 M,
> diyalog 5 M, Tatoeba/CV 5 M, Vikisözlük 2 M). Yukarıdaki %15 diyalog / %15 kitap karışımı bu veriyle imkânsız (1 mr token diyalog
> binlerce GPU saati). Uygulanan: küçük kaynaklar ≤4 tekrar, hacim FineWeb; FineWeb'de konuşma biçimli belgeler (forum/soru-cevap,
> ≈%11) önce seçilir. Gerçek dağılım `data/ham_v3/derleme/ISTATISTIK.md`.

- [x] **Step 1: Test** — kopya içeren listeden kopyalar elenir, farklı belgeler korunur; boş girdi hata vermez.
- [ ] **Step 2: Uygula**, dedup'ı mevcut verinin %1'inde çalıştırıp elenen oranı raporla.
- [ ] **Step 3: Derlemeyi üret** (gecelik işler; FineWeb-2 akışı, ~9 GB metin), istatistik tablosunu plana ekle; lisans satırı olmayan kaynak girmez.

### Görev 9c: Konu verisi — matematik, fizik, kimya, tarih (spec §5, 2026-10-18)

**Files:**
- Create: `source/veri/matematik.py` (program üretimi adım adım soru-çözüm), `source/toplayicilar/vikikitap.py`, `source/veri/pdf_metin.py` (MEB/OGM ve üniversite PDF'leri → temiz metin; üstbilgi/sayfa no/içindekiler atılır, Türkçe karakter onarımı), `source/toplayicilar/acik_ders.py` (Ankara/Atatürk/TÜBA açık ders, `lisans: nc`), `source/degerlendirme/bilgi_testi.py`
- Test: `source/testler/test_matematik.py`

**Interfaces:**
- Produces: `soru_uret(tur: Literal["toplama","cikarma","carpma","bolme","kesir","yuzde","denklem","problem"], zorluk: int, tohum) -> {"soru","cozum_adimlari","cevap"}` (cevap Python ile hesaplanır, kesin); `hesapla(ifade: str) -> str` (yalnız sayı/işleç/parantez; ast ile, `eval` yok; hesap aracının çekirdeği); `bilgi_testi.olc(api, kume) -> {"matematik","fizik","kimya","tarih"}`.

- [ ] **Step 1: Test** — üretilen her sorunun `cevap`ı bağımsız hesapla aynı; adımlar Türkçe ve son adım cevabı içerir; `hesapla("12*37") == "444"`, `hesapla("__import__('os')")` hata; bölmede sıfır hatası anlaşılır Türkçe mesaj. FAIL.
- [ ] **Step 2: Uygula**; 200 bin matematik örneği (ön eğitim metni + SFT), Vikikitap + üniversite açık ders toplama, MEB/OGM PDF'lerini metne çevirme (kullanıcı iletir), lisans tablosu `veri_lisanslari.md` §C. Tarih: Türkiye tarihi ağırlıklı.
- [ ] **Step 3: Bilgi testi kümesi** (matematik 300 program üretimi; fizik/kimya/tarih 50'şer, kullanıcı kontrolünden geçer), v0.3.3 tabanı ölçülür. Commit.

### Görev 10: Tokenizer v2 — v0.3.5

**Files:**
- Modify: `source/cekirdek/tokenizer.py` (`tokenizer_egit` parametresi `sozluk_boyutu`; konuşma özel tokenları `<|sistem|>`, `<|kullanici|>`, `<|asistan|>`, `<|son|>` korunur; **hesap aracı için `<|hesap|>`, `<|/hesap|>` eklenir** (spec §5); `split_digits=True` kalır)
- Create: `config/tokenizer-v2.yaml`
- Test: `source/testler/test_konusma.py`

**Interfaces:**
- Produces: `data/tokenizer_v2/tokenizer.model` (≈ 48 bin parça; eğitim metni derleme v3'ten dengeli örnek: diyalog dahil).

- [ ] **Step 1: Test `test_tokenizer_v2_verimi`** — Kaan-Konuşma-Test girdilerinde ve 500 rastgele Vikipedi cümlesinde "kelime başına token" v1'den **≥ %5 düşük**; özel tokenlar sabit kimlikte; `<|son|>` tek parça.
- [ ] **Step 2: Eğit** (CPU, ~15–25 dk), testi çalıştır; PASS değilse sözlük boyutu/örnek karışımı değiştirilir.
- [ ] **Step 3: Derlemeyi v2 ile tokenlaştır** (`veri_hazirla`; `.bin` ~14 GB) ve Kaggle veri kümesi olarak yükle (yükleme hızına dikkat: ev hattı ~1 MB/sn → parçalı yükleme veya sunucu içi sıkıştırma planla).
- [ ] **Step 4: Commit.** *(Tokenizer v2 sonrası v1 checkpoint'leri uyumsuzdur; v0.3.x hattı bu noktada v0.4'ten ayrılır.)*

### Görev 11: 537M yapılandırması ve prova koşusu — v0.3.6 (hedef 2026-10-16'da 300M → 537M oldu)

**Files:**
- Create: `config/kaan-orta-540m.yaml` (yapıldı), `cekirdek` aktivasyon kaydı (`ModelAyarlari.aktivasyon_kaydi`, yapıldı), eğitim günlüğüne token/sn + GPU belleği (yapıldı)
- Test: `source/testler/test_duman.py`

**Interfaces:**
- Produces: yapılandırma: `sozluk_boyutu 48000`, `katman_sayisi 24`, `gizli_boyut 1280`, `bas_sayisi 20`, `baglam_uzunlugu 2048`, `aktivasyon_kaydi: true`; parametre **537M** (test `test_v04_yapilandirmasi_5_kat`: 500–560M).

- [x] **Step 1: Test `test_v04_yapilandirmasi_5_kat` + `test_aktivasyon_kaydi_ayni_kayip_ve_gradyan`** (yapılandırmayı yükleyip `GPT(...).parametre_sayisi()` aralık içinde).
- [x] **Step 2: Prova** (2026-10-16. Prova 1: olağan AdamW → ilk geri yayılımda OOM. **Prova 2** `kaan-orta-prova-2`: adamw8bit + aktivasyon kaydı + gradient_as_bucket_view, toplu 4, bağlam 2048, 2×T4 → **4.574 token/sn, adım ~58 sn, GPU 12.1/14.6 GB** (yalnız ilk 10 adım; ±%10). 6.8 mr token ≈ 410 saat ≈ **~7 hafta** (iki hesap, haftada 60 saat); 10.7 mr ≈ 11 hafta.) — `kaggle_is.py gonder … --dakika 20` ile ölç: token/sn, GPU belleği (T4 16 GB; OOM'da `toplu_boyut`↓, `birikim_adimi`↑), `son.pt` boyutu (≈ 3.5 GB; parça indirme süresini hesaba kat). Beklenti ≈ 10 bin token/sn.
- [ ] **Step 3: Eğitim bütçesini kesinleştir** (`7 mr token ÷ ölçülen token/sn ÷ 3600` saat → hafta); sonucu bu plana yaz. Kota yetmiyorsa seçenekler: TPU portu, arkadaş katkıları (kendi hesapları), token hedefini 5–6 mr'a çekmek.
- [ ] **Step 4: Commit.**

### Görev 12: v0.4 ön eğitim zinciri — v0.4 (≈ 5–7 hafta)

**Files:**
- Modify: `source/bulut/yonetici.py` (parça sayısı/sürekliliği; `--parca-dakika` 540; `YOKLAMA_SN` 300)
- Config: `config/kaan-orta-300m.yaml` (`en_fazla_adim` = bütçeden)

- [ ] **Step 1: `kaan-kaggle-yonetici` servisini 537M yapılandırmasıyla başlat; iki hesabı sırayla kullanacak şekilde `yonetici.py`'ye `--hesap` dönüşümü ekle** (veri kümesi iki hesapta da erişilebilir olmalı) (mevcut hata toparlama, Telegram bildirimi, kota bekleme aynen).
- [ ] **Step 2: Haftalık kontrol** — her parça sonunda doğrulama kaybı + 3 örnek metin (Telegram); kayıp **iki ardışık parçada düzelmezse** durdurup veri/LR incelemesi.
- [ ] **Step 3: Yedek** — her 2 parçada `yedekle.sh`; Drive/HF yedeği kurulduysa yükle (yoksa yerel + ikinci disk kopyası).
- [ ] **Step 3b: Tavlama** — son ~%10 adımda veri karışımı yüksek kaliteye (diyalog, Vikipedi, Vikikaynak, Tatoeba/CV) kayar, öğrenme oranı sıfıra iner (`egitim.tavlama_baslangici`, `veri.tavlama_klasoru`; test: karışım geçişi adımda olur).
- [ ] **Step 4: Tamamlanma ölçütü** — `en_fazla_adim`'a ulaşıldı **ve** doğrulama kaybı v0.3 ön eğitiminin (3.27) **en az 0.3 altında**. Altında kalırsa +%20 adım eklemek mi, veri mi sorusu kullanıcıyla karara bağlanır.

### Görev 13: v0.4 SFT'ler, ölçüm kapısı ve beta devri — v0.4

**Files:**
- Create: `config/kaan-orta-sohbet.yaml`, `config/kaan-orta-rag.yaml`, `docs/beta_devir.md`, `releases/kaan-orta-v0.4/`
- Modify: `products/api/kaan_api.py` (yeni model yolu, `ozellikler`'e `surum: "v0.4"`)

- [ ] **Step 1: Sohbet SFT** (Görev 7 karışımı, tokenizer v2 ile yeniden tokenlaştırılmış; 300M, tek/çift GPU) → **Step 2: RAG SFT** (aynı RAG verisi v2 şablonuyla; küçük LR) → **Step 3: Kaan-Konuşma-Test + Kaan-Test (bilgi)**.
- [ ] **Step 3b: Seçme-eleme turları (2–3)** — `veri/secme_eleme.py`: her istem için 4 cevap (Kaggle), otomatik süzgeç (döngü/kimlik/yazım/trol) + Gemma-4-12B hakem puanı, en iyi cevap + beta geri bildirimi (`egitim_izni=1`) ile yeniden ince ayar; her tur sonunda kör puan artmazsa dur.
- [ ] **Step 4: Ölçüm kapısı (spec'teki ölçütler + benzerini üret: biçim ≥ %90, yenilik ≥ %90, uygunluk ≥ %70):** döngü ≤ %2, tekrar-3gram ≤ %5, distinct-2 ≥ 0.80, doğallık ≥ 3.5/5, konuya uygunluk ≥ %75, kimlik tutarlılığı %100, 3 turlu bağlam ≥ %70, tanım doğruluğu ≥ v0.3. **Geçmeyen ölçüt için** tek hedefli düzeltme turu (veri ekle/DPO yerine basit seçme-eleme) en fazla 2 kez.
- [ ] **Step 5: CPU sunum ölçümü** (int8 küçültme dahil): ilk token ≤ 3 sn, ≥ 3 token/sn; sağlanmazsa quantization görevi eklenir.
- [ ] **Step 6: Beta devri** — `beta_devir.md`: API sözleşmesi (sürüm, alanlar), ölçüm tablosu, bilinen sorunlar, veri/lisans tablosu, KVKK için "loglanan/loglanmayan" listesi, hız sınırları önerisi, "dürüstlük uyarısı" metni. **Beta çalışması ayrı sohbette bu belgeden başlar.**
- [ ] **Step 7: Model kartı, yayın klasörü, yedek, commit; Telegram'a "v0.4 beta adayı hazır".** `config/modeller.json` → `{"ek": ["kaan-kucuk-v0.3.3"]}` (v0.3.3 seçicide kalır), `kaan-api` MemoryMax 3G, kilometre taşı arşivine v0.4.

---

## Kendi denetimim

- **Kapsam:** spec'in 6 kapsam maddesi → Görev 2–3 (ölçü, çözümleme), 4–7 (kişilik, diyalog verisi), 8 (yönlendirme), 9–10 (derleme, tokenizer), 11–13 (300M, SFT, beta). Spec ölçütlerinin her biri Görev 13 Step 4'te.
- **Tür tutarlılığı:** `dongu_var_mi`, `rapor`, `uret_akis(…, ngram_yasagi)`, `kisilik.SISTEM_SOHBET`, `dogrula`, `karistir`, `niyet` adları görevler arasında aynı.
- **Açık riskler:** (1) diyalog verisi kalitesi (Görev 6 insan örneklemi ve Görev 7 kapısı bunun için); (2) Kaggle kotası/şartları (Görev 11 bütçe, Görev 12 durdurma kuralı); (3) 110M kapısı geçilmezse v0.4 beklentisini düşürmek.
- **Sizden gereken:** Görev 2 senaryo girdileri ve Görev 6 insan diyalogları (siz + arkadaşlar), Görev 4 kişilik onayı, Görev 6 lisans kararları.
