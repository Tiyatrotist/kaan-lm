#!/usr/bin/env python3
"""Önbellek kırıcı: dist/ içindeki tüm göreli JS içe aktarmalarına ve index.html'deki js/css bağlantılarına ?v=<sürüm> ekler/günceller.
Neden: sunucuda Cache-Control başlığı yok; tarayıcı bazı alt kaynakları (özellikle ES modüllerini) eski önbellekten verebiliyor.
Kullanım: python3 surum_yukselt.py        (her arayüz değişikliğinden sonra; sürüm = şimdiki zaman damgası)
Tüm içe aktarmalar AYNI sürümü taşır; böylece aynı modül iki kez yüklenmez."""
import pathlib, re, sys, time

KOK = pathlib.Path(__file__).parent / 'dist'
surum = sys.argv[1] if len(sys.argv) > 1 else time.strftime('%Y%m%d%H%M%S')

# from './x.js'  /  from './x.js?v=1  /  import('./x.js')
ICE = re.compile(r"""((?:from\s+|import\s*\(\s*)['"](?:\./|\.\./js/)[\w\-]+\.js)(?:\?v=[\w]+)?(['"])""")
for dosya in sorted((KOK / 'js').glob('*.js')) + sorted((KOK / 'tanitim').glob('*.js')) + sorted((KOK / 'yonetim').glob('*.js')) + sorted((KOK / 'basvuru').glob('*.js')) + sorted((KOK / 'aile').glob('*.js')):
    s = dosya.read_text(encoding='utf-8')
    yeni = ICE.sub(lambda m: f"{m.group(1)}?v={surum}{m.group(2)}", s)
    if yeni != s:
        dosya.write_text(yeni, encoding='utf-8')

# index.html ve tanıtım sayfaları: css ve js bağlantıları (yazi.css dahil); harici adres yok
YOL = re.compile(r'((?:href|src)="(?:\.\./|/)?(?:(?:stil|js|yazi|aile)/[\w\-]+|tanitim/site|site|yonetim|basvuru|basvuru/basvuru)\.(?:css|js))(?:\?v=\w+)?(")')
for html in [KOK / 'index.html'] + sorted((KOK / 'tanitim').glob('*.html')) + sorted((KOK / 'yonetim').glob('*.html')) + sorted((KOK / 'basvuru').glob('*.html')) + sorted((KOK / 'aile').glob('*.html')):
    s = html.read_text(encoding='utf-8')
    yeni = YOL.sub(lambda m: f"{m.group(1)}?v={surum}{m.group(2)}", s)
    if yeni != s:
        html.write_text(yeni, encoding='utf-8')

# service worker kabuk sürümü
sw = KOK / 'sw.js'
s = sw.read_text(encoding='utf-8')
yeni = re.sub(r"const SURUM = 'kaan-kabuk-[\w\-]+';", f"const SURUM = 'kaan-kabuk-{surum}';", s)
if yeni != s:
    sw.write_text(yeni, encoding='utf-8')
print('sürüm', surum)
