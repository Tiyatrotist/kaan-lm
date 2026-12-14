# Ders 04 — Eğitim: Modele Öğretmek

**Kod:** `cekirdek/egitim.py`, `cekirdek/degerlendirme.py`, ayarlar: `config/kaan-mini.yaml`

## Bir eğitim adımı
1. `.bin`'den rastgele bloklar al: `x` = tokenlar, `y` = bir sağa kaydırılmış hali.
2. **İleri geçiş:** model her konumda sonraki token için olasılık verir.
3. **Kayıp:** doğru tokena verilen olasılığın `-log`'u (çapraz entropi). Ortalama alınır.
4. **Geri geçiş:** `kayip.backward()` her parametrenin kayba etkisini (gradyan) hesaplar.
5. **AdamW:** parametreleri gradyanın tersi yönünde küçük bir adım kaydırır.

## Kaybı okumak
| Kayıp | Perplexity | Anlamı |
|---|---|---|
| ~10.4 | ~32000 | Başlangıç: rastgele tahmin (ln 32000) |
| ~7 | ~1100 | Sık tokenları öğrendi (ve, bir, bu...) |
| ~5 | ~150 | Ekleri ve kısa kalıpları öğreniyor |
| ~4 | ~55 | Dilbilgisel cümleler |
| <3.5 | <33 | Küçük model için iyi |

**Eğitim kaybı ↓, doğrulama kaybı ↑ = aşırı öğrenme (ezber).** Veri az demektir;
daha fazla veri ekleyin ya da `dropout: 0.1` deneyin.

## Önemli ayarlar
- **`ogrenme_orani`** — en kritik ayar. Çok büyük: kayıp patlar/NaN. Çok küçük: yavaş öğrenir.
  Küçük modeller büyüğünü kaldırır (Kaan-mini 1e-3, Kaan-küçük 6e-4).
- **Isınma + kosinüs** (`ogrenme_orani_hesapla`) — ilk `isinma_adimi` boyunca 0'dan yükselir,
  sonra kosinüs eğrisiyle `en_dusuk_ogrenme_orani`'na iner.
- **Gradyan birikimi** (`birikim_adimi`) — RAM yetmediğinde: 4 küçük toplu = 1 büyük toplu etkisi.
- **Gradyan kırpma** (`gradyan_kirpma: 1.0`) — ani büyük gradyanların modeli bozmasını engeller.
- **Ağırlık azaltma** (`agirlik_azaltma: 0.1`) — ağırlıkları küçük tutar, genellemeye yardım eder.

## CPU gerçeği (bu sunucu)
Ölçüm: Kaan-mini **~600 token/sn**, adım başı (8×4×256 token) ~14 sn.
- 2000 adım ≈ 8 saat ≈ 16M token. Gece başlatın, sabah bakın.
- 4 çekirdek de kullanılır (`cpu_is_parcacigi: 4`); eğitim sırasında n8n vb. yavaşlayabilir.
- Hızlandırmak için: `baglam_uzunlugu` ↓, `katman_sayisi` ↓ veya sözlüğü 16k yapmak
  (çıkış katmanı CPU süresinin yaklaşık yarısını yiyor).

## Uzun eğitimi arka planda çalıştırmak
```bash
cd /srv/apps/kaan
nohup ./source/kaan.sh egit > logs/kaan-mini-nohup.log 2>&1 &
tail -f logs/kaan-mini-egit.log          # ilerlemeyi izle
```
Yarıda keserseniz (Ctrl+C, elektrik kesintisi) tekrar `egit` deyin: `workspaces/kaan-mini/son.pt`'den
**kaldığı yerden devam eder**. Baştan başlamak için: `egit --sifirdan`.
`en_fazla_adim`'ı artırıp yeniden `egit` derseniz eğitim uzar.

## Çıktılar (`workspaces/<deney_adi>/`)
- `son.pt` — en son durum (model + optimizer) → devam için
- `en_iyi.pt` — en düşük doğrulama kaybındaki model → kullanım için
- `metrikler.jsonl` — her satır bir ölçüm; grafik çizmek için
- `ayarlar.json` — bu deneyin tam ayarları (tekrarlanabilirlik)

```bash
./source/kaan.sh degerlendir workspaces/kaan-mini/en_iyi.pt
```

## Alıştırmalar
1. 200 adımlık kısa bir deney yapın (`en_fazla_adim: 200`, `deney_adi: deneme-lr`).
   Sonra `ogrenme_orani: 3e-3` ile tekrarlayın. Kayıp eğrileri nasıl farklı?
2. `metrikler.jsonl`'dan eğitim ve doğrulama kaybını çizen küçük bir Python betiği yazın.
3. Eğitim sırasında `uret` ile her 500 adımda örnek alın; modelin "gelişimini" kaydedin.
