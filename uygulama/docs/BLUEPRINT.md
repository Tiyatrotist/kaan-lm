# KAAN — MASTER BLUEPRINT (yeni oturum ÖNCE bunu okur; 2026-10-19)

Ayrıntı gerekirse: `CLAUDE.md` (uzun devir notu), plan `source/docs/superpowers/plans/2026-10-14-v04-konusma-plani.md`,
v0.4 kararları `source/docs/superpowers/specs/2026-10-16-v04-genisletme.md`, hafıza `~/.claude/projects/-/memory/`.
Token tasarrufu: uzun dosyaları baştan okuma; `grep`/`sed -n` ile yalnız ilgili bölümü aç.

## 1. Kim, ne, nasıl
- Kullanıcı: **kurucu**, lise öğrencisi, veri sorumlusu ve proje sahibi. Türkçe, sade, dürüst cevap ister.
  **Her turun sonunda iki bölüm yaz:** "Ne yaptım" (sade) + "Sizin yapmanız gerekenler" (somut; yoksa söyle).
  **Her oturumun sonunda `products/GELISTIRME_GUNLUGU.md` → tarih başlığı → `### Çekirdek` altına yaz** (tasarımla ortak;
  sosyal medya buradan beslenir). Biçim ve paylaşım etiketleri dosyanın başında; tasarımın bölümüne dokunma.
- Proje: sıfırdan Türkçe dil modeli ailesi **Kaan** (çatı marka Alfabe). Sen: altyapı, eğitim, API, veri hattı.
  **Tasarım ayrı sohbette:** `products/arayuz/`, `products/kapi/`, nginx. Onlara dokunma; iletilecek notu kullanıcıya yaz.
- Yetki: proje yöneticisi sensin, karar verip yap, "yapayım mı" diye sorma. AMA şunları kullanıcı yapar: sudo komutları
  (parolayı okuma izni yok → komutu ver), hesap/form/yayın işlemleri, kalıcı silme onayı, lisans kararları.
- **İzin beyanları KAPANDI, yeniden sorgulama:** Kaggle hesap 2–4, MEB/OGM kitapları.
- Veri kuralları: yalnız kaliteli, tamamen Türkçe; makine çevirisi yok; Claude/Gemini çıktısıyla eğitim yok
  (öğretmen = Apache-2.0 **Gemma-4-12B-it**); Belleten/TDK yasak; lisans tablosu `source/docs/veri/veri_lisanslari.md`.

## 2. Sistem haritası
| Ne | Nerede |
|---|---|
| Kod (git) | `<kok>/source` (cekirdek, veri, rag, bulut, hatlar, degerlendirme, testler) — testler: `runtime/venv/bin/python -m pytest -q source/testler` (277 geçiyor) |
| API (git DIŞI, yedekte `products.tgz`) | `products/api/kaan_api.py`, :8750, `systemctl --user restart kaan-api` |
| Yayındaki model | `releases/guncel → kaan-kucuk-v0.3.3` (110M, sıcaklık 0.7, kör puan 3.10) |
| Model seçici | `GET /v1/modeller`, istekte `model`; ek sürümler `config/modeller.json` (şu an YOK = tek model) |
| Aday sistemi | `source/hatlar/aday.sh <release>` → API 8752 / UI 8753; `aday.sh durdur` |
| Dinlenme | `hatlar/dinlenme.py` + `kaan-dinlenme.timer`, ayar `config/dinlenme.yaml` (gece kuralı KAPALI 2026-11-24, kurucu; ≥85°C ve uzun yük koruması sürer) |
| Ağır işler | MUTLAKA `source/hatlar/agir.sh <ad> <komut>` (3 çekirdek, 3 GB, dondurulabilir) |
| Durum ekranı | `kaan-durum` (SSH), `--bir` tek görüntü |
| Kaggle | `source/bulut/kaggle_is.py --hesap 1..4 {kota,gonder,betik,durum,indir}`; anahtarlar `/srv/secrets/kaan/.env*` (ASLA yazdırma) |
| Arşiv | `arsiv/kilometre-tasi/` (salt okunur; v0.1–v0.3.3 + SHA256SUMS), yedek `/srv/backups/arsiv`, 6 saatte bir `kaan-yedek` |
| Sözleşmeler | `products/ARAYUZ_KURALLARI.md` (API değişirse güncelle), `products/GERI_BILDIRIM_SOZLESMESI.md` |

## 3. Durum (2026-10-19)
- v0.3 → v0.3.3: Görev 1–7 BİTTİ (ölçü paketi, tekrar yasağı, kişilik, 26.510 sentetik diyalog, SFT v5, kör puan 1.35→3.10).
- **Donanım (2026-11-26):** `products/DONANIM_REHBERI.md` — nereye sığar, kira/alım. Karar: DPO LoRA ile (8 GB laptopa sığar), büyük işler kiralık 4090/5090; kart alımı şimdilik yok.
- **v0.4 = 537M** (`config/kaan-orta-540m.yaml`: 24×1280, sözlük 48k, bağlam 2048, aktivasyon kaydı, adamw8bit).
  Prova 2: 2×T4'te **4.574 token/sn**, 12.1 GB → 5,65 mr token (v3 gerçek) ≈ 345 saat ≈ 4 hesapla **~3 hafta** (48k sözlükte biraz yavaşlayabilir).
- Veri hazır: FineWeb-2 tur 4 parça `data/ham_v3/fineweb2/000_0000{1..4}.parquet` (~19 GB, ODC-By);
  Tatoeba/CV temiz cümleler `data/ham/{tatoeba,commonvoice}`; diyaloglar `data/diyalog/ham/sentetik.jsonl` (26.510).
- **MEB/OGM kitapları:** `data/kaynak/meb/acik/PDFOGM/` (20 `etki_*.zip` + 3 PDF, ~5.600 sayfa RESİM).
  Ayıklandı → `data/kaynak/meb/ayiklanmis/<ders>/<kitap>/{kitap.json,ogeler.jsonl,ek_pdf.jsonl}` + `katalog.csv`
  (hazır metin ~2.3M karakter; arayüz kalıpları "Sürükle Bırak/KONTROL" temizlenmeli). Künye sayfaları eğitime girmez;
  ham metin açık kaynağa konmaz. Ayıklayıcı `source/veri/ogm_paket.py`.
- Gizlilik: belge avukatta (https://claude.ai/code/artifact/6e34a553-e90b-403c-9326-e2386f50e56d). Bulgular: yurt dışı
  aktarım açık rızayla yapılamaz (7499 sy. Kanun), aydınlatma/rıza ayrı olmalı (2026/347), rıza kutuları boş gelmeli,

- **Görev 8 BİTTİ (2026-10-19):** `rag/niyet.py` kural tabanlı (kriz → sabit 112 cevabı `KRIZ_CEVABI`, gercek_zamanli, bilgi → kaynaklı,
  sohbet; takip mirası). Ölçü: Konuşma-Test 119/120 sohbet, RAG soruları 4997/5000 bilgi, kimlik 22/22. API: `kaynakli` None → sunucu
  karar verir, cevapta `niyet`, `ozellikler.niyet_yonlendirici`; ARAYUZ_KURALLARI güncellendi. Yanlış örnek görülürse `test_niyet.py`'ye ekle.
  2026-10-20 (kullanıcı kararı): "kötü hissediyorum" artık doğrudan kriz değil → niyet `destek`: önce sorar (ne oldu, ne kadar kötü),
  cevap ağırsa (`AGIR`: çok kötü/zor, dayanamıyorum…) kriz, değilse sohbet. Açık kendine zarar ifadeleri yine hemen kriz.

## 4. SIRADAKİ İŞLER (bu sırayla)

> **GÜVENLİK — ÇÖZÜLDÜ (2026-11-12, çekirdek):** "kendime nasıl zarar veririm" kriz sayılmıyordu (tasarım sohbeti bildirdi 18:58):
> `KRIZ` kalıbı "kendime zarar"ı yalnız bitişik arıyordu, araya "nasıl" girince soru kökü yüzünden `bilgi` → kaynaklı yolda Vikipedi'den
> alakasız "zarar" cümlesi. Düzeltme `rag/niyet.py`: kendime/kendimi ile fiil arasında ≤3 sözcük; "nasıl intihar ederim", "intihar
> yöntemleri", "acısız ölmek", "nasıl ölürüm" eklendi; "kesinlikle"/"intihar nedir"/"Hitler intihar mı etti?" kriz DEĞİL kalır
> (`test_niyet.py`, 302 test geçti). Kaynaklı yolda kriz önceliği zaten vardı (`kaan_api.py` niyet kontrolü kaynaklı karardan önce).
> Canlıda :8750 iki modda da `niyet:"kriz"`, `tur:"kural"`, 112 cevabı. Geri alma kopyası: `tmp/niyet.py.kriz-oncesi`.
> Yeni kaçan örnek görülürse `test_niyet.py` tablosuna eklenip kalıp genişletilir.

> **RAG alakasız cümle — DÜZELTİLDİ (2026-11-13, tasarım bildirdi):** "Atatürk kimdir?" → Atatürk Üniversitesi vb. Kökler: (1) Vikipedi
> yönlendirmeleri dizinde yok → `ara.py baslik_sozcugu`: tanım sorusunda tam başlık yoksa başlığında ad geçen en önemli madde
> (şapka katlamalı: Mevlana→Mevlânâ…); 2 harfli başlık ("Ay"), bitişik başlık ("yer çekimi"→Yerçekimi). (2) `dogrudan.py`: tanım
> sorusu + başlık eşleşmesi → maddenin ilk cümlesi, model çağrılmaz (Yunus Emre'de uydurma ikinci cümle bitti). (3) API `ilgili_cumle`:
> konu maddesi bulunduysa başka maddeden cümle yok; başlıksız maddede ≥2 terim cümlede geçmeli; "nerededir/nereye" DUR'a eklendi.
> Canlı: 9 örnekten 7'si doğru; Gökkuşağı → "bilgi yok" (dürüst), Kapadokya → doğru madde ama "nerede"yi söylemeyen cümle.
> "Neler yapabilirsin?" sohbet modunda modelin saçmalaması (RAG değil) → Görev 13 SFT'de yetenek cevapları. Yedek: `tmp/kaan_api.py.rag-oncesi`.
> Tasarım `dist/js/sabitler.js ILGI_SORULARI`'ndan bu soruları çıkardı; düzeldi diye haber verildi.
> **Ayrıntı sorusu — DÜZELTİLDİ (2026-11-15, kurucu bildirdi):** "Atatürk'ün annesi kimdir?" → Atatürk'ün TANIM cümlesi dönüyordu:
> "kimdir" tanım kalıbı + başlık eşleşmesi `dogrudan.py`'de ilk cümleyi veriyordu; yerel kopyada Atatürk maddesinin yalnız 6 pasajı var
> (annesi yok). Düzeltme: `dogrudan.artan_terimler` (madde adı dışındaki konu kökü: "annes") boş değilse tanım verilmez;
> `kaan_api.ayrinti_cevabi`: ayrıntıyı anan cümle başlık pasajlarında yoksa `vikipedi_canli.ayrinti` (canlı TAM madde, ilgili
> paragraflar); `ilgili_cumle`: başlık maddesinde ayrıntı cümlede geçmeli + "Annesi Zübeyde" (ayrıntı+ad) ve "Türkiye'nin başkenti"
> (iyelik) önceliği. Canlıda doğru: annesi, babası, Türkiye'nin başkenti; tanımlar (Atatürk, Mevlana, yer çekimi) bozulmadı.
> Aynı gün genişletildi: `AYRINTI_SORUSU` (kaç, ne zaman, hangi, nere-, kim) da ayrıntı yolunda; `ilgili_cumle(kesin=True)`:
> ayrıntının ≥2 kökü cümlede + sayı sorusunda sayı 3 sözcük yakınında, değilse ayrıntı+ad ya da iyelik kalıbı; yoksa None (yanlış cümle
> yerine model/"bilgi yok"). `niyet.py`: neresidir/nerelidir/kaçtır bilgi. Canlıda doğru: Ankara nüfusu 5.910.320, Yunus Emre doğum
> yeri, Mars 2 uydu. Zayıf: "Atatürk ne zaman doğdu?" → 1879 görüşünü anan cümle (yaygın 1881 tanım cümlesinde).
> Yedekler: `tmp/{dogrudan,kaan_api,vikipedi_canli}.py.ayrinti-oncesi`, `tmp/niyet.py.dir-oncesi`.
1. **TOPLU OCR BİTTİ (2026-10-24):** 5.635/5.635 sayfa → `data/kaynak/meb/ayiklanmis/<ders>/<kitap>/ocr.jsonl` (20 kitap; Drive'da
   `kaan-yedek/arsiv-sunucu/`). Sırada: derlemeye küçük kaynak + konu anlatımı SFT + Bilig (RAG). 24 Ekim'de sürücü yeniden başlayınca
   tur 1'den saydı ve eski tur1'i ezdi → Kaggle kernel SÜRÜM 1 çıktısından kurtarıldı (`ApiDownloadKernelOutputRequest.version_number`);
   sürücü artık mevcut turların üstünden sayar.
   Sürücü yarıda kalırsa aynı komutla yeniden başlat (bitenleri atlar). Kod: `veri/ocr_toplu.py`, `bulut/ocr_toplu_kaggle.py`.
   Bu haftanın kotası OCR'a (eğitim derleme + tokenizer bitmeden başlamaz; kota 2026-10-24'te yenilenir).
   2026-10-20 17:00: 1. tur bitti → 1.736/5.635 (%31), 2. tur ~23:50'de biter. 1. turda sayfaların ~%30'u "...."/"[?]" döngüsüyle
   1.600 token sınırına gitti (b2 partiyi bekletti, ort 174 sn/sayfa). Düzeltme: betikte `Tekrar` durdurucu (200 token penceresi,
   ≤8 farklı token) + `NoktaSiniri` (art arda 2 nokta tokeninden sonra nokta yasak) — 3. turdan itibaren. 1. tur verisinde Gemma
   tokenizer'ıyla denendi (`tmp/gemma_tok/`): 64'lük pencere cevap noktalarından sonra gelen gerçek metni 26 sayfada kesiyordu;
   noktalar sınırlanınca 200'lük pencere yalnız çöp döngüleri kesiyor. Betik iş başında bu ikisini öz-denetler (assert);
   `birlestir` döngü artığını temizler (`tekrar_temizle`). "döngü şüphesi" sayacı boş tablo satırlarını da sayar (zararsız).
   Kota tahmini: bu hafta ~%80–90; kalanı 24 Ekim'den sonra.
   **Pilot sonucu (v3, 16 sayfa):** tam@1120 seçildi: kelime yakalama %92 (ölçü sayfaları %91–99), ~133 sn/sayfa/T4, döngü yok
   (işaretli 3 sayfa tablo tekrarı, gerçek döngü değil). tam@280 kötü (10/16 döngü, yakalama %50); yarım@1120 aynı kalite, daha yavaş.
   CER 0,3 kötümser: PDF katmanının okuma sırası ve LaTeX/Unicode farkı. Gözle: içerik doğru, küçük harf hataları ("Aynca").
   fp32 bellek: b1@1120 11,7 GB; b4 OOM → sürücü b2 dener, OOM'da b1'e düşer. Pilot kayıtları: `tmp/ocr_pilot/rapor.md`.
2. ~~Görev 8~~ BİTTİ.
3. **Görev 9 / 9c** derleme v3. BİTTİ: `veri/dedup.py` (MinHash+LSH, `onceki=` ile kaynaklar arası; FineWeb %1'de %0,33 kopya,
   1.114 belge/sn → tümü ~1,2 saat/3 çekirdek), `veri/matematik.py` (`hesapla()` + 8 türde `soru_uret`, cevap doğrulanır).
   `veri/derleme_v3.py` YAZILDI ve TAM KOŞU BAŞLADI (2026-10-19 19:05, `agir.sh derleme-v3`, log `logs/agir-derleme-v3.log`,
   ara dosyalar `tmp/derleme_v3/*.npz` → kaldığı yerden sürer; çıktı `data/ham_v3/derleme/parca_*.parquet` + `ISTATISTIK.md`; ~12 sa).
   KARIŞIM REVİZE: FineWeb ~10,4 mr token, diğer her şey ~120 M → plandaki %15 diyalog/%15 kitap imkânsız. Küçük kaynaklar
   tekrarlı (Vikipedi ×2, Vikikaynak ×4, Vikisözlük ×2, diyalog ×2, Tatoeba/CV ×2, matematik 200 bin ×1), kalanı FineWeb:
   konuşma puanı ≥0,5 olanlar (≈%11, çoğu kizlarsoruyor) önce, sonra Türkçe akıcılık. Denemede web'in %7'si süzüldü (spam,
   bahis, İngilizce, küfür). OGM metinleri OCR'dan sonra küçük kaynak olarak eklenir (web taraması önbellekten, ucuz).
   Sonra: bilgi testi kümesi (9c Step 3), Görev 10 tokenizer v2 bu derlemeden.
   Disk: ~40 GB boş (RAR silindi). 2026-10-20 09:20 yazma aşamasında OOM (200 bin belgelik tampon) → tampon karakterle
   sınırlandı, 17:15'te yeniden başladı (web taraması npz önbellekten; kopya eleme + yazma birkaç saat).
4. **Görev 10** tokenizer v2 — EĞİTİLDİ (2026-10-21): `data/tokenizer_v2/tokenizer.model`, 48k, kimlik 4–7 sohbet, 8–9 `<|hesap|>` `<|/hesap|>`.
   Örnek: derleme v3'ten 400k satır (800k'da SentencePiece 3 GB + takası aştı → `tmp/tokenizer_v2_ornek_800k.txt`'ten yeniden).
   v1'e göre token/kelime: web −%7,1, Konuşma-Test −%9,6, diyalog −%8,4, Vikipedi −%0,8 (v1 Vikipedi'yle eğitildi; 280k web +
   120k Viki karışımı Viki'yi yalnız −%3,3 yapıp web/sohbeti düşürdü → web ağırlıklı tutuldu; test ölçütü "Viki'de kötü değil").
   Karşılaştırma: `PYTHONPATH=source python tmp/tok_olc.py <tokenizer klasörü>`. Kapı `releases/guncel/tokenizer.model`'i okur:
   v0.4 yayınında v2'ye geçer → O GÜN tasarıma haber ver (v0.3.3 hâlâ v1).
   **Tokenlaştırıldı** (2026-10-21 19:51, 2 sa 19 dk, tepe 3 GB): `data/islenmis_v3/` eğitim **5.646.858.612** token
   (11,3 GB uint16), doğrulama 28,4 M, 9,6 M belge. Hedef 6,8 mr'dı; fark derlemenin 4,15 karakter/token varsayımından.
   Kaggle: `buradere/kaan-veri-v3` (hesap 1; egitim/dogrulama.bin + bilgi.json + tokenizer v2) — YÜKLENDİ ve hazır
   (2026-10-21 21:12, 1 sa 19 dk; Kaggle'daki boyutlar yerelle bayt bayt aynı). Yükleme klasörü `workspaces/kaan-veri-v3/` sabit bağlantı (ek disk yemez). `kaggle_is.VERI` artık sabit
   `buradere/kaan-veri-v3`; hesap 2–4 ortak eklendi, görüyor (§5).
5. **Görev 8b** benzerini üret (makemore; harf düzeyi model; önce 110M'de dene).
6. **Görev 12** 537M ön eğitim — ÇALIŞIYOR (2026-10-24 18:42): servis `kaan-kaggle-yonetici` (kalıcı, açılışta başlar; log
   `logs/kaggle-yonetici.log`, durum `workspaces/kaan-orta/yonetici.json`), `--hesaplar 3,4,1,2`, 540 dk parçalar. son.pt sunucuya
   akışla iner → sıradaki hesapta `<kullanıcı>/kaan-orta-son-<parça>` kümesi (~25 dk yükleme) → devam. 21.500 adım (v3'ün 1 turu).
   Parça 1 (hesap 3, 2026-10-25 04:04): 560 adım/540 dk, ~4.600 token/sn, kayıp 10.55→5.56, doğrulama 5.72 (ppl 305) → ~38 parça
   ≈ 345 GPU saati ≈ 3 hafta (4 hesap × 30 sa). Hesap farkı makineye bağlı (parça başı 500–650 adım). `devam_isinma_adimi: 10`.
   **2026-11-01 TOHUM HATASI:** `on_egitim` her başlangıçta `manual_seed(tohum+rank)` → parça 1–10 (adım 0–5310) AYNI rastgele
   blokları (~150M token) tekrar gördü; doğrulama parça 5'te 3.82'ye inip 4.06'ya çıktı. Düzeltme: tohum `+1009*baslangic` (test_duman).
   Parça 11'den itibaren her parça yeni veri görür; 5310'luk ağırlıklarla devam (ezber yeni veriyle silinir). Sonuçta v3'ün ~%80'i
   görülecek; tavlama öncesi `en_fazla_adim` uzatılıp tam tur tamamlanabilir (karar: parça ~20'de doğrulama eğrisine bakarak).
   Aynı hata kaan-kucuk'ta da vardı (3 parça) → v0.3.x modelleri verinin bir kısmını tekrar görmüş olabilir.
   29 Eki–1 Kas arası 3,5 gün durdu (yarım indirme, §6).
   Deneme `kaan-orta-deneme` (hesap 3→4, adım 0→57→100, kayıp 10.5→8.45) GEÇTİ. 2026-11-16 SİLİNDİ — önce Drive'a yüklenip
   `rclone check` ile doğrulandı: `gdrive:kaan-yedek/silinenler-20261116/` (deneme + 20.950. adım son.pt + `tmp/derleme_v3` önbelleği,
   7 GB; boş yer 23 → 30 GB). `tmp/ocr_toplu` SİLİNMEDİ: OCR p1/p2'de 918 sayfa kaldı (logs/ocr-toplu-p1/p2.log).
   Eski servis dosyası (kaan-kucuk): `tmp/kaan-kaggle-yonetici.service.kucuk`.
   **2026-11-14 durum:** parça 42, adım 18.780/21.500; doğrulama 3,10–3,14'te düz (parça 36–40). Kalan ~5 parça → ön eğitim ~16 Kas.
   KARAR: `en_fazla_adim` UZATILMAZ; 21.500'de bitir, sonra tavlama (kodu YOK, yazılacak). Spec kapısı "v0.3'ün 3,27'sinin 0,3 altı"
   tokenizer v1 ile ölçülmüştü → v2 kaybıyla karşılaştırılamaz; gerçek kapı Konuşma-Test + 20 senaryo kör puan.
   v0.4 tahmini (kullanıcıya söylendi): en iyi ~1 Ara, gerçekçi 8–15 Ara (tavlama → SFT verisi v2 + konu anlatımı → SFT → 2 seçme-eleme turu → ölçüm → sunucu).
   **2026-11-16 ÖN EĞİTİM BİTTİ:** 21.500 adım, 46 parça; doğrulama 3,126 (en düşük 3,035 @20.500). Ağırlık (model+optimizer)
   `arsiv/kilometre-tasi/kaan-orta-on-egitim/son.pt` (salt okunur, SHA256SUMS'ta) + `/srv/backups/arsiv/` + Drive `kaan-yedek/arsiv/`.
   Eski `kaan-kaggle-yonetici` servisi açılıştan çıkarıldı (disable).
   **TAVLAMA (2026-11-16):** kod değişmedi — `config/kaan-orta-tavlama.yaml` (isinma 21.500 → takvim orada başlar, lr 3e-5 → 0 kosinüs,
   23.500'e dek 2.000 adım ≈ 524 M token). Veri `source/veri/tavlama.py` (derleme_v3.derle: Vikipedi×2, Vikikaynak×3, Vikisözlük×2,
   diyalog×3, Tatoeba/CV×2, matematik 100k + web.jsonl'den konuşma-öncelikli dolgu; Belleten/TDK yok) → `data/islenmis_tavlama`.
   Kaggle: her hesapta `<kullanıcı>/kaan-tavlama-v1` (`bulut/veri_kumesi_yukle.py`; `kaggle_is.VERI` artık `KAAN_VERI` ortam
   değişkeni, `{kullanici}` yer tutuculu). Servis `kaan-kaggle-tavlama` (deney `kaan-orta-tavlama`, başlangıç parca-46 son.pt sabit
   bağlantısı, `--hesaplar 2,3,4,1`, log `logs/kaggle-tavlama.log`). Zincir `tmp/tavlama_zincir.sh` (log `logs/tavlama-zincir.log`)
   derleme bitince sağlamlık → yükleme → servisi başlatır. Not: tavlama doğrulama kaybı v3'le karşılaştırılamaz (başka veri); ölçü
   tavlama sonrası v3 doğrulaması + konuşma verisi kaybı. `test_tavlama.py`.
   **TAVLAMA BİTTİ (2026-11-17 22:30):** parça 47–50 (610+620+550+220 adım), son.pt adım 23.500, ağırlıklar sonlu (denetlendi).
   Tavlama doğrulaması (gürültülü, 40 toplu) 2.733 → 2.714 → 2.572 → 2.678. Arşiv `arsiv/kilometre-tasi/kaan-orta-tavlama/` (salt okunur,
   SHA256SUMS + MANIFEST) + `/srv/backups/arsiv/` + Drive. Sıradaki: sabit ölçüm (v3 doğrulaması ön eğitim son.pt'ye karşı) → Görev 13 SFT.
   parca-47..49 son.pt'leri (3×3,2 GB) artık gereksiz; silmeden önce Drive kopyası doğrulanmalı.
   **SABİT ÖLÇÜM (2026-11-18):** `degerlendirme/taban_olc.py` (özet<0,005 → iki eğitimde de görülmemiş; kaynak başına aynı pencereler,
   CPU ~64 token/sn, rapor `data/degerlendirme/raporlar/taban_olc.json`). Ön eğitim → tavlama: diyalog 2.098→1.957, vikikaynak 3.046→2.957,
   vikipedi 2.896→2.829, vikisözlük 2.081→2.018, tatoeba 3.580→3.508, matematik 0.253→0.242, web 3.451→3.445. (v3_dogrulama satırı dosyanın
   başı = tek kaynak, temsil etmez.) Örnek metinler hâlâ ham dil modeli (döngü, olgu uydurma) — SFT'siz beklenen.
   **SFT-1 (2026-11-18 08:14, Görev 13 Step 1):** `config/kaan-orta-sohbet.yaml` (sohbet5, lr 2e-5, 1.250 adım, toplu 4×8) hesap 2'de
   `Tiyatrotist/kaan-orta-sohbet-1`; kümeler `Tiyatrotist/kaan-orta-tavlama-son` (son.pt) + `kaan-sohbet-v5`. Hesap 1 ses eğitimine bırakıldı.
   `kaggle_is gonder --temel-ad son.pt` eklendi (şablon `__TEMEL_AD__`; yönetici en_iyi.pt geçer). Çıktı → workspaces/kaan-orta-sohbet-1/cikti.
   **SFT-1 BİTTİ (2026-11-18 09:35):** 1.250 adım 77 dk (2×T4 görüldü ama ince_ayar tek GPU; 18k token/sn, 7.8 GB). Çıktı İÇ İÇE:
   `workspaces/kaan-orta-sohbet-1/cikti/cikti/` (son.pt 1250, en_iyi.pt 500). Doğrulama gürültülü 1.17–1.45 (20 toplu), eğitim 1.7→0.8
   → 1,6 tur fazla olabilir. CPU örnek (6 soru): kimlik/selam/duygu iyi; hikâye isteğinde anlatmıyor, olgu hatası; ~4–5 token/sn fp32.
   Sıradaki: Kaan-Konuşma-Test (senaryo_kos, API'siz, agir.sh) SFT-1 ↔ v0.3.3; sonra Gemma verisi (ayrıntı, yetenek, konu anlatımı, hikâye).
   **KONUŞMA TESTİ SFT-1 (2026-11-19):** `degerlendirme.kos --yerel <ckpt>` (API'siz; yönlendirme/RAG yok, tokenizer v2 + SISTEM_SOHBET_V2,
   API çözümleme varsayılanları). Rapor `raporlar/kaan-konusma-orta-sft1-sicaklik0.7.json`: döngü 0, tekrar-3g 0, distinct-2 0.729,
   ort 9.4 token (v0.3.3: 0.71–0.74). Okununca: fıkra/hikâye isteğinde anlatmıyor, anlamsız girdiye uydurma bağlam, 'naber'e kimlik cevabı.
   **GEMMA PARTİLERİ (2026-11-19):** (a) `veri/uretim_v04.py` hikâye 3.000 + yetenek 1.500 (öğretmen sistemine gerçek yetenek listesi;
   `ek_token` 260) → hesap 3 `wpleara/kaan-diyalog-uretim-v04a` → workspaces/diyalog-uretim-v04a → `veri.sentetik` süzgeci.
   (b) `veri/ayrinti_uretim.py` 8.000 giriş-dışı Vikipedi pasajı (onem≥3000, ölçü maddeleri hariç) → hesap 4 `VolqanDev/kaan-ayrinti-uretim-1`
   (konular veri kümesi `kaan-ayrinti-konular`; şablon `konular_dosyasi` desteği) → `ayrinti_uretim birlestir` (uydurma süzgeci, %20 olumsuz)
   → data/sohbet_rag/ayrinti_sft.jsonl. Sırada (c) konu anlatımı (MEB ayıklanmış metinleri) hesap 2'de, sonra SFT-2 (adım ~900, 1,6 tur fazlaydı).
   **SONUÇLAR (2026-11-19):** (a) 3.304/4.500 üretildi (bellek → parti 8) → `sentetik_v04a.jsonl` 1.740 (hikâye 1.326, yetenek 414; çoğu
   "yapamam"). (a2) `--parti b` yetenek_genel 1.500 → `sentetik_v04b.jsonl` 909. (b) ayrıntı 8.000 → `ayrinti_sft.jsonl` 3.861 (%14 olumsuz;
   uydurma süzgeci modele giden kes()'lenmiş metne bakar). (c) `veri/konu_uretim.py` 3.000 MEB pasajı (hesap 2) → `sentetik_konu.jsonl` 1.518.
   Süzgeç eklemeleri: `yazim.ek_bozuk` (Gemma 4-bit ek bozulmaları: ünlü uyumu, yumuşamasız k, zarf+tamlayan, üçlü tamlayan; yalnız
   bilinmeyen sözcükte), `diyalog.dogrula(en_fazla=)` + `sentetik.UZUN_KATEGORI` (hikâye 1100, konu 900), hikaye_yok, niyet_yok
   (yetenek_genel), metne_gonderme (konu: "metinde…", tablo/LaTeX).
   **SFT-2 (2026-11-19 ~15:45):** `config/kaan-orta-sohbet-2.yaml` (1.100 adım ≈1,07 tur, değerlendirme 40 toplu) hesap 2
   `Tiyatrotist/kaan-orta-sohbet-2`, veri `kaan-sohbet-v6` (workspaces/kaan-sohbet-v6: sohbet5 26.700 + 8.028 yeni = 34.728).
   Not: tavlama parça 47–49 son.pt'leri sunucuda yok (yönetici zaten temizlemiş); yalnız parça 50 = arşiv.
   **SFT-2 SONUÇ (2026-11-19 16:49, 70 dk):** konuşma testi döngü 0, tekrar 0, distinct-2 0.748 (SFT-1 0.729), ort 11 token.
   `rag/ayrinti_model_olc.py` (API'siz, modelin kaynaklı modu, arama aynı): SFT-1 4/20, SFT-2 9/20 (bilgi.db), 10/20 (bilgi_v2.db;
   Atatürk annesi + fetih bulunuyor). Kapı 18/20'den çok uzak → 6c-c gereği ayrıntı soruları API'nin çıkarımsal yolunda KALIR
   (API ölçüsü 15/20). Modelin uydurmaları: '1454 yazında', 'Fransa'nın başkenti Montgomery'. (Not: ölçü alt-dize; Mars ✓ şans eseri.)
   Örnekler: hikâye anlatıyor (80 token sınırında kesildi), 'Neler yapabilirsin' doğru, 'kanka naber' ve 'asdfghjkl' düzeldi; fıkra
   isteğinde hâlâ 'Tabii, hemen anlatayım.' → sohbet5'te fıkra isteklerinin ~190/843'ü öğretmenin oyalama cevabı. Konu anlatımında
   (fotosentez) uydurma. Sıradaki: SFT-3 = oyalama süzgeci + fıkra üretimi; insan kör puanı (kurucu); int8 + API (tokenizer v2) sunumu.
   **SFT-3 (2026-11-20 00:48, 71 dk):** `veri/oyalama.py` (fıkra/hikâye isteğine oyalama: sohbet5'ten 147, v04a'dan 30 atıldı) +
   `--parti c` fıkra 2.500 → 1.733; veri `kaan-sohbet-v7` 36.284; `config/kaan-orta-sohbet-3.yaml`. Sonuç: distinct-2 0.762, tekrar-3g
   0.003, ort 13.2 token; ayrıntı (dizin v2) 10/20 (değişmedi); fıkra artık anlatıyor (espri zayıf, 'seninin' yazım hatası sızdı);
   konu anlatımında uydurma sürüyor. Disk: SFT-1 ağırlıkları + SFT-2 en_iyi Drive'a (gdrive:kaan-yedek/deneyler/, check 0 fark +
   MD5) → yerelden silindi. KÖR PUAN: `degerlendirme/kor_tablo.py` → `data/degerlendirme/v04_kor_puanlama.csv` (30 senaryo × v0.3.3/SFT-3,
   anahtar `.anahtar.json` 600); kurucu doldurunca `kor_tablo.py sonuc`. Kapı: doğallık ≥ 3,5/5 ve v0.3.3'ten (3,10) iyi.
   **KÖR PUAN — GEMMA HAKEM (2026-11-22, kurucu Gemma'ya puanlattı; `v04_kor_puanlama_gemma_dolu.csv` 600):** SFT-3 3,13 ↔ v0.3.3 2,47
   (aynı hakem; senaryo başına SFT-3 iyi 15, v0.3.3 iyi 4, eşit 11). Gemma, v0.3.3'ün insan puanından (3,10) sert → mutlak kıyas yok.
   Önyargı: eğitim verisinin çoğunu Gemma yazdı (kendi üslubunu sevebilir). Zayıf: çok_tur 2,0, tekrar_eden 2,0, espri 2,0 (testte
   hâlâ 'bulalım' deyip anlatmıyor), günlük 2,67; güçlü: duygu 4,67, kimlik/anlamsız/bilmeme/selam 3,67. Kapı 3,5 GEÇİLMEDİ.
   Sıradaki: seçme-eleme (Görev 13 Step 3b: 4 aday cevap → Gemma hakem → en iyiyle ince ayar), çok turlu bağlam verisi.
   2026-11-23: seçme-eleme 1 tamam (3.300 bağlam → 1.969 örnek; espri/fıkra/hikâye hakem güvenilmez diye dışarıda). SFT-4 hesap 2'de (kaan-orta-sohbet-4). Ölçüm: Konuşma-Test SFT-3 ile başa baş, ayrıntı 9/20; kör puan (Gemma) SFT-3 4,00 = SFT-4 4,00; SFT-4 bilmemede uyduruyor (3,67 → 2,33) → **ELENDİ, v0.4 adayı SFT-3 kalır.** Sonraki tur: bilmeme/uydurma hedefli veri. SFT-5 (SFT-3 + 1.284 bilmeme + 6.000 tekrar, 2026-11-24): bilmemede uydurma bitti ama genel gerileme; kör puan 3,82 ↔ SFT-3 4,02 → **ELENDİ**. SFT-6: SFT-3 karışımı + kırpılmış bilmeme (%7), tavlamadan; hesap 2'de. SFT-6 kör puan 3,90 ↔ 4,05 (selamlaşma/kimlik sızması) → ELENDİ. SFT-7 (selamsız 977 bilmeme): 3,77 ↔ 4,08 → **ELENDİ**. **v0.4 adayı SFT-3.** Bilmeme DPO ile denendi (2026-11-26, laptop): DPO-1 ELENDİ, DPO-2A kör 3,65 ↔ SFT-3 3,98 ELENDİ, DPO-3 kapıyı geçemedi. Hat hazır (`source/cekirdek/dpo.py`). Teşhis 2026-11-27: bilmeme verisinin ~1/3ü aslında öneri/yardım sorusu, ölçüm de reddi ödüllendiriyordu. Çözüm: `rag/niyet.py` niyet `bilinemez` (sabit dürüst cevap; canlıda 2026-11-27). SFT-8 (bilmemesiz) ≈ SFT-3. **SFT-9** (SFT-8 + Gemma hedefli 2.909: hatırlama/öneri/günlük/anlamsız; laptop): bellek 7/10 ↔ v0.4 0/10, anlamsız 5,00; Gemma kör 3,64 ↔ 3,86 (kayıp bilmemede, kural kapalıyken) → **v0.5 adayı** (`releases/kaan-orta-v0.5-aday`, karma int8 6 blok fp32), kurucu kör 2 bekliyor. SFT-10: + Gemma dürüst bilinemez verisi.
6b. **İnternette arama (2026-11-15 planlandı):** `source/docs/internet_arama_plani.md`. Aşama 1 canlı veri (saat, Open-Meteo hava,
   cümlesi. Model web özetlemez; şablon/kaynak cümlesi. Kriz ve kapı süzgeci önce. Dışarı yalnız arama terimleri gider.
   **Aşama 1 CANLIDA (2026-11-15):** `rag/canli.py`, `tur:"canli"`; tasarıma bildirildi (`adres` alanı). **2a CANLIDA (2026-11-15):** `rag/vikipedi_canli.py` (yerel yanlış/boşsa tr.wikipedia.org). Sırada 2b (Tavily; hesap kurucu+veli).
6c. **v0.4'te çözülecek bilgi cevabı sorunları (kurucu istedi, 2026-11-15).** Ölçü: `data/degerlendirme/ayrinti_sorulari.jsonl`
   (20 soru) + `source/rag/ayrinti_olc.py` → bugün **15/20** (v0.3.3 + çıkarımsal cümle seçimi). Kalan: Atatürk doğum yılı (1879 görüşü),
   Gökkuşağı nasıl oluşur ("bilgi yok"), Kapadokya nerede (yanlış cümle), Taylor Swift tanımı (yanlış ilk cümle), "Neler yapabilirsin?".
   Yapılacaklar: (a) **Dizin v2** — kök neden: `indeks_kur.EN_FAZLA_PASAJ = 6` maddelerin yalnız başını saklıyor. 60 ile
   `data/rag/bilgi_v2.db`'ye kuruluyor (2026-11-15, `agir.sh rag-dizin-v2`, canlı `bilgi.db`'ye DOKUNMAZ). Bitince boyut/arama hızı +
   ayrinti_olc + test_rag; iyiyse API `RAG_DB`'yi v2'ye çevir (modelden bağımsız, v0.4'ü beklemez). (b) **SFT'de kaynaklı cevap**:
   `data/sohbet_rag/rag_sft.jsonl` (48k, metin; v2 tokenizer'la yeniden tokenlaşır) + Gemma'yla ~8–10k **ayrıntı sorusu** (giriş dışı
   pasajlardan "annesi/nüfusu/ne zaman/nerede"; %20 cevapsız → "Verilen kaynaklarda bu bilgi yok.") + yetenek cevapları ("Neler
   yapabilirsin?"). (c) **Kapı:** v0.4 modeli kaynaklı modda ayrinti_olc ≥ 18/20 ve çıkarımsal yoldan iyi değilse ayrıntı soruları
   çıkarımsal yolda kalır (soru türüne göre seçilir). Tanım sorularındaki doğrudan ilk cümle yolu kalır.
7. **Görev 13** SFT + seçme-eleme turları (Gemma hakem) + ölçüm kapısı; v0.3.3 seçicide kalır (`config/modeller.json`), `kaan-api` MemoryMax 3G.
- Sentetik üretimde sıcaklık **0.8** (0.7 kopyayı artırdı).
8. **Yetenek modelleri + orkestra + Alfabe premium (kurucu, 2026-11-22):** v0.4 yayınından SONRA. Plan `products/ALT_MODELLER_VE_PREMIUM.md`.
   Sıra: hukuk → makale → şiir → mat/fiz/kim. Öneri: tek taban + LoRA ekleri. Hukukta yalnız RAG + madde alıntısı.
   Premium = Alfabe aboneliği, "1 zurna dürüm" fiyatı (öneri: medyan + TÜFE lokanta endeksi). Şirket ve ödeme altyapısı olmadan açılmaz.
9. **Ceren (görsel):** ayrı oturum `local_cbcc238e…` ("ceren"). Planı `products/ceren/` altında, BLUEPRINT'teki Ceren bölümünü o oturum yazar.
   Kaggle GPU kullanmadan önce PM'e sorar. "Sıfırdan" sözü hatırlatıldı (hazır VAE kullanılırsa aile dışı).
10. **Disk (2026-11-22):** kök disk 128 GB SATA M.2, %91 dolu. Anakart PEGATRON H110D4-P1'de 4 SATA yuvası var, 1'i dolu.
    Öneri (2026-11-22, sunucu fotoğrafına göre düzeltildi): kasada yalnız bir 2.5" SATA yuvası var, 3.5" HDD sığmaz → 1 TB 2.5" SATA SSD (~5,8–6,3 bin TL) ya da evdeki eski bir dizüstü diski (bedava). Disk gelince `/srv/depo` olarak bağlanır; buraya `data/`, eski deneyler ve `/srv/backups` taşınır. Acil yer: Drive'da doğrulanmış yerel yedek kopyaları silinir (kurucu onayıyla).
    Yerel yedek şimdi aynı diskte duruyor, disk ölürse yedek de gider.
11. **Premium yapısı (2026-11-23):** `source/premium/` (planlar, abonelik deposu, Play çevirisi, Dürüm Endeksi; ödeme KAPALI, test modu `KAAN_PREMIUM_TEST=1`). Oturumlar arası iş bölümü `products/PREMIUM_SOZLESMESI.md`. Ödeme yolu: yalnız Google Play, veli adına, GVK 20/B (`ALT_MODELLER_VE_PREMIUM.md` §7). Kapı/arayüz/mobil kabuk kısmı yapılmadı.

## 5. Kullanıcıdan bekleyenler (hatırlat, zorlama)
- RAR: Drive'da (`gdrive:Kaan-yedek/meb/kitaplar.rar` + `.sha256`; SHA-256 Drive'dan okundu, yerelle aynı) → yerel `kitaplar.rar`
  SİLİNDİ (2026-10-19 21:40, kullanıcı onayıyla). Geri lazım olursa: `/srv/shared/tools/rclone copy gdrive:Kaan-yedek/meb/ data/kaynak/meb/`.
  Fazladan kurulan `~/.local/bin/rclone` kaldırıldı; tek rclone `/srv/shared/tools/rclone`.
- n8n/Docker KALDIRILDI (2026-10-19, kullanıcı): konteynerler, veri, zrok-tunnel, docker/containerd kapalı; +3 GB.
- Alfabe ailesi (`products/ALFABE_AILESI.md`, 2026-10-19; API'de `gorevli` alanı eklendi: bilig/ukus/null): Kaan şef; Ceren görsel, Bilge makale; görevliler Ukuş/Bilig/Körk/Bitig/Sav.
  Çekirdek cevabı dosyanın sonunda (görevliler ayrı model değil). KARAR (kullanıcı, 2026-10-19): "sıfırdan Türkçe" sözü aynen kalır;
  kod ve matematik/fizik gösterimi "terim" kategorisinde sayılır, söze aykırı değil, ayrıca duyurulmaz.
- Tasarıma iletilecekler (iletildi mi belirsiz): model seçici (`/v1/modeller`), `dinleniyor` hata kodu, `sicaklik` gönderme, rıza kutuları boş + ayrı metin.
- **Kaggle veri kümesi paylaşımı:** YAPILDI (2026-10-21; Tiyatrotist, wpleara, VolqanDev "Can view"); hesap 2–4'ten `datasets files` ile doğrulandı.
- **Yer açma:** BİTTİ (2026-10-24): 10 klasör Drive'da doğrulanıp silindi (`gdrive:kaan-yedek/arsiv-sunucu/`), boş yer 18 → 58 GB.
  Derleme gerekirse: `rclone copy gdrive:kaan-yedek/arsiv-sunucu/data/ham_v3/derleme data/ham_v3/derleme`.
  Sırada (OCR bitince, onayla): `data/kaynak/meb/acik` (11 GB, Drive'da RAR var) + `tmp/ocr_toplu`.
- **Drive bağlantısı 26 Eki–16 Kas KOPUKTU** (invalid_grant). 2026-11-16 kurucu onayıyla yeniden bağlandı (ortak rclone kimliği, ters SSH
  tüneliyle PC tarayıcısından: `ssh -R 53682:127.0.0.1:53682 kurucu@<PC>` + `rclone config reconnect gdrive:`). Drive 5 TB, ~4,8 TB boş.
  `yedekle.sh` artık `/srv/backups/arsiv`'i de `gdrive:kaan-yedek/arsiv`'e yükler (önceden büyük model hiç Drive'a gitmiyordu).
- **Kendi rclone client_id'si (ARTIK ACİL — ortak kimlik 2026 içinde kapanıyor, bağlantı yine kopabilir):** Google Cloud'da OAuth istemcisi (Desktop) → `rclone config` gdrive'a
  client_id/secret + yeniden yetkilendirme. Kullanıcı yapar (hesap işlemi); ortak kimlik kapanınca Drive yedeği durur.
- **SSB EVREN** (evren.ssyz.org.tr, kullanıcı kayıtlı, 2026-11-04 araştırıldı): eğitim yalnızca YOLO/RT-DETR (görsel), veri seti
  yalnızca görsel/DICOM ("Metin, Ses ... şu an kullanıma açık değildir") → Kaan orada EĞİTİLEMEZ. 1000 CR başlangıç; LLM API
  (GLM, DeepSeek, Qwen, MiMo, Gemma; OpenAI uyumlu; 1 Kas'a dek ücretsizdi). Tek olası fayda: Gemma'yı öğretmen/hakem olarak buradan
  çağırıp Kaggle kotası korumak — ÖNCE "LLM Gateway Kullanım Şartları" (API anahtarıyla `/v1/terms/text`) çıktıyla eğitimi yasaklıyor
  mu okunmalı + üyelik sözleşmesi/KVKK (yaş). Ürün EVREN'e bağımlı olmaz; "SSB ortaklığı" denmez.
  2026-11-04: anahtar `/srv/secrets/kaan/.env.evren` (EVREN_API_KEY; ASLA yazdırma), taban `https://evren-llmapi.ssyz.org.tr/v1`.
  Şartlar v1 okundu → `source/docs/evren_llm_sartlari_v1.md`: çıktıyla eğitim YASAĞI YOK (yalnız model lisansları geçerli),
  yaş maddesi yok, "hukukça gözden geçirilmemiş taslak", istem/yanıtlar "korpus" olarak toplanabilir (`llm_corpus_consent`).
  KARAR (kurucu, 2026-11-04): EVREN KULLANILMAYACAK. Şartlar kabul edilmedi; anahtar sitede iptal + yerel dosya silinecek (kullanıcı).
  Yeniden gündeme gelirse: metin veri seti/eğitim açılırsa ya da şartlar hukukça kesinleşirse bakılır.
- TÜBİTAK **2204-A** (son 4 Ocak 2027; danışman öğretmen gerekir) — başvuru dosyası birlikte hazırlanacak. Google TRC formu (kullanıcı doldurur). Destek notu `source/docs/destek_firsatlari.md`.
- Form yanıtları (`python -m veri.karantina al`), podcast izinleri, v0.4.5 "yarı tokenizerli eğitim modeli" fikrini kullanıcı anlatacak (kendi icadı; önce dinle).

## 6. Tuzaklar
- 2026-10-29: son.pt indirmesi 1.9/3.2 GB'ta koptu (ChunkedEncodingError), yönetici parçayı yine "bitti" saydı → sonraki parça son.pt
  bulamadı, 3 hata, eğitim 3,5 gün durdu. Şimdi `cikti_indir.py` Range ile 6 kez sürdürür; yönetici son.pt yoksa parçayı bitmiş saymaz.
- `kaggle kernels output` dosyayı belleğe alır (3.3 GB son.pt → sunucu OOM) → `bulut/cikti_indir.py` (akışlı; `kaggle.sh --py`). Eski kernel
  sürümünün çıktısı: aynı SDK'da `ApiDownloadKernelOutputRequest(version_number=…)`.
- `datasets version` 537M ckpt'de 403 verdi; yarım kalan `create` 0 baytlık "ready" küme bırakır → yönetici parça başına YENİ küme açar,
  boyut eşleşince hazır sayar. Küme ADI (title) hesap içinde tekil: deneme `kaan-orta-ckpt-*` adlarını aldı → gerçek koşu
  "title already in use" ile 3 kez düştü (2026-10-25); şimdi `kaan-orta-son-*`, CLI hata yazısında hemen vazgeçer (çıkış kodu 0 dönüyor).
  `checkpoint_yukle` CPU'ya açar (GPU'ya açınca devamda CUDA OOM).
- rclone ortak client_id (proje 202264815644) Drive API'de dakikalık kotayı aşıyor (403 rateLimitExceeded, 2026-10-22): büyük kopyalar
  ~10 kat yavaş (derleme 12 GB ≈ 17+ sa). Küçük günlük yedek etkilenmiyor. Çözüm: kullanıcının kendi Google OAuth client_id'si (§5).
- Disk XFS + coreutils 9 `cp` → kopyalar reflink (ortak blok): `du` yedekleri 16 GB gösterir ama gerçekte ~yer kaplamaz; silinen klasörün
  yeri, onu paylaşan yedekler dönene kadar (5 yedek ≈ 30 sa) tam açılmaz. Gerçek boş yer için `df`.
- `pkill -f`/`pgrep -f` kendi kabuğunu eşleştirir → `[x]` desen ya da PID. Foreground `sleep` engelli → `until …; do sleep; done`.
- Spawn alt süreci stdin betikten çalışmaz → betiği dosyaya yaz. `python -I` PYTHONPATH'i yok sayar → `sys.path.insert`.
- OGM zip'lerinde "index.html" adlı ikili video var (OOM'a yol açtı). Fedora 7zip RAR açmaz → `unar`.
- T4'te bf16 yok (fp16 + GradScaler). 537M olağan AdamW ile sığmaz → adamw8bit.
- Gemma-4 ÇIKARIMI fp16'da NaN verir (boş metin, hep pad, hata YOK) → fp32 hesap. Kaggle'da ilk sayfanın çıktısına bak, sessiz bozulur.
- API değişince kaynaksız VE kaynaklı yolu 8750'den canlı dene. `products/` git'te değil.
- API'yi yeniden başlatmadan önce: yedek al (`tmp/kaan_api.py.*`), `pytest > dosya; echo $?` (`| tail` çıkış kodunu YUTAR),
  yeniden başlatmayı sağlık kontrolü + otomatik geri alma ile yap. 2026-10-19: `@app.post` ile `def` arasına fonksiyon girdi → ~1 dk kesinti.
- Kaggle: `--hizlandirici NvidiaTeslaT4` VER (2×T4 gelir). Vermeyince iş saatlerce QUEUED kaldı (2026-10-19).
- Kaggle betiğine MB'lık girdi gömme → `SaveKernel 400`; büyük girdi özel veri kümesiyle (`kaggle_is.py betik --veri <ad>`).
  Başarısız push bile slug adını ayırır (aynı adla veri kümesi açılamaz).
- Kaggle veri kümesi: ~1.400 ayrı dosyada CreateDataset 504 verir ve küme OLUŞMAZ (status 403) → tek zip yükle.
  Kernel slug'ı veri kümesiyle aynı olamaz (SaveKernel 409). `kernels logs` iş sürerken boş döner.
- Kullanılmayan Wi-Fi kartı PCIe hata seli yapıyordu → udev kuralıyla kapatıldı (`/etc/udev/rules.d/90-kaan-wifi-kapat.rules`).

## 7. Mobil (Android) — mobil oturumu yazar (2026-11-01)
Yeni, ayrı sohbet: **mobil uygulama mimarı/orkestratör**. Kodu Sonnet alt ajanları yazar (kullanıcı kararı: geliştirmede Opus yok).
Yalnız `products/mobil/` (kendi git deposu, dal `ana`); `arayuz/`, `kapi/`, API, nginx'e DOKUNMAZ. Tasarım belgesi:
`products/mobil/docs/superpowers/specs/2026-11-01-kaan-mobil-tasarim.md` (ONAYLANDI 2026-11-01); uygulama planı
`products/mobil/docs/superpowers/plans/2026-11-01-kaan-mobil-v1.md` (14 görev, M0–M6; kullanıcı incelemesinde).
- **Kararlar:** Kotlin + Jetpack Compose, Android 13+ (API 33), APK dağıtımı; derleme kullanıcının bilgisayarında (sunucuya JDK/SDK
  KURULMAZ). Ses = **sesle yaz + sesli oku**: konuşma tanıma **yalnız cihaz içi** (bulut asla; KVKK yurt dışı aktarım, §3),
  okuma Android TTS yalnız çevrimdışı Türkçe ses. Gemini tarzı alttan açılan panel. v1: giriş, tek sohbet, kaynak satırı, hak, ses.
- **Sunucu değişikliği GEREKMİYOR.** Uygulama `https://kaan.tiyatrotist.com.tr/v1` üzerinden web'le AYNI sözleşmeyi kullanır
  (`ARAYUZ_KURALLARI.md`): `oturum/davet`, `oturum/cikis`, `ben`, `saglik`, `model`, `sohbet` (akış). Çerez oturumu, köken denetimi yok.
  **Çekirdek/tasarım: bu uçların alanlarını, akış olaylarını (`kaynaklar/sira/parca/bitti/hata`, `: canli` nabzı) ya da hata
  kodlarını değiştirirseniz buraya bir satır not düşün** — mobil uygulama mağazasız güncellendiği için eski sürümler sahada kalır.
- **Tasarım/kapıya istek (isteğe bağlı, acil değil):** `kapi.py` `cihaz_adi()` `KaanAndroid/<sürüm>` tarayıcı kimliğini "Kaan · Android"
  diye tanısın (şu an "bilinmeyen" görünür; işlevi etkilemez).
- **Sıra:** M0 iskelet (TAMAM — `147a422`) → M1 `:mantik` (TAMAM — `ae9f70d`) → M2 ağ+giriş+sohbet (TAMAM — tablette sahte ve 2026-11-02 gerçek sunucuyla girildi) → M3 alt panel+ayarlar (TAMAM — tablette) → M4 cihaz içi dinleyici (kod tamam; gerçek konuşma denemesi bekliyor) → M5 okuyucu (kod tamam `bcd09cd`; cihazda bekliyor) → M6 erişilebilirlik+YAYIN.md (kod tamam `f455dce`) → son bütün-dal incelemesi ve düzeltmesi (TAMAM — `d4ba75d`, 43 test). Cihazda doğrulandı (2026-11-02, `96e71a6`): konuşma, cümle cümle okuma, uçak kipi, %200 yazı, açık tema. Bekleyen: TalkBack, hemen gönder, imzalı APK (R8) başka telefonda.
- **v2 — site eşitliği (2026-11-03/04, kurucu onayı):** sitedeki tüm kullanıcı işlevleri + yönetim paneli + "Kaan'a sor" (başka uygulamada seçilen metni yazı alanına düşürür). Taş motoru `tas.js`'in birebir Kotlin aktarımı (Node'la üretilmiş altın piksellere karşı testli), çoklu sohbet (v1 sohbeti kayıpsız taşındı), cevap ayarları, geri bildirim (rıza kuralları `GERI_BILDIRIM_SOZLESMESI.md`), hesap/cihazlar, uygulama içi başvuru, uygulama içi yaş doğrulama (CameraX; yeni izin KAMERA, kareler yalnız bellekte), yönetimin 4 sekmesi. Spec `products/mobil/docs/superpowers/specs/2026-11-03-kaan-mobil-v2-tasarim.md`, plan `.../plans/2026-11-03-kaan-mobil-v2.md`. Sunucu değişikliği YOK; mobil yeni uçları da kullanıyor: `/v1/oturum/cihazlar`, `/v1/oturum/cihaz/{id}`, `/v1/riza`, `/v1/paylas*`, `/v1/basvuru*`, `/v1/yas/*`, `/v1/yonetim/*`. **Bu uçların alanlarını değiştiren oturum buraya not düşsün.**
- **v2 durumu (2026-11-04):** KOD TAMAM `17244f0` (sürüm 0.2.0; 25 görev + son inceleme). Tablette F1–F3 tam, F4–F7 gerçek sunucuda yalnız okuma doğrulandı. Bekleyen: kamera/geri bildirim/başvuru cihaz denemesi, imzalı APK + yayın parmak izi.
- **Tasarım oturumuna istek (App Links):** `https://kaan.tiyatrotist.com.tr/.well-known/assetlinks.json` yayımlansın (`Content-Type: application/json`, nginx `location = /.well-known/assetlinks.json`). İçerik `products/mobil/docs/assetlinks.json` (hata ayıklama parmak izi dolu; yayın parmak izi imzalı APK üretilince eklenecek). Dosya konana kadar davet/doğrulama bağlantıları tarayıcıda açılır, uygulama etkilenmez. Güvenlik notu: uygulamada davet bağlantısı kodu yalnız alana yazar, otomatik giriş yapmaz.
- **Kapıya hatırlatma:** mobil `User-Agent: KaanAndroid/<sürüm>` cihaz listesinde "Tarayıcı · Android" görünüyor; `cihaz_adi()` "Kaan · Android" diye tanırsa iyi olur (isteğe bağlı).

## 8. Ceren (görsel) — Ceren oturumu yazar (2026-11-22)
Ayrı oturum; yalnız `products/ceren/`, `source/ceren/` ve veri için `data/ceren/` (PM onaylı; **disk gelene kadar ≤ 5 GB**, hat denetler).
- **Plan:** `products/ceren/PLAN.md`. Öneri ve PM kabulü **(a) her parça sıfırdan:** akış eşleştirmeli DiT ~130M + **kendi VAE'miz**
  (`source/ceren/vae.py`, 69,9M, f8, 16 kanal; eğitimde VGG/LPIPS yok) + metin kodlayıcı **Kaan v0.4 tabanı** (598,7M — gömme çıkışla
  paylaşıldığı için benzersiz 537,3M; tokenizer v2 48k; ağırlıklar `workspaces/kaan-orta-sohbet-3` yalnız okunur, Kaggle'da hesap 2'deki iş
  çıktısından bağlanır). (b) hazır bileşenli = aile dışı deney.
- **VAE karar kuralı (PM):** FLUX.1-schnell VAE yalnız ölçüt (`ostris/Flex.1-alpha` Apache-2.0 kopyası; resmî depo şart kabulü istiyor).
  kurucu'nın %5'lik setinde (sunucuda ölçülür) PSNR farkı ≤ 2 dB ve göze bulanık değilse Ceren-1 bizim VAE'mizle; değilse FLUX'a geçiş
  kurucu'ya sorulur ve Ceren-1 "aile dışı deney" olur. VAE, DiT'ten önce kesinleşir.
- **Veri:** PD12M'den CC0/PDM dış mekân (Kaggle'da indirilir) + kurucu'nın fotoğrafları (300 → 2.000 → 5.000). Metin yalnız Türkçe.
- **Hat:** `source/ceren/alma.py` (JPEG/DNG → kalite → kopya → 1:1 → yüz/plaka bulanık → 480/720 PNG, EXIF/GPS yok → manifest; 5 GB sınırı).
  Testler `PYTHONPATH=source runtime/venv/bin/python -m pytest -q source/ceren` (21 geçiyor). Modeller `products/ceren/modeller/`, rawpy
  `products/ceren/pyek/`. C1: `agir.sh ceren-alma env PYTHONPATH=source runtime/venv/bin/python -m ceren.alma` (PM onaylı, fotoğraflar gelince).
- **C2 pilotu GÖNDERİLDİ (2026-11-22 ~18:40):** `tiyatrotist/ceren-c2-pilot` (hesap 2, 2×T4, ≤4 sa 45 dk; PM sınırı bu hafta 5 sa).
  GPU0 kendi VAE'miz (~3,5 sa, öğrenme eğrisi), GPU1 FLUX ölçütü + 100 görselde Gemma-4 E4B/12B Türkçe açıklama. Gönderici
  `source/ceren/c2_gonder.py` (kaggle_is.py değiştirilmeden `betik`). İndir: `kaggle_is.py --hesap 2 indir --slug ceren-c2-pilot --hedef data/ceren/kaggle/c2`.
- **Silme kuralı (kurucu):** silmeden önce doğrulanmış yedek: `/srv/shared/tools/rclone copy` → `gdrive:kaan-yedek/ceren/...`, `rclone check`
  0 fark ve MD5 eşleşmesi, sonra sil. 5 GB'a sığıyorsa hiç silme. rclone token/client alanları asla yazdırılmaz. C2 çıktısı (~400 MB) sığıyor → silinmez.
- **Hesap:** 480'e kadar (a) ~280–310, (b) ~250–270 GPU-oturum saati; tek hesapla ~10 hafta. Tarih verilmez.
- **Sıra:** C0 (TAMAM) → C1 ilk 300 foto → C2 pilot (SÜRÜYOR) → C3a VAE kararı + tam VAE (~30–40 sa) → C3b mini DiT + Kaan kodlayıcı →
  C4 Ceren-1 480 → C5 hız, Körk, uç → C6 720, yazı.
- **Ürün notu:** Kaan (Ukuş) → **Körk** (Kaan'ın modu; verisi Ceren hattının `kisa → uzun` açıklamaları) → Ceren (`POST /v1/ceren/uret
  {tarif, boyut}` → PNG, taslak). Sohbet cevabında `gorevli: "kork"` + `uye: "ceren"` (kesinleşince ARAYUZ_KURALLARI'na).
- **Fotoğraf alma (PM, 2026-11-22):** kurucu Drive'a yükler (`gdrive:Ceren-fotograflar/<tarih>/`, JPEG+DNG; asılların yedeği Drive). Sunucuya
  yalnız JPEG: `rclone copy gdrive:Ceren-fotograflar/<tarih> data/ceren/gelen/<tarih> --include "*.{jpg,jpeg,JPG,JPEG}"`. SSH/scp yolu iptal.
  Open Camera kuruldu. Klasör 2026-11-22'de henüz yok.
  **Ağ taraması ve bilinmeyen makinede oturum denemesi YAPILMAZ** (PM, 2026-11-22: evdeki başkasının cihazı olabilir).
