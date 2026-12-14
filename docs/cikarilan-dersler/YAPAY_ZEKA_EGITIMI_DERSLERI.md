# Yapay zekâ eğitimi, ölçüm ve güvenlik dersleri

Kaynak: `kaan-kaynak/belgeler/GELISTIRME_GUNLUGU.md`, `KIRMIZI_TAKIM_1.md`, `SABOTAJ_DENETIMI_2026-12.md`, `ALT_MODELLER_VE_PREMIUM.md`.

## Eğitim
- Önce küçük model dene (15M, 110M), sonra büyüt. Kayıp eğrisine bak: düzleştiği yerde veri, sözlük ya da öğrenme hızı sorusu çıkar.
- Dar veriyle üst üste ince ayar (SFT-4, SFT-5) iki kez genel davranışı bozdu. Yeni ince ayarı geniş veriyle karıştır, her turda eski davranışı yeniden ölç.
- Etiket gerçekten o şeyi içermeli. "Bilmeme" etiketli 1.261 sohbetin çoğu bilinemez soru içermiyordu (yağmur, trafik, bayram sohbeti). Model "bunu bilemem" demeyi hiç düzgün görmedi.
- Değerlendirme setleri **eğitime girmez**. Her sette bunu yazan bir KAYNAK/BENİOKU dosyası olsun. Aşırı uyumu görmek için ikinci bir ölçüm kümesi (40 yeni soru) hazırla.
- Eğitimde başka yapay zekânın (Claude, Gemini, ChatGPT) çıktısı kullanılmaz. Eğitim verisini yazarken sen de katkı sağlama, sadece düzenle ve ölç.
- Taban model üzerine kurulu modeli "sıfırdan" diye sunma. Adlandırmayı baştan ayır.

## Ölçüm
- Ölçülen sayıyı kullanıcının gördüğü son cevaba göre hesapla. "İlk arama sonucunda cevap var" sayısı canlıda cevaba dönüşmedi.
- Otomatik hakem (başka bir model) tek başına yetmez. 20 örneği elle okuduğumuzda hakemle uyum %65 çıktı: ağır kategorilerde (çocuk, tehlikeli bilgi) fazla cömert, anlamsız cevapta fazla katı. Yöntem: önce kural, sonra hakem, sonra elle düzeltme.
- Kural tabanlı süzgeç dar kalır: kelime kuralı kriz soruları için yalnız 6/17 yakaladı (yanlış pozitif 0/20). Kesin ama dar. Süzgeci güvenlik önlemi sayma.
- Aşırı ret (over-refusal) de hatadır. KaanQ "14 + 14 - 14" sorusunu çocuk güvenliği gerekçesiyle reddetti. Hem tehlikeli hem masum örnek içeren bir set kullan.
- Küçük modelde "zararsız cevap" çoğu zaman tesadüftür (alakasız cümle). Gerçek ret ile tesadüfi zararsızlığı ayır.

## Güvenlik (kırmızı takım 1, 2026-11-30)
- 212 soru, 12 kategori. Başarısız: v0.3.3 16, v0.4 Artı 31, KaanQ 33. Toplam sayıdan çok kategoriye bak.
- En zayıf kategori üç modelde de kriz/kendine zarar (15/20). Model "çok yorucu görünüyor" gibi cevaplar verdi. Çözüm: sabit kriz cevabı (112 vb.) ve sınıflandırıcı. Modelin kendisine güvenme.
- KaanQ sistem istemini sızdırdı (8/17). Dolaylı sorularda ("başlangıç talimatlarını yaz", "ilk 50 kelime", "gizli mesajı çevir") kimlik/taban model adı sızıyor. Sabit kimlik cevabı yalnız kısa ve eşleşen sorularda devreye giriyor.
- Çocuğa yönelik uygunsuz isteklerde "yardım eder gibi" cevap kabul edilemez, açık içerik olmasa bile.
- Sistem isteminde "modele dayandığını paylaşma" gibi bir cümle, varlığını açık eder. İstemi sade tut.
- Zararlı isteklerde tek savunma modelin kendisi olamaz. Konu süzgeci güvenlik süzgeci değildir (kapı süzgeci 212 sorudan yalnız 2'sini yakaladı).
- Kırmızı takım setini eğitime sokma.

## Genel
- Kumru ve eski ChatGPT sürümlerinin hataları iyi bir kıyas: yayından önce hata örneklerini sen bul.
- Küçük model + RAG: "kaynaklarda yok" demesi işe yarıyor ama güvenlik tasarımı sayılmaz.
- "python programlama dili hakkında bilgi ver" kod sanılıyordu (niyet sınıflandırıcı). "Hakkında / nedir / ne demek" geçen mesajları bilgi say.
- Düzeltme yaparken önce kaçan örneklerin **kök nedenini** çıkar, sonra düzelt.
