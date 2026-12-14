# Mühendislik dersleri (sunucu, dağıtım, bulut eğitim)

Kaynak: `kaan-kaynak/belgeler/BLUEPRINT.md` §6 "Tuzaklar", `GELISTIRME_GUNLUGU.md`, `canli-servise-dokunma.md`.

## Komut satırı
- `pkill -f` / `pgrep -f` kendi kabuğunu da eşler. PID kullan ya da `[x]` desenini kullan.
- Geçici sunucuyu `& P=$!` ile başlat, `kill $P` ile kapat. Port aramak için `ss -ltnp 'sport = :PORT'`. Gevşek grep canlı bir llama-server'ı öldürmüştü (2026-12-03).
- `cmd | tail` çıkış kodunu yutar. `cmd > dosya; echo $?`.
- Alt sürecin stdin'inden betik çalıştırma, betiği dosyaya yaz. `python -I` PYTHONPATH'i yok sayar, `sys.path.insert` kullan.
- Foreground `sleep` engelli ortamlarda `until ...; do sleep; done` ya da arka plan işi.

## Dağıtım
- API değişince hem kaynaklı hem kaynaksız yolu canlı dene.
- Yeniden başlatma öncesi: yedek (`tmp/<dosya>.<tarih>`), `pytest`, sağlık kontrolü, otomatik geri alma.
- nginx: sunucu düzeyi `frame-ancestors 'none'` iframe önizlemeyi kapatır, önizleme için ayrı `location` ve kendi CSP'sini kapıdan geçir.
- nginx `limit_req` anahtarı `X-Forwarded-For`'un tamamı olursa istemci başa sahte IP ekleyip sınırı aşar. Anahtar başlığın SON öğesi olmalı (Cloudflare gerçek IP'yi sona ekler).
- Cloudflare 100 sn sessizlikte bağlantıyı keser: uzun akışlarda 20 sn'de bir `: canli` SSE yorumu gönder.
- Düz http isteklerini https'e yönlendir (`CF-Visitor` başlığı), ama yerel ve tünel isteklerini bozma.
- Alan adı: DNS ve e-posta yönlendirme Cloudflare'de. Gelen posta Email Routing ile Gmail'e gider. Giden posta için ayrı servis (Resend) gerekir. İletilen posta Gmail'de spam'e düşebilir (gönderen doğrulaması iletimde bozulur): "Spam'e gönderme" filtresi kur. Ayrıntı: `kaan-kaynak/belgeler/ALAN_ADI_VE_POSTA.md`.
- Cihaz bilgisi (IP, parmak izi) sabit değildir. DHCP ile değişir, bağlanamazsan kullanıcıdan iste. Ağ taraması yapma.

## Kaggle / bulut eğitim
- GPU türünü açıkça ver (`NvidiaTeslaT4`). Vermezsen iş saatlerce kuyrukta kalabiliyor.
- Betiğe MB'lık girdi gömme (`SaveKernel 400`). Büyük girdiyi veri kümesiyle ver.
- Çok sayıda küçük dosyayla veri kümesi oluşturma (504 ve küme oluşmaz). Tek zip yükle.
- Veri kümesi ve kernel adları hesap içinde tekil. Başarısız push bile adı ayırır, deneme adlarını gerçek koşularla karıştırma.
- Büyük çıktıyı indirmek için akışlı indirme kullan. Standart `kernels output` dosyayı belleğe alıp sunucuyu OOM'a düşürdü. İndirme yarıda kopabilir: Range ile sürdür, dosya yoksa parçayı "bitti" sayma. (2026-10-29: 3,5 gün eğitim durdu.)
- T4'te bf16 yok, fp16 + GradScaler. 537M parametre sıradan AdamW ile sığmaz, 8 bit AdamW kullan.
- Çıkarım fp16'da NaN verebilir ve hata yazmaz (boş metin, hep pad). Sessiz bozulma için ilk sayfanın çıktısını gözle kontrol et.
- Checkpoint'i CPU'ya yükle, GPU'ya açarsan devamda CUDA OOM.
- GPU'da yalnızca fp16'da görünen hatalar CPU kuru koşusunda çıkmaz. Girdi ve ağırlık bellek düzeni (`channels_last` / `.contiguous()`) tutarlı olmalı. Bu hata Ceren eğitiminde (C2) tekrarlandı.
- Google Drive: ortak OAuth client_id dakikalık kotaya takılır (403 rateLimitExceeded), büyük kopyalar ~10 kat yavaşlar. Kendi OAuth client_id'ni kullan.
- XFS + `cp` reflink: `du` şişkin gösterir, gerçek boşluk için `df`.
- Kullanılmayan Wi-Fi kartı PCIe hata seli yapabilir (udev kuralıyla kapatıldı).

## Veri ve dosya
- Zip içinde "index.html" adlı dev ikili dosya bulunabilir: açmadan önce türünü ve boyutunu kontrol et (OOM yaptı).
- Okuyucu (OCR/VLM) model boş satırları ("........") binlerce nokta olarak yazıp vakit kaybedebilir. Düşük çözünürlükte tekrar döngüsüne girer. Çözünürlüğü ve çıktı sınırını ayarla.
- Kayıt/oyun skorlarında "süren" ya da bitmemiş kayıtları sayma. Cevap denetleyicide "listedeki her adı/harfi sayan cevap doğru sayılır" boşluğunu kapat (Meydan, 2026-12-07).
- Bir iş kısmen başarısızsa "bitti" saymak yerine başarısızlığı sonraki adıma taşıyıp çökertme. Durum bayrağını yalnız gerçek çıktıya (dosya var mı, boyut eşleşiyor mu) bağla.
