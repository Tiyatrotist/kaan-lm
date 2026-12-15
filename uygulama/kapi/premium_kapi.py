"""Premium abonelik uç noktaları (çekirdek: source/premium). Ödeme henüz kapalı: yalnız durum, endeks ve test modu çalışır.
Uç noktalar: bkz. kapi.py başındaki liste. Ham satın alma jetonu ya da özeti hiçbir cevapta yer almaz."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from fastapi import FastAPI, Request

CEKIRDEK_KAYNAK = Path("<kok>/source")
if str(CEKIRDEK_KAYNAK) not in sys.path:
    sys.path.append(str(CEKIRDEK_KAYNAK))   # append: kapı modüllerinin önüne geçmesin
from premium import abonelik, durum_endeksi, planlar  # noqa: E402

# Play ürün kimlikleri çekirdekteki URUNLER'den: yalnız kaan_<plan>_aylik biçimindekiler (eski kaan_premium_aylik görünmez)
PLAY_URUN = {ad: f"kaan_{ad}_aylik" for ad in ("baslangic", "arti") if f"kaan_{ad}_aylik" in abonelik.URUNLER}
BEKLENIYOR = {"durum": "bekleniyor",
              "mesaj": "İlk ölçüm bekleniyor: en az 5 dükkânın menü fiyatı toplanınca fiyat burada görünecek."}


def plan_adi(kullanici_id) -> str:
    """Etkin plan adı; abonelik deposu okunamazsa ücretsiz (sohbet asla çökmesin)."""
    try:
        return abonelik.etkin_plan(kullanici_id)
    except Exception:  # noqa: BLE001
        return "ucretsiz"


def test_modu() -> bool:
    return os.environ.get("KAAN_PREMIUM_TEST") == "1"


def kur(app: FastAPI, *, vt_kilidi, oturumdaki_kullanici, bugun, hata, kullanim) -> None:
    def fiyatlar() -> dict:
        """Ücretli planların güncel fiyatı; endeks okunamaz ya da hesaplanamazsa boş (fiyat_tl null)."""
        try:
            veri = json.loads(Path(durum_endeksi.VERI_YOLU).read_text(encoding="utf-8"))
            return {ad: p["guncel_fiyat"] for ad, p in durum_endeksi.menu(veri, bugun()[:7])["planlar"].items()}
        except (ValueError, OSError, KeyError, TypeError):
            return {}

    def durum_cevabi(kid) -> dict:
        fiyat = fiyatlar()
        try:
            o = abonelik.ozet(kid)
        except Exception:  # noqa: BLE001 — depo okunamazsa ücretsiz (hak.py ile aynı davranış)
            o = {"plan": "ucretsiz", "gorunen_ad": "Ücretsiz", "urun_id": None, "durum": None, "bitis": None, "saglayici": None}
        return {"plan": o["plan"], "gorunen_ad": o["gorunen_ad"], "urun_id": PLAY_URUN.get(o["plan"]) if o["urun_id"] == "kaan_premium_aylik" else o["urun_id"], "durum": o["durum"],
                "bitis": o["bitis"], "saglayici": o["saglayici"], "ozellikler": planlar.ozellikler(o["plan"]),
                "planlar": [{"ad": ad, "gorunen_ad": planlar.plan(ad).gorunen_ad, "seviye": planlar.plan(ad).seviye,
                             "urun_id": PLAY_URUN.get(ad), "fiyat_tl": 0 if ad == "ucretsiz" else fiyat.get(ad), "ozellikler": planlar.ozellikler(ad)}
                            for ad in ("ucretsiz", "baslangic", "arti")],
                "odeme_acik": False, "test_modu": test_modu()}

    def oturum(istek: Request):
        with vt_kilidi:
            return oturumdaki_kullanici(istek)

    @app.get("/v1/abonelik/durum")
    def durum(istek: Request):
        k = oturum(istek)
        if k is None:
            return hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
        return durum_cevabi(k["id"])

    @app.get("/v1/abonelik/durum-endeksi")
    def endeks():
        try:
            veri = json.loads(Path(durum_endeksi.VERI_YOLU).read_text(encoding="utf-8"))
            return {"durum": "hazir", **durum_endeksi.menu(veri, bugun()[:7])}
        except (ValueError, OSError, KeyError, TypeError):
            return BEKLENIYOR

    @app.get("/v1/abonelik/modeller")
    def modeller(istek: Request):
        k = oturum(istek)
        if k is None:
            return hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
        plan = plan_adi(k["id"])
        return {"plan": plan,
                "modeller": [{"kimlik": m["kimlik"], "ad": m["ad"], "aciklama": m["aciklama"], "acik": True, "carpan": m["carpan"], "gunluk": None, "kalan": None} for m in planlar.MODELLER],
                "efor": {"varsayilan": 2, "en_fazla": planlar.plan(plan).en_fazla_efor,
                         "duraklar": [{"deger": i, "ad": ad} for i, ad in enumerate(("Hızlı", "Dengeli", "Derin", "En derin"), 1)],
                         "plan_sinirlari": [{"plan": ad, "gorunen_ad": planlar.plan(ad).gorunen_ad, "efor": planlar.plan(ad).en_fazla_efor}
                                            for ad in ("baslangic", "arti")]},
                "kullanim": kullanim(k)}

    @app.post("/v1/abonelik/dogrula")
    def dogrula():
        return hata("odeme_kapali", "Ödeme henüz açık değil.", 503)

    @app.post("/v1/abonelik/bildirim")
    def bildirim():
        return hata("odeme_kapali", "Ödeme henüz açık değil.", 503)

    @app.post("/v1/abonelik/test-satin-al")
    async def test_satin_al(istek: Request):
        k = oturum(istek)
        if k is None:
            return hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
        if k["durum"] != "etkin" or k["rol"] != "yonetici":
            return hata("yetki_yok", "Bu işlem yalnızca yöneticiler içindir.", 403)
        if not test_modu():
            return hata("test_modu_kapali", "Test modu kapalı.", 403)
        govde = await istek.body()
        try:
            plan = json.loads(govde).get("plan", "arti") if govde.strip() else "arti"
        except (ValueError, AttributeError):
            plan = None
        if plan not in ("baslangic", "arti"):
            return hata("gecersiz_plan", "Plan 'baslangic' ya da 'arti' olmalı.", 400)
        abonelik.test_satin_al(k["id"], plan)
        return durum_cevabi(k["id"])
