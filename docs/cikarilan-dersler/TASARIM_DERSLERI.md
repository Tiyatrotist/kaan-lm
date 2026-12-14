# Tasarım dersleri

Tam tasarım dili `skills/kaan-tasarim/SKILL.md` içinde (Apple HIG + Material 3 esinli). Bu dosya yalnız **deneyerek öğrenilenleri** özetler.
Kaynak: `kaan-tasarim` skill'i, `ARAYUZ_KURALLARI.md`, `ARAYUZ_DURUM.md`, `STUDIO.md`, `anlatimda-eksi-sayma.md`.

## Yöntem (her tasarım işinde)
1. **Önce bak.** Ekran görüntüsü al: 390×844 ve 1280×800 (kullanıcı ekranı 1872×960 ise onu da), açık ve koyu tema, her durum (boş, yükleniyor, hata, çevrimdışı).
2. **Yaz:** ekran başına 3–6 madde eleştiri.
3. **Değiştir**, yeniden çek, **önce/sonra yan yana** göster.
4. Mümkünse gerçek cihazda dene (telefon). Sahte veriyle çizilen ekran gerçek cevabı göstermez.
5. Kullanıcının kendi yorumunu hemen kurala çevir ve ihlal etme (aşağıdaki liste buradan geldi).

## Kullanıcının koyduğu kesin kurallar (ihlal etme)
- Hareketle açılan şey hareketle kapanır. Çekmecede ✕ yok. Sayfada (sheet) ya tutamaç ya ✕, ikisi birden asla.
- Kapanış parmağı izler ve kesintisiz biter. "Bir anda yok olma" yasak.
- Klavye açıkken ikincil metin gizlenir. Düğmeler klavyeyi kapatmaz (`mousedown` → `preventDefault`).
- Yerli (Android) ekranlar da aynı dilde: sistem gri düğmeleri, kutu düğmeler yasak.
- Ayarlar hiyerarşik: kök sayfa + bölüm sayfaları. Masaüstünde iki bölme.
- Android geri tuşu hiçbir ekranda uygulamadan atmaz, önce bir adım geri.
- Dokunma alanı görünen kutunun tamamıdır.
- Masaüstü ayrı tasarlanır: telefon düzenini büyütmek yetmez (menüler küçük kalmıştı).
- Çok küçük ekranda bile gösterme: karmaşık ekranda (Studio) telefonda "bilgisayarda çalışır" ekranı + geri bağlantı.

## Yazı/ses
- Sitede her şeyi açıklama, eksileri listeleme. Gerçek kullanıcı tepkisi: fazla açıklama "yapay zekâ metni" gibi duruyor.
- Cevap metni serif, arayüz metni sans. Emoji, parıltı (✨), mor-mavi gradyan, cam kart yığını, her yerde gölge yok.
- Marka rengi (firuze) az kullanılırsa değerli. Zemin nötr gri.
- Düğme metni fiil ("Gönder", "Sil", "Vazgeç"). Hata metni: ne oldu + ne yapabilirsin.

## Çalışan kalıplar
- Basış `scale(.96)` ve yaylı geri. Menü tetikleyiciden büyür. Liste girişi 30–40 ms aralıklı.
- Boş durum, yükleniyor (iskelet), hata, çevrimdışı hepsi tasarlanır. Ham metin yok.
- Hareket azaltma modunda yalnız solma.
- Maskot ya da çizimde ayrıntı (el açısı, rotasyon, oran) iki denemede oturdu: kullanıcı "el gibi değil" dedi, Kilroy pozuna geçildi. Önce referansa bak, sonra çiz.
- Önizleme iframe'i için kendi CSP'si ve sandbox: üst sayfa ve çerezler kapalı kalır.

## Meydan/Studio'dan
- Karmaşık özelliği önce aşamalarla (Faz A, B, C) çıkar. Her fazda gerçek model ile uçtan uca dene.
- Oyun ya da test arayüzünde skor tablosu kişi adı göstermez.
- Kullanıcı içeriği paylaşımı (topluluk soruları) denetim gerektirir. Önce kapalı tut.
