# Telifi geçmiş eski kitap ve gazeteler — değerlendirme (2026-10-15)

Hukuki görüş DEĞİLDİR; kararlar kullanıcıdadır. Doğrulanmayanlar "doğrulanmadı" diye işaretlidir.

## 1. Hukuki çerçeve (FSEK 5846; web araştırması)
- Gerçek kişi: mali haklar **ölümden sonra 70 yıl**. Bugün (2026) **1955 ve öncesinde ölenlerin** eserleri serbesttir (süre 31 Aralık'ta biter; 1955'te ölenler 1 Ocak 2026'da girdi).
- Tüzel kişi eser sahibi (ör. şirket/kurum yapımı derleme): **aleniyet tarihinden 70 yıl**. Manevi haklar süresizdir (eser sahibi adı belirtme vb.).
- **FSEK m.31:** resmen yayımlanan kanun, tüzük, yönetmelik, tebliğ, genelge ve kaza kararları serbestçe kullanılabilir (Resmî Gazete hukuk metinleri için dayanak). Meclis tutanakları bu listede AÇIKÇA yok: doğrulanmadı.
- **Tuzaklar:** (a) Eski bir Osmanlıca eserin **modern Latin harfli çevirisi/yayını** (editör, çevirmen) ayrı bir "işleme eser"dir, o kişinin hakkı sürer; yalnızca **özgün Latin harfli eski baskılar** (1 Aralık 1928 sonrası) ya da hakları belgeli düzeltilmiş metinler (Vikikaynak) güvenlidir. (b) Gazete bir derlemedir ama **imzalı yazıların** yazarlarının ölüm tarihi ayrı sayılır (1940'ta yazıp 1980'de ölen yazarın yazısı 2050'ye kadar korunur) → gazetede risk kitaptan yüksektir. (c) Dijital arşivin kullanım şartı telifi geçmiş olsa bile **ayrıca bağlayıcı** olabilir.

## 2. Kaynaklar
| Kaynak | Ne bulduk | Durum |
|---|---|---|
| **Vikikaynak** | Zaten kullanıyoruz (4 bin eser). Eser eser kamu malı/CC BY-SA. | En güvenlisi; genişletilebilir |
| **Milli Kütüphane dijital koleksiyon** | Telifi dolmuş kitaplar öncelikle taranıp sitede açılıyor; ulusal gazetelerin 2023 sonuna kadarki sayıları dijitalleşmiş (basın açıklaması). Erişim **üyelik/e-Devlet** ile; kullanıcı yönetmeliği ticari çoğaltmayı kısıtlıyor (FSEK m.38 istisnası hariç). | **Toplu indirme izni belirsiz → yazılı izin gerekir.** Giriş/hesap işlemini kullanıcı yapar; ben bot koruması/oturum aşmam |
| **Internet Archive** | Metaveri sorgusu: Türkçe, 1900–1955 → **1.199 kayıt**; 1929–1955 (Latin dönemi) → **870**; bunun 257'si dergi/gazete (Ülkü Dergisi, Halk Bilgisi Haberleri…). Telif alanı çoğunlukla boş (yükleyici beyanı). | Kayıt tek tek kontrol gerekir; **hacim küçük** (aşağıda) |
| TBMM tutanakları / Resmî Gazete (1920–) | Var (Resmî Gazete hukuk metinleri m.31 kapsamında). Konuşma/sohbet için faydasız (hukuk/siyaset dili). | Düşük öncelik |
| HF "Turkish_Documents_Datasets_PDF" | CC-BY-4.0 iddiası; alt kaynakları belirtilmiyor. | **Doğrulanmadı**, kullanma |

## 3. Değer: dürüst hesap
- **Hacim:** 870 kayıt × (kitap/sayı başına ~30–100 bin token) ≈ en çok **birkaç on milyon token** (kabaca tahmin). v0.4 ön eğitimi için hedef ≈ **6 milyar** token, bugün 617 milyon var: eski kaynaklar toplamın **%1'i bile değil**. Asıl veri darboğazı başka (FineWeb-2 vb.; Görev 9).
- **Konuşmaya katkı: çok az.** 1930–50 gazete/kitap dili, 1930'lardaki Öz Türkçe dil devrimi nedeniyle bugünkü konuşma Türkçesinden farklıdır (arkaik sözcükler) ve resmî/edebî tondadır. Sohbet kalitesi için ağırlığı düşük tutulmalı (**≤ %5**).
- **Asıl kazanç: "temiz veri" hikâyesi** → açık kaynak yayın (bkz. `arsiv/kilometre-tasi/ACIK_KAYNAK_HAZIRLIK.md`, seçenek B): lisansı sorunsuz bir çekirdek.
- **Teknik maliyet:** OCR gürültüsü (mevcut `kaliteli_mi`/Türkçe puanı süzgeci kullanılır), sütun/başlık/reklam dağınıklığı, Osmanlıca sayfaların elenmesi.

## 4. Önerilen yol (Görev 9'un alt işi, düşük öncelik)
1. **Vikikaynak'ı genişlet** (hak durumu belgeli olan her eser; ek izin gerekmez).
2. **Internet Archive pilotu:** 1929–1955 Türkçe kayıtlardan 20–30'unu seç, hak durumunu elle kontrol et, OCR kalitesini ölç, gerçek token hacmini ölç; **ancak değer çıkarsa** ölçeklendir (kayıt başına yalnızca izinli/açık işaretli olanlar, hız sınırlı, bot koruması yok sayılmaz).
3. **Milli Kütüphane:** kullanıcı resmî yoldan toplu kullanım izni ister (ben başvuru metnini taslak yaparım). İzin gelmeden toplanmaz.
4. Gazete için yalnızca **70 yıldan eski + Latin harfli + imzasız/haber** içerik ve ancak hukuki görüşten sonra.
