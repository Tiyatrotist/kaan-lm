#!/usr/bin/env python3
"""Tanıtım sitesini bağımsız yayına (Cloudflare Pages "dosya yükle") hazırlar: yayin/kaan-site/ + yayin/kaan-site.zip.
Uygulamanın dist/ dosyalarından yalnızca siteyi çalıştıran parçaları alır; yolları düzleştirir (../ → ./).
Kullanım: python3 site/yayin_hazirla.py [--uygulama https://tunel-adresi] [--api https://tunel-adresi/v1]
Öncesinde: python3 site/uret.py && python3 surum_yukselt.py"""
import argparse, pathlib, re, shutil, sys
KOK = pathlib.Path(__file__).parent.parent
DIST = KOK / 'dist'
CIKTI = KOK / 'yayin' / 'kaan-site'
ap = argparse.ArgumentParser()
ap.add_argument('--uygulama', default='baslat.html', help="'Sohbete git' bağlantılarının hedefi (tünel/alan adresi)")
ap.add_argument('--api', default='', help="canlı durum için API kökü (ör. https://.../v1); boşsa canlı durum kapalı")
ap.add_argument('--duz', action='store_true', help='tüm dosyaları tek klasöre koy (GitHub web arayüzünden yükleme için); CSP <meta> ile eklenir')
a = ap.parse_args()
if a.duz: CIKTI = KOK / 'yayin' / 'kaan-site-duz'

if CIKTI.exists(): shutil.rmtree(CIKTI)
CIKTI.mkdir(parents=True)

# 1) sayfalar: ../ → ./, manifest bağlantısı (uygulamaya ait) çıkar, uygulama bağlantısı
for f in sorted((DIST / 'tanitim').glob('*.html')):
    s = f.read_text(encoding='utf-8')
    s = re.sub(r'\s*<link rel="manifest"[^>]*>', '', s)
    s = s.replace('href="../" data-uygulama', f'href="{a.uygulama}" data-uygulama')
    s = s.replace('href="../basvuru/" data-basvuru', f'href="{a.uygulama.rstrip("/")}/basvuru/" data-basvuru')
    s = re.sub(r'(href|src)="\.\./', r'\1="', s)
    (CIKTI / f.name).write_text(s, encoding='utf-8')

# 2) site.css, site.js (import yolları ./js/…, ayarlar)
shutil.copy(DIST / 'tanitim' / 'site.css', CIKTI / 'site.css')
js = (DIST / 'tanitim' / 'site.js').read_text(encoding='utf-8')
js = js.replace("'../js/", "'./js/")
js = re.sub(r"const UYGULAMA_ADRESI = '[^']*';", f"const UYGULAMA_ADRESI = '{a.uygulama}';", js)
js = re.sub(r"const API_KOKU = '[^']*';", f"const API_KOKU = '{a.api}';", js)
(CIKTI / 'site.js').write_text(js, encoding='utf-8')

# 3) js bağımlılık kapanışı (yalnızca gerekenler)
(CIKTI / 'js').mkdir()
kuyruk = re.findall(r"from '\./js/([\w\-]+\.js)", js)
gorulen = set(['tema-erken.js'])
while kuyruk:
    ad = kuyruk.pop()
    if ad in gorulen: continue
    gorulen.add(ad)
    metin = (DIST / 'js' / ad).read_text(encoding='utf-8')
    kuyruk += re.findall(r"from '\./([\w\-]+\.js)", metin)
for ad in sorted(gorulen):
    shutil.copy(DIST / 'js' / ad, CIKTI / 'js' / ad)

# 4) stil, yazı tipleri, simge
(CIKTI / 'stil').mkdir()
for ad in ('tokenlar', 'taban', 'bilesenler', 'hareket'):
    shutil.copy(DIST / 'stil' / f'{ad}.css', CIKTI / 'stil' / f'{ad}.css')
shutil.copytree(DIST / 'yazi', CIKTI / 'yazi')
shutil.copy(DIST / 'favicon.svg', CIKTI / 'favicon.svg')

# 5) Cloudflare Pages başlıkları (_headers): güvenlik + önbellek
baglanti = "'self'" + (' ' + re.match(r'(https?://[^/]+)', a.api).group(1) if a.api else '')
(CIKTI / '_headers').write_text(f"""/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: no-referrer
  Content-Security-Policy: default-src 'self'; connect-src {baglanti}; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'
  Cache-Control: no-cache
/yazi/*
  Cache-Control: public, max-age=31536000, immutable
""", encoding='utf-8')

# 6) doğrulama: tüm göreli bağlantılar ve içe aktarmalar mevcut mu
kirik = []
for f in CIKTI.rglob('*'):
    if f.suffix == '.html':
        for r in re.findall(r'(?:href|src)="([^"#]+)"', f.read_text(encoding='utf-8')):
            if r.startswith(('http', 'mailto', 'data:')): continue
            if not (f.parent / r.split('?')[0]).exists(): kirik.append((f.name, r))
    elif f.suffix == '.js':
        for r in re.findall(r"from '(\.[^']+)'", f.read_text(encoding='utf-8')):
            if not (f.parent / r.split('?')[0]).exists(): kirik.append((f.name, r))
if kirik: print('KIRIK:', kirik); sys.exit(1)

if a.duz:
    # alt klasörleri köke taşı, yolları düzelt, CSP'yi <meta> olarak ekle (GitHub Pages özel başlık desteklemez)
    for alt in ('js', 'stil', 'yazi'):
        for f in list((CIKTI / alt).iterdir()):
            shutil.move(str(f), CIKTI / f.name)
        (CIKTI / alt).rmdir()
    (CIKTI / '_headers').unlink()
    csp = f"default-src 'self'; connect-src {baglanti}; img-src 'self' data:; style-src 'self' 'unsafe-inline'"
    for f in CIKTI.glob('*.html'):
        t = f.read_text(encoding='utf-8')
        t = re.sub(r'(href|src)="(?:stil|js|yazi)/', r'\1="', t)
        t = t.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n  <meta http-equiv="Content-Security-Policy" content="{csp}">', 1)
        f.write_text(t, encoding='utf-8')
    j = (CIKTI / 'site.js').read_text(encoding='utf-8').replace("'./js/", "'./")
    (CIKTI / 'site.js').write_text(j, encoding='utf-8')
    (CIKTI / 'README.md').write_text('# Kaan\n\nKaan tanıtım sitesi. Sıfırdan Türkçe eğitilmiş küçük bir yapay zekâ modeli.\nBu depo yalnızca yayınlanmış statik sayfaları içerir.\n', encoding='utf-8')
    for f in CIKTI.iterdir():
        if f.suffix == '.html':
            for r in re.findall(r'(?:href|src)="([^"#]+)"', f.read_text(encoding='utf-8')):
                if not r.startswith(('http', 'mailto', 'data:')) and not (CIKTI / r.split('?')[0]).exists(): kirik.append((f.name, r))
        elif f.suffix == '.js':
            for r in re.findall(r"from '(\.[^']+)'", f.read_text(encoding='utf-8')):
                if not (CIKTI / r.split('?')[0]).exists(): kirik.append((f.name, r))
    if kirik: print('KIRIK:', kirik); sys.exit(1)
shutil.make_archive(str(CIKTI), 'zip', CIKTI)
boyut = sum(x.stat().st_size for x in CIKTI.rglob('*') if x.is_file())
print(f"hazır: {CIKTI} ({len(list(CIKTI.rglob('*')))} öğe, {boyut/1024:.0f} KB) ve {CIKTI.parent/'kaan-site.zip'}")
