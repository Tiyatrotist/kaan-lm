"""Kullanıcı adı (2026-11-15, kullanıcı isteği: "bütün kullanıcılara kullanıcı adı"): her hesabın tek, benzersiz @adı.
Kurallar: 3–20 karakter; küçük harf (Türkçe harfler dahil), rakam, alt çizgi ve nokta; harfle başlar, nokta/alt çizgiyle bitmez,
iki nokta yan yana olmaz. Büyük harfle yazılan Türkçe kurallarına göre küçültülür (I→ı, İ→i). Ayrılmış ve kaba adlar alınamaz.
Değiştirme: ilk seçim serbest, sonra 7 günde bir. Eski adlar 30 gün kimseye verilmez (karışıklık ve taklit olmasın).
Uçlar (nginx /v1/oturum/ → kapı): GET /v1/oturum/kullanici-adi?ad=… (uygun mu), POST /v1/oturum/kullanici-adi {ad}.
Deneme: python -I kullanici_adi.py"""
from __future__ import annotations

import re
import time

from fastapi import FastAPI, Request

DESEN = re.compile(r"^[a-zçğıöşü](?:[a-z0-9çğıöşü_]|\.(?!\.)){1,18}[a-z0-9çğıöşü]$")
DEGISIM_ARALIGI = 7 * 86400
ESKI_AD_KORUMA = 30 * 86400

AYRILMIS = {
    "kaan", "alfabe", "ceren", "bilge", "admin", "yonetici", "yönetici", "yonetim", "yönetim", "destek", "yardim", "yardım",
    "sistem", "resmi", "resmî", "ekip", "kaanekibi", "kaan_ekibi", "alfabeekibi", "moderator", "moderatör", "root", "test",
    "kullanici", "kullanıcı", "anonim", "bilinmeyen", "null", "undefined", "iletisim", "iletişim", "guvenlik", "güvenlik",
    "tiyatrotist", "kurucu", "buğra", "bugradere", "buğradere",
}
# Kaba söz kökleri (adın içinde geçmesi yeter). shortcut: kısa, elle yazılmış liste; kötüye kullanım görülürse yönetici paneline bildirim ekle.
# ("oç", "seks" gibi kökler YOK: koç, seksen gibi masum adları yakalıyordu.)
KABA = ("amk", "amına", "amina", "orospu", "sikiş", "sikis", "sikik", "siktir", "yarrak", "götveren", "gotveren",
        "pezevenk", "kahpe", "ibne", "kaltak", "piç", "gavat", "fuck", "shit", "bitch", "porn")


def kucult(ad: str) -> str:
    """Türkçe küçültme + baştaki @ ve boşlukların atılması."""
    return str(ad or "").strip().lstrip("@").replace("I", "ı").replace("İ", "i").lower()


def neden_uygun_degil(ad: str) -> str | None:
    """Biçim/ad denetimi (veritabanına bakmaz). Uygunsa None, değilse kullanıcıya gösterilecek kısa neden."""
    if len(ad) < 3:
        return "En az 3 karakter olmalı."
    if len(ad) > 20:
        return "En fazla 20 karakter olabilir."
    if not re.fullmatch(r"[a-z0-9çğıöşü_.]+", ad):
        return "Yalnız harf, rakam, alt çizgi ( _ ) ve nokta kullanabilirsin."
    if not DESEN.match(ad):
        if not ad[0].isalpha():
            return "Harfle başlamalı."
        if ad[-1] in "._":
            return "Nokta ya da alt çizgiyle bitemez."
        return "İki nokta yan yana olamaz."
    if ad in AYRILMIS or ad.replace(".", "").replace("_", "") in AYRILMIS:
        return "Bu ad ayrılmış, başka bir ad seç."
    duz = ad.replace(".", "").replace("_", "")
    if any(k in duz for k in KABA):
        return "Bu ad kullanılamaz, başka bir ad seç."
    return None


def kur(app: FastAPI, *, vt, vt_kilidi, oturumdaki_kullanici, hata) -> None:
    sutun = {r["name"] for r in vt.execute("PRAGMA table_info(kullanicilar)")}
    if "kullanici_adi" not in sutun:
        vt.execute("ALTER TABLE kullanicilar ADD COLUMN kullanici_adi TEXT")
        vt.execute("ALTER TABLE kullanicilar ADD COLUMN kullanici_adi_zaman INTEGER")
    vt.execute("CREATE UNIQUE INDEX IF NOT EXISTS kullanici_adi_tek ON kullanicilar(kullanici_adi) WHERE kullanici_adi IS NOT NULL")
    vt.execute("CREATE TABLE IF NOT EXISTS eski_kullanici_adlari (ad TEXT PRIMARY KEY, kullanici_id TEXT NOT NULL, birakildi INTEGER NOT NULL)")

    def alinmis_mi(ad: str, kid: str) -> bool:
        if vt.execute("SELECT 1 FROM kullanicilar WHERE kullanici_adi=? AND id<>?", (ad, kid)).fetchone():
            return True
        r = vt.execute("SELECT kullanici_id, birakildi FROM eski_kullanici_adlari WHERE ad=?", (ad,)).fetchone()
        return bool(r and r["kullanici_id"] != kid and r["birakildi"] > time.time() - ESKI_AD_KORUMA)

    @app.get("/v1/oturum/kullanici-adi")
    def uygun_mu(istek: Request, ad: str = ""):
        with vt_kilidi:
            k = oturumdaki_kullanici(istek)
            if k is None:
                return hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
            ad = kucult(ad)[:40]
            neden = neden_uygun_degil(ad)
            if neden is None and ad != k["kullanici_adi"] and alinmis_mi(ad, k["id"]):
                neden = "Bu ad alınmış."
        return {"ad": ad, "uygun": neden is None, "neden": neden}

    @app.post("/v1/oturum/kullanici-adi")
    async def kaydet(istek: Request):
        try:
            g = await istek.json()
        except ValueError:
            g = {}
        ad = kucult(g.get("ad") if isinstance(g, dict) else "")[:40]
        with vt_kilidi:
            k = oturumdaki_kullanici(istek)
            if k is None:
                return hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
            if ad == k["kullanici_adi"]:
                return {"kullanici_adi": ad}
            neden = neden_uygun_degil(ad)
            if neden:
                return hata("gecersiz_kullanici_adi", neden, 422)
            simdi = int(time.time())
            if k["kullanici_adi"] and (k["kullanici_adi_zaman"] or 0) > simdi - DEGISIM_ARALIGI:
                kalan = -(-((k["kullanici_adi_zaman"] or 0) + DEGISIM_ARALIGI - simdi) // 86400)
                return hata("cok_erken", f"Kullanıcı adını 7 günde bir değiştirebilirsin. {kalan} gün sonra yeniden dene.", 429)
            if alinmis_mi(ad, k["id"]):
                return hata("alinmis", "Bu ad alınmış.", 409)
            if k["kullanici_adi"]:
                vt.execute("INSERT INTO eski_kullanici_adlari VALUES (?, ?, ?) ON CONFLICT(ad) DO UPDATE SET "
                           "kullanici_id=excluded.kullanici_id, birakildi=excluded.birakildi", (k["kullanici_adi"], k["id"], simdi))
            vt.execute("DELETE FROM eski_kullanici_adlari WHERE ad=? AND kullanici_id=?", (ad, k["id"]))  # kendi eski adına dönebilir
            vt.execute("UPDATE kullanicilar SET kullanici_adi=?, kullanici_adi_zaman=? WHERE id=?", (ad, simdi, k["id"]))
        return {"kullanici_adi": ad}


if __name__ == "__main__":
    def kontrol(ad, beklenen):
        n = neden_uygun_degil(kucult(ad))
        assert (n is None) == beklenen, (ad, n)
    for a in ("gülşen", "Ayşe.Yılmaz", "IŞIK_42", "@kaan_sever", "ali", "ömer.faruk", "koç.seksen"):
        kontrol(a, True)
    for a in ("ab", "1ali", "ali.", "ali_", "a..b", "ali veli", "ali-veli", "kaan", "Admin", "k.a.a.n", "x" * 21, "siktirgit", "emoji😀"):
        kontrol(a, False)
    assert kucult("IŞIK") == "ışık" and kucult(" @İpek ") == "ipek"
    print("kullanici_adi: 20/20 denetim geçti")
