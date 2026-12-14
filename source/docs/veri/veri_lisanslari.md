# Veri lisansları ve kararlar (Görev 6 Step 2; ilk sürüm 2026-10-15)

Karar sütunu: `kullan` / `kullanma` / `onay bekliyor` (kullanıcı). Hukuki görüş değildir.
"Doğrulama" sütunu, iddianın bizim tarafımızdan kontrol edilip edilmediğini söyler.

## A. Zaten kullandıklarımız
| Kaynak | Ne için | Lisans | Doğrulama | Karar |
|---|---|---|---|---|
| Türkçe Vikipedi dökümü | ön eğitim, ince ayar, RAG | CC BY-SA 4.0 | kullanılıyor | kullan (atıf) |
| Vikisözlük | ince ayar, RAG | CC BY-SA | kullanılıyor | kullan (atıf) |
| Vikikaynak (4.168 eser; Ömer Seyfettin hikâyeleri, Nutuk, Aşk-ı Memnu dahil) | ön eğitim, RAG | kamu malı / CC BY-SA | dizinde görüldü (2026-10-15) | kullan |
| FineWeb-2 `tur_Latn` (= süzülmüş Common Crawl) | ön eğitim (**v0.4'ün asıl hacim kaynağı**) | ODC-By | kullanılıyor | kullan (atıf) |
| Belleten (TTK, DergiPark) | (yalnız v0.1–v0.3 ön eğitimi) | **belirsiz** | — | **kullanma** (karar 2026-10-15; `veri.diyalog.YASAK_KAYNAKLAR`) |
| TDK sözlüğü | (yalnız v0.1–v0.3 ince ayarı) | hakları TDK | — | **kullanma** (karar 2026-10-15; `veri.diyalog.YASAK_KAYNAKLAR`) |

## B. Kullanıcı araştırması (2026-10-15, Google yapay zekâ cevabı; ekran görüntüleri `data/kaynak/arastirma/`)
| Öneri | Bizim kontrol | Öneri kararı |
|---|---|---|
| Telif süresi ölümden sonra 70 yıl | Doğru (FSEK m.27; tüzel kişide aleniyetten 70 yıl) | — |
| "Kişisel/hobi kullanımda adil kullanım (fair use) olur" | **Yanlış/uygulanamaz:** fair use ABD kavramı; Türkiye'de yok, FSEK'in dar istisnaları var. Kaan **beta ile başkalarına açılıyor**, "kişisel kullanım" sayılmaz. | — |
| Podcast/ses verisi; Common Voice, LibriSpeech, MSP-Podcast | Kaan **metin** modeli; ses veri seti gereksiz. LibriSpeech ve MSP-Podcast **İngilizce**. Common Voice'un yalnızca **CC0 Türkçe metin cümleleri** işe yarar (planda zaten aday). | podcast: kullanma · CV cümleleri: kullan (kısa günlük cümle) |
| Eski gazeteler (telif dolmuş) | Doğru ama eksik: 1928 öncesi **Osmanlıca (Arap harfli)**; imzalı yazılarda yazarın ölüm tarihi ayrı sayılır. Ayrıntı: `telifi-gecmis-kaynaklar.md` | onay bekliyor (düşük öncelik) |
| Kanun, yönetmelik, mahkeme kararları | Doğru (FSEK m.31). Sohbet için faydasız (hukuk dili). | düşük öncelik |
| Belediye/bakanlık açık veri portalları | Çoğu sayısal tablo, az metin; her portalın kendi lisansı var. | kullanma (değer düşük) |
| Sentetik veri GPT-4/Claude ile | **Proje kuralı: hayır.** Bu hizmetlerin şartları çıktılarıyla rakip model eğitimini kısıtlıyor (araştırmanın kendisi de bunu belirtiyor). Yalnızca Apache-2.0/MIT açık model. | kullanma |
| Kullanıcı izinli veri (KVKK) | Doğru; bizim geri bildirim sistemi tam bu (`products/GERI_BILDIRIM_SOZLESMESI.md`). | kullan (rızayla) |
| Ömer Seyfettin (ö.1920), Tevfik Fikret (ö.1915), M. Akif (ö.1936), Halid Ziya (ö.1945), Nutuk | Ölüm yılları doğru, eserler serbest. **Ama** bu eserler aslen Osmanlıca; modern Latin harfli **sadeleştirilmiş** baskılar editörün işleme eseri olabilir → yalnızca Vikikaynak sürümleri. Bir kısmı zaten elimizde. Dil ağır/eski: sohbete katkısı az. | kullan (Vikikaynak'tan) |
| Sabahattin Ali (ö.1948) romanları | Telif 2019'da doldu; Latin harfli yazılmış, **modern ve diyaloglu düzyazı** (sohbet tonuna en yakın öneri). Vikikaynak'ta romanları **yok**. Temiz dijital metin bulmak gerekir; hacim küçük (~0,5 milyon token). | onay bekliyor (kaynak metin bulunursa kullan) |
| HF `TURKCELL/TURKCESEM` | **Hugging Face'te bulunamadı** (2026-10-15 API araması) | — (yok) |
| HF `boun-tabi-LMTuRK` | **Veri seti bulunamadı**; benzer `boun-tabi/nli_tr` (karışık lisans, "other" dahil), `boun-tabi/squad_tr` (**CC BY-NC-ND**: türev/ticari yasak) | kullanma |
| HF `turkish_news_corpus` | **Bulunamadı**; benzer adlı küçük setlerin çoğunda lisans yok | kullanma |
| Kaggle tweet / ürün yorumu veri setleri | "Açık lisans" çoğu zaman yükleyicinin beyanı; tweet/yorumun hakları yazarında, kullanıcı adları kişisel veri. | kullanma (tek tek doğrulanmadıkça) |
| Common Crawl Türkçe süzme | Doğru; **zaten FineWeb-2 ile** yapıyoruz (daha iyi süzülmüş). | kullan (FineWeb-2) |

## C. Görev 6 adayları (sohbet verisi)
| Kaynak | Lisans | Doğrulama | Karar |
|---|---|---|---|
| İnsan yazımı diyaloglar (siz + arkadaşlar) | bize ait | — | kullan |
| Geri bildirim "ideal cevap"ları | rızalı (eğitim izni) | sistem kurulunca | kullan |
| Tatoeba Türkçe cümleler | CC BY 2.0 FR (bilinen) | indirirken kaynağından teyit edilecek | **kullan** (onay 2026-10-15; atıf) |
| Common Voice Türkçe metin cümleleri | CC0 (bilinen) | indirirken kaynağından teyit edilecek | **kullan** (onay 2026-10-15) |
| Yayımlanmamış deneme podcast bölümleri (kullanıcının arkadaşı yaptı, yalnız kullanıcıya gönderdi; mp3 → `data/kaynak/podcast/`) → Whisper (MIT) ile yazıya döküm | hak sahibi: yapımcı + bölümlerde konuşan herkes | **yazılı izin** (mesaj yeterli; metin aşağıda) | izin gelince **kullan** (ön eğitim, konuşma dili) |
| OPUS OpenSubtitles tr | belirsiz | — | kullanma (onay yoksa) |
| Qwen3.5 (0.8B–122B; Qwen org) ile sentetik diyalog | **Apache-2.0** | HF API, 2026-10-15 | aday (Step 3: Türkçe kalite denemesi) |
| Gemma 4 (12B, 26B-A4B, 31B; google org) ile sentetik diyalog | **Apache-2.0** | HF API, 2026-10-15 | aday (Step 3) |
| Gemma 3 / Gemma 3n | "gemma" özel lisansı (Apache/MIT değil; türev model şartları) | HF API, 2026-10-15 | **kullanma** |

**Hacim gerçeği:** Buradaki kaynakların hiçbiri v0.4'ün ~6 milyar tokenlık ön eğitim ihtiyacını tek başına karşılamaz; o hacim FineWeb-2'den gelir (Görev 9).
Sohbet becerisi ise yalnızca C bölümünden (diyalog verisi) gelir; A/B'deki metinlerin hiçbiri diyalog değildir.

## D. Podcast izin metni (yapımcının göndereceği; WhatsApp mesajı yeterli, ekran görüntüsü `data/kaynak/podcast/IZIN/` altına)
> Gönderdiğim podcast deneme bölümlerinin yazıya dökülerek Kaan yapay zekâ modelinin eğitiminde kullanılmasına (modelin ticari
> kullanımı ve açık kaynak olarak yayımlanması dahil) izin veriyorum. Bölümlerde konuşan herkes bu kullanıma onay verdi.
> Ses dosyaları paylaşılmayacak; yalnızca yazıya dökülmüş metin kullanılacak.

İşleme kuralları: ses dosyaları yalnız bu sunucuda (`data/kaynak/podcast/`, izin 700), buluta/Drive'a gitmez; döküm doğrulanınca
istenirse silinir. Dökümde özel kişilerin adı, telefon, adres vb. kişisel veri süzgecinden geçer (`veri.diyalog.dogrula` kalıpları).


## C. Konu verisi (matematik, fizik, kimya, tarih — spec §5, 2026-10-18)
| Kaynak | Ne için | Lisans | Doğrulama | Karar |
|---|---|---|---|---|
| MEB / OGM Materyal kitapları (PDF, kullanıcı iletir; `data/kaynak/meb/`) | ön eğitim, konu anlatımı SFT | MEB | **kullanıcı beyanı (2026-10-18):** okul müdürü üst makamlara bildirdi, MEB/OGM'nin bilgisi var, sorun yok | kullan (eğitimde). **Ham metin açık kaynak veri setine KONMAZ** (künyede "her hakkı saklıdır, yayımlanamaz" ibaresi var); künye sayfaları (kişi adları) eğitime girmez |
| Üniversite açık ders malzemeleri (Ankara Ü. ANKADEM, Atatürk Ü. ADM, TÜBA Açık Ders) | ön eğitim (konu metni) | CC BY-NC-SA (ticari olmayan) | sitelerde belirtilmiş (2026-10-18) | kullan, **`lisans: nc` etiketiyle** (ticari bir sürüm çıkarsa derlemeden çıkarılabilsin) |
| Anadolu Ü. Açıköğretim e-kitapları | — | açık lisans YOK (yalnız ücretsiz erişim) | 2026-10-18 | kullanma |
| Vikikitap (tr.wikibooks) | ön eğitim | CC BY-SA | — | kullan (atıf) |
| OpenStax (İngilizce) → makine çevirisi | — | CC BY | — | **kullanma**: veri kuralı makine çevirisi kokan veriyi dışlar; Türkçe özgün kaynaklar (MEB/OGM, üniversite) yeterli |
| Program üretimi matematik (`veri/matematik.py`) | ön eğitim, SFT | bizim üretimimiz | — | kullan |
