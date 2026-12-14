# Ders 09 — Gözetimsiz Eğitim: Sistem Kendini Nasıl Korur?

Uzun eğitimde kimse başında olmayabilir. Kaan'ın hattı şu felaketlere karşı hazırlıklıdır:

| Sorun | Önlem | Kod |
|---|---|---|
| Elektrik kesintisi / yeniden başlatma | Servis açılışta başlar (`enable`), `son.pt`'den devam eder; en fazla ~100 adım (~25 dk) kaybolur | `hatlar/tam_egitim.sh`, `kaan-egitim.service` |
| Süreç ölürse (OOM, `kill -9`) | `Restart=on-failure` — 2 dk sonra yeniden başlar | `kaan-egitim.service` |
| Kayıp NaN olur / patlar | Adım atlanır, son anlık görüntüye (`adim-XXXXXX.pt`) dönülur, öğrenme oranı yarıya iner; 5 geri sarmadan sonra durup haber verir | `cekirdek/egitim.py` |
| Eğitim "çalışıyor" ama takılı | Bekçi 15 dk'da bir log'a bakar; 40 dk sessizse servisi yeniden başlatır | `hatlar/bekci.sh` |
| Disk / model dosyası bozulur | 6 saatte bir yerel (`/srv/backups/daily`) + Google Drive yedeği, sağlama toplamlı | `hatlar/yedekle.sh` |
| Habersiz kalmak | Telegram: başlama, her 500 adımda kayıp + örnek metin, hata, yedek, bitiş | `cekirdek/bildirim.py` |

## Sık komutlar
```bash
tail -f /srv/apps/kaan/logs/kaan-mini-egit.log          # canlı ilerleme
systemctl --user status kaan-egitim                     # servis durumu
systemctl --user restart kaan-egitim                    # elle yeniden başlat (kaldığı yerden sürer)
systemctl --user stop kaan-egitim                       # durdur
/srv/apps/kaan/source/hatlar/yedekle.sh                 # anında yedek
cat /srv/apps/kaan/logs/kaan-rapor.txt                  # bitince test raporu
```
Servis açılışta kendiliğinden başlamasın istiyorsanız: `systemctl --user disable kaan-egitim`.

## Alıştırmalar
1. `tmp/drill` ortamında (küçük model) eğitimi `kill -9` ile öldürüp sistemin devam etmesini izleyin (`KAAN_SINAMA=1`, bkz. `tam_egitim.sh` başı).
2. `test_nan_geri_sarma` testini okuyun: ağırlıkları kasıtlı bozarak güvenlik ağını nasıl sınıyoruz?
3. `bekci.sh`'e RAM kullanımı uyarısı ekleyin.
