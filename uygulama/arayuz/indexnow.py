#!/usr/bin/env python3
"""IndexNow: site haritalarındaki adresleri Bing/Yandex/Seznam'a bildirir (Google desteklemez).
Kullanım: python3 indexnow.py   (tanıtım sayfası değişince, uret.py + surum_yukselt.py'den sonra; her yayında değil).
Anahtar dosyası: dist/2947e4469d9976ac2ef21c517c47e24c.txt ve dist/aile/ aynısı (nginx iki alan adında da sunar)."""
import json, pathlib, re, urllib.request
ANAHTAR = '2947e4469d9976ac2ef21c517c47e24c'
DIST = pathlib.Path(__file__).parent / 'dist'
for host, harita in (('kaan.tiyatrotist.com.tr', DIST / 'seo/sitemap.xml'), ('alfabe.tiyatrotist.com.tr', DIST / 'aile/sitemap.xml')):
    adresler = re.findall(r'<loc>(.*?)</loc>', harita.read_text(encoding='utf-8'))
    govde = json.dumps({'host': host, 'key': ANAHTAR, 'keyLocation': f'https://{host}/{ANAHTAR}.txt', 'urlList': adresler}).encode()
    istek = urllib.request.Request('https://api.indexnow.org/indexnow', govde, {'Content-Type': 'application/json; charset=utf-8'})
    with urllib.request.urlopen(istek, timeout=20) as c:
        print(host, len(adresler), 'adres', c.status)
