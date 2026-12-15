"""Köprü (2026-11-15): Android uygulamasının Dinle ekranı ile açık Kaan sayfası arasında kısa mesaj taşır.
Neden: Dinle'den siteye adresle (#soru=…) dönmek Brave'de sayfayı baştan yüklüyordu (sesli sohbet kapanıyordu), site de
dinleme ekranını dokunuşsuz yeniden açamıyordu. Köprüyle Dinle açık kalır: konuşma → site sorar → cevap metni Dinle'ye döner,
Dinle cihazda okur ve yeniden dinler. Sayfa hiç yeniden yüklenmez.

Akış: site (oturumlu) POST /v1/kopru → {belirtec}; Dinle'yi intent ile açarken belirteci verir.
  Dinle → site:  POST /v1/kopru/{b}/site      {tur: soru|kapat, metin}   (çerez yok; belirteç yeter)
  site  → Dinle: POST /v1/kopru/{b}/uygulama  {tur: cevap|yazi|hata, metin}   (yalnız köprünün sahibi)
  okuma:         GET  /v1/kopru/{b}/{alici}   (en çok 25 sn bekler; site tarafını yalnız sahibi okur)
Hiçbir şey diske yazılmaz; köprü 15 dk boşta kalınca silinir. Tek süreç (uvicorn tek işçi) varsayımı: bellek içi.
Deneme: python -I kopru_denetim.py"""
from __future__ import annotations

import asyncio
import re
import secrets
import time
from collections import deque

from fastapi import FastAPI, Request

BOSTA_SN = 15 * 60
BEKLE_SN = 25
EN_COK_KOPRU = 500
KISI_BASI = 3
KUYRUK = 20
METIN_SINIRI = 8000
TURLER = {"site": {"soru", "kapat"}, "uygulama": {"cevap", "yazi", "hata"}}
BELIRTEC = re.compile(r"^[A-Za-z0-9_-]{20,64}$")

kopruler: dict[str, dict] = {}


def _temizle(simdi: float) -> None:
    for b in [b for b, k in kopruler.items() if simdi - k["zaman"] > BOSTA_SN]:
        k = kopruler.pop(b)
        for o in k["olay"].values():
            o.set()   # bekleyenler boş dönsün


def kur(app: FastAPI, *, vt, vt_kilidi, oturumdaki_kullanici, hata) -> None:
    def sahip(istek: Request):
        with vt_kilidi:
            k = oturumdaki_kullanici(istek)
        return None if k is None else k["id"]

    def bul(b: str):
        _temizle(time.time())
        return kopruler.get(b) if BELIRTEC.match(b or "") else None

    @app.post("/v1/kopru")
    async def ac(istek: Request):
        kid = sahip(istek)
        if kid is None:
            return hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
        simdi = time.time()
        _temizle(simdi)
        benim = sorted((k["zaman"], b) for b, k in kopruler.items() if k["kid"] == kid)
        for _, b in benim[:max(0, len(benim) - KISI_BASI + 1)]:   # en eskisi kapanır
            kopruler.pop(b, None)
        if len(kopruler) >= EN_COK_KOPRU:
            return hata("mesgul", "Şu an çok yoğun. Biraz sonra yeniden dene.", 503)
        b = secrets.token_urlsafe(24)
        kopruler[b] = {"kid": kid, "zaman": simdi, "site": deque(maxlen=KUYRUK), "uygulama": deque(maxlen=KUYRUK),
                       "olay": {"site": asyncio.Event(), "uygulama": asyncio.Event()}}
        return {"belirtec": b}

    @app.post("/v1/kopru/{b}/{alici}")
    async def yaz(b: str, alici: str, istek: Request):
        k = bul(b)
        if k is None or alici not in TURLER:
            return hata("kopru_yok", "Bağlantı kapandı.", 404)
        if alici == "uygulama" and sahip(istek) != k["kid"]:
            return hata("erisim_yok", "Bu işlem için izniniz yok.", 403)
        try:
            g = await istek.json()
        except ValueError:
            g = None
        if not isinstance(g, dict) or g.get("tur") not in TURLER[alici] or not isinstance(g.get("metin", ""), str):
            return hata("gecersiz", "Geçersiz istek.", 400)
        k["zaman"] = time.time()
        k[alici].append({"tur": g["tur"], "metin": g.get("metin", "")[:METIN_SINIRI]})
        k["olay"][alici].set()
        return {"tamam": True}

    @app.get("/v1/kopru/{b}/{alici}")
    async def oku(b: str, alici: str, istek: Request):
        k = bul(b)
        if k is None or alici not in TURLER:
            return hata("kopru_yok", "Bağlantı kapandı.", 404)
        if alici == "site" and sahip(istek) != k["kid"]:
            return hata("erisim_yok", "Bu işlem için izniniz yok.", 403)
        k["zaman"] = time.time()
        olay = k["olay"][alici]
        if not k[alici]:
            olay.clear()
            try:
                await asyncio.wait_for(olay.wait(), BEKLE_SN)
            except asyncio.TimeoutError:
                pass
        mesajlar = list(k[alici])
        k[alici].clear()
        olay.clear()
        return {"mesajlar": mesajlar, "acik": b in kopruler}
