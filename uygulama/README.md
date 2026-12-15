# Kaan uygulaması

Kaan sohbet ürününün web arayüzü, Android uygulaması ve sunucu kapısı. Sunucu tarafı model API'si ana depodadır: https://github.com/Tiyatrotist/kaan-lm

| Klasör | İçerik |
|---|---|
| `arayuz/` | Web arayüzü (düz HTML/CSS/JS, derleme yok) ve tanıtım sitesi. `dist/` yayına giden hâli |
| `mobil/` | Android uygulaması (Kotlin, Jetpack Compose) ve saf Kotlin iş mantığı (`mantik/`) |
| `mobil-kabuk/` | Siteyi saran ince Android kabuğu |
| `kapi/` | Kullanıcı kapısı: giriş, davet, kota, yaş denetimi, geri bildirim (Python) |
| `docs/` | Tasarım kuralları, sözleşme taslakları, kırmızı takım ve sabotaj denetimi, yol haritası |

## Notlar
- Firebase ve Google OAuth kimlikleri `<…>` yer tutucularıyla değiştirildi; kendi projenle doldurman gerekir (`arayuz/yapilandirma/firebase-web.json`).
- E-posta adresleri `example.com` ile değiştirildi. Dosya yolları `<kok>` yer tutucusu.
- Proje donduruldu; canlı hizmet yok. Kod olduğu gibi paylaşılıyor, hazır çalışır bir ürün olarak değil.
- Tasarım dili ve alınan dersler için `docs/` ve ana depodaki `docs/cikarilan-dersler/`.
