# Kaan arayüzü

Kaan'la sohbet için web arayüzü. Saf HTML + CSS + ES modülü; derleme, Node, CDN yok. Sözleşme: `../ARAYUZ_KURALLARI.md`.

## Çalıştırma
Sunma hazır: `kaan-arayuz.service` (nginx, 8751) `dist/` klasörünü sunar, `/v1/` yolunu API'ye (8750) yönlendirir. Dosyalar anında yansır.

```bash
# kendi bilgisayarınızdan
ssh -L 8751:127.0.0.1:8751 tserver@<yerel-ip>
# sonra tarayıcıda
http://localhost:8751
```

## Yapı
```
dist/
  index.html          tek sayfa; simge takımı (SVG sembolleri) burada
  favicon.svg
  yazi/               yerel yazı tipleri (Red Hat Text/Display, Noto Serif) + yazi.css + LISANS.txt
  stil/
    tokenlar.css      "Çini" paleti (açık/koyu), yazı tipi ve hareket belirteçleri — renkler yalnızca burada
    taban.css         sıfırlama, odak halkası, düğmeler, Kaan işareti (K) durumları
    bilesenler.css    yerleşim, kenar çubuğu, yazılı sayfa, yazı alanı, ayarlar, açılış katmanı
    hareket.css       tüm keyframe'ler + prefers-reduced-motion
  js/
    tema-erken.js     (klasik betik) kayıtlı temayı çizimden önce uygular
    ana.js            giriş noktası; modülleri bağlar
    sabitler.js       API_TABANI = '/v1', sınırlar, örnek sorular
    api.js            saglik / model / akışlı sohbet (fetch + ReadableStream)
    depo.js           localStorage: çoklu sohbet + ayarlar
    sohbet.js         mesaj çizimi, akış yazımı, durdur / yeniden üret / kopyala, yazı alanı
    kenar.js          sohbet listesi (gruplu, arama, yeniden adlandırma, silme onayı)
    ayarlar.js        ayarlar penceresi (tema, yaratıcılık, cevap uzunluğu, model bilgisi)
    durum.js          10 sn'lik sağlık yoklaması
    tema.js           sistem/açık/koyu + dairesel geçiş
    gorunum.js        DOM yardımcıları, özel Kaan harfleri (logo) ve K simgesi
    tas.js            firuze taşı motoru: her yüzey kendi tohumundan üretilir (kayma yok, yavaş ton nefesi) + canvas denetleyicisi
    menu.js           tek tip açılır menü (efor, sohbet ⋯, liste ⋯)
    efor.js           model/efor seçici
    disaaktar.js      Markdown/JSON dışa aktarma
test/
  sahte_api.js        sahte (mock) API; tarayıcı konsoluna yapıştırılır (dist/ içinde değildir)
```

## Tasarım
- **Yazılı sayfa:** balon/avatar yok; Kaan'ın cevabı serif ile sayfaya yazılır, her parça yayılıp kurur.
- **Palet:** açık tema firuze tonlu (deniz köpüğü zemin, derin teal mürekkep); koyu tema nötr pastel gri, firuze yalnızca vurgu ve taşta. Renkler yalnızca `stil/tokenlar.css`.
- **Logo:** elle çizilmiş "Kaan" harfleri (kesik köşe, elmas boşluklu `a`, sivri omuzlu `n`) SVG maskesidir; içi firuze taşı (`js/tas.js`; her örnek kendi tohumundan üretilir, kaymaz; ton alanı çok yavaş nefes alır). K simgesi bekler, düşünür, yazar, hata verince sarsılır.
- Hareket azaltma (`prefers-reduced-motion`) açıksa hareketler yalnızca kısa solmaya iner.

## Tanıtım sitesi
`site/sablon.html` + `site/sayfalar/*.html` → `python3 site/uret.py` → `dist/tanitim/`. Plan: `BETA_PLANI.md`.

## Tanıtım sitesini yayına hazırlama (Cloudflare Pages)
`python3 site/uret.py && python3 surum_yukselt.py && python3 site/yayin_hazirla.py` → `yayin/kaan-site.zip` (Pages'te "dosya yükle"). Ayrıntı: `BETA_PLANI.md` §8c.

## Güncelleme sonrası (önemli)
Dosyaları değiştirdikten sonra `python3 surum_yukselt.py` çalıştırın: tüm JS içe aktarmalarına/CSS bağlantılarına yeni `?v=` ekler; tarayıcı eski önbellekten servis etmez. PWA: `manifest.webmanifest`, `sw.js`, `simge/` (simgeler saf Python ile üretildi; betik repoda yok, tek seferlik).

## Test (sahte API ile)
Gerçek modele yük bindirmeyin. Sayfa açıkken `test/sahte_api.js` içeriğini konsola yapıştırın; sonra
`__sahte.mod = 'mesgul' | 'hata' | 'akis_hatasi' | 'koptu' | 'uzun' | 'bos'`, `__sahte.kapali = true`, `__sahte.yukleniyor = true`
ile durumları deneyin.

## Git
Bu klasörün kendi deposu var (`git init` burada yapıldı). Commit mesajları Türkçe ve kısa.

## Üçüncü taraf kütüphaneler
Belge ekleme (`dist/js/belge.js`) için dağıtım dosyaları `dist/vendor/` altında, sürümü sabit ve LICENSE dosyalarıyla durur; CDN yok. Yalnız kullanıcı dosya seçince yüklenir.
- `vendor/pdfjs-4.10.38/` — pdf.js (`pdf.min.mjs`, `pdf.worker.min.mjs`), Apache-2.0. Worker aynı kökenden dosya olarak verilir (CSP: `blob:` ve `unsafe-eval` yok).
- `vendor/mammoth-1.13.0/` — mammoth (`mammoth.browser.min.js`), BSD-2-Clause. DOCX → düz metin.
Yükseltme: boş bir dizinde `npm pack <paket>@<sürüm> --ignore-scripts`, dosyaları kopyala, yol ve sürümü `js/belge.js` başındaki sabitlerde güncelle.
Ataç düğmesi yalnız `GET /v1/saglik` cevabında `belge: true` (ya da `/v1/model` → `ozellikler.belge`) varsa görünür. Test: `test/belge_denetim.mjs` (örnek belgeler: `test/belge_ornek/uret.py`).
