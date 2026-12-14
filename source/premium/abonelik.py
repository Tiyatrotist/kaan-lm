"""Abonelik deposu (SQLite). Kapının veritabanından ayrı dosyadır; ham jeton saklanmaz."""
import hashlib
import os
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import planlar

VARSAYILAN_YOL = "/srv/apps/kaan/runtime/premium/abonelik.sqlite3"
# Play grace period (odeme_sorunu) erişim verir; iptal yalnız bitise kadar.
ERISIM_VEREN = {"aktif", "odeme_sorunu", "iptal"}

URUNLER = {"kaan_baslangic_aylik": "baslangic", "kaan_arti_aylik": "arti", "test_baslangic": "baslangic",
           "test_arti": "arti", "test_premium": "arti", "kaan_premium_aylik": "arti"}


def _plan_adi(urun_id) -> str:
    """Bilinmeyen ürün kimliği güvenli tarafa (baslangic) düşer."""
    return URUNLER.get(urun_id, "baslangic")


_SEMA = """
CREATE TABLE IF NOT EXISTS abonelikler (
  kullanici_id TEXT NOT NULL, saglayici TEXT NOT NULL CHECK (saglayici IN ('play','test')),
  urun_id TEXT, satin_alma_jetonu_ozet TEXT NOT NULL, durum TEXT NOT NULL,
  bitis TEXT NOT NULL, onaylandi INTEGER NOT NULL DEFAULT 0, guncelleme TEXT NOT NULL,
  UNIQUE (kullanici_id, saglayici, satin_alma_jetonu_ozet));
CREATE TABLE IF NOT EXISTS olaylar (
  id INTEGER PRIMARY KEY AUTOINCREMENT, zaman TEXT NOT NULL, kullanici_id TEXT NOT NULL,
  saglayici TEXT NOT NULL, satin_alma_jetonu_ozet TEXT NOT NULL, durum TEXT NOT NULL, bitis TEXT NOT NULL);
"""


def zaman_coz(metin: str) -> datetime:
    """RFC 3339 / ISO-8601 metni UTC datetime yapar (Google nanosaniye verebilir)."""
    metin = re.sub(r"(\.\d{6})\d+", r"\1", metin.strip().replace("Z", "+00:00"))
    t = datetime.fromisoformat(metin)
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)


def _simdi() -> datetime:
    return datetime.now(timezone.utc)


def _baglan() -> sqlite3.Connection:
    yol = Path(os.environ.get("KAAN_PREMIUM_DB", VARSAYILAN_YOL))
    yol.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(yol)
    db.row_factory = sqlite3.Row
    db.executescript(_SEMA)
    return db


def _ozet(jeton: str) -> str:
    return hashlib.sha256(jeton.encode()).hexdigest()


def kaydet(kullanici_id, saglayici, urun_id, jeton, durum, bitis, onaylandi=False):
    """Upsert; her çağrı olaylar tablosuna da bir satır ekler."""
    if saglayici not in ("play", "test"):
        raise ValueError("saglayici 'play' ya da 'test' olmalı")
    bitis = zaman_coz(bitis).isoformat() if bitis else _simdi().isoformat()   # beklemede: Play bitiş vermez → erişim yok
    ozet, an = _ozet(jeton), _simdi().isoformat()
    with _baglan() as db:
        db.execute(
            "INSERT INTO abonelikler VALUES (?,?,?,?,?,?,?,?) "
            "ON CONFLICT (kullanici_id, saglayici, satin_alma_jetonu_ozet) DO UPDATE SET "
            "urun_id=excluded.urun_id, durum=excluded.durum, bitis=excluded.bitis, "
            "onaylandi=excluded.onaylandi, guncelleme=excluded.guncelleme",
            (str(kullanici_id), saglayici, urun_id, ozet, durum, bitis, int(bool(onaylandi)), an),
        )
        db.execute(
            "INSERT INTO olaylar (zaman, kullanici_id, saglayici, satin_alma_jetonu_ozet, durum, bitis) "
            "VALUES (?,?,?,?,?,?)",
            (an, str(kullanici_id), saglayici, ozet, durum, bitis),
        )


def _erisim_var(durum: str, bitis: str, simdi: datetime) -> bool:
    return durum in ERISIM_VEREN and zaman_coz(bitis) > simdi


def etkin_plan(kullanici_id, simdi=None) -> str:
    """Erişim veren aboneliklerin en yüksek seviyeli planı; yoksa ucretsiz."""
    simdi = simdi or _simdi()
    with _baglan() as db:
        satirlar = db.execute(
            "SELECT durum, bitis, urun_id FROM abonelikler WHERE kullanici_id=?", (str(kullanici_id),)
        ).fetchall()
    adlar = [_plan_adi(s["urun_id"]) for s in satirlar if _erisim_var(s["durum"], s["bitis"], simdi)]
    return max(adlar, key=lambda a: planlar.plan(a).seviye, default="ucretsiz")


def onay_bekleyenler(simdi=None) -> list:
    """Play'e acknowledge edilmesi gereken (onaylandi=0) erişim veren kayıtlar."""
    simdi = simdi or _simdi()
    with _baglan() as db:
        satirlar = db.execute(
            "SELECT * FROM abonelikler WHERE onaylandi=0 AND saglayici='play'"
        ).fetchall()
    return [dict(s) for s in satirlar if _erisim_var(s["durum"], s["bitis"], simdi)]


def test_satin_al(kullanici_id, plan="arti", gun=30):
    """Gerçek para olmadan test aboneliği; yalnız KAAN_PREMIUM_TEST=1 ile."""
    if os.environ.get("KAAN_PREMIUM_TEST") != "1":
        raise PermissionError("test modu kapalı (KAAN_PREMIUM_TEST=1 gerekir)")
    if plan not in ("baslangic", "arti"):
        raise ValueError("plan 'baslangic' ya da 'arti' olmalı")
    bitis = (_simdi() + timedelta(days=gun)).isoformat()
    kaydet(kullanici_id, "test", f"test_{plan}", f"test-{kullanici_id}-{plan}", "aktif", bitis, True)


def ozet(kullanici_id, simdi=None) -> dict:
    """Kapı/arayüz için: {plan, gorunen_ad, urun_id, durum, bitis, saglayici}.
    Erişim veren kayıtlardan en yüksek seviyeli, eşitlikte en geç bitişli; yoksa son kayıt."""
    simdi = simdi or _simdi()
    with _baglan() as db:
        satirlar = [dict(s) for s in db.execute(
            "SELECT durum, bitis, saglayici, urun_id FROM abonelikler WHERE kullanici_id=? ORDER BY guncelleme DESC",
            (str(kullanici_id),)).fetchall()]
    etkin = [s for s in satirlar if _erisim_var(s["durum"], s["bitis"], simdi)]
    s = (max(etkin, key=lambda x: (planlar.plan(_plan_adi(x["urun_id"])).seviye, zaman_coz(x["bitis"])))
         if etkin else (satirlar[0] if satirlar else None))
    ad = _plan_adi(s["urun_id"]) if etkin else "ucretsiz"
    return {"plan": ad, "gorunen_ad": planlar.plan(ad).gorunen_ad, "urun_id": s and s["urun_id"],
            "durum": s and s["durum"], "bitis": s and s["bitis"], "saglayici": s and s["saglayici"]}
