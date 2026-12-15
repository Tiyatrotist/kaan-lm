#!/usr/bin/env python3
"""Tanıtım sitesi üretici: site/sablon.html + site/sayfalar/*.html → dist/tanitim/*.html (derleme aracı gerekmez).
Kullanım: python3 site/uret.py   (sayfa/şablon değişince; ardından surum_yukselt.py)"""
import pathlib, re, html, json
KOK = pathlib.Path(__file__).parent
HEDEF = KOK.parent / 'dist' / 'tanitim'
ALAN = 'https://kaan.tiyatrotist.com.tr'
OG = f'{ALAN}/tanitim/og-kaan.png'
# slug: (başlık ≤60, açıklama ~150, anahtar, temiz adres)
SAYFALAR = {
    'index': ('Kaan yapay zekâ (Kaan AI) nedir? Sıfırdan Türkçe model', 'Kaan yapay zekâ (Kaan AI), sıfırdan Türkçe eğitilen ücretsiz yerli sohbet modelidir. Alfabe ailesinden; Google ya da e-postayla hesap aç, hemen sor.', 'ana', '/hakkinda'),
    'sinirlar': ('Kaan neler yapabilir? Türkçe yapay zekânın sınırları', 'Türkçe dil modeli Kaan nelerde iyi, nelerde zayıf? Küçük bir modelin neleri yapabildiğini, nerede yanıldığını dürüstçe anlatıyoruz.', 'sinirlar', '/sinirlar'),
    'sss': ('Kaan yapay zekâ hakkında sık sorulan sorular', 'Kaan AI nedir, ücretli mi, sohbetlerin saklanıyor mu, TUSAŞ’ın KAAN uçağıyla ilgisi var mı? Türkçe yapay zekâ Kaan hakkında kısa cevaplar.', 'sss', '/sss'),
    'gunluk': ('Kaan geliştirme günlüğü — Türkçe yapay zekâ nasıl yapılıyor', 'Kaan geliştirme günlüğü: sıfırdan Türkçe yapay zekâ modeli nasıl eğitiliyor? Yaptığımız işleri, ölçtüğümüz sayıları ve yanıldığımız yerleri yazıyoruz.', 'gunluk', '/gunluk'),
    'model': ('Kaan’ın modeli: sıfırdan eğitilmiş Türkçe dil modeli', 'Kaan, yaklaşık 110 milyon parametreli, sıfırdan Türkçe eğitilmiş küçük bir dil modeli. Veri ilkeleri, kaynaklı cevaplar ve sınırları burada.', 'model', '/model'),
    'durum': ('Kaan durumu: yapay zekâ şu an çalışıyor mu?', 'Türkçe yapay zekâ Kaan şu an çalışıyor mu, sırada kaç kişi var? Kaan’ın canlı durumunu buradan görebilirsin.', 'durum', '/durum'),
    'baslat': ('Kaan’ı kullanmaya başla — ücretsiz Türkçe yapay zekâ', 'Kaan ücretsiz ve herkese açık: Google ya da e-postayla bir dakikada hesap aç, Türkçe yapay zekâ ile hemen sohbet etmeye başla.', 'baslat', '/baslat'),
    'gizlilik': ('Gizlilik ve aydınlatma — Kaan', 'Kaan gizlilik ve KVKK aydınlatma metni (taslak): hangi veri tutulur, ne kadar süre saklanır, nasıl silinir.', 'gizlilik', '/gizlilik'),
    'kosullar': ('Kullanım koşulları — Kaan', 'Kaan beta kullanım koşulları (taslak): hizmetin kapsamı, kullanım hakkı ve sorumluluk.', 'kosullar', '/kosullar'),
    '404': ('Sayfa bulunamadı — Kaan', 'Aradığınız sayfa bulunamadı.', '404', None),
}
def jsonld(slug, icerik):
    if slug == 'index':
        d = {'@context': 'https://schema.org', '@type': 'WebApplication', 'name': 'Kaan', 'alternateName': ['Kaan AI', 'Kaan yapay zekâ', 'Kaan yapay zeka'], 'url': ALAN + '/',
             'description': 'Sıfırdan Türkçe eğitilen, ücretsiz yerli yapay zekâ sohbet modeli.',
             'applicationCategory': 'UtilitiesApplication', 'operatingSystem': 'Web, Android', 'inLanguage': 'tr',
             'isAccessibleForFree': True, 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'TRY'},
             'publisher': {'@type': 'Organization', 'name': 'Alfabe', 'url': 'https://alfabe.tiyatrotist.com.tr/'},
             'creator': {'@type': 'Person', 'name': 'kurucu', 'url': 'https://tiyatrotist.com.tr/', 'sameAs': ["https://tiyatrotist.com.tr/","https://github.com/Tiyatrotist","https://x.com/Tiyatrotist","https://instagram.com/Tiyatrotist","https://youtube.com/@Tiyatrotist"]}}
    elif slug == 'sss':
        guc = lambda h: html.unescape(re.sub(r'<[^>]+>', '', h)).strip()
        d = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
            {'@type': 'Question', 'name': guc(q), 'acceptedAnswer': {'@type': 'Answer', 'text': guc(c)}}
            for q, c in re.findall(r'<summary>(.*?)</summary><div class="cevap">(.*?)</div>', icerik)]}
    elif slug == 'gunluk':
        guc = lambda h: html.unescape(re.sub(r'<[^>]+>', '', h)).strip()
        yazar = {'@type': 'Person', 'name': 'kurucu'}
        yazilar = []
        for gun_id, iso, govde in re.findall(r'<article class="gunluk-gun" id="(t-(\d{4}-\d\d-\d\d))">(.*?)</article>', icerik, re.S):
            for i, (b, p) in enumerate(re.findall(r'<h3>(.*?)</h3>\s*<p>(.*?)</p>', govde, re.S), 1):
                yazilar.append({'@type': 'BlogPosting', 'headline': guc(b), 'description': guc(p)[:200], 'datePublished': iso, 'inLanguage': 'tr',
                                'author': yazar, 'mainEntityOfPage': f'{ALAN}/gunluk#{gun_id}'})
        d = {'@context': 'https://schema.org', '@type': 'Blog', 'name': 'Kaan geliştirme günlüğü', 'url': ALAN + '/gunluk', 'inLanguage': 'tr',
             'publisher': {'@type': 'Organization', 'name': 'Alfabe', 'url': 'https://alfabe.tiyatrotist.com.tr/'}, 'blogPost': yazilar}
    elif slug == 'model':
        d = {'@context': 'https://schema.org', '@type': 'TechArticle', 'headline': 'Kaan’ın modeli', 'url': ALAN + '/model', 'inLanguage': 'tr',
             'description': 'Kaan’ın ne tür bir model olduğu, veri ilkeleri, kaynaklı cevaplar ve sınırları.',
             'author': {'@type': 'Person', 'name': 'kurucu'}, 'dateModified': '2026-11-16',
             'publisher': {'@type': 'Organization', 'name': 'Alfabe', 'url': 'https://alfabe.tiyatrotist.com.tr/'},
             'about': {'@type': 'SoftwareApplication', 'name': 'Kaan', 'url': ALAN + '/', 'applicationCategory': 'UtilitiesApplication', 'inLanguage': 'tr'}}
    else:
        return ''
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace('</', '<\\/') + '</script>'
def ust(slug, baslik, aciklama, adres, icerik):
    e = html.escape
    s = f'<meta name="description" content="{e(aciklama)}">\n  <title>{e(baslik)}</title>'
    if adres is None:
        return s + '\n  <meta name="robots" content="noindex">'
    url = ALAN + adres
    og = [('og:type', 'website'), ('og:site_name', 'Kaan'), ('og:locale', 'tr_TR'), ('og:title', baslik),
          ('og:description', aciklama), ('og:url', url), ('og:image', OG), ('og:image:width', '1200'), ('og:image:height', '630'),
          ('og:image:alt', 'Kaan: Harfi harfine Türkçe.')]
    s += f'\n  <link rel="canonical" href="{url}">'
    s += ''.join(f'\n  <meta property="{k}" content="{e(v)}">' for k, v in og)
    s += '\n  <meta name="twitter:card" content="summary_large_image">'
    j = jsonld(slug, icerik)
    return s + ('\n  ' + j if j else '')
sablon = (KOK / 'sablon.html').read_text(encoding='utf-8')
for slug, (baslik, aciklama, anahtar, adres) in SAYFALAR.items():
    icerik = (KOK / 'sayfalar' / f'{slug}.html').read_text(encoding='utf-8').rstrip('\n')
    s = sablon
    for k, v in {'{{ust}}': ust(slug, baslik, aciklama, adres, icerik), '{{sayfa}}': anahtar, '{{icerik}}': icerik}.items():
        s = s.replace(k, v)
    for a in ('sinirlar', 'sss', 'durum', 'gunluk', 'model'):
        s = s.replace('{{akt_%s}}' % a, ' aria-current="page"' if anahtar == a else '')
    (HEDEF / f'{slug}.html').write_text(s, encoding='utf-8')
# Eski beta.html adresi (paylaşılmış bağlantılar) yeni sayfaya yönlenir
(HEDEF / 'beta.html').write_text('<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="robots" content="noindex">'
    '<meta http-equiv="refresh" content="0; url=/baslat"><title>Kaan</title></head>'
    '<body><p><a href="/baslat">Kaan’ı kullanmaya başla</a></p></body></html>\n', encoding='utf-8')
print('üretildi:', ', '.join(f'{k}.html' for k in SAYFALAR))
