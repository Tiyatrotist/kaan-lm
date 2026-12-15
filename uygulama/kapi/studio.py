"""Alfabe Studio S1 arka ucu (products/alfabe/STUDIO.md): proje + metin dosyaları, sürümler, zip, Kaan'a iş verme (öneri).

Ayrı veritabanı (KAAN_STUDIO_VT, varsayılan runtime/beta/studio.sqlite3). Kapıdan yalnız: oturum (geçiş kodu üretmek için), kullanıcı satırı
(durum/ad), plan (premium mi), model çağrısı ve günlük hak. Studio'nun kendi oturumu `studio_oturum` çerezidir; jeton ve kod yalnız
SHA-256 özetiyle saklanır. Studio içeriği (dosya, istem, model cevabı) hiçbir yerde günlüğe yazılmaz.

Uçlar (hepsi /v1/studio/ altında, JSON; hata biçimi kapının `hata` yardımcısı → {"hata": {kod, mesaj, neden?}}):
  POST gecis (kapı oturumu) · POST gir {kod} · GET ben · POST cikis
  GET|POST projeler · PATCH|DELETE projeler/{id} · GET projeler/{id}/dosyalar · GET|PUT|DELETE projeler/{id}/dosya
  POST projeler/{id}/tasi · GET projeler/{id}/surumler · POST projeler/{id}/geri-al · POST projeler/{id}/ice-aktar (multipart) · GET projeler/{id}/zip
  GET|POST projeler/{id}/gorevler · PATCH|DELETE projeler/{id}/gorevler/{gid}   (notlar: projedeki NOTLAR.md dosyası)
  Görev ağacı (§17): gorev.ust_id (aynı proje, döngü yok, derinlik ≤ 3, üst silinince alt silinir); proje.hedef (≤ 500 karakter, PATCH projeler)
  POST projeler/{id}/akis-cikar {hedef?} → {gorevler:[{baslik, aciklama, alt:[…]}]} önizleme (oluşturmaz) · POST projeler/{id}/gorevler/toplu {gorevler:[ağaç]} (≤ 50, tek işlem)
  GET modeller (model listesi + efor sınırı) · PATCH projeler/{id} {ad?, model?, efor?}
  GET sablonlar · POST projeler {ad, sablon?} ya da {ilk_mesaj} (ad ilk mesajdan türer)
  GET projeler/{id}/sohbet · POST projeler/{id}/sohbet {metin, model?} → text/event-stream (parca / bitti {cevap, kaynaklar, token} / hata)
  POST projeler/{id}/sohbet/kayit {rol, tur, metin, veri} (özel iletiler: sorular/plan/ilerleme/ozet) · PATCH projeler/{id}/sohbet/{mid} (yalnız ilerleme/ozet satırı; Faz C §19)
  GET onizle/{pid}/{yol:path} → HTML önizleme (CSS/JS/SVG satır içi; CSP sandbox allow-scripts, ağ yok)
  POST uret → text/event-stream (parca / bitti / hata); dosyaya YAZMAZ
  POST projeler/{id}/sor {soru, model?} → text/event-stream (parca / bitti {cevap, kaynaklar, token} / hata); proje dosyalarından kaynaklı cevap
Tarihler: Unix saniyesi (tam sayı). Çalıştırma: kapi.py içinden. Deneme: source/testler/test_studio.py"""
from __future__ import annotations

import asyncio
import hashlib
import io
import json
import math
import os
import posixpath
import urllib.parse
import re
import secrets
import sqlite3
import sys
import threading
import time
import zipfile
from email.parser import BytesParser
from email.policy import default as eposta_ilkesi
from pathlib import Path

import aiohttp
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse

import hak

CEREZ = "studio_oturum"
OTURUM_GUN = 30
GECIS_SN = 60
DOSYA_SINIRI = 256 * 1024           # bayt
PROJE_DOSYA_SINIRI = 200
KULLANICI_SINIRI = 10 * 1024 * 1024   # kullanıcının toplam dosya baytı (yalnız güncel içerik; sürümler sayılmaz)
SURUM_SAYISI = 20                   # dosya başına tutulan son sürüm
YUKLEME_SINIRI = 12 * 1024 * 1024   # ice-aktar gövdesi
ZIP_GIRDI_SINIRI = 500              # zip içinde bakılacak en çok girdi
ZIP_OKUMA_SINIRI = 20 * 1024 * 1024   # zip'ten açılan toplam bayt (bomba koruması)
AD_SINIRI = 80
ISTEK_SINIRI = 500                  # uret: kullanıcı isteği (karakter)
API_MESAJ_SINIRI = 12000            # Kaan API: mesaj başına karakter (kaan_api.Mesaj; env KAAN_API_MESAJ_SINIRI ile aynı varsayılan)
GUVENLI_MESAJ = 2000                # modelin bağlamı öğrenilemezse: karakter sınırı (eski değer) ve çıktı tokenı
GUVENLI_CIKTI = 600
CIKTI_TOKEN = 1200                  # Kaan API: en_fazla_token üst sınırı (bağlam küçükse bağlamın yarısına iner)
BAGLAM_PAYI = 100                   # sistem iletisi + sohbet şablonu için ayrılan token
GOREV_SINIRI = 200                  # proje başına görev
GOREV_DERINLIK = 3                  # ağaç: kök = 1
TOPLU_SINIRI = 50                   # toplu oluşturmada en çok görev
HEDEF_SINIRI = 500
AKIS_GOREV = 8                      # akis-cikar: en çok görev (alt görevler dahil), en çok 2 düzey
GOREV_DURUMLARI = ("yapilacak", "yapiliyor", "bitti")
SOR_PARCA_SATIR, SOR_ADIM = 40, 30  # sor: parça boyu ve kayma (10 satır örtüşme)
SOR_PARCA_KARAKTER = 3000           # tek parçanın modele giden en çok karakteri (tek satırlık dev dosya koruması)
SOR_INDEKS_KARAKTER = 1_500_000     # shortcut: sor yalnız ilk ~1,5 MB metni indeksler (dosya yoluna göre sıralı); büyük projede ilerisi aranmaz
SOHBET_SINIRI = 200                 # proje başına saklanan mesaj; eskiler silinir
SOHBET_TURLERI = ("metin", "sorular", "plan", "ilerleme", "ozet")   # §19: sohbette özel iletiler (soru kartı özeti, plan, canlı ilerleme, akış özeti)
SOHBET_OZEL_METIN = 4000
SOHBET_VERI_SINIRI = 24000          # bayt (JSON)
DURUM_KARAKTER = 700                # sohbet istemine giren proje durumu (hedef + görevler + dosyalar)
SOHBET_GECMIS = 6                   # modele giden son mesaj sayısı (3 tur); bağlama sığmazsa eskiden başlayarak atılır
SOHBET_GECMIS_KARAKTER = 600        # geçmişteki tek mesajdan modele giden en çok karakter
SOR_ADAY = 8                        # modele en çok bu kadar parça
SABLON_KLASORU = Path(__file__).resolve().parent / "studio_sablonlar"
BAGLAM_KARAKTER = 300               # seçimde modele verilen çevre (her yan, en çok)
KOD_UZANTILARI = {"py", "js", "ts", "tsx", "jsx", "html", "css", "json", "sh", "c", "h", "cpp", "hpp", "java", "kt", "go", "rs", "rb", "php",
                  "sql", "yml", "yaml", "toml", "xml", "swift", "cs", "lua"}
NABIZ_SN = 20
ISIM_KURALI = "Kullanıcının adını bilmiyorsan içerikte [Adın] gibi bir yer tutucu bırak; kendi adını içeriğe yazma."
SISTEM = ("Senin adın Kaan; bir yardımcısın. Kullanıcının dosyasını düzenle: isteği uygula. Yanıtında yalnızca istenen yeni içeriği "
          "tek bir ``` bloğu içinde ver; blok dışında açıklama yazma. " + ISIM_KURALI)
SISTEM_SOR = ("Senin adın Kaan; bir yardımcısın. Aşağıdaki numaralı kaynaklar kullanıcının projesinden parçalardır. Soruyu yalnızca bu kaynaklara dayanarak, kısa "
              "yanıtla; dayandığın kaynakları cümlenin sonunda [1] [2] biçiminde göster. Kaynaklarda yoksa bilmediğini söyle.")
SISTEM_AKIS = ("Senin adın Kaan; hedefleri küçük, yapılabilir görevlere bölen bir planlayıcısın. Kullanıcının hedefini en çok 2 düzeyde ve toplam en çok 8 göreve böl. "
               "YALNIZCA numaralı liste yaz. Ana görevler '1.', '2.' diye; alt görevler '1.1', '1.2' diye numaralanır. Her satır: 'Numara Kısa başlık: tek cümle açıklama'. "
               "Başka metin, giriş, sonuç ya da biçimlendirme yazma. Türkçe yaz.")
SISTEM_SOHBET = ("Senin adın Kaan; kullanıcıyla Türkçe sohbet eden, belge ve kod yazmasına yardım eden bir yardımcısın. Kısa ve net yanıtla. "
                 "Kod ya da yeni bir belge yazarsan ``` bloğu içinde ver. Aşağıda numaralı kaynaklar varsa onlara dayan ve cümlenin sonunda [1] "
                 "biçiminde göster; yoksa kendi bilginle yanıtla. 'Proje durumu' verilmişse ona göre yanıtla. " + ISIM_KURALI)
SISTEM_ADIM = ("Senin adın Kaan; bir yardımcısın. Verilen görevi kendin uygula; soru sorma, onay isteme. Kod ya da belge yazarsan yalnızca içeriği "
               "tek bir ``` bloğu içinde ver (bloğun başına dil adını yaz); blok dışına en çok bir sonuç cümlesi yaz. " + ISIM_KURALI)
# ---- §18 Faz B: proje türü şablonları (tür tanıma, hazır sorular, klasör düzeni, şablon plan) --------------------------------------------------
GOREV_TURLERI = ("yeni", "duzenle", "metin", "yok")
CALISMALAR = ("bekliyor", "calisiyor", "izin_bekliyor", "tamam", "hata", "reddedildi")
CALISMA_DURUM = {"bekliyor": "yapilacak", "calisiyor": "yapiliyor", "izin_bekliyor": "yapiliyor", "tamam": "bitti", "hata": "yapilacak", "reddedildi": "yapilacak"}
TALIMAT_SINIRI = 1000
PLAN_GOREV = 12                     # plan: en çok görev (eforla düşer)
PLAN_DERIN = 2
EFOR_GOREV = {1: 4, 2: 6, 3: 8, 4: 12}
EFOR_SORU = {1: 0, 2: 2, 3: 4, 4: 4}   # en çok toplam soru
EFOR_EK_SORU = {1: 0, 2: 0, 3: 1, 4: 2}  # KaanQ'nun ekleyebileceği
KILIT_SN = 600                      # takılı kalmış çalıştırma kilidi bu kadar sn sonra düşer
Q = lambda soru, *sec, coklu=False: {"soru": soru, "secenekler": list(sec), "coklu": coklu}   # noqa: E731
TUR_SABLON = {
    "web_sitesi": {"ad": "web sitesi", "anahtar": ["web", "site", "sayfa", "html", "portfolyo", "blog"],
                   "duzen": "index.html, css/ (stil dosyaları), js/ (betikler), img/ (görseller), metin içerikleri icerik/ klasöründe .md",
                   "sorular": [Q("Site ne için?", "Kişisel tanıtım", "Portfolyo", "Blog", "Etkinlik ya da proje"),
                               Q("Hangi bölümler olsun?", "Hakkımda", "Projeler", "İletişim", "Blog yazıları", coklu=True),
                               Q("Görünüm nasıl olsun?", "Sade ve açık renkli", "Koyu tema", "Renkli ve canlı")],
                   "varsayilan": [("yeni", "index.html", "Sayfa iskeleti", "Sayfanın HTML iskeletini yaz"), ("yeni", "css/stil.css", "Stil dosyası", "Sayfanın stilini yaz"),
                                  ("yeni", "js/betik.js", "Betik", "Sayfa için küçük bir betik yaz")]},
    "odev_raporu": {"ad": "ödev raporu", "anahtar": ["ödev", "odev", "rapor", "kompozisyon", "makale"],
                    "duzen": "bolumler/01-giris.md, bolumler/02-gelisme.md, bolumler/03-sonuc.md biçiminde numaralı bölümler",
                    "sorular": [Q("Rapor kaç sayfa olsun?", "1-2 sayfa", "3-5 sayfa", "6 sayfadan uzun"),
                                Q("Hangi bölümler olsun?", "Giriş", "Yöntem", "Bulgular", "Sonuç", coklu=True),
                                Q("Dil nasıl olsun?", "Resmî", "Sade")],
                    "varsayilan": [("yeni", "bolumler/01-giris.md", "Giriş", "Konuyu tanıtan giriş bölümünü yaz"), ("yeni", "bolumler/02-gelisme.md", "Gelişme", "Konuyu işleyen ana bölümü yaz"),
                                   ("yeni", "bolumler/03-sonuc.md", "Sonuç", "Sonuç bölümünü yaz")]},
    "dilekce": {"ad": "dilekçe", "anahtar": ["dilekçe", "dilekce", "itiraz", "şikayet", "şikâyet"],
                "duzen": "dilekce.md tek dosya",
                "sorular": [Q("Kime hitap ediyorsun?", "Okul müdürlüğü", "Kurum ya da belediye", "Mahkeme", "Başka"),
                            Q("Dilekçenin amacı nedir?", "Başvuru", "Şikâyet", "İtiraz", "Talep")],
                "varsayilan": [("yeni", "dilekce.md", "Dilekçe", "Dilekçeyi resmî biçimde yaz")]},
    "cv": {"ad": "özgeçmiş", "anahtar": ["cv", "özgeçmiş", "ozgecmis", "özgeçmiş"],
           "duzen": "cv.md tek dosya",
           "sorular": [Q("Hangi amaçla?", "Staj", "İlk iş", "Okul ya da burs", "Başka"),
                       Q("Hangi bölümler olsun?", "Eğitim", "Deneyim", "Beceriler", "Projeler", coklu=True)],
           "varsayilan": [("yeni", "cv.md", "Özgeçmiş", "Özgeçmişi düzenli bölümlerle yaz")]},
    "python": {"ad": "Python projesi", "anahtar": ["python", "betik", "script", "program", "uygulama", "oyun"],
               "duzen": "src/<paket>/ (kaynak), tests/ (testler), README.md",
               "sorular": [Q("Program ne türde?", "Komut satırı aracı", "Oyun", "Veri işleme", "Küçük kütüphane"),
                           Q("Test yazılsın mı?", "Evet", "Hayır")],
               "varsayilan": [("yeni", "src/uygulama/ana.py", "Ana program", "Programın ana dosyasını yaz"), ("yeni", "tests/test_ana.py", "Testler", "Ana programın testlerini yaz"),
                              ("yeni", "README.md", "Açıklama", "Projenin ne yaptığını ve nasıl çalıştığını kısaca yaz")]},
    "genel": {"ad": "belge", "anahtar": [], "duzen": "gerekirse bolumler/ klasörü; yoksa tek dosya",
              "sorular": [Q("Çıktı nasıl olsun?", "Tek belge", "Birkaç bölümlü belge", "Kısa not"), Q("Ton nasıl olsun?", "Resmî", "Sade", "Samimi")],
              "varsayilan": [("yeni", "belge.md", "Belge", "İsteğe uygun belgeyi yaz")]},
}
KLASOR_UZANTI = {"web_sitesi": {"css": "css/", "js": "js/", "png": "img/", "jpg": "img/", "jpeg": "img/", "svg": "img/", "gif": "img/", "webp": "img/", "md": "icerik/"}}
KLASOR_ISTISNA = {"README.md", "NOTLAR.md"}
SISTEM_SORU = ("Senin adın Kaan; bir yardımcısın. Kullanıcının isteğini netleştirmek için en çok {n} kısa soru öner. YALNIZCA şu JSON'u yaz: "
               '{{"sorular":[{{"soru":"...","secenekler":["...","..."]}}]}} Her sorunun 2-4 kısa seçeneği olsun. Başka metin yazma. Türkçe yaz.')
SISTEM_PLAN = ("Senin adın Kaan; işi küçük adımlara bölen bir planlayıcısın. YALNIZCA şu biçimde yaz: ilk satır 'HEDEF: tek cümle'. Sonra her satır: "
               "'Numara tür dosya | Başlık: tek cümle talimat'. tür: yeni (yeni dosya), duzenle (var olan dosya), metin (dosyasız), yok (üst başlık). "
               "Dosya yoksa '-' yaz. Alt adımlar '1.1' diye numaralanır, en çok 2 düzey. Dosyaları klasörlere ayır. Başka metin yazma. Türkçe yaz.")
SISTEM_KONTROL = ("Senin adın Kaan; bir yardımcısın. Aşağıdaki dosyayı istekle karşılaştır. Sorun yoksa yalnızca TAMAM yaz. Sorun varsa düzeltilmiş dosyanın tamamını tek bir ``` bloğunda ver; başka açıklama yazma. " + ISIM_KURALI)
SISTEM_BICIM = ("Senin adın Kaan; bir yardımcısın. Aşağıdaki metnin yalnızca biçimini düzelt (başlıklar, listeler, yazım); anlamı ve içeriği değiştirme. "
                "Düzeltilmiş metnin tamamını tek bir ``` bloğunda ver; başka açıklama yazma. " + ISIM_KURALI)
_PLAN_SATIR = re.compile(r"^(\s*)(?:[-*]\s+)?(\d+(?:\.\d+)*)[.)]?\s+\[?(yeni|düzenle|duzenle|metin|yok)\]?\s+(\S+)\s*[|:]\s*(.+?)\s*$", re.I)


def tr_kucuk(m: str) -> str:
    return m.replace("İ", "i").replace("I", "ı").lower()


def tur_tani(metin) -> str:
    """İstek metninden proje türü: anahtar kelimelerin en çok eşleştiği tür (eşitlikte sıradaki); hiçbiri yoksa genel."""
    m, en, secilen = tr_kucuk(metin if isinstance(metin, str) else ""), 0, "genel"
    for ad, t in TUR_SABLON.items():
        n = sum(1 for a in t["anahtar"] if re.search(r"(?<!\w)" + re.escape(tr_kucuk(a)), m))
        if n > en:
            en, secilen = n, ad
    return secilen


def klasorle(tur, yol: str) -> str:
    """Klasörsüz dosyayı türün düzenine yerleştirir (yalnız tanımlı kurallar; var olan klasörlü yola dokunmaz)."""
    if "/" in yol:
        return yol
    uz = yol.rsplit(".", 1)[-1].lower() if "." in yol else ""
    if tur == "python" and uz == "py":
        return ("tests/" if yol.startswith("test_") else "src/uygulama/") + yol
    if tur == "odev_raporu" and uz == "md" and yol not in KLASOR_ISTISNA:
        return "bolumler/" + yol
    return KLASOR_UZANTI.get(tur, {}).get(uz, "") + yol if yol not in KLASOR_ISTISNA and yol != "index.html" else yol


DIL_UZANTI = {"html": "html", "htm": "html", "css": "css", "js": "js", "javascript": "js", "ts": "ts", "typescript": "ts", "py": "py", "python": "py", "json": "json",
              "md": "md", "markdown": "md", "sh": "sh", "bash": "sh", "shell": "sh", "svg": "svg", "xml": "xml", "yaml": "yml", "yml": "yml", "sql": "sql", "txt": "txt", "text": "txt"}
METIN_DOSYA_ALTSINIR = 200          # dosyasız metin adımı: bundan kısa düzyazı dosya olmaz, yalnız sonuç olarak kalır
_TR_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜâîû", "cgiosuCGIOSUaiu")


def yol_adi(baslik: str) -> str:
    a = re.sub(r"[^a-z0-9]+", "-", (baslik or "").translate(_TR_ASCII).lower()).strip("-")[:40].strip("-")
    return a or "dosya"


def yol_cikar(tur, dil: str, baslik: str, mevcut, duzyazi=False) -> str:
    """Kod bloğunun dili + görev başlığından, proje türünün düzenine göre dosya yolu (örn. css → css/, js → js/; düzyazı → notlar/ ya da türün klasörü).
    `mevcut` (var olan + planlı yollar) ile çakışırsa -2, -3 eklenir. Sonuç her zaman geçerli (yol_denetle) bir yoldur."""
    mevcut = set(mevcut)
    dil = (dil or "").strip().lower()
    uz = "md" if duzyazi else DIL_UZANTI.get(dil) or (dil if re.fullmatch(r"[a-z0-9]{1,5}", dil) else "txt")
    if tur == "genel" and (uz in ("html", "css", "js") or any(y.endswith(".html") for y in mevcut)):
        tur = "web_sitesi"
    ad = "index" if uz == "html" and tur == "web_sitesi" and "index.html" not in mevcut else yol_adi(baslik)
    n = 1
    while True:
        yol_ = klasorle(tur, f"{ad}{'' if n == 1 else '-' + str(n)}.{uz}")
        if uz == "md" and "/" not in yol_:
            yol_ = "notlar/" + yol_
        if yol_ not in mevcut:
            return yol_denetle(yol_)
        n += 1


_KOD_BLOGU = re.compile(r"```([^\n`]*)\n(.*?)(?:\n?```|\Z)", re.S)


def ilk_cumle(metin: str, azami=160) -> str:
    """Kod blokları atılmış düzyazının ilk cümlesi (sonuç satırı); düzyazı yoksa boş."""
    t = " ".join(_KOD_BLOGU.sub(" ", metin or "").replace("**", "").replace("`", "").replace("#", " ").split())
    m = re.match(r"(.+?[.!?])(\s|$)", t)
    t = m.group(1) if m else t
    return t if len(t) <= azami else t[:azami - 1].rstrip() + "…"


def adim_cikar(tam: str, gorev, tur, mevcut):
    """Dosyasız (metin / yok) adımın cevabı → (yol, icerik, kod_mu) ya da None. Kod bloğu varsa en büyüğü dosya olur; yoksa 'metin' adımının
    yeterince uzun düzyazısı notlar/ (ya da türün klasörü) altında .md olur. Görevde hedef_dosya zaten varsa o yol kullanılır."""
    bloklar = [((d.strip().split() or [""])[0].lower(), c.strip("\n")) for d, c in _KOD_BLOGU.findall(tam or "") if c.strip()]
    if bloklar:
        dil, icerik = max(bloklar, key=lambda b: len(b[1]))
        kod = True
    else:
        icerik, dil, kod = (tam or "").strip(), "md", False
        if gorev["tur"] != "metin" or len(icerik) < METIN_DOSYA_ALTSINIR:
            return None
    yol_ = gorev["hedef_dosya"] or yol_cikar(tur, dil, gorev["baslik"], mevcut, duzyazi=not kod)
    return yol_, icerik + "\n", kod


def plan_ayristir(metin: str):
    """Modelin sıkı satır biçimi → (hedef, [{baslik, aciklama, tur, hedef_dosya, talimat, alt}]). Numarasız/biçimsiz satır atlanır; en çok 2 düzey; üstsüz alt satır kök olur."""
    hedef, kokler = "", []
    for ham in (metin or "").splitlines():
        if not hedef and re.match(r"^\s*HEDEF\s*:", ham, re.I):
            hedef = ham.split(":", 1)[1].strip()[:HEDEF_SINIRI]
            continue
        m = _PLAN_SATIR.match(ham.replace("\t", "    "))
        if not m:
            continue
        girinti, no, tur, yol, yazi = m.groups()
        yazi = yazi.replace("**", "").replace("`", "").strip()
        baslik, _, talimat = yazi.partition(":") if 0 < yazi.find(":") <= 90 else (yazi, "", "")
        baslik, talimat = baslik.strip()[:200], talimat.strip()[:TALIMAT_SINIRI]
        if not baslik or no.count(".") >= PLAN_DERIN:
            continue
        tur = tr_kucuk(tur).replace("düzenle", "duzenle")
        d = {"baslik": baslik, "aciklama": talimat[:500], "tur": tur, "hedef_dosya": None if yol in ("-", "—") else yol.strip("`"), "talimat": talimat, "alt": []}
        if ("." in no or len(girinti) >= 2) and kokler:
            kokler[-1]["alt"].append(d)
        else:
            kokler.append(d)
    return hedef, kokler


def plan_duzenle(tur, agac, var, proje_model="otomatik", azami=PLAN_GOREV):
    """Planı doğrular/düzeltir (güven sınırı: istemciden gelen plan da buradan geçer). Yol `yol_denetle`; derinlik ≤ 2; ≤ azami görev;
    dosya varsa 'yeni' → 'duzenle', yoksa 'duzenle' → 'yeni'; model: proje modeli otomatik değilse onunki, yoksa dosyalı → KaanQ, dosyasız → Kaan; talimat boşsa başlıktan."""
    gorulen, sayi = set(var), [0]

    def oge(d, derin):
        if not isinstance(d, dict) or sayi[0] >= azami:
            return None
        baslik = d.get("baslik")
        baslik = " ".join(baslik.replace("**", "").split())[:200] if isinstance(baslik, str) else ""
        if not baslik:
            return None
        yol = d.get("hedef_dosya")
        if isinstance(yol, str) and yol.strip() not in ("", "-"):
            try:
                yol = yol_denetle(klasorle(tur, yol.strip().strip("`")))
            except Hata:
                return None
        else:
            yol = None
        t = d.get("tur") if d.get("tur") in GOREV_TURLERI else None
        if yol:
            t = "duzenle" if yol in gorulen else "yeni"
            gorulen.add(yol)
        elif t in ("yeni", "duzenle") or t is None:
            t = "metin" if t else "yok"
        sayi[0] += 1
        model = d.get("model")
        if proje_model in hak.MODEL_ADRES:
            model = proje_model
        elif not (isinstance(model, str) and model in hak.MODEL_ADRES):
            model = "kaanq-1" if yol else "kaan"   # dosya yazan her adım KaanQ: Kaan 0.4 belge metni yazamıyor (2026-12-07 gerçek deneme)
        aciklama = d.get("aciklama") if isinstance(d.get("aciklama"), str) else ""
        talimat = d.get("talimat") if isinstance(d.get("talimat"), str) and d["talimat"].strip() else ""
        talimat = (talimat.strip() or (f"{baslik}: {aciklama.strip()}" if aciklama.strip() else baslik))[:TALIMAT_SINIRI]
        alt = [x for x in (oge(a, derin + 1) for a in (d.get("alt") if isinstance(d.get("alt"), list) and derin < PLAN_DERIN else [])) if x]
        return {"baslik": baslik, "aciklama": aciklama[:500], "tur": t, "hedef_dosya": yol, "model": model, "talimat": talimat, "alt": alt}
    return [x for x in (oge(d, 1) for d in (agac if isinstance(agac, list) else [])) if x]


def plan_yollari(agac) -> list:
    return sorted({d["hedef_dosya"] for d in _duz(agac) if d.get("hedef_dosya")})


def _duz(agac):
    for d in agac:
        yield d
        yield from _duz(d.get("alt", []))


def varsayilan_plan(tur, istek):
    """Model biçimli plan veremezse şablondan basit plan (ham ağaç; plan_duzenle'den geçer)."""
    return [{"baslik": b, "aciklama": t, "tur": r, "hedef_dosya": y, "talimat": t, "alt": []} for r, y, b, t in TUR_SABLON[tur]["varsayilan"]]


def ek_sorulari_ayristir(metin: str, azami: int) -> list:
    """KaanQ'nun JSON'u → [{soru, secenekler, coklu}] (en çok `azami`); bozuk ya da biçimsiz → []."""
    try:
        i, j = metin.index("{"), metin.rindex("}")
        liste = json.loads(metin[i:j + 1]).get("sorular")
    except (ValueError, AttributeError):
        return []
    sonuc = []
    for q in liste if isinstance(liste, list) else []:
        sec = q.get("secenekler") if isinstance(q, dict) else None
        soru = q.get("soru") if isinstance(q, dict) else None
        if not isinstance(soru, str) or not 3 <= len(soru.strip()) <= 120 or not isinstance(sec, list):
            continue
        sec = [x.strip() for x in sec if isinstance(x, str) and 1 <= len(x.strip()) <= 40][:4]
        if len(sec) >= 2 and len(sonuc) < azami:
            sonuc.append({"soru": soru.strip(), "secenekler": sec, "coklu": q.get("coklu") is True})
    return sonuc


SEMA = """
CREATE TABLE IF NOT EXISTS proje (id TEXT PRIMARY KEY, kullanici_id TEXT NOT NULL, ad TEXT NOT NULL, olusturma INTEGER NOT NULL, guncellendi INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS proje_kullanici ON proje(kullanici_id);
CREATE TABLE IF NOT EXISTS dosya (proje_id TEXT NOT NULL REFERENCES proje(id) ON DELETE CASCADE, yol TEXT NOT NULL, icerik TEXT NOT NULL,
  boyut INTEGER NOT NULL, surum INTEGER NOT NULL, guncellendi INTEGER NOT NULL, PRIMARY KEY (proje_id, yol));
CREATE TABLE IF NOT EXISTS surum (proje_id TEXT NOT NULL REFERENCES proje(id) ON DELETE CASCADE, yol TEXT NOT NULL, surum INTEGER NOT NULL,
  icerik TEXT NOT NULL, boyut INTEGER NOT NULL, tarih INTEGER NOT NULL, PRIMARY KEY (proje_id, yol, surum));
CREATE TABLE IF NOT EXISTS gorev (id TEXT PRIMARY KEY, proje_id TEXT NOT NULL REFERENCES proje(id) ON DELETE CASCADE, baslik TEXT NOT NULL,
  aciklama TEXT NOT NULL DEFAULT '', durum TEXT NOT NULL CHECK (durum IN ('yapilacak','yapiliyor','bitti')), sira REAL NOT NULL, dosyalar TEXT NOT NULL DEFAULT '[]',
  olusturuldu INTEGER NOT NULL, guncellendi INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS gorev_proje ON gorev(proje_id);
CREATE TABLE IF NOT EXISTS sohbet (id INTEGER PRIMARY KEY AUTOINCREMENT, proje_id TEXT NOT NULL REFERENCES proje(id) ON DELETE CASCADE,
  rol TEXT NOT NULL CHECK (rol IN ('kullanici','kaan')), metin TEXT NOT NULL, kaynaklar TEXT NOT NULL DEFAULT '[]', zaman INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS sohbet_proje ON sohbet(proje_id, id);
CREATE TABLE IF NOT EXISTS izin (id INTEGER PRIMARY KEY AUTOINCREMENT, proje_id TEXT NOT NULL REFERENCES proje(id) ON DELETE CASCADE,
  kapsam TEXT NOT NULL CHECK (kapsam IN ('proje','dosya')), yol TEXT, olusturuldu INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS izin_proje ON izin(proje_id);
CREATE TABLE IF NOT EXISTS gecis_kodu (kod_ozet TEXT PRIMARY KEY, kullanici_id TEXT NOT NULL, bitis INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS studio_oturum (jeton_ozet TEXT PRIMARY KEY, kullanici_id TEXT NOT NULL, olusturma INTEGER NOT NULL, bitis INTEGER NOT NULL);
"""
ozet = lambda m: hashlib.sha256(m.encode("utf-8")).hexdigest()  # noqa: E731


class Hata(Exception):
    def __init__(self, kod, mesaj, durum, **ek):
        self.kod, self.mesaj, self.durum, self.ek = kod, mesaj, durum, ek


def yol_denetle(yol) -> str:
    """Güven sınırı: göreli, normalize, `..`/baş `/`/NUL/ters bölü yok, ≤200 karakter."""
    if (not isinstance(yol, str) or not 1 <= len(yol) <= 200 or "\0" in yol or "\\" in yol or yol.startswith("/")
            or posixpath.normpath(yol) != yol or yol == "." or ".." in yol.split("/") or any(ord(c) < 32 for c in yol)):
        raise Hata("gecersiz_yol", "Dosya yolu geçersiz.", 422)
    return yol


ONIZLEME_CSP = ("sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; "
                "base-uri 'none'; form-action 'none'")
_ETIKET_LINK = re.compile(r"<link\b[^>]*>", re.I)
_ETIKET_BETIK = re.compile(r"<script\b([^>]*?)>\s*</script\s*>", re.I)
_ETIKET_IMG = re.compile(r"<img\b[^>]*>", re.I)
_ETIKET_A = re.compile(r"(<a\b[^>]*?\bhref\s*=\s*)([\"'])(?!#)[^\"']*\2", re.I)
_OZNITELIK = re.compile(r"""\b([a-zA-Z-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""")


def _oz(etiket: str, ad: str):
    for m in _OZNITELIK.finditer(etiket):
        if m.group(1).lower() == ad:
            return m.group(2) if m.group(2) is not None else m.group(3)
    return None


def goreli_yol(href, dizin: str):
    """Sayfadaki href → proje kökünden yol; dış adres (şema, //, #), kök dışına çıkan ya da geçersiz yol → None."""
    if not isinstance(href, str) or not href.strip() or re.match(r"^([a-z][a-z0-9+.-]*:|//|#)", href.strip(), re.I):
        return None
    h = urllib.parse.unquote(re.split(r"[?#]", href.strip())[0])
    yol = posixpath.normpath(h[1:] if h.startswith("/") else posixpath.join(dizin, h))
    try:
        return yol_denetle(yol)
    except Hata:
        return None


def onizleme_html(icerik: str, yol: str, oku) -> str:
    """Önizleme sayfası: proje CSS/JS/SVG dosyaları satır içine alınır (ağ yok; CSP başlığı zaten ağı kapatır), sayfa dışı bağlantılar # olur.
    oku(yol) → metin | None. Bulunamayan dosyaya işaret eden etiket kaldırılır."""
    dizin = posixpath.dirname(yol)

    def link(m):
        e = m.group(0)
        if "stylesheet" not in (_oz(e, "rel") or "").lower():
            return e
        y = goreli_yol(_oz(e, "href"), dizin)
        c = oku(y) if y else None
        return "" if c is None else "<style>" + re.sub(r"</(style)", r"<\\/\1", c, flags=re.I) + "</style>"

    def betik(m):
        a = m.group(1)
        if _oz("<x " + a + ">", "src") is None:
            return m.group(0)
        y = goreli_yol(_oz("<x " + a + ">", "src"), dizin)
        c = oku(y) if y else None
        return "" if c is None else "<script>" + re.sub(r"</(script)", r"<\\/\1", c, flags=re.I) + "</script>"

    def img(m):
        e = m.group(0)
        src = _oz(e, "src")
        if src is None or src.lower().startswith("data:"):
            return e
        y = goreli_yol(src, dizin)
        c = oku(y) if y and y.lower().endswith(".svg") else None
        if c is None:
            return re.sub(r"\bsrc\s*=\s*(\"[^\"]*\"|'[^']*')", "", e, flags=re.I)
        return re.sub(r"\bsrc\s*=\s*(\"[^\"]*\"|'[^']*')", 'src="data:image/svg+xml;charset=utf-8,' + urllib.parse.quote(c) + '"', e, count=1, flags=re.I)

    icerik = _ETIKET_LINK.sub(link, icerik)
    icerik = _ETIKET_BETIK.sub(betik, icerik)
    icerik = _ETIKET_IMG.sub(img, icerik)
    return _ETIKET_A.sub(lambda m: m.group(1) + '"#"', icerik)   # sayfa içi gezinme: çerçeve çerezsiz (Lax) olduğundan başka sayfaya gidemez


def metin_denetle(icerik) -> tuple[str, int]:
    """(metin, bayt). Yalnız UTF-8 metin; NUL içeren ya da kodlanamayan = ikili → 415; ≤256 KB → yoksa 413."""
    if not isinstance(icerik, str):
        raise Hata("gecersiz_istek", "İçerik metin olmalı.", 422)
    try:
        ham = icerik.encode("utf-8")
    except UnicodeEncodeError:
        raise Hata("ikili_dosya", "Yalnız metin dosyaları kabul edilir.", 415) from None
    if b"\0" in ham:
        raise Hata("ikili_dosya", "Yalnız metin dosyaları kabul edilir.", 415)
    if len(ham) > DOSYA_SINIRI:
        raise Hata("sinir", "Dosya 256 KB'tan büyük olamaz.", 413, neden="sinir")
    return icerik, len(ham)


def sablonlari_oku() -> dict:
    """studio_sablonlar/<id>/ → {id: {id, ad, aciklama, dosyalar: {yol: metin}}}; klasör adı kimliktir."""
    sonuc = {}
    for d in sorted(SABLON_KLASORU.iterdir()) if SABLON_KLASORU.is_dir() else []:
        if d.is_dir() and (d / "sablon.json").is_file():
            m = json.loads((d / "sablon.json").read_text("utf-8"))
            dosyalar = {f.relative_to(d).as_posix(): f.read_text("utf-8") for f in sorted(d.rglob("*")) if f.is_file() and f.name != "sablon.json"}
            sonuc[d.name] = {"id": d.name, "ad": m["ad"], "aciklama": m["aciklama"], "dosyalar": dosyalar}
    return sonuc


_AKIS_SATIR = re.compile(r"^(\s*)(?:[-*]\s+)?(\d+(?:\.\d+)*)[.)]?\s+(.+?)\s*$")


def akis_ayristir(metin: str) -> list:
    """Modelin numaralı listesi → [{baslik, aciklama, alt:[{baslik, aciklama, alt:[]}]}] (en çok 2 düzey, en çok AKIS_GOREV görev).
    Düzey: '1.1' biçimi ya da girinti (≥ 2 boşluk/sekme) alt görevdir. 'Başlık: açıklama' ayrılır. Üstsüz alt satır ve numarasız satır atlanır."""
    kokler, sayi = [], 0
    for ham in (metin or "").splitlines():
        m = _AKIS_SATIR.match(ham.replace("\t", "    "))
        if not m:
            continue
        girinti, no, yazi = m.groups()
        yazi = yazi.replace("**", "").replace("`", "").strip()
        baslik, _, aciklama = yazi.partition(":") if 0 < yazi.find(":") <= 90 else (yazi, "", "")
        baslik, aciklama = baslik.strip()[:200], aciklama.strip()[:500]
        if not baslik or sayi >= AKIS_GOREV:
            continue
        alt = "." in no or len(girinti) >= 2
        dugum = {"baslik": baslik, "aciklama": aciklama, "alt": []}
        if alt:
            if not kokler:
                continue
            kokler[-1]["alt"].append(dugum)
        else:
            kokler.append(dugum)
        sayi += 1
    return kokler


def kur(app: FastAPI, *, vt, vt_kilidi, oturumdaki_kullanici, hata, plan_adi, ayar, kota_kontrol, harca, vt_yolu=None) -> None:
    yol = Path(vt_yolu or os.environ.get("KAAN_STUDIO_VT", "<kok>/runtime/beta/studio.sqlite3"))
    yol.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(yol, check_same_thread=False, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SEMA)
    for tablo, sutun, tanim in (("proje", "model", "TEXT NOT NULL DEFAULT 'otomatik'"), ("proje", "efor", "INTEGER"), ("sohbet", "model", "TEXT"),
                                  ("proje", "hedef", "TEXT NOT NULL DEFAULT ''"), ("gorev", "ust_id", "TEXT REFERENCES gorev(id) ON DELETE CASCADE"),
                                  ("gorev", "tur", "TEXT NOT NULL DEFAULT 'yok'"), ("gorev", "hedef_dosya", "TEXT"), ("gorev", "model", "TEXT"),
                                  ("gorev", "talimat", "TEXT NOT NULL DEFAULT ''"), ("gorev", "sonuc", "TEXT NOT NULL DEFAULT ''"),
                                  ("gorev", "calisma", "TEXT NOT NULL DEFAULT 'bekliyor'"), ("gorev", "oneri", "TEXT"),
                                  ("sohbet", "tur", "TEXT NOT NULL DEFAULT 'metin'"), ("sohbet", "veri", "TEXT NOT NULL DEFAULT '{}'")):   # §16, §17, §18, §19 göçü
        if sutun not in {r["name"] for r in db.execute(f"PRAGMA table_info({tablo})")}:
            db.execute(f"ALTER TABLE {tablo} ADD COLUMN {sutun} {tanim}")
    os.chmod(yol, 0o600)
    kilit = threading.RLock()
    oturum_kutusu: dict = {}
    baglam_onbellek: dict = {}   # model kimliği → /v1/model baglam_uzunlugu (yalnız alınabilenler)
    sablonlar = sablonlari_oku()

    # CSRF: çerezli değiştiren isteklerde Origin yalnız izinli köken olabilir (gecis Kaan'dan, gerisi Studio'dan).
    studio_koken = os.environ.get("KAAN_STUDIO_KOKEN", "https://alfabe.tiyatrotist.com.tr")
    kaan_koken = os.environ.get("KAAN_UYGULAMA_KOKEN", "https://kaan.tiyatrotist.com.tr")

    @app.middleware("http")
    async def koken_denetle(istek: Request, sonraki):
        yol_ = istek.url.path
        if yol_.startswith(P + "/") and istek.method not in ("GET", "HEAD", "OPTIONS"):
            koken = istek.headers.get("origin")
            izinli = kaan_koken if yol_ == P + "/gecis" else studio_koken
            if koken is not None and koken != izinli:
                return hata("koken", "Bu istek bu adresten yapılamaz.", 403)
        return await sonraki(istek)

    def simdi() -> int:
        return int(time.time())

    def hatali(e: Hata) -> JSONResponse:
        return hata(e.kod, e.mesaj, e.durum, **e.ek)

    # shortcut: Studio önizlemede yalnız yöneticiye açık (KAAN_STUDIO_ACIK=herkes ile herkese açılır), yayında env değişir.
    acik = os.environ.get("KAAN_STUDIO_ACIK", "yonetici")

    def plan_k(k) -> str:
        """Studio yalnız yöneticideyken yönetici en üst planın sınırlarıyla çalışır (ücretsizin 300 token'ı dosyayı yarıda keser)."""
        return "arti" if "rol" in k.keys() and k["rol"] == "yonetici" else plan_adi(k["id"])

    def izinli(k) -> bool:
        return acik == "herkes" or ("rol" in k.keys() and k["rol"] == "yonetici")

    def kisi(istek: Request):
        """Studio oturumundaki kapı kullanıcısı (askıdaysa yok) ya da None."""
        jeton = istek.cookies.get(CEREZ)
        if not jeton or len(jeton) > 200:
            return None
        with kilit:
            o = db.execute("SELECT kullanici_id FROM studio_oturum WHERE jeton_ozet=? AND bitis>?", (ozet(jeton), simdi())).fetchone()
        if o is None:
            return None
        with vt_kilidi:
            k = vt.execute("SELECT * FROM kullanicilar WHERE id=?", (o["kullanici_id"],)).fetchone()
        return k if k is not None and k["durum"] == "etkin" and izinli(k) else None

    def ad_of(k) -> str:
        return (k["kullanici_adi"] if "kullanici_adi" in k.keys() and k["kullanici_adi"] else None) or k["ad"] or "Kullanıcı"

    def premium_mi(k) -> bool:
        return plan_k(k) != "ucretsiz"

    async def govde(istek: Request) -> dict:
        try:
            g = await istek.json()
        except ValueError:
            g = None
        if not isinstance(g, dict):
            raise Hata("gecersiz_istek", "İstek okunamadı.", 422)
        return g

    def kullanilan(kid) -> int:
        return db.execute("SELECT COALESCE(SUM(d.boyut),0) FROM dosya d JOIN proje p ON p.id=d.proje_id WHERE p.kullanici_id=?", (kid,)).fetchone()[0]

    def proje_bul(kid, pid):
        p = db.execute("SELECT * FROM proje WHERE id=? AND kullanici_id=?", (pid, kid)).fetchone() if isinstance(pid, str) else None
        if p is None:
            raise Hata("proje_yok", "Proje bulunamadı.", 404)
        return p

    def proje_json(p) -> dict:
        n = db.execute("SELECT COUNT(*) FROM dosya WHERE proje_id=?", (p["id"],)).fetchone()[0]
        return {"id": p["id"], "ad": p["ad"], "guncellendi": p["guncellendi"], "dosya_sayisi": n, "model": p["model"], "efor": p["efor"], "hedef": p["hedef"]}

    def yaz(p, yol_, icerik, onceki=None) -> int:
        """Dosyayı yazar (kilit içinde, tek işlem); yeni sürüm numarasını döndürür. İçerik değişmediyse sürüm artmaz."""
        yol_ = yol_denetle(yol_)
        icerik, boyut = metin_denetle(icerik)
        d = db.execute("SELECT icerik, boyut, surum FROM dosya WHERE proje_id=? AND yol=?", (p["id"], yol_)).fetchone()
        if onceki is not None and (d is None or d["surum"] != onceki):
            raise Hata("surum_cakisma", "Dosya başka yerde değişmiş.", 409)
        if d is not None and d["icerik"] == icerik:
            return d["surum"]
        if d is None and db.execute("SELECT COUNT(*) FROM dosya WHERE proje_id=?", (p["id"],)).fetchone()[0] >= PROJE_DOSYA_SINIRI:
            raise Hata("sinir", "Bir projede en çok 200 dosya olabilir.", 413, neden="sinir")
        if kullanilan(p["kullanici_id"]) - (d["boyut"] if d else 0) + boyut > KULLANICI_SINIRI:
            raise Hata("sinir", "Toplam depolama sınırına (10 MB) ulaşıldı.", 413, neden="sinir")
        n, t = (d["surum"] + 1 if d else 1), simdi()
        db.execute("INSERT OR REPLACE INTO dosya (proje_id, yol, icerik, boyut, surum, guncellendi) VALUES (?, ?, ?, ?, ?, ?)", (p["id"], yol_, icerik, boyut, n, t))
        db.execute("INSERT INTO surum (proje_id, yol, surum, icerik, boyut, tarih) VALUES (?, ?, ?, ?, ?, ?)", (p["id"], yol_, n, icerik, boyut, t))
        db.execute("DELETE FROM surum WHERE proje_id=? AND yol=? AND surum<=?", (p["id"], yol_, n - SURUM_SAYISI))
        db.execute("UPDATE proje SET guncellendi=? WHERE id=?", (t, p["id"]))
        return n

    def islem(f):
        """Kilit + tek işlem; Hata → hata cevabı (içerik hiçbir yerde günlüğe yazılmaz)."""
        def sar(*a, **k):
            with kilit:
                db.execute("BEGIN IMMEDIATE")
                try:
                    s = f(*a, **k)
                    db.execute("COMMIT")
                    return s
                except BaseException:
                    db.execute("ROLLBACK")
                    raise
        return sar

    def giris_gerekli():
        return hata("giris_gerekli", "Devam etmek için giriş yap.", 401)

    P = "/v1/studio"

    # ---- oturum -----------------------------------------------------------------------------------------------------------------
    @app.post(P + "/gecis")
    async def gecis(istek: Request):
        with vt_kilidi:
            k = oturumdaki_kullanici(istek)
        if k is None:
            return giris_gerekli()
        if not izinli(k):
            return hata("bulunamadi", "Bulunamadı.", 404)
        kod, t = secrets.token_urlsafe(32), simdi()
        with kilit:
            db.execute("DELETE FROM gecis_kodu WHERE bitis<=? OR kullanici_id=?", (t, k["id"]))
            db.execute("INSERT INTO gecis_kodu VALUES (?, ?, ?)", (ozet("gecis:" + kod), k["id"], t + GECIS_SN))
        return {"kod": kod}

    @app.post(P + "/gir")
    async def gir(istek: Request):
        try:
            kod = (await govde(istek)).get("kod")
        except Hata as e:
            return hatali(e)
        kod = kod if isinstance(kod, str) and 20 <= len(kod) <= 200 else ""
        t = simdi()
        with kilit:
            r = db.execute("DELETE FROM gecis_kodu WHERE kod_ozet=? RETURNING kullanici_id, bitis", (ozet("gecis:" + kod),)).fetchone() if kod else None
            if r is None or r["bitis"] <= t:
                return hata("gecis_gecersiz", "Geçiş kodu geçersiz ya da süresi dolmuş.", 401)
            jeton = secrets.token_urlsafe(32)
            db.execute("DELETE FROM studio_oturum WHERE bitis<=?", (t,))
            db.execute("INSERT INTO studio_oturum VALUES (?, ?, ?, ?)", (ozet(jeton), r["kullanici_id"], t, t + OTURUM_GUN * 86400))
        with vt_kilidi:
            k = vt.execute("SELECT * FROM kullanicilar WHERE id=?", (r["kullanici_id"],)).fetchone()
        if k is None or k["durum"] != "etkin":
            return hata("hesap_askida", "Hesabın askıya alındı.", 403)
        y = JSONResponse({"kullanici_adi": ad_of(k), "premium": premium_mi(k)})
        y.set_cookie(CEREZ, jeton, max_age=OTURUM_GUN * 86400, httponly=True, secure=True, samesite="lax", path="/")   # Domain yok
        return y

    @app.get(P + "/ben")
    async def ben(istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        with kilit:
            bayt = kullanilan(k["id"])
        return {"kullanici_adi": ad_of(k), "premium": premium_mi(k), "kullanim": {"bayt": bayt, "sinir": KULLANICI_SINIRI}}

    @app.post(P + "/cikis")
    async def cikis(istek: Request):
        jeton = istek.cookies.get(CEREZ)
        if jeton:
            with kilit:
                db.execute("DELETE FROM studio_oturum WHERE jeton_ozet=?", (ozet(jeton),))
        y = JSONResponse({"tamam": True})
        y.delete_cookie(CEREZ, path="/")
        return y

    # ---- projeler ---------------------------------------------------------------------------------------------------------------
    def ad_denetle(g) -> str:
        ad = g.get("ad")
        ad = ad.strip() if isinstance(ad, str) else ""
        if not 1 <= len(ad) <= AD_SINIRI or any(ord(c) < 32 for c in ad):
            raise Hata("gecersiz_ad", "Proje adı 1-80 karakter olmalı.", 422)
        return ad

    def sarmal(f):
        """Oturum + Hata → cevap. f(k, istek, *a) kilit içinde değil; db işlerini kendisi `islem` ile yapar."""
        async def cagri(istek: Request, **yol_degiskenleri):
            k = kisi(istek)
            if k is None:
                return giris_gerekli()
            try:
                return await f(k, istek, **yol_degiskenleri)
            except Hata as e:
                return hatali(e)
        return cagri

    def hedef_denetle(v) -> str:
        v = "" if v is None else v.strip() if isinstance(v, str) else None
        if v is None or len(v) > HEDEF_SINIRI or any(ord(c) < 32 and c not in "\n\t" for c in v):
            raise Hata("gecersiz_hedef", "Hedef en çok 500 karakter olabilir.", 422)
        return v

    def ad_turet(metin) -> str:
        """İlk mesajdan proje adı: tek satır, ~40 karakter, kelime sınırında kesilir."""
        t = " ".join(metin.split()) if isinstance(metin, str) else ""
        if not t:
            raise Hata("gecersiz_ad", "Proje adı 1-80 karakter olmalı.", 422)
        if len(t) > 40:
            kes = t[:41].rsplit(" ", 1)[0] if " " in t[:41] else ""
            t = (kes if len(kes) >= 10 else t[:40]).rstrip(" .,;:!?-") + "…"
        return t

    def model_efor_denetle(k, g):
        """(model | None, efor | None): yalnız gövdede olanlar denetlenir. Model: otomatik ya da bilinen kimlik; efor: 1..planın en çoğu ya da null."""
        model, efor = g.get("model"), g.get("efor")
        if "model" in g and not (isinstance(model, str) and (model == "otomatik" or model in hak.MODEL_ADRES)):
            raise Hata("gecersiz_model", "Böyle bir model yok.", 422)
        if efor is not None and (not isinstance(efor, int) or isinstance(efor, bool) or not 1 <= efor <= hak.planlar.plan(plan_k(k)).en_fazla_efor):
            raise Hata("gecersiz_efor", "Cevap uzunluğu bu plan için geçersiz.", 422)
        return (model if "model" in g else None), efor

    def model_sec(g, p, otomatik):
        """(model, acik_secim): gövdedeki model, yoksa projeninki; 'otomatik' ya da geçersiz → `otomatik` (bugünkü kural)."""
        m = g.get("model") if "model" in g else p["model"]
        return (m, True) if isinstance(m, str) and m in hak.MODEL_ADRES else (otomatik, False)

    def efor_tavani(k, g, p, cikti):
        """Çıktı token sınırı: efor (gövde ya da proje; plan sınırıyla kırpılır) ≤ model çıktı sınırı. Efor yoksa model sınırı."""
        e = g.get("efor") if isinstance(g.get("efor"), int) and not isinstance(g.get("efor"), bool) else p["efor"]
        if not isinstance(e, int) or isinstance(e, bool) or e < 1:
            return cikti
        return min(cikti, hak.planlar.EFOR[min(e, 4, hak.planlar.plan(plan_k(k)).en_fazla_efor)][0])

    GUCLU = {"kaan": "yazı ve sohbet", "kaan-0.3.3": "hızlı, kısa işler", "kaanq-1": "kod ve akıcı sohbet"}
    EFOR_AD = {1: "Hızlı", 2: "Dengeli", 3: "Derin", 4: "En derin"}
    EFOR_ACIKLAMA = {1: "Soru sormaz, kısa plan kurar", 2: "En çok 2 soru sorar", 3: "Sorular, plan ve her adımda öz-kontrol", 4: "Öz-kontrol ve KaanQ'nun biçim denetimi"}

    @app.get(P + "/modeller")
    async def modeller(istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        kimlikler = [m["kimlik"] for m in hak.planlar.MODELLER]
        lim = dict(zip(kimlikler, await asyncio.gather(*(sinirlar(m) for m in kimlikler))))
        en = hak.planlar.plan(plan_k(k)).en_fazla_efor
        liste = [{"kimlik": "otomatik", "ad": "Otomatik", "aciklama": "Kodda KaanQ, metinde Kaan yazar", "guclu": "her iş", "baglam_token": None, "en_fazla_cikti": None, "carpan": None}]
        for m in hak.planlar.MODELLER:
            b = baglam_onbellek.get(m["kimlik"])
            liste.append({"kimlik": m["kimlik"], "ad": m["ad"], "aciklama": m["aciklama"], "guclu": GUCLU.get(m["kimlik"], ""), "baglam_token": b,
                          "en_fazla_cikti": lim[m["kimlik"]][2], "carpan": m["carpan"]})
        liste.append({"kimlik": "ceren", "ad": "Ceren", "aciklama": "Görsel üreten model", "yakinda": True})
        return {"modeller": liste, "efor": {"varsayilan": en, "en_fazla": en, "secenekler": [{"deger": d, "ad": EFOR_AD[d], "aciklama": EFOR_ACIKLAMA[d], "token": hak.planlar.EFOR[d][0]} for d in sorted(hak.planlar.EFOR)]}}

    @app.get(P + "/sablonlar")
    async def sablon_listesi(istek: Request):
        if kisi(istek) is None:
            return giris_gerekli()
        return [{"id": s["id"], "ad": s["ad"], "aciklama": s["aciklama"], "dosyalar": list(s["dosyalar"])} for s in sablonlar.values()]

    @app.get(P + "/projeler")
    async def projeler(istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        with kilit:
            return [proje_json(p) for p in db.execute("SELECT * FROM proje WHERE kullanici_id=? ORDER BY guncellendi DESC", (k["id"],))]

    @app.post(P + "/projeler")
    async def proje_ekle(istek: Request):
        async def f(k, istek):
            g = await govde(istek)
            ad = ad_denetle(g) if "ad" in g or "ilk_mesaj" not in g else ad_turet(g["ilk_mesaj"])
            model, efor = model_efor_denetle(k, g)
            model = model or "otomatik"
            sablon = g.get("sablon")
            if sablon is not None and (not isinstance(sablon, str) or sablon not in sablonlar):
                raise Hata("bilinmeyen_sablon", "Böyle bir şablon yok.", 422)

            @islem
            def ekle():
                if not premium_mi(k) and db.execute("SELECT COUNT(*) FROM proje WHERE kullanici_id=?", (k["id"],)).fetchone()[0] >= 1:
                    raise Hata("premium_gerekli", "Ücretsiz planda 1 proje açılabilir.", 403, neden="premium")
                if db.execute("SELECT COUNT(*) FROM proje WHERE kullanici_id=?", (k["id"],)).fetchone()[0] >= 200:
                    raise Hata("sinir", "Proje sayısı sınırına ulaşıldı.", 413, neden="sinir")
                t, pid = simdi(), "p_" + secrets.token_hex(8)
                db.execute("INSERT INTO proje (id, kullanici_id, ad, olusturma, guncellendi, model, efor) VALUES (?, ?, ?, ?, ?, ?, ?)", (pid, k["id"], ad, t, t, model, efor))
                for yol_, metin in (sablonlar[sablon]["dosyalar"] if sablon else {}).items():
                    yaz(proje_bul(k["id"], pid), yol_, metin)   # sınır aşılırsa Hata → proje de geri alınır
                return proje_json(proje_bul(k["id"], pid))
            return ekle()
        return await sarmal(f)(istek)

    @app.patch(P + "/projeler/{pid}")
    async def proje_ad(pid: str, istek: Request):
        async def f(k, istek, pid):
            g = await govde(istek)
            if not ({"ad", "model", "efor", "hedef"} & g.keys()):
                raise Hata("gecersiz_istek", "Değiştirilecek bir alan yok.", 422)
            ad = ad_denetle(g) if "ad" in g else None
            model, efor = model_efor_denetle(k, g)
            hedef = hedef_denetle(g["hedef"]) if "hedef" in g else None

            @islem
            def yap():
                p = proje_bul(k["id"], pid)
                db.execute("UPDATE proje SET ad=?, model=?, efor=?, hedef=?, guncellendi=? WHERE id=?",
                           (ad or p["ad"], model or p["model"], efor if "efor" in g else p["efor"], p["hedef"] if hedef is None else hedef, simdi(), pid))
                return proje_json(proje_bul(k["id"], pid))
            return yap()
        return await sarmal(f)(istek, pid=pid)

    @app.delete(P + "/projeler/{pid}")
    async def proje_sil(pid: str, istek: Request):
        async def f(k, istek, pid):
            @islem
            def yap():
                proje_bul(k["id"], pid)
                db.execute("DELETE FROM proje WHERE id=?", (pid,))   # dosya + surum: ON DELETE CASCADE
                return {"silindi": True}
            return yap()
        return await sarmal(f)(istek, pid=pid)

    # ---- dosyalar ---------------------------------------------------------------------------------------------------------------
    @app.get(P + "/projeler/{pid}/dosyalar")
    async def dosyalar(pid: str, istek: Request):
        async def f(k, istek, pid):
            with kilit:
                proje_bul(k["id"], pid)
                return [{"yol": r["yol"], "boyut": r["boyut"], "guncellendi": r["guncellendi"]}
                        for r in db.execute("SELECT yol, boyut, guncellendi FROM dosya WHERE proje_id=? ORDER BY yol", (pid,))]
        return await sarmal(f)(istek, pid=pid)

    def dosya_getir(pid, yol_):
        d = db.execute("SELECT * FROM dosya WHERE proje_id=? AND yol=?", (pid, yol_denetle(yol_))).fetchone()
        if d is None:
            raise Hata("dosya_yok", "Dosya bulunamadı.", 404)
        return d

    @app.get(P + "/projeler/{pid}/dosya")
    async def dosya_oku(pid: str, istek: Request, yol: str = ""):
        async def f(k, istek, pid):
            with kilit:
                proje_bul(k["id"], pid)
                d = dosya_getir(pid, yol)
                return {"yol": d["yol"], "icerik": d["icerik"], "surum": d["surum"]}
        return await sarmal(f)(istek, pid=pid)

    @app.get(P + "/onizle/{pid}/{yol:path}")
    async def onizle(pid: str, yol: str, istek: Request):
        """Proje HTML'ini kendi çerçevesinde sunar (iframe src; sandbox'sız çalıştırılmaz). Başlıklar: ONIZLEME_CSP (ağ, form, üst gezinme yok)."""
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        try:
            with kilit:
                proje_bul(k["id"], pid)
                d = dosya_getir(pid, yol)
                oku = lambda y: (lambda r: r["icerik"] if r else None)(db.execute("SELECT icerik FROM dosya WHERE proje_id=? AND yol=?", (pid, y)).fetchone())  # noqa: E731
                if not d["yol"].lower().endswith((".html", ".htm")):
                    raise Hata("gecersiz_yol", "Yalnız HTML dosyası önizlenir.", 422)
                govde = onizleme_html(d["icerik"], d["yol"], oku)
        except Hata as e:
            return hatali(e)
        return Response(govde, media_type="text/html; charset=utf-8", headers={"Content-Security-Policy": ONIZLEME_CSP, "X-Content-Type-Options": "nosniff",
                                                                              "Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})

    @app.put(P + "/projeler/{pid}/dosya")
    async def dosya_yaz(pid: str, istek: Request):
        async def f(k, istek, pid):
            g = await govde(istek)
            onceki = g.get("onceki_surum")
            if onceki is not None and (not isinstance(onceki, int) or isinstance(onceki, bool)):
                raise Hata("gecersiz_istek", "onceki_surum sayı olmalı.", 422)

            @islem
            def yap():
                return {"surum": yaz(proje_bul(k["id"], pid), g.get("yol"), g.get("icerik"), onceki)}
            return yap()
        return await sarmal(f)(istek, pid=pid)

    @app.delete(P + "/projeler/{pid}/dosya")
    async def dosya_sil(pid: str, istek: Request, yol: str = ""):
        async def f(k, istek, pid):
            @islem
            def yap():
                proje_bul(k["id"], pid)
                dosya_getir(pid, yol)
                db.execute("DELETE FROM dosya WHERE proje_id=? AND yol=?", (pid, yol))
                db.execute("DELETE FROM surum WHERE proje_id=? AND yol=?", (pid, yol))
                db.execute("UPDATE proje SET guncellendi=? WHERE id=?", (simdi(), pid))
                return {"silindi": True}
            return yap()
        return await sarmal(f)(istek, pid=pid)

    @app.post(P + "/projeler/{pid}/tasi")
    async def tasi(pid: str, istek: Request):
        async def f(k, istek, pid):
            g = await govde(istek)

            @islem
            def yap():
                proje_bul(k["id"], pid)
                eski, yeni = yol_denetle(g.get("eski")), yol_denetle(g.get("yeni"))
                dosya_getir(pid, eski)
                if eski != yeni:
                    if db.execute("SELECT 1 FROM dosya WHERE proje_id=? AND yol=?", (pid, yeni)).fetchone():
                        raise Hata("yol_var", "Bu yolda zaten bir dosya var.", 409)
                    for tablo in ("dosya", "surum"):
                        db.execute(f"UPDATE {tablo} SET yol=? WHERE proje_id=? AND yol=?", (yeni, pid, eski))
                    db.execute("UPDATE proje SET guncellendi=? WHERE id=?", (simdi(), pid))
                return {"yol": yeni}
            return yap()
        return await sarmal(f)(istek, pid=pid)

    @app.get(P + "/projeler/{pid}/surumler")
    async def surumler(pid: str, istek: Request, yol: str = ""):
        async def f(k, istek, pid):
            with kilit:
                proje_bul(k["id"], pid)
                yol_denetle(yol)
                return [{"surum": r["surum"], "tarih": r["tarih"], "boyut": r["boyut"]} for r in
                        db.execute("SELECT surum, tarih, boyut FROM surum WHERE proje_id=? AND yol=? ORDER BY surum DESC", (pid, yol))]
        return await sarmal(f)(istek, pid=pid)

    @app.post(P + "/projeler/{pid}/geri-al")
    async def geri_al(pid: str, istek: Request):
        async def f(k, istek, pid):
            g = await govde(istek)

            @islem
            def yap():
                p = proje_bul(k["id"], pid)
                yol_ = yol_denetle(g.get("yol"))
                n = g.get("surum")
                s = db.execute("SELECT icerik FROM surum WHERE proje_id=? AND yol=? AND surum=?", (pid, yol_, n)).fetchone() if isinstance(n, int) else None
                if s is None:
                    raise Hata("surum_yok", "Sürüm bulunamadı.", 404)
                return {"surum": yaz(p, yol_, s["icerik"])}   # güncel içerik aynıysa sürüm artmaz
            return yap()
        return await sarmal(f)(istek, pid=pid)

    # ---- görevler ---------------------------------------------------------------------------------------------------------------
    def gorev_json(r) -> dict:
        return {"id": r["id"], "baslik": r["baslik"], "aciklama": r["aciklama"], "durum": r["durum"], "sira": r["sira"],
                "dosyalar": json.loads(r["dosyalar"]), "ust_id": r["ust_id"], "olusturuldu": r["olusturuldu"], "guncellendi": r["guncellendi"],
                "tur": r["tur"], "hedef_dosya": r["hedef_dosya"], "model": r["model"], "talimat": r["talimat"], "sonuc": r["sonuc"], "calisma": r["calisma"],
                "oneri_var": r["oneri"] is not None}

    def gorev_alani(g: dict, alan: str):
        """Gövdedeki görev alanını denetler; alan yoksa None değil `...` döner (PATCH'te dokunma)."""
        if alan not in g:
            return ...
        v = g[alan]
        if alan == "baslik":
            v = v.strip() if isinstance(v, str) else ""
            if not 1 <= len(v) <= 200 or any(ord(c) < 32 for c in v):
                raise Hata("gecersiz_baslik", "Görev başlığı 1-200 karakter olmalı.", 422)
        elif alan == "aciklama":
            if v is None:
                v = ""
            if not isinstance(v, str) or len(v) > 5000:
                raise Hata("gecersiz_aciklama", "Açıklama en çok 5000 karakter olabilir.", 422)
        elif alan == "durum":
            if v not in GOREV_DURUMLARI:
                raise Hata("gecersiz_durum", "Durum yapilacak, yapiliyor ya da bitti olmalı.", 422)
        elif alan == "sira":
            if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
                raise Hata("gecersiz_sira", "Sıra sayı olmalı.", 422)
            v = float(v)
        elif alan == "ust_id":
            if v is not None and not isinstance(v, str):
                raise Hata("gecersiz_ust", "Üst görev geçersiz.", 422)
        elif alan == "calisma":   # elle: yeniden dene (bekliyor) ya da adımı atla (reddedildi)
            if v not in ("bekliyor", "reddedildi"):
                raise Hata("gecersiz_calisma", "Çalışma durumu bekliyor ya da reddedildi olabilir.", 422)
        elif alan == "tur":
            if v not in GOREV_TURLERI:
                raise Hata("gecersiz_tur", "Görev türü yeni, duzenle, metin ya da yok olmalı.", 422)
        elif alan == "hedef_dosya":
            v = None if v in (None, "") else yol_denetle(v)
        elif alan == "model":
            if v is not None and not (isinstance(v, str) and v in hak.MODEL_ADRES):
                raise Hata("gecersiz_model", "Böyle bir model yok.", 422)
        elif alan == "talimat":
            v = "" if v is None else v
            if not isinstance(v, str) or len(v) > TALIMAT_SINIRI:
                raise Hata("gecersiz_talimat", "Talimat en çok 1000 karakter olabilir.", 422)
        elif alan == "dosyalar":
            if v is None:
                v = []
            if not isinstance(v, list) or len(v) > 20:
                raise Hata("gecersiz_dosyalar", "Dosyalar en çok 20 yol içeren bir liste olmalı.", 422)
            v = [yol_denetle(y) for y in v]
        return v

    def gorev_bul(pid, gid):
        r = db.execute("SELECT * FROM gorev WHERE id=? AND proje_id=?", (gid, pid)).fetchone() if isinstance(gid, str) else None
        if r is None:
            raise Hata("gorev_yok", "Görev bulunamadı.", 404)
        return r

    def ust_denetle(pid, gid, ust):
        """Üst görev: aynı projede olmalı, kendi altında olmamalı (döngü), ağaç derinliği ≤ 3 (gid'in kendi alt ağacı dahil)."""
        if ust is None:
            return
        u = db.execute("SELECT id FROM gorev WHERE id=? AND proje_id=?", (ust, pid)).fetchone()
        if u is None:
            raise Hata("gecersiz_ust", "Üst görev bu projede yok.", 422)
        derin, x = 0, ust
        while x is not None:
            if x == gid:
                raise Hata("dongu", "Bir görev kendi altına taşınamaz.", 422)
            derin += 1
            r = db.execute("SELECT ust_id FROM gorev WHERE id=?", (x,)).fetchone()
            x = r["ust_id"] if r else None
        yuksek, kat = 1, [gid] if gid else []
        while kat:
            kat = [r["id"] for g_ in kat for r in db.execute("SELECT id FROM gorev WHERE ust_id=?", (g_,))]
            yuksek += 1 if kat else 0
        if derin + yuksek > GOREV_DERINLIK:
            raise Hata("derinlik", "Görevler en çok 3 düzey olabilir.", 422)

    def son_sira(pid, durum) -> float:
        return db.execute("SELECT COALESCE(MAX(sira), 0) FROM gorev WHERE proje_id=? AND durum=?", (pid, durum)).fetchone()[0] + 1

    def genel_sira(pid) -> float:
        return db.execute("SELECT COALESCE(MAX(sira), 0) FROM gorev WHERE proje_id=?", (pid,)).fetchone()[0] + 1   # kardeş sırası durumlar arasında da artar

    @app.get(P + "/projeler/{pid}/gorevler")
    async def gorevler(pid: str, istek: Request):
        async def f(k, istek, pid):
            with kilit:
                proje_bul(k["id"], pid)
                return [gorev_json(r) for r in db.execute(
                    "SELECT * FROM gorev WHERE proje_id=? ORDER BY CASE durum WHEN 'yapilacak' THEN 0 WHEN 'yapiliyor' THEN 1 ELSE 2 END, sira, olusturuldu, id", (pid,))]
        return await sarmal(f)(istek, pid=pid)

    @app.post(P + "/projeler/{pid}/gorevler")
    async def gorev_ekle(pid: str, istek: Request):
        async def f(k, istek, pid):
            g = await govde(istek)
            baslik, aciklama = gorev_alani(g, "baslik"), gorev_alani(g, "aciklama")
            durum, dosyalar, ust = gorev_alani(g, "durum"), gorev_alani(g, "dosyalar"), gorev_alani(g, "ust_id")
            ek = {a: gorev_alani(g, a) for a in ("tur", "hedef_dosya", "model", "talimat")}
            ek = {a: v for a, v in ek.items() if v is not ...}
            if baslik is ...:
                raise Hata("gecersiz_baslik", "Görev başlığı 1-200 karakter olmalı.", 422)
            durum = "yapilacak" if durum is ... else durum
            aciklama, dosyalar = ("" if aciklama is ... else aciklama), ([] if dosyalar is ... else dosyalar)

            @islem
            def yap():
                proje_bul(k["id"], pid)
                if db.execute("SELECT COUNT(*) FROM gorev WHERE proje_id=?", (pid,)).fetchone()[0] >= GOREV_SINIRI:
                    raise Hata("sinir", "Bir projede en çok 200 görev olabilir.", 413, neden="sinir")
                ust_denetle(pid, None, None if ust is ... else ust)
                t, gid = simdi(), "g_" + secrets.token_hex(8)
                db.execute("INSERT INTO gorev (id, proje_id, baslik, aciklama, durum, sira, dosyalar, olusturuldu, guncellendi, ust_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (gid, pid, baslik, aciklama, durum, genel_sira(pid), json.dumps(dosyalar), t, t, None if ust is ... else ust))
                if ek:
                    db.execute(f"UPDATE gorev SET {', '.join(a + '=?' for a in ek)} WHERE id=?", (*ek.values(), gid))   # alan adları yukarıdaki sabit listeden
                return gorev_json(gorev_bul(pid, gid))
            return yap()
        return await sarmal(f)(istek, pid=pid)

    @app.patch(P + "/projeler/{pid}/gorevler/{gid}")
    async def gorev_guncelle(pid: str, gid: str, istek: Request):
        async def f(k, istek, pid, gid):
            g = await govde(istek)
            yeni = {a: gorev_alani(g, a) for a in ("baslik", "aciklama", "durum", "sira", "dosyalar", "ust_id", "tur", "hedef_dosya", "model", "talimat", "calisma")}
            yeni = {a: v for a, v in yeni.items() if v is not ...}

            @islem
            def yap():
                proje_bul(k["id"], pid)
                eski = gorev_bul(pid, gid)
                if "ust_id" in yeni:
                    ust_denetle(pid, gid, yeni["ust_id"])
                if "calisma" in yeni:
                    yeni["oneri"] = None
                    if "durum" not in yeni:
                        yeni["durum"] = CALISMA_DURUM[yeni["calisma"]]
                if "durum" in yeni and "sira" not in yeni and yeni["durum"] != eski["durum"]:
                    yeni["sira"] = son_sira(pid, yeni["durum"])   # sütun değişince sona gider
                if "dosyalar" in yeni:
                    yeni["dosyalar"] = json.dumps(yeni["dosyalar"])
                yeni["guncellendi"] = simdi()
                db.execute(f"UPDATE gorev SET {', '.join(a + '=?' for a in yeni)} WHERE id=?", (*yeni.values(), gid))   # alan adları yukarıdaki sabit listeden
                return gorev_json(gorev_bul(pid, gid))
            return yap()
        return await sarmal(f)(istek, pid=pid, gid=gid)

    @app.delete(P + "/projeler/{pid}/gorevler/{gid}")
    async def gorev_sil(pid: str, gid: str, istek: Request):
        async def f(k, istek, pid, gid):
            @islem
            def yap():
                proje_bul(k["id"], pid)
                gorev_bul(pid, gid)
                db.execute("DELETE FROM gorev WHERE id=?", (gid,))
                return {"silindi": True}
            return yap()
        return await sarmal(f)(istek, pid=pid, gid=gid)

    def duzlestir(gorevler):
        duz, kuyruk = [], [(d, None, 1) for d in reversed(gorevler)] if isinstance(gorevler, list) else None
        if kuyruk is None:
            raise Hata("gecersiz_istek", "Görev listesi geçersiz.", 422)
        while kuyruk:
            d, ust, derin = kuyruk.pop()
            if not isinstance(d, dict) or derin > GOREV_DERINLIK:
                raise Hata("derinlik" if derin > GOREV_DERINLIK else "gecersiz_istek", "Görevler en çok 3 düzey olabilir." if derin > GOREV_DERINLIK else "Görev geçersiz.", 422)
            v = {a: gorev_alani(d, a) for a in ("baslik", "aciklama", "durum", "dosyalar", "tur", "hedef_dosya", "model", "talimat")}
            if v["baslik"] is ...:
                raise Hata("gecersiz_baslik", "Görev başlığı 1-200 karakter olmalı.", 422)
            v = {a: (x if x is not ... else dv) for (a, x), dv in zip(v.items(), (None, "", "yapilacak", [], "yok", None, None, ""))}
            duz.append((v, ust))
            if len(duz) > TOPLU_SINIRI:
                raise Hata("sinir", "Bir seferde en çok 50 görev eklenebilir.", 413, neden="sinir")
            alt = d.get("alt", [])
            if not isinstance(alt, list):
                raise Hata("gecersiz_istek", "Alt görevler liste olmalı.", 422)
            kuyruk.extend((x, len(duz) - 1, derin + 1) for x in reversed(alt))
        if not duz:
            raise Hata("gecersiz_istek", "Eklenecek görev yok.", 422)
        return duz

    def gorevleri_ekle(pid, duz):
        """Kilit + işlem içinde çağrılır: düzleştirilmiş görev ağacını ekler, görev satırlarını döndürür."""
        if db.execute("SELECT COUNT(*) FROM gorev WHERE proje_id=?", (pid,)).fetchone()[0] + len(duz) > GOREV_SINIRI:
            raise Hata("sinir", "Bir projede en çok 200 görev olabilir.", 413, neden="sinir")
        t, kimlikler, sira = simdi(), [], genel_sira(pid)
        for i, (v, ust) in enumerate(duz):
            gid = "g_" + secrets.token_hex(8)
            kimlikler.append(gid)
            db.execute("INSERT INTO gorev (id, proje_id, baslik, aciklama, durum, sira, dosyalar, olusturuldu, guncellendi, ust_id, tur, hedef_dosya, model, talimat) "
                       "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (gid, pid, v["baslik"], v["aciklama"], v["durum"], sira + i, json.dumps(v["dosyalar"]), t, t, None if ust is None else kimlikler[ust],
                        v["tur"], v["hedef_dosya"], v["model"], v["talimat"]))
        return [gorev_json(gorev_bul(pid, g_)) for g_ in kimlikler]

    @app.post(P + "/projeler/{pid}/gorevler/toplu")
    async def gorev_toplu(pid: str, istek: Request):
        async def f(k, istek, pid):
            duz = duzlestir((await govde(istek)).get("gorevler"))

            @islem
            def yap():
                proje_bul(k["id"], pid)
                return {"gorevler": gorevleri_ekle(pid, duz)}
            return yap()
        return await sarmal(f)(istek, pid=pid)

    # ---- içe / dışa aktarma -----------------------------------------------------------------------------------------------------
    def multipart_parcalar(tur: str, ham: bytes):
        """python-multipart yok: stdlib e-posta ayrıştırıcısıyla (dosya adı, bayt) çiftleri."""
        if not tur.lower().startswith("multipart/form-data"):
            raise Hata("gecersiz_istek", "multipart/form-data bekleniyor.", 422)
        ileti = BytesParser(policy=eposta_ilkesi).parsebytes(b"Content-Type: " + tur.encode("latin-1", "ignore") + b"\r\nMIME-Version: 1.0\r\n\r\n" + ham)
        for parca in ileti.iter_parts():
            ad = parca.get_filename()
            if ad:
                yield ad, parca.get_payload(decode=True) or b""

    def metne_cevir(ham: bytes):
        try:
            s = ham.decode("utf-8")
        except UnicodeDecodeError:
            return None
        return None if "\0" in s else s

    @app.post(P + "/projeler/{pid}/ice-aktar")
    async def ice_aktar(pid: str, istek: Request):
        async def f(k, istek, pid):
            with kilit:
                proje_bul(k["id"], pid)
            if int(istek.headers.get("content-length") or 0) > YUKLEME_SINIRI:
                raise Hata("sinir", "Yükleme çok büyük.", 413, neden="sinir")
            ham = await istek.body()
            if len(ham) > YUKLEME_SINIRI:
                raise Hata("sinir", "Yükleme çok büyük.", 413, neden="sinir")
            adaylar, ikili, gecersiz, buyuk, okunan = [], 0, 0, 0, 0   # adaylar: (yol, metin)
            for ad, veri in multipart_parcalar(istek.headers.get("content-type", ""), ham):
                if ad.lower().endswith(".zip") and veri[:2] == b"PK":
                    try:
                        z = zipfile.ZipFile(io.BytesIO(veri))
                    except zipfile.BadZipFile:
                        raise Hata("zip_bozuk", "Zip dosyası okunamadı.", 422) from None
                    girdiler = z.infolist()
                    if len(girdiler) > ZIP_GIRDI_SINIRI:
                        raise Hata("sinir", "Zip içinde çok fazla girdi var.", 413, neden="sinir")
                    for gi in girdiler:
                        if gi.is_dir():
                            continue
                        try:
                            yol_ = yol_denetle(gi.filename)
                        except Hata:
                            gecersiz += 1
                            continue
                        if gi.file_size > DOSYA_SINIRI or gi.flag_bits & 0x1:   # şifreli ya da bildirilen boyut büyük: açma
                            buyuk += 1
                            continue
                        try:
                            with z.open(gi) as a:
                                parca = a.read(DOSYA_SINIRI + 1)   # başlıktaki boyuta güvenme: en çok 256 KB + 1 okunur
                        except (zipfile.BadZipFile, RuntimeError, NotImplementedError):
                            gecersiz += 1
                            continue
                        okunan += len(parca)
                        if okunan > ZIP_OKUMA_SINIRI:
                            raise Hata("sinir", "Zip açıldığında çok büyük.", 413, neden="sinir")
                        if len(parca) > DOSYA_SINIRI:
                            buyuk += 1
                        elif (s := metne_cevir(parca)) is None:
                            ikili += 1
                        else:
                            adaylar.append((yol_, s))
                else:
                    try:
                        yol_ = yol_denetle(ad)
                    except Hata:
                        gecersiz += 1
                        continue
                    if len(veri) > DOSYA_SINIRI:
                        buyuk += 1
                    elif (s := metne_cevir(veri)) is None:
                        ikili += 1
                    else:
                        adaylar.append((yol_, s))

            @islem
            def yap():
                p = proje_bul(k["id"], pid)
                for yol_, s in adaylar:
                    yaz(p, yol_, s)   # sınır aşılırsa Hata → işlem geri alınır (hep ya da hiç)
                return {"eklenen": len(adaylar), "atlanan_ikili": ikili, "atlanan_buyuk": buyuk, "atlanan_yol": gecersiz}
            return yap()
        return await sarmal(f)(istek, pid=pid)

    @app.get(P + "/projeler/{pid}/zip")
    async def zip_indir(pid: str, istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        try:
            with kilit:
                proje_bul(k["id"], pid)
                satirlar = db.execute("SELECT yol, icerik FROM dosya WHERE proje_id=? ORDER BY yol", (pid,)).fetchall()
        except Hata as e:
            return hatali(e)
        ara = io.BytesIO()
        with zipfile.ZipFile(ara, "w", zipfile.ZIP_DEFLATED) as z:
            for r in satirlar:
                z.writestr(r["yol"], r["icerik"])
        return Response(ara.getvalue(), media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{pid}.zip"'})

    # ---- Kaan'a iş ver ----------------------------------------------------------------------------------------------------------
    async def istemci() -> aiohttp.ClientSession:
        if oturum_kutusu.get("s") is None or oturum_kutusu["s"].closed or oturum_kutusu["d"] is not asyncio.get_running_loop():
            oturum_kutusu["d"] = asyncio.get_running_loop()
            oturum_kutusu["s"] = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None, sock_read=330))
        return oturum_kutusu["s"]

    def olay(ad: str, veri: dict) -> bytes:
        return f"event: {ad}\ndata: {json.dumps(veri, ensure_ascii=False)}\n\n".encode()

    async def baglam_ogren(model):
        """Modelin /v1/model baglam_uzunlugu'nu bir kez öğrenip önbelleğe alır; alınamazsa None (önbelleğe yazılmaz, sonra yine denenir)."""
        if model in baglam_onbellek:
            return baglam_onbellek[model]
        s = await istemci()
        for adres in hak.MODEL_ADRES[model]():
            try:
                async with s.get(f"{adres}/v1/model", timeout=aiohttp.ClientTimeout(total=3)) as y:
                    b = (await y.json(content_type=None)).get("baglam_uzunlugu") if y.status == 200 else None
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, AttributeError):
                continue
            if isinstance(b, int) and not isinstance(b, bool) and b > 0:
                baglam_onbellek[model] = b
                return b
        return None

    async def sinirlar(model):
        """(mesaj karakter sınırı, girdi token sınırı | None, çıktı token sınırı). Bağlam bilinmiyorsa güvenli: 2000 karakter, 600 token."""
        b = await baglam_ogren(model)
        if b is None:
            return GUVENLI_MESAJ, None, GUVENLI_CIKTI
        cikti = min(CIKTI_TOKEN, b // 2)
        return API_MESAJ_SINIRI, max(0, b - cikti - BAGLAM_PAYI), cikti

    def sigmaz(m, lim) -> bool:
        kar, girdi, _ = lim
        return len(m) > kar or (girdi is not None and hak.tok.say(SISTEM) + hak.tok.say(m) > girdi)

    def istem_kur(yol_, icerik, secim, istek_metni, yeni, lim):
        """(kullanıcı mesajı, birleştirme işlevi). Hatalı/sığmayan → Hata (413 buyuk). Model cevabı: yeni içerik ya da seçimin yerine metin."""
        buyuk = Hata("buyuk", "Dosya modelin bağlamına sığmıyor; bir bölüm seçip dene.", 413, neden="buyuk")
        cikti_sigar = lambda metin: hak.tok.say(metin) * 1.25 + 40 <= lim[2]  # noqa: E731  geri yazılacak metin cevap sınırına sığmalı
        if yeni:
            return f"Dosya: {yol_}\nİstek: {istek_metni}\nBu dosyanın tüm içeriğini yaz.", lambda m: m
        if secim is None:
            m = f"Dosya: {yol_}\nİstek: {istek_metni}\nDosyanın tamamı:\n```\n{icerik}\n```\nDosyanın yeni halinin tamamını ver."
            if sigmaz(m, lim) or not cikti_sigar(icerik):
                raise buyuk
            return m, lambda yeni_metin: yeni_metin
        bas, son = secim
        sec = icerik[bas:son]
        onceki, sonraki = icerik[max(0, bas - BAGLAM_KARAKTER):bas], icerik[son:son + BAGLAM_KARAKTER]
        m = (f"Dosya: {yol_}\nİstek: {istek_metni}\nÖnceki satırlar:\n{onceki}\nDeğiştirilecek kısım:\n```\n{sec}\n```\n"
             f"Sonraki satırlar:\n{sonraki}\nYalnızca değiştirilecek kısmın yerine geçecek metni ver.")
        if sigmaz(m, lim) or not cikti_sigar(sec):
            raise buyuk
        return m, lambda yeni_metin: icerik[:bas] + yeni_metin + icerik[son:]

    def kod_blogu(metin: str) -> str:
        b = re.search(r"```[^\n`]*\n(.*?)(?:\n?```|\Z)", metin, re.S)
        return b.group(1) if b else metin.strip("\n")

    async def model_cagir(k, model, sistem, mesaj, cikti):
        """Hak denetimi + Kaan API'ye akışlı istek. (yanıt, çarpan, istem_tahmini) ya da hata cevabı."""
        adresler = hak.MODEL_ADRES[model]()
        carpan_model = next(m["carpan"] for m in hak.planlar.MODELLER if m["kimlik"] == model)
        plan = plan_k(k)
        mesajlar = [{"rol": "sistem", "icerik": sistem}, {"rol": "kullanici", "icerik": mesaj}]
        istem_tahmin = hak.tok.say(sistem) + hak.tok.say(mesaj)
        tavan, red = kota_kontrol(k, plan, carpan_model, istem_tahmin)
        if red is not None:
            return red
        api_govde = {"mesajlar": mesajlar, "akis": True, "kaynakli": False, "en_fazla_token": max(1, min(cikti, tavan, hak.planlar.plan(plan).en_fazla_cevap_token)),   # API plan tavanına zaten kırpar; 600 üstü 422
                     "sicaklik": 0.2}
        s = await istemci()
        for adres in adresler:
            try:
                yanit = await s.post(f"{adres}/v1/sohbet", json=api_govde, headers={"X-Kaan-Plan": plan})
                break
            except aiohttp.ClientConnectorError:
                continue
            except aiohttp.ClientError:
                return hata("baglanti_koptu", "Kaan'a ulaşılamıyor. Birazdan tekrar deneyin.", 503)
        else:
            return hata("baglanti_koptu", "Kaan'a ulaşılamıyor. Birazdan tekrar deneyin.", 503)
        if yanit.status != 200:
            yanit.release()
            return hata("model_hatasi", "Kaan şu an cevap veremedi.", 502)
        return yanit, (carpan_model if adres == adresler[0] else 1), istem_tahmin

    def akisla(yanit, k, model, carpan, istem_tahmin, bitis):
        """API akışını `parca` olaylarına çevirir, hakkı düşer; bitince bitis(tam_metin, nedeni, birim) → son olay baytları."""
        async def akis():
            tampon, metin, sayilar, nedeni = "", [], (None, None), None
            okuyucu, bekleyen = yanit.content.iter_any().__aiter__(), None
            try:
                while True:
                    if bekleyen is None:
                        bekleyen = asyncio.ensure_future(okuyucu.__anext__())
                    hazir, _ = await asyncio.wait({bekleyen}, timeout=NABIZ_SN)
                    if not hazir:
                        yield b": canli\n\n"
                        continue
                    gorev, bekleyen = bekleyen, None
                    try:
                        parca = gorev.result()
                    except StopAsyncIteration:
                        break
                    tampon += parca.decode("utf-8", "ignore")
                    while "\n\n" in tampon:
                        blok, tampon = tampon.split("\n\n", 1)
                        for satir in blok.split("\n"):
                            if not satir.startswith("data:"):
                                continue
                            try:
                                o = json.loads(satir[5:].strip())
                            except ValueError:
                                continue
                            if isinstance(o.get("parca"), str):
                                metin.append(o["parca"])
                                yield olay("parca", {"metin": o["parca"]})
                            if o.get("bitti"):
                                sayilar, nedeni = (o.get("token_sayisi"), o.get("istem_token")), o.get("bitis_nedeni")
            finally:
                if bekleyen is not None:
                    bekleyen.cancel()
                yanit.release()
                if sayilar[0] is not None or metin:   # istemci kopsa da üretilen kadarı hakka düşer
                    ok = lambda x: isinstance(x, int) and not isinstance(x, bool)  # noqa: E731
                    c = sayilar[0] if ok(sayilar[0]) else hak.tok.say("".join(metin))
                    i = sayilar[1] if ok(sayilar[1]) else istem_tahmin
                    birim = math.ceil((c + i / 4) * carpan)
                    harca(k["id"], birim, i + c, model)
                    akis.birim = birim
            yield bitis("".join(metin), nedeni, getattr(akis, "birim", 0))
        return StreamingResponse(akis(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.post(P + "/uret")
    async def uret(istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        try:
            g = await govde(istek)
            istek_metni = g.get("istek")
            if not isinstance(istek_metni, str) or not 1 <= len(istek_metni.strip()) <= ISTEK_SINIRI:
                raise Hata("gecersiz_istek", "İstek 1-500 karakter olmalı.", 422)
            yol_ = yol_denetle(g.get("yol"))
            yeni = g.get("yeni_dosya") is True
            with kilit:
                proje_bul(k["id"], g.get("proje"))
                d = db.execute("SELECT icerik FROM dosya WHERE proje_id=? AND yol=?", (g["proje"], yol_)).fetchone()
            if yeni and d is not None:
                raise Hata("yol_var", "Bu yolda zaten bir dosya var.", 409)
            if not yeni and d is None:
                raise Hata("dosya_yok", "Dosya bulunamadı.", 404)
            icerik = "" if d is None else d["icerik"]
            secim = g.get("secim")
            if secim is not None:
                if (not isinstance(secim, dict) or not all(isinstance(secim.get(a), int) and not isinstance(secim.get(a), bool) for a in ("bas", "son"))
                        or not 0 <= secim["bas"] <= secim["son"] <= len(icerik)):
                    raise Hata("gecersiz_istek", "Seçim aralığı geçersiz.", 422)
                secim = (secim["bas"], secim["son"])
            p_ = proje_bul(k["id"], g["proje"])
            model, acik_secim = model_sec(g, p_, None)
            dosya_adi = yol_.rsplit("/", 1)[-1]
            if not acik_secim and "." in dosya_adi and dosya_adi.rsplit(".", 1)[-1].lower() in KOD_UZANTILARI:
                model = "kaanq-1"   # otomatik: kod işleri KaanQ; açık seçim kodda da geçer
            model = model or "kaan"
            lim = await sinirlar(model)
            mesaj, birlestir = istem_kur(yol_, icerik, secim, istek_metni.strip(), yeni, lim)
        except Hata as e:
            return hatali(e)
        if ayar("acik", "1") != "1":
            return hata("bakimda", "Kaan şu an bakımda. Biraz sonra tekrar dene.", 403)
        sonuc = await model_cagir(k, model, SISTEM, mesaj, lim[2])
        if isinstance(sonuc, Response):
            return sonuc
        yanit, carpan, istem_tahmin = sonuc

        def bitis(tam, nedeni, birim):
            if nedeni == "uzunluk":
                return olay("hata", {"neden": "kesildi"})
            if not tam.strip():
                return olay("hata", {"neden": "bos"})
            return olay("bitti", {"oneri": birlestir(kod_blogu(tam)), "token": birim})
        return akisla(yanit, k, model, carpan, istem_tahmin, bitis)

    # ---- Projene sor ------------------------------------------------------------------------------------------------------------
    def parcalara_bol(dosyalar):
        """[(yol, bas_satir, son_satir, metin)]: ~40 satırlık, 10 satır örtüşen parçalar (satır numaraları 1'den)."""
        sonuc = []
        for yol_, icerik in dosyalar:
            satirlar = icerik.split("\n")
            for bas in range(0, len(satirlar), SOR_ADIM):
                metin = "\n".join(satirlar[bas:bas + SOR_PARCA_SATIR])
                if metin.strip():
                    sonuc.append((yol_, bas + 1, min(bas + SOR_PARCA_SATIR, len(satirlar)), metin))
                if bas + SOR_PARCA_SATIR >= len(satirlar):
                    break
        return sonuc

    def en_yakinlar(parcalar, soru):
        """BM25 (rag.belge._Dizin) ile soruya en yakın parçaların sırası; hiçbiri eşleşmezse dosya sırası."""
        if "<kok>/source" not in sys.path:
            sys.path.append("<kok>/source")
        from rag.belge import _Dizin   # geç içe aktarma: kapı yalnız sor çağrılınca RAG modüllerini yükler
        from rag.metinler import sorgu_terimleri
        sirali = [i for _, i in _Dizin([p[3] for p in parcalar]).puanla(sorgu_terimleri(soru))]
        return sirali or list(range(len(parcalar)))

    def sor_mesaji(parcalar, secilen, soru, kisalt=None, gecmis=(), durum=""):
        kaynak = "\n\n".join(f"[{n}] {parcalar[i][0]} (satır {parcalar[i][1]}-{parcalar[i][2]}):\n```\n{parcalar[i][3][:kisalt or SOR_PARCA_KARAKTER]}\n```"
                              for n, i in enumerate(secilen, 1))
        oncesi = ("Önceki konuşma:\n" + "\n".join(gecmis) + "\n\n") if gecmis else ""
        return (f"Proje durumu:\n{durum}\n\n" if durum else "") + (f"Kaynaklar:\n{kaynak}\n\n" if secilen else "") + oncesi + f"Soru: {soru}"

    def proje_metinleri(pid):
        """([(yol, metin)] indekslenecek boş olmayan dosyalar, toplam karakter, kod karakteri). Kilit içinde çağrılmaz; kendisi alır."""
        with kilit:
            satirlar = db.execute("SELECT yol, icerik FROM dosya WHERE proje_id=? ORDER BY yol", (pid,)).fetchall()
        toplam = kod = 0
        dosyalar = []
        for r in satirlar:
            if r["icerik"].strip():
                toplam += len(r["icerik"])
                kod += len(r["icerik"]) if r["yol"].rsplit(".", 1)[-1].lower() in KOD_UZANTILARI and "." in r["yol"] else 0
                if sum(len(d[1]) for d in dosyalar) < SOR_INDEKS_KARAKTER:
                    dosyalar.append((r["yol"], r["icerik"]))
        return dosyalar, toplam, kod

    def dosya_listesi(pid, ek=()):
        """Var olan + plandaki (görevlerin hedef_dosya'sı) yollar, sıralı ve tekil."""
        with kilit:
            var = [r["yol"] for r in db.execute("SELECT yol FROM dosya WHERE proje_id=? ORDER BY yol", (pid,))]
            plan = [r["hedef_dosya"] for r in db.execute("SELECT hedef_dosya FROM gorev WHERE proje_id=? AND hedef_dosya IS NOT NULL AND hedef_dosya<>''", (pid,))]
        return sorted(set(var) | set(plan) | set(ek))

    def proje_durumu(pid, p_) -> str:
        """Sohbet istemine giren kısa proje durumu: hedef, görev listesi (durumlarıyla), dosyalar. Boş projede ''. En çok DURUM_KARAKTER."""
        ad = {"yapilacak": "yapılacak", "yapiliyor": "yapılıyor", "bitti": "bitti"}
        with kilit:
            gorevler = db.execute("SELECT baslik, durum FROM gorev WHERE proje_id=? ORDER BY sira, olusturuldu, id", (pid,)).fetchall()
        yollar = dosya_listesi(pid)
        if not (p_["hedef"] or gorevler or yollar):
            return ""
        satir = []
        if p_["hedef"]:
            satir.append("Hedef: " + p_["hedef"][:200])
        if gorevler:
            satir.append("Görevler: " + "; ".join(f"{i}. {g['baslik'][:40]} ({ad[g['durum']]})" for i, g in enumerate(gorevler[:12], 1)) + (f"; +{len(gorevler) - 12} görev" if len(gorevler) > 12 else ""))
        if yollar:
            satir.append("Dosyalar: " + ", ".join(yollar[:25]))
        return "\n".join(satir)[:DURUM_KARAKTER]

    async def kaynak_sec(dosyalar, soru, lim, gecmis=(), durum=""):
        """(parçalar, seçilenler, mesaj): BM25 ile en yakın parçalar, bağlama sığdığı kadar; sığmazsa önce geçmiş, sonra parça kısalır."""
        parcalar = await asyncio.to_thread(parcalara_bol, dosyalar) if dosyalar else []
        sira = (await asyncio.to_thread(en_yakinlar, parcalar, soru))[:SOR_ADAY] if parcalar else []
        gecmis = list(gecmis)
        secilen = []   # sığdığı kadar: en az 1 parça (gerekirse kısaltılarak)
        for i in sira:
            if secilen and sigmaz(sor_mesaji(parcalar, secilen + [i], soru, gecmis=gecmis, durum=durum), lim):
                break
            secilen.append(i)
        while gecmis and sigmaz(sor_mesaji(parcalar, secilen, soru, gecmis=gecmis, durum=durum), lim):
            gecmis.pop(0)
        while durum and sigmaz(sor_mesaji(parcalar, secilen, soru, gecmis=gecmis, durum=durum), lim):   # geçmişten sonra durum kısalır, en sonda gider
            durum = durum[:len(durum) // 2] if len(durum) > 120 else ""
        mesaj = sor_mesaji(parcalar, secilen, soru, gecmis=gecmis, durum=durum)
        while sigmaz(mesaj, lim) and len(mesaj) > 400 and secilen:   # tek parça bile sığmıyorsa kısalt
            mesaj = sor_mesaji(parcalar, secilen, soru, kisalt=max(100, (len(mesaj) - len(soru)) // 2 - 200), gecmis=gecmis, durum=durum)
        return parcalar, secilen, mesaj

    def anilanlar(tam, adet):
        anilan = []
        for grup in re.findall(r"\[(\d+(?:\s*[,;]\s*\d+)*)\]", tam):
            anilan += [int(n) for n in re.findall(r"\d+", grup) if 1 <= int(n) <= adet and int(n) not in anilan]
        return anilan

    @app.post(P + "/projeler/{pid}/sor")
    async def sor(pid: str, istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        try:
            g = await govde(istek)
            soru = g.get("soru")
            if not isinstance(soru, str) or not 1 <= len(soru.strip()) <= ISTEK_SINIRI:
                raise Hata("gecersiz_istek", "Soru 1-500 karakter olmalı.", 422)
            soru = soru.strip()
            with kilit:
                p_ = proje_bul(k["id"], pid)
            dosyalar, toplam, kod = proje_metinleri(pid)
            if not dosyalar:
                raise Hata("bos_proje", "Projede sorulacak metin yok.", 422, neden="bos_proje")
            model, _ = model_sec(g, p_, "kaanq-1" if kod * 2 > toplam else "kaan")
            lim = await sinirlar(model)
            cikti = efor_tavani(k, g, p_, lim[2])
            parcalar, secilen, mesaj = await kaynak_sec(dosyalar, soru, lim)
        except Hata as e:
            return hatali(e)
        if ayar("acik", "1") != "1":
            return hata("bakimda", "Kaan şu an bakımda. Biraz sonra tekrar dene.", 403)
        sonuc = await model_cagir(k, model, SISTEM_SOR, mesaj, cikti)
        if isinstance(sonuc, Response):
            return sonuc
        yanit, carpan, istem_tahmin = sonuc
        kaynak_json = lambda n: {"no": n, "yol": parcalar[secilen[n - 1]][0], "bas_satir": parcalar[secilen[n - 1]][1], "son_satir": parcalar[secilen[n - 1]][2]}  # noqa: E731

        def bitis(tam, nedeni, birim):
            if not tam.strip():
                return olay("hata", {"neden": "bos"})
            return olay("bitti", {"cevap": tam, "kaynaklar": [kaynak_json(n) for n in (anilanlar(tam, len(secilen)) or range(1, len(secilen) + 1))], "token": birim})
        return akisla(yanit, k, model, carpan, istem_tahmin, bitis)

    # ---- Sohbet (§15) -----------------------------------------------------------------------------------------------------------
    def sohbet_json(r) -> dict:
        return {"id": r["id"], "rol": r["rol"], "metin": r["metin"], "kaynaklar": json.loads(r["kaynaklar"]), "zaman": r["zaman"], "model": r["model"],
                "tur": r["tur"], "veri": json.loads(r["veri"])}

    @islem
    def sohbet_yaz(pid, rol, metin, kaynaklar=(), model=None, tur="metin", veri=None):
        """Mesajı ekler (satırı döndürür); proje başına son 200 kalır. Proje bu arada silindiyse sessizce bırakır."""
        if db.execute("SELECT 1 FROM proje WHERE id=?", (pid,)).fetchone() is None:
            return None
        sid = db.execute("INSERT INTO sohbet (proje_id, rol, metin, kaynaklar, zaman, model, tur, veri) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                         (pid, rol, metin, json.dumps(list(kaynaklar)), simdi(), model, tur, json.dumps(veri or {}, ensure_ascii=False))).lastrowid
        db.execute("DELETE FROM sohbet WHERE proje_id=? AND id NOT IN (SELECT id FROM sohbet WHERE proje_id=? ORDER BY id DESC LIMIT ?)", (pid, pid, SOHBET_SINIRI))
        return sohbet_json(db.execute("SELECT * FROM sohbet WHERE id=?", (sid,)).fetchone())

    def ozel_alanlar(g, tam=True):
        """Özel sohbet iletisi gövdesi: (rol, tur, metin, veri). Yalnız bilinen türler; boyut sınırlı (içerik günlüğe yazılmaz)."""
        tur, metin, veri = g.get("tur", "metin" if tam else None), g.get("metin"), g.get("veri")
        if tur is not None and tur not in SOHBET_TURLERI or (tam and g.get("rol") not in ("kullanici", "kaan")):
            raise Hata("gecersiz_istek", "Sohbet iletisi geçersiz.", 422)
        if metin is not None and (not isinstance(metin, str) or not 1 <= len(metin) <= SOHBET_OZEL_METIN) or (tam and metin is None):
            raise Hata("gecersiz_istek", "Sohbet iletisi 1-4000 karakter olmalı.", 422)
        if veri is not None and (not isinstance(veri, dict) or len(json.dumps(veri, ensure_ascii=False).encode()) > SOHBET_VERI_SINIRI):
            raise Hata("gecersiz_istek", "Sohbet verisi geçersiz ya da büyük.", 422)
        return g.get("rol"), tur, metin, veri

    @app.get(P + "/projeler/{pid}/sohbet")
    async def sohbet_liste(pid: str, istek: Request):
        async def f(k, istek, pid):
            with kilit:
                proje_bul(k["id"], pid)
                return [sohbet_json(r) for r in db.execute("SELECT * FROM sohbet WHERE proje_id=? ORDER BY id", (pid,))]
        return await sarmal(f)(istek, pid=pid)

    @app.post(P + "/projeler/{pid}/sohbet/kayit")
    async def sohbet_kayit(pid: str, istek: Request):
        """Planlama konuşmasını (soru kartı özeti, plan, canlı ilerleme, akış özeti) sohbet geçmişine yazar; model çağrılmaz."""
        async def f(k, istek, pid):
            rol, tur, metin, veri = ozel_alanlar(await govde(istek))
            with kilit:
                proje_bul(k["id"], pid)
            return await asyncio.to_thread(sohbet_yaz, pid, rol, metin, [], None, tur, veri)
        return await sarmal(f)(istek, pid=pid)

    @app.patch(P + "/projeler/{pid}/sohbet/{mid}")
    async def sohbet_guncelle(pid: str, mid: int, istek: Request):
        """Canlı ilerleme iletisini günceller (ilerleme → ozet). Yalnız özel iletiler değişir; düz sohbet iletileri değişmez."""
        async def f(k, istek, pid, mid):
            _, tur, metin, veri = ozel_alanlar(await govde(istek), tam=False)

            @islem
            def yap():
                proje_bul(k["id"], pid)
                r = db.execute("SELECT * FROM sohbet WHERE id=? AND proje_id=?", (mid, pid)).fetchone()
                if r is None or r["tur"] not in ("ilerleme", "ozet"):
                    raise Hata("mesaj_yok", "Güncellenecek ilerleme iletisi yok.", 404)
                db.execute("UPDATE sohbet SET tur=?, metin=?, veri=? WHERE id=?",
                           (tur or r["tur"], r["metin"] if metin is None else metin, r["veri"] if veri is None else json.dumps(veri, ensure_ascii=False), mid))
                return sohbet_json(db.execute("SELECT * FROM sohbet WHERE id=?", (mid,)).fetchone())
            return yap()
        return await sarmal(f)(istek, pid=pid, mid=mid)

    @app.post(P + "/projeler/{pid}/sohbet")
    async def sohbet(pid: str, istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        try:
            g = await govde(istek)
            metin = g.get("metin")
            if not isinstance(metin, str) or not 1 <= len(metin.strip()) <= ISTEK_SINIRI:
                raise Hata("gecersiz_istek", "Mesaj 1-500 karakter olmalı.", 422)
            metin = metin.strip()
            with kilit:
                p_ = proje_bul(k["id"], pid)
                onceki = [f"{'Kullanıcı' if r['rol'] == 'kullanici' else 'Kaan'}: {r['metin'][:SOHBET_GECMIS_KARAKTER]}" for r in reversed(db.execute(
                    "SELECT rol, metin FROM sohbet WHERE proje_id=? AND tur='metin' ORDER BY id DESC LIMIT ?", (pid, SOHBET_GECMIS)).fetchall())]
                durum = proje_durumu(pid, p_)
            dosyalar, toplam, kod = proje_metinleri(pid)
            model, _ = model_sec(g, p_, "kaan")
            lim = await sinirlar(model)
            cikti = efor_tavani(k, g, p_, lim[2])
            parcalar, secilen, mesaj = await kaynak_sec(dosyalar, metin, lim, onceki, durum)
        except Hata as e:
            return hatali(e)
        if ayar("acik", "1") != "1":
            return hata("bakimda", "Kaan şu an bakımda. Biraz sonra tekrar dene.", 403)
        sonuc = await model_cagir(k, model, SISTEM_SOHBET, mesaj, cikti)
        if isinstance(sonuc, Response):
            return sonuc
        yanit, carpan, istem_tahmin = sonuc
        await asyncio.to_thread(sohbet_yaz, pid, "kullanici", metin)

        def bitis(tam, nedeni, birim):
            if not tam.strip():
                return olay("hata", {"neden": "bos"})
            kaynaklar = [{"no": n, "yol": parcalar[secilen[n - 1]][0], "bas_satir": parcalar[secilen[n - 1]][1], "son_satir": parcalar[secilen[n - 1]][2]}
                         for n in anilanlar(tam, len(secilen))]
            sohbet_yaz(pid, "kaan", tam, kaynaklar, model)   # kesilen (uzunluk) cevap da tamamlanmış sayılır; hata/boş yazılmaz
            return olay("bitti", {"cevap": tam, "kaynaklar": kaynaklar, "token": birim, "model": model})
        return akisla(yanit, k, model, carpan, istem_tahmin, bitis)

    # ---- Akışı çıkar (§17): hedef → görev ağacı önizlemesi; görev OLUŞTURMAZ (onaydan sonra gorevler/toplu) ---------------------------
    @app.post(P + "/projeler/{pid}/akis-cikar")
    async def akis_cikar(pid: str, istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        try:
            g = await govde(istek)
            with kilit:
                p_ = proje_bul(k["id"], pid)
            hedef = hedef_denetle(g["hedef"]) if "hedef" in g else p_["hedef"]
            if not hedef:
                raise Hata("hedef_yok", "Önce bir hedef yaz.", 422, neden="hedef_yok")
            model, _ = model_sec(g, p_, "kaan")
            lim = await sinirlar(model)
        except Hata as e:
            return hatali(e)
        if ayar("acik", "1") != "1":
            return hata("bakimda", "Kaan şu an bakımda. Biraz sonra tekrar dene.", 403)
        gorevler = []
        for deneme in range(2):   # boş ya da bozuk gelirse bir kez yeniden dene
            mesaj = f"Hedef: {hedef}" + ("\nÖnceki cevabın biçime uymadı. Yalnızca numaralı liste yaz: '1. Başlık: açıklama', alt görev '1.1 Başlık: açıklama'." if deneme else "")
            sonuc = await model_cagir(k, model, SISTEM_AKIS, mesaj, lim[2])
            if isinstance(sonuc, Response):
                return sonuc
            yanit, carpan, istem_tahmin = sonuc
            tam = {"m": ""}

            def bitis(metin, nedeni, birim):
                tam["m"] = metin
                return b""
            akis = akisla(yanit, k, model, carpan, istem_tahmin, bitis)
            async for _ in akis.body_iterator:   # hak sohbetle aynı yoldan düşer (akisla finally)
                pass
            gorevler = akis_ayristir(tam["m"])
            if gorevler:
                break
        if not gorevler:
            return hata("bos", "Kaan bir akış çıkaramadı. Hedefi biraz daha açık yazıp yeniden dene.", 502, neden="bos")
        return {"gorevler": gorevler}

    # ======================================================================================================================================
    # §18 Faz B: sorular → plan → akış → adım adım iş. Uçlar (hepsi /v1/studio/ altında):
    #   POST projeler/{id}/planla/sorular {istek} → {tur, sorular:[{id, soru, secenekler, coklu}]}
    #   POST projeler/{id}/planla {istek, cevaplar?} → {hedef, tur, gorevler:[ağaç], dosya_agaci:[yol], yedek}  (görev OLUŞTURMAZ)
    #   POST projeler/{id}/plan-uygula {plan} → {hedef, gorevler}  (hedef + görevler tek işlemde; dosyalar adım çalışınca oluşur)
    #   POST projeler/{id}/akis/sonraki → {gorev | None, kalan, biten, toplam}  (derinlik öncelikli, sira sırası)
    #   POST projeler/{id}/gorevler/{gid}/calistir → text/event-stream (parca / izin / bitti / hata)
    #   GET projeler/{id}/gorevler/{gid}/oneri · POST projeler/{id}/gorevler/{gid}/izin {karar: bir_kez|dosya|proje|reddet}
    #   GET projeler/{id}/izinler · DELETE projeler/{id}/izinler/{iid}
    # ======================================================================================================================================
    calisanlar: dict = {}   # proje kimliği → başlangıç saniyesi: aynı projede aynı anda tek çalıştırma

    def efor_etkin(k, g, p):
        """Etkin efor 1..4: gövde ya da proje; yoksa planın en çoğu; plan sınırıyla kırpılır."""
        en = hak.planlar.plan(plan_k(k)).en_fazla_efor
        e = g.get("efor") if isinstance(g.get("efor"), int) and not isinstance(g.get("efor"), bool) else p["efor"]
        return max(1, min(e if isinstance(e, int) and not isinstance(e, bool) else en, en, 4))

    async def model_akis(k, model, sistem, mesaj, cikti, sonuc, ilet):
        """Model çağrısı (hak/kota `model_cagir` yolundan) → baytlar. ilet=False: yalnız nabız geçer. sonuc: metin, neden, birim ya da hata (cevap)."""
        r = await model_cagir(k, model, sistem, mesaj, cikti)
        if isinstance(r, Response):
            sonuc["hata"] = r
            return
        yanit, carpan, istem_tahmin = r

        def bitis(metin, nedeni, birim):
            sonuc.update(metin=metin, neden=nedeni, birim=birim)
            return b""
        async for b in akisla(yanit, k, model, carpan, istem_tahmin, bitis).body_iterator:
            if b and (ilet or b.startswith(b":")):
                yield b

    async def model_metin(k, model, sistem, mesaj, cikti):
        s: dict = {}
        async for _ in model_akis(k, model, sistem, mesaj, cikti, s, False):
            pass
        return s

    def hata_nedeni(r) -> str:
        try:
            h = json.loads(r.body)["hata"]
            return h.get("neden") or h.get("kod") or str(r.status_code)
        except (ValueError, KeyError, TypeError, AttributeError):
            return str(getattr(r, "status_code", "hata"))

    def kota_mi(r) -> bool:
        return r.status_code in (403, 429)

    def istek_denetle(g) -> str:
        m = g.get("istek")
        if not isinstance(m, str) or not 1 <= len(m.strip()) <= ISTEK_SINIRI:
            raise Hata("gecersiz_istek", "İstek 1-500 karakter olmalı.", 422)
        return m.strip()

    def kod_dosyasi(yol_) -> bool:
        return bool(yol_) and "." in yol_.rsplit("/", 1)[-1] and yol_.rsplit(".", 1)[-1].lower() in KOD_UZANTILARI

    # ---- sorular ----------------------------------------------------------------------------------------------------------------
    @app.post(P + "/projeler/{pid}/planla/sorular")
    async def planla_sorular(pid: str, istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        try:
            g = await govde(istek)
            metin = istek_denetle(g)
            with kilit:
                p_ = proje_bul(k["id"], pid)
            tur, efor = tur_tani(metin), efor_etkin(k, g, p_)
            sorular = TUR_SABLON[tur]["sorular"][:EFOR_SORU[efor]]
            ek_say = min(EFOR_EK_SORU[efor], EFOR_SORU[efor] - len(sorular))
            model, _ = model_sec(g, p_, "kaanq-1")
            lim = await sinirlar(model)
        except Hata as e:
            return hatali(e)
        if ek_say > 0 and ayar("acik", "1") == "1":
            mesaj = f"İstek: {metin}\nTür: {TUR_SABLON[tur]['ad']}\nZaten sorulanlar: " + "; ".join(q["soru"] for q in sorular)
            s = await model_metin(k, model, SISTEM_SORU.format(n=ek_say), mesaj, min(lim[2], 300))
            if s.get("hata") is not None and kota_mi(s["hata"]):
                return s["hata"]
            sorular = sorular + (ek_sorulari_ayristir(s.get("metin") or "", ek_say) if s.get("hata") is None else [])   # bozuk ya da ulaşılamaz: yalnız şablon
        return {"tur": tur, "efor": efor, "sorular": [{"id": f"s{i}", **q} for i, q in enumerate(sorular, 1)]}

    # ---- plan -------------------------------------------------------------------------------------------------------------------
    def cevaplar_metni(c) -> str:
        if c is None or c == [] or (isinstance(c, dict) and c.get("atla")):
            return "Kaan karar versin."
        if not isinstance(c, list) or len(c) > 8:
            raise Hata("gecersiz_istek", "Cevaplar geçersiz.", 422)
        satirlar = []
        for x in c:
            cv = x.get("cevap") if isinstance(x, dict) else None
            cv = ", ".join(cv) if isinstance(cv, list) and all(isinstance(y, str) for y in cv) else cv
            soru = x.get("soru") if isinstance(x, dict) and isinstance(x.get("soru"), str) else ""
            if not isinstance(cv, str) or len(cv) > 300 or len(soru) > 200:
                raise Hata("gecersiz_istek", "Cevaplar geçersiz.", 422)
            if cv.strip():
                satirlar.append(f"- {soru.strip()} {cv.strip()}".replace("  ", " "))
        return "\n".join(satirlar) or "Kaan karar versin."

    def plan_mesaji(metin, tur, cevaplar, var, azami, lim):
        """İstem kısa tutulur (KaanQ -c 4096, tek sıra): sığmazsa önce var olan dosya listesi, sonra örnek, sonra cevaplar atılır."""
        t = TUR_SABLON[tur]
        ornek = "HEDEF: Kişisel bir web sitesi\n1 yeni index.html | Sayfa: ana sayfayı yaz\n1.1 yeni css/stil.css | Stil: görünümü yaz\n2 metin - | Not: kısa bir açıklama yaz"
        for seviye in (3, 2, 1, 0):
            parca = [f"İstek: {metin}", f"Tür: {t['ad']}", f"Klasör düzeni: {t['duzen']}"]
            if seviye >= 1:
                parca.append(f"Cevaplar:\n{cevaplar}")
            if seviye >= 3 and var:
                parca.append("Var olan dosyalar: " + ", ".join(var[:20]))
            parca.append(f"En çok {azami} satır.")
            if seviye >= 2:
                parca.append("Örnek biçim:\n" + ornek)
            m = "\n".join(parca)
            if not sigmaz(m, lim):
                return m
        return m[:max(200, lim[0])]

    @app.post(P + "/projeler/{pid}/planla")
    async def planla(pid: str, istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        try:
            g = await govde(istek)
            metin = istek_denetle(g)
            cevaplar = cevaplar_metni(g.get("cevaplar"))
            with kilit:
                p_ = proje_bul(k["id"], pid)
                var = [r["yol"] for r in db.execute("SELECT yol FROM dosya WHERE proje_id=? ORDER BY yol", (pid,))]
            tur, efor = tur_tani(metin), efor_etkin(k, g, p_)
            model, _ = model_sec(g, p_, "kaanq-1")
            lim = await sinirlar(model)
        except Hata as e:
            return hatali(e)
        if ayar("acik", "1") != "1":
            return hata("bakimda", "Kaan şu an bakımda. Biraz sonra tekrar dene.", 403)
        azami, agac, hedef = EFOR_GOREV[efor], [], ""
        for deneme in range(2):   # bozuk ya da boş gelirse bir kez yeniden dene
            mesaj = plan_mesaji(metin, tur, cevaplar, var, azami, lim) + ("\nÖnceki cevabın biçime uymadı. Yalnızca 'HEDEF:' satırı ve numaralı satırlar yaz." if deneme else "")
            s = await model_metin(k, model, SISTEM_PLAN, mesaj, lim[2])
            if s.get("hata") is not None:
                if kota_mi(s["hata"]):
                    return s["hata"]
                break
            hedef, ham = plan_ayristir(s.get("metin") or "")
            agac = plan_duzenle(tur, ham, var, p_["model"], azami)
            if agac:
                break
        yedek = not agac
        if yedek:   # model biçimli plan veremedi: şablondan basit plan; başarısız olmaz
            agac = plan_duzenle(tur, varsayilan_plan(tur, metin), var, p_["model"], azami)
        return {"hedef": (hedef or metin)[:HEDEF_SINIRI], "tur": tur, "efor": efor, "gorevler": agac, "dosya_agaci": plan_yollari(agac), "yedek": yedek}

    @app.post(P + "/projeler/{pid}/plan-uygula")
    async def plan_uygula(pid: str, istek: Request):
        async def f(k, istek, pid):
            g = await govde(istek)
            pl = g.get("plan")
            if not isinstance(pl, dict) or not isinstance(pl.get("gorevler"), list):
                raise Hata("gecersiz_istek", "Plan geçersiz.", 422)
            hedef = hedef_denetle(pl.get("hedef"))
            tur = pl.get("tur") if pl.get("tur") in TUR_SABLON else "genel"

            @islem
            def yap():
                p_ = proje_bul(k["id"], pid)
                var = [r["yol"] for r in db.execute("SELECT yol FROM dosya WHERE proje_id=?", (pid,))]
                agac = plan_duzenle(tur, pl["gorevler"], var, p_["model"], PLAN_GOREV)   # istemciden gelen plan da doğrulanır
                if not agac:
                    raise Hata("gecersiz_istek", "Plan boş ya da geçersiz.", 422)
                if hedef:
                    db.execute("UPDATE proje SET hedef=?, guncellendi=? WHERE id=?", (hedef, simdi(), pid))
                for d in _duz(agac):
                    d["dosyalar"] = []
                return {"hedef": hedef or p_["hedef"], "gorevler": gorevleri_ekle(pid, duzlestir(agac))}
            return yap()
        return await sarmal(f)(istek, pid=pid)

    # ---- izinler ----------------------------------------------------------------------------------------------------------------
    def izin_var(pid, yol_) -> bool:
        return db.execute("SELECT 1 FROM izin WHERE proje_id=? AND (kapsam='proje' OR (kapsam='dosya' AND yol=?))", (pid, yol_)).fetchone() is not None

    @app.get(P + "/projeler/{pid}/izinler")
    async def izinler(pid: str, istek: Request):
        async def f(k, istek, pid):
            with kilit:
                proje_bul(k["id"], pid)
                return [{"id": r["id"], "kapsam": r["kapsam"], "yol": r["yol"], "olusturuldu": r["olusturuldu"]}
                        for r in db.execute("SELECT * FROM izin WHERE proje_id=? ORDER BY id", (pid,))]
        return await sarmal(f)(istek, pid=pid)

    @app.delete(P + "/projeler/{pid}/izinler/{iid}")
    async def izin_sil(pid: str, iid: int, istek: Request):
        async def f(k, istek, pid, iid):
            @islem
            def yap():
                proje_bul(k["id"], pid)
                if db.execute("DELETE FROM izin WHERE id=? AND proje_id=? RETURNING id", (iid, pid)).fetchone() is None:
                    raise Hata("izin_yok", "İzin bulunamadı.", 404)
                return {"silindi": True}
            return yap()
        return await sarmal(f)(istek, pid=pid, iid=iid)

    # ---- görev çalıştırma -------------------------------------------------------------------------------------------------------
    def fark_say(eski: str, yeni: str) -> dict:
        import difflib
        a, b = eski.splitlines(), yeni.splitlines()
        e = s_ = 0
        for etiket, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if etiket in ("replace", "delete"):
                s_ += i2 - i1
            if etiket in ("replace", "insert"):
                e += j2 - j1
        return {"eklenen": e, "silinen": s_}

    @islem
    def gorev_durumu(pid, gid, calisma, sonuc=None):
        db.execute("UPDATE gorev SET calisma=?, durum=?, sonuc=COALESCE(?, sonuc), oneri=NULL, guncellendi=? WHERE id=? AND proje_id=?",
                   (calisma, CALISMA_DURUM[calisma], sonuc, simdi(), gid, pid))

    @islem
    def oneri_sakla(pid, gid, o):
        db.execute("UPDATE gorev SET oneri=?, calisma='izin_bekliyor', durum='yapiliyor', guncellendi=? WHERE id=? AND proje_id=?", (json.dumps(o, ensure_ascii=False), simdi(), gid, pid))

    @islem
    def oneri_isle(kid, pid, gid, karar):
        """Bekleyen öneriyi uygular ya da reddeder. karar: uygula (izin zaten var) | bir_kez | dosya | proje | reddet. Uygulama sürüm bırakır; 409 kuralları `yaz`ın."""
        p_ = proje_bul(kid, pid)
        gr = gorev_bul(pid, gid)
        if gr["calisma"] != "izin_bekliyor" or gr["oneri"] is None:
            raise Hata("izin_beklemiyor", "Bu görev bir izin beklemiyor.", 409, neden="izin_beklemiyor")
        o, t = json.loads(gr["oneri"]), simdi()
        if karar == "reddet":
            db.execute("UPDATE gorev SET calisma='reddedildi', durum='yapilacak', sonuc=?, oneri=NULL, guncellendi=? WHERE id=?", (f"{o['yol']} için değişiklik reddedildi", t, gid))
            return {"gorev": gorev_json(gorev_bul(pid, gid))}
        if karar == "dosya" and not db.execute("SELECT 1 FROM izin WHERE proje_id=? AND kapsam='dosya' AND yol=?", (pid, o["yol"])).fetchone():
            db.execute("INSERT INTO izin (proje_id, kapsam, yol, olusturuldu) VALUES (?, 'dosya', ?, ?)", (pid, o["yol"], t))
        if karar == "proje" and not db.execute("SELECT 1 FROM izin WHERE proje_id=? AND kapsam='proje'", (pid,)).fetchone():
            db.execute("INSERT INTO izin (proje_id, kapsam, yol, olusturuldu) VALUES (?, 'proje', NULL, ?)", (pid, t))
        if o["yeni"] and db.execute("SELECT 1 FROM dosya WHERE proje_id=? AND yol=?", (pid, o["yol"])).fetchone():
            raise Hata("yol_var", "Bu yolda bu arada bir dosya oluşmuş.", 409, neden="yol_var")
        surum = yaz(p_, o["yol"], o["icerik"], None if o["yeni"] else o["taban"])   # çakışmada surum_cakisma 409 → izin kaydı da geri alınır
        eski = db.execute("SELECT icerik FROM surum WHERE proje_id=? AND yol=? AND surum=?", (pid, o["yol"], surum - 1)).fetchone()
        fo = fark_say(eski["icerik"] if eski and not o["yeni"] else "", o["icerik"])
        dosyalar = json.loads(gr["dosyalar"])
        if o["yol"] not in dosyalar:
            dosyalar.append(o["yol"])
        ozet_ = f"{o['yol']} {'oluşturuldu' if o['yeni'] else 'düzenlendi'} (+{fo['eklenen']} −{fo['silinen']})"
        db.execute("UPDATE gorev SET calisma='tamam', durum='bitti', sonuc=?, oneri=NULL, dosyalar=?, guncellendi=? WHERE id=?", (ozet_, json.dumps(dosyalar), t, gid))
        return {"gorev": gorev_json(gorev_bul(pid, gid)), "surum": surum, "yol": o["yol"], "eylem": "yeni" if o["yeni"] else "duzenle", "fark_ozeti": fo}

    async def adim_mesaji(pid, p_, yol_, icerik, yeni, talimat, lim):
        """Adım istemi: hedef, görev talimatı, dosya ağacı ve ilgili dosyalardan kısa parçalar; sığmazsa bağlam kademeli kısalır (`uret` mantığı: istem_kur)."""
        hedef = (p_["hedef"] or "")[:200]
        yollar = dosya_listesi(pid, [yol_] if yol_ else [])   # var olan + plandaki yollar: bağlantılar bunlara göre yazılır
        if not kod_dosyasi(yol_):   # metin dosyası: html/css/js adları istemde olursa Kaan 0.4'ün niyet yönlendiricisi 'kod' sayıp KaanQ'ya yönlendirir (cevap dosyaya yazılırdı)
            yollar = [y for y in yollar if not kod_dosyasi(y)]
        with kilit:
            var_sayi = db.execute("SELECT COUNT(*) FROM dosya WHERE proje_id=?", (pid,)).fetchone()[0]
        ilgili = []
        if var_sayi > 1:
            dosyalar, _, _ = proje_metinleri(pid)
            diger = [(y, c) for y, c in dosyalar if y != yol_ and (kod_dosyasi(yol_) or not kod_dosyasi(y))]
            parcalar = await asyncio.to_thread(parcalara_bol, diger) if diger else []
            try:
                sira = (await asyncio.to_thread(en_yakinlar, parcalar, talimat))[:2] if parcalar else []
            except Exception:   # RAG modülü yoksa bağlamsız sürer
                sira = []
            ilgili = [f"[{parcalar[i][0]}]\n{parcalar[i][3][:500]}" for i in sira]
        for seviye in (3, 2, 1, 0):
            parca = ([f"Proje hedefi: {hedef}"] if hedef and seviye >= 1 else []) + ([f"Proje dosyaları: {', '.join(yollar[:25])}", "Bağlantılarda bu yolları aynen kullan."] if yollar and seviye >= 2 else [])
            if ilgili and seviye >= 3:
                parca.append("İlgili parçalar:\n" + "\n".join(ilgili))
            parca.append(f"Görev: {talimat}")
            parca.append("Dosyayı kısa tut: en çok yaklaşık 40 satır; sade, eksiksiz yaz, yarım bırakma.")   # cevap tavanı ~600 token: uzun dosya kesilir
            try:
                mesaj, birlestir = istem_kur(yol_, icerik, None, "\n".join(parca), yeni, lim)
            except Hata:
                if seviye == 0:
                    raise
                continue
            if yeni and sigmaz(mesaj, lim) and seviye > 0:
                continue
            if yeni and sigmaz(mesaj, lim):
                raise Hata("buyuk", "Görev modelin bağlamına sığmıyor.", 413, neden="buyuk")
            return mesaj, birlestir

    def proje_turu(pid, p_) -> str:
        """Proje türü (TUR_SABLON anahtarı): ad + hedeften; belirsizse var olan dosyalara göre (html varsa web sitesi)."""
        tur = tur_tani(f"{p_['ad']} {p_['hedef']}")
        if tur == "genel" and any(y.endswith(".html") for y in dosya_listesi(pid)):
            return "web_sitesi"
        return tur

    def calisma_olayi(gid, o):
        return olay("izin", {"gorev": gid, "yol": o["yol"], "eylem": "yeni" if o["yeni"] else "duzenle", "fark_ozeti": o["fark"]})

    @app.get(P + "/projeler/{pid}/gorevler/{gid}/oneri")
    async def oneri_oku(pid: str, gid: str, istek: Request):
        async def f(k, istek, pid, gid):
            with kilit:
                proje_bul(k["id"], pid)
                gr = gorev_bul(pid, gid)
                if gr["oneri"] is None:
                    raise Hata("oneri_yok", "Bekleyen öneri yok.", 404)
                o = json.loads(gr["oneri"])
                d = db.execute("SELECT icerik FROM dosya WHERE proje_id=? AND yol=?", (pid, o["yol"])).fetchone()
            return {"yol": o["yol"], "eylem": "yeni" if o["yeni"] else "duzenle", "taban": d["icerik"] if d and not o["yeni"] else "", "oneri": o["icerik"], "fark_ozeti": o["fark"]}
        return await sarmal(f)(istek, pid=pid, gid=gid)

    @app.post(P + "/projeler/{pid}/gorevler/{gid}/izin")
    async def izin_karari(pid: str, gid: str, istek: Request):
        async def f(k, istek, pid, gid):
            karar = (await govde(istek)).get("karar")
            if karar not in ("bir_kez", "dosya", "proje", "reddet"):
                raise Hata("gecersiz_karar", "Karar bir_kez, dosya, proje ya da reddet olmalı.", 422)
            try:
                return oneri_isle(k["id"], pid, gid, karar)
            except Hata as e:
                if e.kod in ("surum_cakisma", "yol_var"):   # öneri eskidi: bekleyen öneri düşer, adım yeniden çalıştırılınca yeniden üretilir
                    gorev_durumu(pid, gid, "hata", "Dosya bu arada değişti")
                raise
        return await sarmal(f)(istek, pid=pid, gid=gid)

    @app.post(P + "/projeler/{pid}/gorevler/{gid}/calistir")
    async def calistir(pid: str, gid: str, istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        try:
            try:
                g = await govde(istek)
            except Hata:
                g = {}
            with kilit:
                p_ = proje_bul(k["id"], pid)
                gr = gorev_bul(pid, gid)
            t0 = calisanlar.get(pid)
            if t0 is not None and simdi() - t0 < KILIT_SN:
                raise Hata("mesgul", "Bu projede başka bir adım çalışıyor. Bitmesini bekle.", 409, neden="mesgul")
            if gr["calisma"] == "izin_bekliyor" and gr["oneri"] is not None:   # kaldığı yerden: model çağrılmaz, izin kartı yeniden gelir
                o = json.loads(gr["oneri"])
                return StreamingResponse(iter([calisma_olayi(gid, o)]), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
            tur, yol_, talimat = gr["tur"], gr["hedef_dosya"], (gr["talimat"] or gr["baslik"])
            efor = efor_etkin(k, g, p_)
            hedef_p = (p_["hedef"] or "")[:200]
            yeni, icerik, taban = False, "", None
            if tur in ("yeni", "duzenle"):
                if not yol_:
                    raise Hata("hedef_yok", "Bu görevin hedef dosyası yok.", 422, neden="hedef_yok")
                with kilit:
                    d = db.execute("SELECT icerik, surum FROM dosya WHERE proje_id=? AND yol=?", (pid, yol_denetle(yol_))).fetchone()
                yeni, icerik, taban = d is None, ("" if d is None else d["icerik"]), (None if d is None else d["surum"])   # var olan dosya baştan yazılmaz: düzenle
            model = gr["model"] if gr["model"] in hak.MODEL_ADRES else model_sec(g, p_, "kaanq-1" if kod_dosyasi(yol_) else "kaan")[0]
            lim = await sinirlar(model)
            duz = tur == "yeni" and yeni and not kod_dosyasi(yol_)   # yeni metin dosyası (.md …): küçük model "Dosya: …" kalıbını sohbet gibi değil komut gibi görüp saçmalıyor; düz görev metni verilir
            if tur in ("yeni", "duzenle") and not duz:
                mesaj, birlestir = await adim_mesaji(pid, p_, yol_, icerik, yeni, talimat, lim)
            else:
                birlestir = lambda m: m  # noqa: E731  (düz metin dosyası: kod bloğu aynen yazılır)
                yollar = dosya_listesi(pid, [yol_] if yol_ else [])
                if model != "kaanq-1":   # Kaan 0.4 niyet yönlendiricisi istemde html/css/js adı görürse 'kod' sayıp yönlendirme cümlesi döndürür
                    yollar = [y for y in yollar if not kod_dosyasi(y)]
                dosya_satiri = [f"Proje dosyaları: {', '.join(yollar[:25])}", "Bağlantılarda bu yolları aynen kullan."] if yollar else []
                mesaj = "\n".join(([f"Proje hedefi: {hedef_p}"] if hedef_p else []) + dosya_satiri + [f"Görev: {talimat}"] + ([f"Bu metin {yol_} dosyasına yazılacak."] if duz else []))
                if sigmaz(mesaj, lim):
                    mesaj = "\n".join(([f"Proje hedefi: {hedef_p}"] if hedef_p else []) + [f"Görev: {talimat}"])
                if sigmaz(mesaj, lim):
                    mesaj = f"Görev: {talimat}"[:lim[0]]
        except Hata as e:
            return hatali(e)
        if ayar("acik", "1") != "1":
            return hata("bakimda", "Kaan şu an bakımda. Biraz sonra tekrar dene.", 403)
        calisanlar[pid] = simdi()
        gorev_durumu(pid, gid, "calisiyor", "")

        async def akis():
            bitti = False
            toplam = [0]

            def hata_ver(neden):
                gorev_durumu(pid, gid, "hata", f"Adım tamamlanamadı ({neden})")
                return olay("hata", {"gorev": gid, "neden": neden})
            try:
                s1: dict = {}
                async for b in model_akis(k, model, SISTEM if tur in ("yeni", "duzenle") and not duz else SISTEM_ADIM, mesaj, lim[2], s1, True):
                    yield b
                toplam[0] += s1.get("birim") or 0
                if s1.get("hata") is not None:
                    yield hata_ver(hata_nedeni(s1["hata"]))
                    return
                tam = s1.get("metin") or ""
                if not tam.strip():
                    yield hata_ver("bos")
                    return
                yol_a, yeni_a, icerik_a, taban_a = yol_, yeni, icerik, taban
                if tur not in ("yeni", "duzenle"):   # metin / yok: kod ya da belge çıktıysa dosya olur (yol çıkarılır), yoksa yalnız sonuç
                    kesik = s1.get("neden") == "uzunluk"
                    c = adim_cikar(tam, gr, proje_turu(pid, p_), dosya_listesi(pid))
                    if c is None or (kesik and c[2]):   # yarım kalmış kodu dosyaya yazma
                        if kesik and c is not None:
                            yield hata_ver("kesildi")
                            return
                        sonuc_ = ilk_cumle(tam) or "Adım tamamlandı"
                        gorev_durumu(pid, gid, "tamam", sonuc_)
                        yield olay("bitti", {"gorev": gid, "calisma": "tamam", "tur": tur, "cevap": tam, "sonuc": sonuc_, "token": toplam[0]})
                        bitti = True
                        return
                    yol_a, oneri = yol_denetle(c[0]), c[1]
                    with kilit:
                        d = db.execute("SELECT icerik, surum FROM dosya WHERE proje_id=? AND yol=?", (pid, yol_a)).fetchone()
                        db.execute("UPDATE gorev SET hedef_dosya=?, tur=? WHERE id=?", (yol_a, tur if not c[2] else ("yeni" if d is None else "duzenle"), gid))
                    yeni_a, icerik_a, taban_a = d is None, ("" if d is None else d["icerik"]), (None if d is None else d["surum"])
                    oneri_dosya = oneri
                else:
                    if s1.get("neden") == "uzunluk":
                        yield hata_ver("kesildi")
                        return
                    oneri_dosya = None
                oneri = oneri_dosya if oneri_dosya is not None else birlestir(kod_blogu(tam))
                kod, cikti_sigar = kod_dosyasi(yol_a), (lambda m, l: hak.tok.say(m) * 1.25 + 40 <= l[2])   # noqa: E731
                if oneri_dosya is None and efor >= 3 and kod and oneri.strip():   # öz-kontrol: tek tur, bütçeye sığmazsa atlanır
                    km = f"İstek: {talimat}\nDosya: {yol_a}\n```\n{oneri}\n```"
                    if not sigmaz(km, lim) and cikti_sigar(oneri, lim):
                        s2: dict = {}
                        async for b in model_akis(k, model, SISTEM_KONTROL, km, lim[2], s2, False):
                            yield b
                        toplam[0] += s2.get("birim") or 0
                        t2 = s2.get("metin") or ""
                        if s2.get("hata") is None and s2.get("neden") != "uzunluk" and "```" in t2 and kod_blogu(t2).strip():
                            oneri = kod_blogu(t2)
                elif oneri_dosya is None and efor >= 4 and not kod and oneri.strip() and model != "kaanq-1":   # en derin: KaanQ, Kaan'ın metnini biçimce gözden geçirir
                    lim_q = await sinirlar("kaanq-1")
                    km = f"```\n{oneri}\n```"
                    if not sigmaz(km, lim_q) and cikti_sigar(oneri, lim_q):
                        s2 = {}
                        async for b in model_akis(k, "kaanq-1", SISTEM_BICIM, km, lim_q[2], s2, False):
                            yield b
                        toplam[0] += s2.get("birim") or 0
                        t2 = s2.get("metin") or ""
                        if s2.get("hata") is None and s2.get("neden") != "uzunluk" and "```" in t2 and kod_blogu(t2).strip():
                            oneri = kod_blogu(t2)
                o = {"yol": yol_a, "yeni": yeni_a, "icerik": oneri, "taban": taban_a, "model": model, "fark": fark_say(icerik_a, oneri)}
                oneri_sakla(pid, gid, o)
                if not (yeni_a or izin_var(pid, yol_a)):   # yeni dosya kendiliğinden oluşur (sürümü kalır); var olan dosyayı değiştirmek izin ister
                    yield calisma_olayi(gid, o)   # izin kararı bekler; izin kartı yeniden `calistir` ya da `izin` ile sürer
                    bitti = True
                    return
                try:
                    r = oneri_isle(k["id"], pid, gid, "uygula")
                except Hata as e:
                    yield hata_ver(e.ek.get("neden") or e.kod)
                    return
                yield olay("bitti", {"gorev": gid, "calisma": "tamam", "tur": tur, "sonuc": r["gorev"]["sonuc"], "yol": r["yol"], "eylem": r["eylem"], "surum": r["surum"],
                                     "fark_ozeti": r["fark_ozeti"], "token": toplam[0]})
                bitti = True
            finally:
                calisanlar.pop(pid, None)
                if not bitti:   # istemci koptu ya da hata dışı çıkış: kilit kalmasın, görev yarım kalmasın
                    with kilit:
                        r = db.execute("SELECT calisma FROM gorev WHERE id=?", (gid,)).fetchone()
                    if r is not None and r["calisma"] == "calisiyor":
                        gorev_durumu(pid, gid, "bekliyor")
        return StreamingResponse(akis(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # ---- sıradaki görev ---------------------------------------------------------------------------------------------------------
    @app.post(P + "/projeler/{pid}/akis/sonraki")
    async def akis_sonraki(pid: str, istek: Request):
        async def f(k, istek, pid):
            @islem
            def yap():
                proje_bul(k["id"], pid)
                satirlar = db.execute("SELECT * FROM gorev WHERE proje_id=? ORDER BY sira, olusturuldu, id", (pid,)).fetchall()
                cocuk: dict = {}
                for r in satirlar:
                    cocuk.setdefault(r["ust_id"], []).append(r)
                bitmis = lambda r: r["calisma"] in ("tamam", "reddedildi") or r["durum"] == "bitti"   # noqa: E731
                sira, kap = [], []   # derinlik öncelikli (ön sıra); kap: alt görevi olan 'yok' kapları

                def gez(r):
                    sira.append(r)
                    if r["tur"] == "yok" and cocuk.get(r["id"]):
                        kap.append(r)
                    for c in cocuk.get(r["id"], []):
                        gez(c)
                for r in cocuk.get(None, []):
                    gez(r)
                tamam_kap = set()
                for r in reversed(kap):   # alt görevleri bitince kap da biter
                    if all(bitmis(c) or c["id"] in tamam_kap for c in cocuk[r["id"]]):
                        tamam_kap.add(r["id"])
                        if r["calisma"] != "tamam":
                            db.execute("UPDATE gorev SET calisma='tamam', durum='bitti', guncellendi=? WHERE id=?", (simdi(), r["id"]))
                kapsiz = [r for r in sira if r["id"] not in {x["id"] for x in kap}]
                kalan = [r for r in kapsiz if not bitmis(r)]
                return {"gorev": gorev_json(gorev_bul(pid, kalan[0]["id"])) if kalan else None, "kalan": len(kalan), "biten": len(kapsiz) - len(kalan), "toplam": len(kapsiz),
                        "mesgul": pid in calisanlar}
            return yap()
        return await sarmal(f)(istek, pid=pid)

    # ---- Meydan (satranç, bulmaca, kör karşılaştırma) ----
    import meydan
    meydan.kur(app, db=db, kilit=kilit, kisi=kisi, giris_gerekli=giris_gerekli, hata=hata, model_metin=model_metin)
