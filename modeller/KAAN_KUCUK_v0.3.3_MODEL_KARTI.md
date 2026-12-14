# Kaan-küçük v0.3.3 (YAYINDA, 2026-10-16; geliştirme adı v0.3.3b)

Sıfırdan, yalnızca Türkçe verilerle eğitilmiş 109.5M parametreli küçük bir dil modeli (GPT, RoPE+SwiGLU+RMSNorm,
32 bin parçalı Türkçe Unigram tokenizer, bağlam 1024). Mimari ayarları `model.pt` içinde gömülüdür.

## Eğitim
- **Ön eğitim:** 15.000 adım ≈ 1.97 milyar token (617M tokenlık verinin ~3.2 turu), 2×Tesla T4, ~20.7 saat (Kaggle ücretsiz kota).
  Doğrulama kaybı 3.27 (perplexity 26.4). v0.1 ile aynı ön eğitim.
- **İnce ayar (sohbet) v0.2:** 4.500 adım, ~66 bin örnek: ~38 bin Vikipedi tanım cümlesi (önemli/uzun maddeler; sağ kişiler
  hariç), 30 bin Vikisözlük tanımı, 1.2 bin TDK tanımı, 95 elle yazılmış genel bilgi, 20 kimlik örneği.
- **Veri kaynakları ve lisanslar:** Vikipedi/Vikisözlük (CC BY-SA), Vikikaynak (kamu malı/CC BY-SA), FineWeb-2 tur_Latn (ODC-By),
  Belleten (TTK, DergiPark; lisans açık değil, iç eğitim), TDK sözlüğü (az miktar; hakları TDK'ya ait).

## Değerlendirme (el ile, küçük örneklem)
- Kimlik, selamlaşma, kısa tanım ve örnek cümle üretimi: **iyi**. v0.1'deki tekrar döngüleri ve sözlük-üslubu kayması büyük
  ölçüde giderildi ("Türkiye'nin başkenti" artık doğru).
- Eğitimde görülen konularda cevaplar çoğunlukla doğru; **görülmeyen** 8 Vikipedi konusunda cümle türü doğru (şirket, filozof,
  oyun, şarkıcı) ama ayrıntıların çoğu **uydurma** (yıl, ülke, kurucu): ör. Ericsson, World of Warcraft, I. Dünya Savaşı, George Best.

## Sınırları (önemli)
- **Olgusal olarak güvenilmez**; makul görünen ama yanlış ayrıntılar üretir. Önemli bilgiler başka kaynaktan doğrulanmalı.
- Akıl yürütme, hesap, uzun metin tutarlılığı zayıf. Gerçek kişiler hakkındaki ifadelere güvenmeyin.

## Lisans / yayın notu
Ön eğitim ve ince ayar verisinde TDK sözlüğü (az miktar) ve Belleten (TTK, lisansı açık değil) bulunur. Bu verilerin hakları ilgili kurumlara aittir; ağırlıkları ticari amaçla kullanmadan önce hukuki görüş alın. Kod MIT lisanslıdır.

## v0.3 farkı: kaynaklı (RAG) mod
- v0.2 üzerine 2.000 adım RAG ince ayarı (48 bin "Kaynak … Soru:" örneği, ~%10 "Verilen kaynaklarda bu bilgi yok." örneği).
- **Kaynaklı mod** (API `kaynakli: true`): Soru yerel Vikipedi dizininde (458 bin madde) aranır, ilk 3 pasaj modele verilir;
  cevapla birlikte kaynaklar döner. Tanım sorularında (X nedir/kimdir) cevaplar kaynağa dayalıdır: görülmeyen 8 konunun 7'sinde doğru.
- Kaynaksız modda v0.2 ile benzer (kimlik, selamlaşma, başkent doğru; "örnek cümle" biraz geriledi).
- **Sınırlar:** Spesifik sorularda (ne zaman, kaç) kaynakta cevap olsa bile model "bilgi yok" diyebilir; bu durumda API kaynaktan
  ilgili cümleyi aynen gösterir (`tur: "kaynak_cumlesi"`). Arama yanlış maddeyi getirirse model yanlış maddeyi özetler.
  Güncel bilgilere (hava, kur, saat) erişemez; sabit bir uyarıyla yanıt verir.

## v0.3.1 farkı (model AYNI; değişen arama ve cevap yolları)
- **Çok kaynaklı dizin:** Vikipedi (458 bin madde) + Vikisözlük (77 bin girdi) + Vikikaynak (4 bin eser: türkü, şiir, kanun, antlaşma).
  Soru türüne göre yönlendirme: "ne demek/anlamı" → Vikisözlük; türkü/şiir/kanun/antlaşma → Vikikaynak; diğerleri → Vikipedi.
- **Doğrudan cevaplar (model çağrılmaz):** sözlük girdisi ("göz ne demek?" → ilk 3 anlam) ve eser metni ("… sözleri" → eserin başı).
  Model RAG ince ayarında bu biçimleri görmediği için doğrudan kaynaktan verilir (`tur: "sozluk"` / `"metin"`).
- Arama hızı: < 0.5 sn (JOIN'siz etiketli FTS; önceki deneme 200 sn sürüyordu).
- **Sınırlar:** Sözlük ve eser sorularında yönlendirme anahtar sözcüklere dayanır ("ne demek", "sözleri"…); başka ifadelerle sorulursa
  Vikipedi yolu çalışır. Eser metni ilk ~600 karakterle sınırlıdır.

## v0.3.2 farkı (model AYNI; değişen çözümleme)
- **Tekrar yasağı** (`tekrar_yasagi`, varsayılan 3): modelin kendi ürettiği aynı 3-token dizisi ikinci kez üretilemez (istemdeki/kaynaktaki
  diziler sayılmaz, alıntı serbest). "Merhaba Merhaba Merhaba…" tipi döngüler kırılır. API alanı `tekrar_yasagi` (0–6, 0 = kapalı).
- **Kaan-Konuşma-Test v1** (120 senaryo, 10 kategori; 144 cevap; iki koşu, üretim rastgele olduğundan aralık verilir):

  | ölçü | v0.3.1 (yasaksız) | v0.3.2 (yasaklı) | v0.4 hedefi |
  |---|---|---|---|
  | döngü oranı | %4.9 – %5.6 | **%0** | ≤ %2 |
  | tekrar eden 3-gram | %4.3 – %4.8 | **%0** | ≤ %5 |
  | distinct-2 (çeşitlilik) | 0.653 | **0.81 – 0.82** | ≥ 0.80 |
  | `tekrar_eden`'de aynı cevap | %42 – %67 | %58 – %67 (değişmedi) | — |
- **Sınır (önemli):** Yasak yalnızca **kalıp tekrarını** kırar; cevapların **anlamını** düzeltmez. Model hâlâ sohbeti anlamıyor
  ("canım sıkıldı" → alakasız cümle; "asdfgh" → uydurma bilgi). Asıl çözüm Görev 5–7 (diyalog verisi, sohbet ince ayarı) ve v0.4 (300M).
  Aynı mesaj üç kez gönderilince kısa cevapların birebir aynı çıkması da düzelmedi (yasak tek cevap içinde çalışır).

## v0.3.3 farkı: sohbet ince ayarı v5 (YENİ AĞIRLIKLAR)
- v0.3 (RAG) üzerine 1.400 adım (2×T4, 19 dk), 30 bin örnek: **%60 diyalog** (Gemma-4-12B-it ile üretilmiş, Apache-2.0; kullanıcı kalite
  puanı 4.58/5; yazım/kişilik/trol süzgecinden geçmiş 17.9 bin diyalog), %25 kaynaklı soru-cevap, %15 kısa tanım (Vikipedi/Vikisözlük).
  **TDK ve Belleten yok** (bu ince ayarda); ön eğitim v0.3 ile aynı olduğundan Belleten izi temel modelde sürüyor (v0.4'te temizlenecek).
- Sistem komutu **SISTEM_SOHBET_V2** (onaylı kişilik; `komut.json`), doğrulama kaybı 1.552 → 1.306.
- **Düzeltme 1:** öğretmen modelin kalıp cümleleri ("seninle sohbet etmek için buradayım" vb.) diyalogların en fazla %1'inde
  bırakıldı (`kalip_sinirla`, kimlik örnekleri hariç); karışım 26.700 örnek, doğrulama kaybı 1.323.
- **Önerilen sıcaklık 0.7** (`komut.json`; API istemci göndermezse bunu kullanır). 0.4'te model kalıplı konuşuyor (distinct-2 0.65).

### Ölçümler (Kaan-Konuşma-Test v1, sıcaklık 0.7)
| ölçü | v0.3.2 (önceki yayın) | **v0.3.3** | kapı |
|---|---|---|---|
| döngü oranı | %0 | **%0** | ≤ %5 ✓ |
| distinct-2 | 0.81 (anlamsız ama çeşitli) | **0.736** | ≥ 0.70 ✓ |
| `tekrar_eden`'de aynı cevap | %58 – %67 | **%0** | — |
| kimlik (otomatik, kaba) | 8/22 | 22/44 | — |
| **insan kör puanı** (20 senaryo, 1–5) | **1.35** | **3.10** | ≥ 3.0 ✓ |

Kör puan kategorilere göre (v0.3.3 / v0.3.2): duygu 5.0/1.0, selamlaşma 3.5/1.0, vedalaşma 3.5/1.5, kimlik 3.5/3.0,
anlamsız girdi 3.0/1.0, tekrar 3.0/1.0, günlük 3.0/1.0, çok tur 3.0/1.5, bilmeme 2.0/1.5, **espri 1.5/1.0**.

### Bilinen zayıflıklar
- Espri/fıkra isteğinde anlamsız cümle; "bilmeme" (hava, rüya tahmini) sorularında "bilmiyorum" demek yerine konuyu kaydırma.
- Çok turlu sohbette son soruyu kaçırabiliyor (kediye ne yedirilir → genel cümle).
- Kimlik: ara sıra "duygularım var", "yemek yerim" gibi insan iddiaları; "seni kim yaptı" sorusunu tam cevaplamıyor.
- Kaynaksız modda olgu uydurma sürüyor ("Ikigai 1980'de kurulmuş bir grup"); bilgi soruları için kaynaklı mod kullanılmalı.
