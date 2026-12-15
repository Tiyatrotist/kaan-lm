# Veri ihtiyacı ve veri bırakma klasörü (2026-12-03)

Bu belge kurucu için. Bulduğun veriyi aşağıdaki klasöre bırak; ben her bakışımda lisansını ve nasıl üretildiğini kontrol ederim,
uygunsa hatta alırım. Bulduğun her şey eğitime girmez, önce kontrol edilir.

## Nereye bırakacaksın
- **Google Drive → `Kaan-veri-gelen` klasörü.**
- Küçük dosya ya da bağlantı listesi olabilir. Bağlantı bırakacaksan `baglantilar.txt` dosyasına her satıra bir adres yaz.
- Büyük veri setini indirme, sadece adresini yaz (Hugging Face adresi yeter); indirmeyi ben sunucuda yaparım.

## Bir veriye bakarken 3 soru
1. **Lisans ne?** Uygun: CC0, CC-BY, CC-BY-SA, ODC-By, Apache, MIT, kamu malı.
   Uygun değil: "NC" (ticari olmayan), "ND" (türetme yok), lisansı yazmayan.
2. **Kim yazdı?** İnsan ya da web olabilir. ChatGPT/GPT-4, Claude ya da Gemini ile üretilmiş ya da çevrilmişse **kullanamayız**.
   Türkçe talimat setlerinin çoğu böyle: "Alpaca", "Orca", "UltraFeedback", "çevrildi" geçiyorsa büyük ihtimalle GPT'dir.
   Gemma ya da Qwen gibi açık lisanslı modellerle üretilmiş veri olabilir.
3. **İçinde kişisel veri var mı?** Forum mesajları, isimli mahkeme kararları, kişilerin sesi gibi. Bunları şimdilik almıyoruz.
   TDK sözlüğü de yasak.

## Neye ihtiyacımız var (öncelik sırasıyla)

| # | Ürün | Ne | Ne kadar | Not |
|---|---|---|---|---|
| 1 | Kaan ön eğitim | Temiz Türkçe metin (web, kitap, akademik) | 15 milyar+ token | 1B model için. FineWeb-2 elimizde. Adaylar: BellaTurca (Akademik + Özenli kısmı), HPLT 2.0 Türkçe, fineweb2-hq-turkish |
| 2 | Kaan sohbet | İnsan yazımı Türkçe soru-cevap, sohbet | 20–50 bin sohbet | GPT'siz hazır set yok gibi; bulursan çok değerli. Yoksa Gemma ile kendimiz üretiriz |
| 3 | Değerlendirme | İnsan yazımı Türkçe sınav ve test soruları (MEB, üniversite sınavı tarzı) | 5–10 bin soru | Sadece ölçmek için, eğitime girmez. Adaylar: TurkishMMLU, TrGLUE, TurkBench |
| 4 | Ceren | Kamu malı / CC0 fotoğraflar (özellikle Türkiye: sokak, tabela, yemek, mimari) | 300 bin – 2 milyon | PD12M elimizde. Wikimedia Commons CC0/kamu malı Türkiye kategorileri iyi aday |
| 5 | Kod ve matematik | Açık lisanslı kod; Türkçe çözümlü matematik soruları | 0,5–1 milyar token kod, 100 bin+ soru | Çevrilmiş matematik setlerinin çoğu Gemini/GPT ile çevrilmiş, dikkat |
| 6 | Ses | Rızası alınmış Türkçe okuma kayıtları | 300+ saat (tanıma), 20–50 saat tek kişi (seslendirme) | Mozilla Common Voice Türkçe (CC0) en temiz aday |
| 7 | Alan metni | Mevzuat, Resmî Gazete, TBMM tutanakları | — | Kanun ve resmî kararlar telif dışı (FSEK md. 31); portal şartlarına bakılır |

## 1 trilyon token hedefi (2026-12-06)

Hedef 1 trilyon (1.000 milyar) token. Bu bir **toplama** hedefi: ilk 1B modeli 20–100 milyar tokenle eğitilir.
Fazlası sonraki modeller (3B), birden çok tur ve daha seçici karışımlar içindir. Bugünkü küçük modeller de
böyle eğitiliyor: SmolLM2-1.7B yaklaşık 11 trilyon token gördü.

**Dürüst gerçek:** internette lisansı uygun, temiz Türkçe metin toplam **80–150 milyar token** kadar. Bu yüzden
1 trilyonun çoğu İngilizce, kod ve matematik olacak. Küçük modellerin hepsi böyle yapılır; Türkçe kalite, Türkçe payı ve sohbet
eğitimiyle gelir.

| Pay | Ne | Yaklaşık | Nereden | Durum |
|---|---|---|---|---|
| %10 | Türkçe web (tekrarlar ayıklanmış) | 100 milyar | FineWeb-2 (~60 milyar) + HPLT 2.0 | HF'de var |
| %1,5 | Azerice, Kazakça, Özbekçe, Kırgızca, Tatarca, Türkmence | 15 milyar | HPLT 2.0 | HF'de var |
| %40 | İngilizce eğitim içerikli web | 400 milyar | FineWeb-Edu (puan ≥ 3) | HF'de var |
| %12 | Kitap, makale, kamu malı metin | 120 milyar | Common Pile | HF'de var |
| %15 | Kod (yalnız serbest lisanslı) | 150 milyar | The Stack v2 | Ayrı izin gerekiyor (Software Heritage) |
| %6 | Matematik | 60 milyar | FineMath + OpenWebMath | HF'de var |
| %1 | Vikipedi, kamu malı kitaplar | 10 milyar | Vikipedi, Gutenberg, Vikikaynak | Kısmen var |
| %14,5 | Diğer İngilizce | 145 milyar | Dolma; DCLM lisansı netleşirse | Dikkat |

### Hugging Face'e yüklerken
- **Zaten HF'de olanı yeniden yükleme, adresini yaz yeter.** Listedeki büyük setleri sunucu doğrudan oradan çeker.
  Kopya yüklemek yer ve zaman kaybı.
- HF ücretsiz hesapta **gizli alan 100 GB**. 1 trilyon token sıkıştırılmış hâlde 2–4 TB eder; hepsini bizim hesaba sığdırmak
  zaten gerekmiyor.
- Sınırı aşmak için veriyi birkaç ücretsiz hesaba bölme. HF'nin kuralı net değil, hesap kapanma riski var. Kaggle'daki gibi
  dikkat çekmesin.
- Yüklediğin her sete küçük bir `KAYNAK.txt` koy: nereden alındı, lisansı ne, tarih.

### Senin emeğinin en çok işe yarayacağı yer (HF'de olmayanlar)
1. **Kamu malı Türkçe kitaplar:** yazarı 70 yıldan önce ölmüş eserler (Vikikaynak, Gutenberg, kamu kütüphanelerinin dijital
   arşivleri). Az ama çok temiz.
2. **Resmî metin:** kanunlar, Resmî Gazete, TBMM tutanakları (telif dışı; portal şartlarına bakılır).
3. **Açık lisanslı Türkçe ders içeriği:** CC-BY ya da CC-BY-SA yazan ders notları, açık ders malzemeleri, DergiPark'ta
   **CC-BY** (NC değil) makaleler.
4. **İnsan yazımı soru-cevap ve sohbet** (yukarıdaki tablonun 2. satırı): en az bulunan, en değerli veri.

Kullanılmayacaklar: CulturaX (lisansı belirsiz, zaten aynı web), tezler (yazar telifi + isim), forumlar, YouTube.

Kaynak: alt ajan araştırması, 2026-12-06. Sayılar veri seti kartlarından ve makalelerden; BellaTurca, StarCoderData ve
HPLT v3 doğrulanamadı. Hukuki görüş değildir.

## YouTube hakkında
YouTube'un kullanım şartları, YouTube'un izin verdiği yollar dışında video ya da ses indirmeyi yasaklıyor, CC-BY videolar için de.
Sesler kişisel veri (KVKK); birinin sesiyle model eğitmek açık rıza ister. Bu yüzden önerim **şimdilik YouTube'u atlamak**.
Yine de istersen en güvenli yol:
- yalnız CC-BY lisanslı videoların **yazıya dökülmüş metni**, ses değil;
- her videonun adresini, kanalını ve lisansını listelemek;
- mümkünse kanal sahibinden izin almak.

Bunu yapmadan önce birlikte karar verelim.

## Kullanamayacağımız bilinenler (araştırma, 2026-12-03)
- merve/turkish_instructions, TFLai/Turkish-Alpaca: GPT kaynaklı (Alpaca).
- ituperceptron/turkish-math-186k: Gemini ile çevrilmiş.
- orca_dpo_pairs-tr ve UltraFeedback çevirileri: GPT kaynaklı.
- bysismo/Turkish-Python-instruction: NC lisans.
- OpenSubtitles: altyazılar telifli.
- BellaTurca'nın ForumSohbetleri kısmı: forum mesajları, kişisel veri.

Kaynak: alt ajan araştırması, 2026-12-03. Lisanslar veri seti kartlarından okundu ve hukuki görüş değildir.
"CHECK" olanları kullanmadan önce kartlarını yeniden okuyacağım.
