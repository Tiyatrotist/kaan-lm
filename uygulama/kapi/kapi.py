"""Kaan kapısı (beta): davetle giriş, oturum ve kullanım limiti. API'nin ÖNÜNDE durur; API koduna dokunmaz.

Akış:  Tarayıcı ─► nginx :8751 ─► POST /v1/sohbet: kapı :8754 (hak.py: oturum + kullanım limiti, akışı iletir) ─► Kaan API :8750
                              └─► diğer /v1/ okumaları: (auth_request /_kapi → 204) ─► Kaan API :8750
Uç noktalar:
  GET  /dogrula              (yalnızca nginx; iç) okumalar için; artık sayım yapmaz (sohbet hak.py'de)
  POST /v1/sohbet            hak.py: kullanım limiti (5 saatlik pencere + 7 günlük tavan; dolunca 403 kota_doldu {yenilenme, tur, plan}) + API'ye
                             vekil (içerik saklanmaz). İsteğe bağlı alanlar: model ("kaan" = Kaan 0.4, varsayılan, kapalıysa 0.3.3'e düşer |
                             "kaan-0.3.3" | "kaanq-1"; bilinmeyen = kaan; "model" API'ye iletilmez) ve efor (1-4; geçerliyse ve istemci
                             en_fazla_token göndermediyse kapı en_fazla_token koymaz, yalnız kullanım azsa kısaltır → X-Kapi-Kirpildi: 1)
  POST /v1/oturum/davet      {kod}  → oturum çerezi (180 gün, her kullanımda yenilenir). Tek kişilik kod hesabın ANAHTARIDIR:
                             aynı kodla en çok CIHAZ_SINIRI cihazda oturum açılır; fazlasında en eski cihazın oturumu kapanır.
  GET  /v1/oturum/cihazlar   oturum açık cihazlar (tarayıcı · işletim sistemi, son kullanım); DELETE /v1/oturum/cihaz/{id}
  POST /v1/oturum/cikis      oturumu kapatır
  POST /v1/oturum/eposta|google|sifre   hesapla giriş (kimlik.py; Firebase Authentication)
  GET  /v1/ben               {kullanici{id,ad,durum,rol}, riza, paylasim_sayisi, token_* (eski, pencereye eşli), kullanim{pencere,hafta}} ya da 401
  GET  /v1/abonelik/durum    {plan, gorunen_ad, urun_id, durum, bitis, saglayici, ozellikler[] (pencere_sinir, hafta_sinir ...), planlar[], odeme_acik, test_modu} (premium_kapi.py)
  GET  /v1/abonelik/modeller {plan, modeller[{kimlik,ad,aciklama,acik,carpan}], efor{varsayilan,en_fazla,duraklar[],plan_sinirlari[]}, kullanim{pencere,hafta}}; giriş gerekli
  GET  /v1/abonelik/durum-endeksi   Dürüm Endeksi menüsü ({durum: hazir|bekleniyor}); oturum gerekmez
  POST /v1/abonelik/dogrula | /bildirim   şimdilik 503 odeme_kapali
  POST /v1/abonelik/test-satin-al   {plan: baslangic|arti (varsayılan arti)}; yalnız yönetici + KAAN_PREMIUM_TEST=1
  + geri bildirim uç noktaları: geri_bildirim.py (rıza, paylaşım, yönetici paneli)
  + beta başvurusu: basvuru.py (form, e-posta doğrulaması, yönetici onayı, davet postası)
Gizlilik: sohbet içeriği yalnızca cevap üretilirken bellekte geçer (token saymak ve API'ye iletmek için); saklanmaz, günlüğe yazılmaz. Tutulanlar: kullanıcı kimliği (rastgele),
  isteğe bağlı ad/not, davet ve oturum jetonlarının SHA-256 özetleri, günlük mesaj sayacı, kullanım olayları (zaman, model, birim; metin yok), rıza ve rol.
  Kullanıcı RIZA VERİRSE paylaştığı soru-cevap çiftleri ayrı dosyada (geri_bildirim.sqlite3) tutulur.
Çalıştırma: runtime/venv/bin/python -I products/kapi/kapi.py   (servis: kaan-kapi.service, 127.0.0.1:8754)
Yönetim:    runtime/venv/bin/python -I products/kapi/kapi_yonet.py --help
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import sys

import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

sys.path.insert(0, str(Path(__file__).parent))   # -I ile çalışınca betik klasörü yolda olmaz
import basvuru  # noqa: E402
import geri_bildirim  # noqa: E402
import hak  # noqa: E402
import kimlik  # noqa: E402
import kullanici_adi  # noqa: E402
import kopru  # noqa: E402
import premium_kapi  # noqa: E402
import studio  # noqa: E402
import yas  # noqa: E402
import yonetim  # noqa: E402

VT_YOLU = Path(os.environ.get("KAAN_KAPI_VT", "<kok>/runtime/beta/kapi.sqlite3"))
HOST = "127.0.0.1"
PORT = int(os.environ.get("KAAN_KAPI_PORT", "8754"))
CEREZ = "kaan_oturum"
OTURUM_GUN = 180
CIHAZ_SINIRI = 3
YENILEME_SN = 86400          # oturum en çok günde bir kez uzatılır (yazma yükü az)
SAAT_DILIMI = ZoneInfo("Europe/Istanbul")

SEMA = """
CREATE TABLE IF NOT EXISTS ayarlar   (anahtar TEXT PRIMARY KEY, deger TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS kullanicilar (
  id TEXT PRIMARY KEY, ad TEXT, olusturma INTEGER NOT NULL, son_gorulme INTEGER,
  kota_gunluk INTEGER, durum TEXT NOT NULL DEFAULT 'etkin');
CREATE TABLE IF NOT EXISTS davetler (
  kod_ozet TEXT PRIMARY KEY, notu TEXT, kalan INTEGER NOT NULL DEFAULT 1, kota_gunluk INTEGER,
  olusturma INTEGER NOT NULL, son_kullanim INTEGER);
CREATE TABLE IF NOT EXISTS oturumlar (
  jeton_ozet TEXT PRIMARY KEY, kullanici_id TEXT NOT NULL REFERENCES kullanicilar(id) ON DELETE CASCADE,
  olusturma INTEGER NOT NULL, bitis INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS kullanim (
  kullanici_id TEXT NOT NULL REFERENCES kullanicilar(id) ON DELETE CASCADE, gun TEXT NOT NULL,
  mesaj INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (kullanici_id, gun));
INSERT OR IGNORE INTO ayarlar VALUES ('acik', '1'), ('varsayilan_kota', '20');
"""

ozet = lambda metin: hashlib.sha256(metin.encode("utf-8")).hexdigest()  # noqa: E731
kod_ozeti = lambda kod: ozet("davet:" + "".join(ch for ch in kod.upper() if ch.isalnum()))  # noqa: E731


def baglan() -> sqlite3.Connection:
    VT_YOLU.parent.mkdir(parents=True, exist_ok=True)
    vt = sqlite3.connect(VT_YOLU, check_same_thread=False, isolation_level=None)
    vt.row_factory = sqlite3.Row
    vt.execute("PRAGMA journal_mode=WAL")
    vt.execute("PRAGMA foreign_keys=ON")
    vt.executescript(SEMA)
    os.chmod(VT_YOLU, 0o600)
    gocler(vt)
    return vt


def sutunlar(vt, tablo):
    return {r["name"] for r in vt.execute(f"PRAGMA table_info({tablo})")}


def gocler(vt) -> None:
    """Kod = hesap anahtarı (2026-10-18): kullanıcıya giriş kodunun özeti, oturuma cihaz etiketi ve son kullanım."""
    if "giris_ozet" not in sutunlar(vt, "kullanicilar"):
        vt.execute("ALTER TABLE kullanicilar ADD COLUMN giris_ozet TEXT")
        # Eski hesaplar: kodun adıyla tek bir hesap eşleşiyorsa (aynı anda açılmışsa) kod o hesabın anahtarı olur;
        # kalan kullanım hakkı kapanır (aynı kod artık yeni hesap açmaz, o hesaba yeni cihaz ekler).
        # Grup kodu (birden çok kişi kullanmış) bağlanmaz: kodun ömründe o adla tek hesap açılmış olmalı.
        for d in vt.execute("SELECT kod_ozet, notu, olusturma, son_kullanim FROM davetler WHERE son_kullanim IS NOT NULL").fetchall():
            adaylar = vt.execute("SELECT id, olusturma FROM kullanicilar WHERE ad IS ? AND olusturma BETWEEN ? AND ? AND giris_ozet IS NULL",
                                 (d["notu"], d["olusturma"], d["son_kullanim"])).fetchall()
            if len(adaylar) == 1 and adaylar[0]["olusturma"] == d["son_kullanim"]:
                vt.execute("UPDATE kullanicilar SET giris_ozet=? WHERE id=?", (d["kod_ozet"], adaylar[0]["id"]))
                vt.execute("UPDATE davetler SET kalan=0 WHERE kod_ozet=?", (d["kod_ozet"],))
    vt.execute("CREATE INDEX IF NOT EXISTS kullanici_giris ON kullanicilar(giris_ozet)")
    # Kodun İLK kullanım sayısı: yalnızca tek kişilik kodlar hesabın anahtarı olur (grup kodu kimseye bağlanmaz)
    if "ilk_kalan" not in sutunlar(vt, "davetler"):
        vt.execute("ALTER TABLE davetler ADD COLUMN ilk_kalan INTEGER")
        vt.execute("UPDATE davetler SET ilk_kalan=kalan WHERE son_kullanim IS NULL")
    vt.execute("CREATE TRIGGER IF NOT EXISTS davet_ilk_kalan AFTER INSERT ON davetler WHEN NEW.ilk_kalan IS NULL "
               "BEGIN UPDATE davetler SET ilk_kalan=NEW.kalan WHERE kod_ozet=NEW.kod_ozet; END")
    if "cihaz" not in sutunlar(vt, "oturumlar"):
        vt.execute("ALTER TABLE oturumlar ADD COLUMN cihaz TEXT")
        vt.execute("ALTER TABLE oturumlar ADD COLUMN son_kullanim INTEGER")
        vt.execute("UPDATE oturumlar SET son_kullanim=olusturma")


def cihaz_adi(ua: str) -> str:
    """Tarayıcı · işletim sistemi (kaba etiket; tam User-Agent saklanmaz)."""
    ua = ua or ""
    tarayici = next((ad for anahtar, ad in (("Edg/", "Edge"), ("OPR/", "Opera"), ("SamsungBrowser", "Samsung Internet"),
                     ("Firefox/", "Firefox"), ("Chrome/", "Chrome"), ("Safari/", "Safari")) if anahtar in ua), "Tarayıcı")
    sistem = next((ad for anahtar, ad in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Windows", "Windows"),
                   ("Mac OS X", "macOS"), ("CrOS", "ChromeOS"), ("Linux", "Linux")) if anahtar in ua), "")
    return f"{tarayici} · {sistem}" if sistem else tarayici


vt = baglan()
vt_kilidi = threading.Lock()


def ayar(anahtar: str, varsayilan: str = "") -> str:
    r = vt.execute("SELECT deger FROM ayarlar WHERE anahtar=?", (anahtar,)).fetchone()
    return r["deger"] if r else varsayilan


def bugun() -> str:
    return datetime.now(SAAT_DILIMI).strftime("%Y-%m-%d")


def yenilenme() -> str:
    """Kotanın yenileneceği an (İstanbul gece yarısı), ISO biçimde."""
    simdi = datetime.now(SAAT_DILIMI)
    yarin = (simdi + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return yarin.isoformat(timespec="seconds")


def oturumdaki_kullanici(istek: Request):
    jeton = istek.cookies.get(CEREZ)
    if not jeton or len(jeton) > 200:
        return None
    r = vt.execute(
        "SELECT k.* FROM oturumlar o JOIN kullanicilar k ON k.id=o.kullanici_id WHERE o.jeton_ozet=? AND o.bitis>?",
        (ozet(jeton), int(time.time()))).fetchone()
    return r


def hata(kod: str, mesaj: str, durum: int, **ek) -> JSONResponse:
    return JSONResponse({"hata": {"kod": kod, "mesaj": mesaj, **ek}}, status_code=durum)


app = FastAPI(title="Kaan kapısı", docs_url=None, redoc_url=None, openapi_url=None)
geri_bildirim.kur(app, oturumdaki_kullanici=oturumdaki_kullanici, vt=vt, vt_kilidi=vt_kilidi, hata=hata)
_hak = hak.kur(app, vt=vt, vt_kilidi=vt_kilidi, oturumdaki_kullanici=oturumdaki_kullanici, ayar=ayar, bugun=bugun,
                      yenilenme=yenilenme, hata=hata)
hak_bilgisi = _hak["hak_bilgisi"]
yonetim.kur(app, vt=vt, vt_kilidi=vt_kilidi, oturumdaki_kullanici=oturumdaki_kullanici, ayar=ayar, bugun=bugun,
            hak_bilgisi=hak_bilgisi, kod_ozeti=kod_ozeti, hata=hata)
yas.kur(app, vt=vt, vt_kilidi=vt_kilidi, oturumdaki_kullanici=oturumdaki_kullanici, hata=hata, bugun=bugun)
basvuru.kur(app, vt=vt, vt_kilidi=vt_kilidi, oturumdaki_kullanici=oturumdaki_kullanici, bugun=bugun, kod_ozeti=kod_ozeti, hata=hata)
kullanici_adi.kur(app, vt=vt, vt_kilidi=vt_kilidi, oturumdaki_kullanici=oturumdaki_kullanici, hata=hata)
kopru.kur(app, vt=vt, vt_kilidi=vt_kilidi, oturumdaki_kullanici=oturumdaki_kullanici, hata=hata)
premium_kapi.kur(app, vt_kilidi=vt_kilidi, oturumdaki_kullanici=oturumdaki_kullanici, bugun=bugun, hata=hata, kullanim=_hak["kullanim"])
studio.kur(app, vt=vt, vt_kilidi=vt_kilidi, oturumdaki_kullanici=oturumdaki_kullanici, hata=hata, plan_adi=premium_kapi.plan_adi, ayar=ayar,
           kota_kontrol=_hak["kota_kontrol"], harca=_hak["harca"])


@app.get("/dogrula")
def dogrula(istek: Request):
    """nginx auth_request (okumalar: sağlık/model). Sohbet artık doğrudan kapıdan geçer (hak.py); burada sayım yok."""
    return Response(status_code=204)


def oturum_ac(kid: str, istek: Request) -> tuple[str, bool]:
    """Yeni oturum; cihaz sınırı aşılırsa en uzun süredir kullanılmayan cihazın oturumu kapanır. (jeton, çıkarıldı_mı)"""
    simdi = int(time.time())
    vt.execute("DELETE FROM oturumlar WHERE bitis<=?", (simdi,))
    acik = vt.execute("SELECT jeton_ozet FROM oturumlar WHERE kullanici_id=? ORDER BY COALESCE(son_kullanim, olusturma)", (kid,)).fetchall()
    cikarildi = False
    while len(acik) >= CIHAZ_SINIRI:
        vt.execute("DELETE FROM oturumlar WHERE jeton_ozet=?", (acik.pop(0)["jeton_ozet"],))
        cikarildi = True
    jeton = secrets.token_urlsafe(32)
    vt.execute("INSERT INTO oturumlar (jeton_ozet, kullanici_id, olusturma, bitis, cihaz, son_kullanim) VALUES (?, ?, ?, ?, ?, ?)",
               (ozet(jeton), kid, simdi, simdi + OTURUM_GUN * 86400, cihaz_adi(istek.headers.get("user-agent", ""))[:60], simdi))
    return jeton, cikarildi


def cerez_yaz(yanit, jeton: str) -> None:
    yanit.set_cookie(CEREZ, jeton, max_age=OTURUM_GUN * 86400, httponly=True, secure=True, samesite="lax", path="/")


@app.post("/v1/oturum/davet")
async def davetle_gir(istek: Request):
    try:
        govde = await istek.json()
        kod = str(govde.get("kod", "")).strip()
    except (ValueError, json.JSONDecodeError, AttributeError):
        kod = ""
    if not (4 <= len(kod) <= 64):
        return hata("gecersiz_istek", "Davet kodunu yazın.", 422)
    with vt_kilidi:
        kozet = kod_ozeti(kod)
        k = vt.execute("SELECT * FROM kullanicilar WHERE giris_ozet=?", (kozet,)).fetchone()
        if k is not None:                                   # kod bir hesabın anahtarı: o hesaba yeni cihaz
            if k["durum"] != "etkin":
                return hata("hesap_askida", "Hesabın askıya alındı. İletişim: iletisim@example.com", 403)
            kid = k["id"]
        else:
            d = vt.execute("SELECT * FROM davetler WHERE kod_ozet=?", (kozet,)).fetchone()
            if d is None or d["kalan"] <= 0:
                return hata("davet_gecersiz", "Bu davet kodu geçersiz ya da kullanılmış.", 403)
            simdi = int(time.time())
            kid = "k_" + secrets.token_hex(8)
            kisisel = d["ilk_kalan"] == 1                     # tek kişilik kod → hesabın anahtarı olur
            vt.execute("INSERT INTO kullanicilar (id, ad, olusturma, son_gorulme, token_gunluk, rol, giris_ozet) VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (kid, d["notu"], simdi, simdi, d["token_gunluk"], d["rol"] or "kullanici", kozet if kisisel else None))
            vt.execute("UPDATE davetler SET kalan=kalan-1, son_kullanim=? WHERE kod_ozet=?", (simdi, d["kod_ozet"]))
        jeton, cikarildi = oturum_ac(kid, istek)
        k = vt.execute("SELECT * FROM kullanicilar WHERE id=?", (kid,)).fetchone()
        yanit = JSONResponse({"kullanici": {"id": kid, "ad": k["ad"]}, "cihaz_cikarildi": cikarildi, **hak_bilgisi(k)})
    cerez_yaz(yanit, jeton)
    return yanit


# Hesapla giriş (e-posta/şifre, Google — Firebase Authentication; kimlik.py)
kimlik.kur(app, vt=vt, vt_kilidi=vt_kilidi, oturumdaki_kullanici=oturumdaki_kullanici, oturum_ac=oturum_ac, cerez_yaz=cerez_yaz,
           hak_bilgisi=hak_bilgisi, ayar=ayar, hata=hata, cerez_adi=CEREZ, bugun=bugun)


@app.get("/v1/oturum/cihazlar")
def cihazlar(istek: Request):
    jeton = istek.cookies.get(CEREZ) or ""
    with vt_kilidi:
        k = oturumdaki_kullanici(istek)
        if k is None:
            return hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
        bu = ozet(jeton)
        satirlar = vt.execute("SELECT jeton_ozet, cihaz, olusturma, son_kullanim FROM oturumlar WHERE kullanici_id=? AND bitis>? "
                              "ORDER BY COALESCE(son_kullanim, olusturma) DESC", (k["id"], int(time.time()))).fetchall()
    return {"sinir": CIHAZ_SINIRI, "kodla_giris": k["giris_ozet"] is not None,
            "cihazlar": [{"id": r["jeton_ozet"][:16], "cihaz": r["cihaz"] or "Bilinmeyen cihaz", "olusturma": r["olusturma"],
                          "son_kullanim": r["son_kullanim"] or r["olusturma"], "bu_cihaz": r["jeton_ozet"] == bu} for r in satirlar]}


@app.delete("/v1/oturum/cihaz/{cid}")
def cihaz_cikar(cid: str, istek: Request):
    if not (8 <= len(cid) <= 16) or not all(c in "0123456789abcdef" for c in cid):
        return hata("gecersiz_istek", "Cihaz bulunamadı.", 422)
    with vt_kilidi:
        k = oturumdaki_kullanici(istek)
        if k is None:
            return hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
        n = vt.execute("DELETE FROM oturumlar WHERE kullanici_id=? AND substr(jeton_ozet,1,?)=?", (k["id"], len(cid), cid)).rowcount
    return {"silindi": bool(n)}


@app.post("/v1/oturum/cikis")
def cikis(istek: Request):
    jeton = istek.cookies.get(CEREZ)
    if jeton:
        with vt_kilidi:
            vt.execute("DELETE FROM oturumlar WHERE jeton_ozet=?", (ozet(jeton),))
    yanit = JSONResponse({"tamam": True})
    yanit.delete_cookie(CEREZ, path="/")
    return yanit


@app.get("/v1/ben")
def ben(istek: Request):
    with vt_kilidi:
        k = oturumdaki_kullanici(istek)
        if k is None:
            return hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
        jeton = istek.cookies.get(CEREZ) or ""
        simdi = int(time.time())
        o = vt.execute("SELECT bitis FROM oturumlar WHERE jeton_ozet=?", (ozet(jeton),)).fetchone()
        uzat = o is not None and o["bitis"] - simdi < OTURUM_GUN * 86400 - YENILEME_SN
        if uzat:                                            # kayan süre: kullanıldıkça 180 gün yeniden başlar
            vt.execute("UPDATE oturumlar SET bitis=?, son_kullanim=? WHERE jeton_ozet=?", (simdi + OTURUM_GUN * 86400, simdi, ozet(jeton)))
        bilgi = {"kullanici": {"id": k["id"], "ad": k["ad"], "kullanici_adi": k["kullanici_adi"], "durum": k["durum"], "rol": k["rol"]},
                 "beta_acik": ayar("acik", "1") == "1",
                 "riza": geri_bildirim.riza_durumu(k),
                 "yas": yas.durum(k),
                 "giris": {"tur": k["giris_turu"]},   # None = yalnız davet koduyla (hesap bağlanmamış)
                 **hak_bilgisi(k)}
    bilgi["paylasim_sayisi"] = geri_bildirim.paylasim_sayisi(k["id"])
    if not uzat:
        return bilgi
    yanit = JSONResponse(bilgi)
    cerez_yaz(yanit, jeton)
    return yanit


if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning", access_log=False)
