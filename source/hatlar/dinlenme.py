#!/usr/bin/env python3
"""Sunucu dinlenme denetçisi (kullanıcı isteği 2026-10-16): gece saatlerinde, aşırı sıcakta ve uzun süreli yoğunlukta sunucu dinlenir.

Dakikada bir (kaan-dinlenme.timer) çalışır:
  - Ağır işler (hatlar/agir.sh ile başlatılanlar, kaan-agir.slice) gece / sıcak / yoğun durumda DONDURULUR, sonra kaldığı yerden sürer.
  - Sohbet API'si `runtime/dinlenme.json`'u okur: `sohbet_dursun` ise yeni cevap başlatmaz ("dinleniyor").
Ayar: config/dinlenme.yaml.  Elle:  dinlenme.py kontrol | durum
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, time as saat
from pathlib import Path

APP = Path("/srv/apps/kaan")
AYAR_YOLU = APP / "config/dinlenme.yaml"
DURUM_YOLU = APP / "runtime/dinlenme.json"
DILIM = "kaan-agir.slice"
AYAR_VARSAYILAN = {"gece": {"saatler": "03:00-07:00", "sohbet_kapali": False},
                   "sicaklik": {"dinlen": 85, "devam": 70},
                   "yuk": {"esik": 3.5, "sure_dk": 10, "devam": 2.5}}
NEDEN = {"normal": "", "gece": "gece dinlenme saatleri", "sicak": "işlemci çok ısındı", "yogun": "uzun süreli yoğunluk"}


def saat_araliginda(simdi: saat, aralik: str) -> bool:
    """"03:00-07:00" gibi aralık; gece yarısını geçebilir ("23:00-02:00"). Bitiş dahil değil."""
    bas, bit = (saat.fromisoformat(s.strip()) for s in aralik.split("-"))
    return bas <= simdi < bit if bas <= bit else (simdi >= bas or simdi < bit)


def karar(ayar: dict, simdi: saat, sicaklik: float | None, yuk_gecmisi: list[float], onceki: str) -> dict:
    """Saf karar işlevi. Öncelik: sıcak > gece > yoğun > normal. Sıcak ve yoğun gecikmelidir (eşikte aç-kapa olmasın)."""
    s, y, g = ayar["sicaklik"], ayar["yuk"], ayar["gece"]
    sicak = sicaklik is not None and (sicaklik >= s["dinlen"] or (onceki == "sicak" and sicaklik >= s["devam"]))
    son = yuk_gecmisi[-int(y["sure_dk"]):]
    yogun = (len(son) >= y["sure_dk"] and min(son) > y["esik"]) or (onceki == "yogun" and bool(yuk_gecmisi) and yuk_gecmisi[-1] > y["devam"])
    gece = bool(g.get("saatler")) and saat_araliginda(simdi, g["saatler"])   # boş = gece kuralı kapalı (kurucu, 2026-11-24)
    durum = "sicak" if sicak else "gece" if gece else "yogun" if yogun else "normal"
    return {"durum": durum, "neden": NEDEN[durum], "agir_dursun": durum != "normal",
            "sohbet_dursun": durum == "sicak" or (durum == "gece" and bool(g.get("sohbet_kapali")))}


def ayar_oku() -> dict:
    try:
        import yaml
        okunan = yaml.safe_load(AYAR_YOLU.read_text(encoding="utf-8")) or {}
    except (OSError, ImportError, ValueError):
        okunan = {}
    return {k: {**v, **(okunan.get(k) or {})} for k, v in AYAR_VARSAYILAN.items()} | {k: v for k, v in okunan.items() if k not in AYAR_VARSAYILAN}


def islemci_sicakligi() -> float | None:
    """coretemp 'Package id 0' (yoksa en sıcak çekirdek)."""
    for h in Path("/sys/class/hwmon").glob("hwmon*"):
        try:
            if (h / "name").read_text().strip() != "coretemp":
                continue
            degerler = {}
            for f in h.glob("temp*_input"):
                etiket = (h / f.name.replace("_input", "_label"))
                degerler[etiket.read_text().strip() if etiket.exists() else f.name] = int(f.read_text()) / 1000
            return degerler.get("Package id 0", max(degerler.values()) if degerler else None)
        except OSError:
            continue
    return None


def durum_oku() -> dict:
    try:
        return json.loads(DURUM_YOLU.read_text())
    except (OSError, ValueError):
        return {}


def dilim(eylem: str) -> None:
    """freeze/thaw; dilimde iş yoksa systemd hata verir, yok sayılır."""
    subprocess.run(["systemctl", "--user", eylem, DILIM], capture_output=True)


def kontrol() -> dict:
    ayar, onceki = ayar_oku(), durum_oku()
    yuk = os.getloadavg()[0]
    gecmis = (onceki.get("yuk_gecmisi") or [])[-59:] + [round(yuk, 2)]
    sicaklik = islemci_sicakligi()
    k = karar(ayar, datetime.now().time(), sicaklik, gecmis, onceki.get("durum", "normal"))
    dilim("freeze" if k["agir_dursun"] else "thaw")
    yeni = {**k, "sicaklik": sicaklik, "yuk": round(yuk, 2), "yuk_gecmisi": gecmis, "zaman": time.time(),
            "gece_saatleri": ayar["gece"]["saatler"],
            "degisti": onceki.get("degisti", time.time()) if onceki.get("durum") == k["durum"] else time.time()}
    DURUM_YOLU.parent.mkdir(parents=True, exist_ok=True)
    gecici = DURUM_YOLU.with_suffix(".tmp")
    gecici.write_text(json.dumps(yeni, ensure_ascii=False))
    gecici.replace(DURUM_YOLU)
    if onceki.get("durum") != k["durum"] and "sicak" in (k["durum"], onceki.get("durum")):
        mesaj = (f"🌡️ Sunucu dinleniyor: işlemci {sicaklik:.0f}°C" if k["durum"] == "sicak"
                 else f"✅ Sunucu soğudu ({sicaklik:.0f}°C), işler sürüyor")
        subprocess.run([str(APP / "source/hatlar/bildir.sh"), mesaj], capture_output=True)
    return yeni


if __name__ == "__main__":
    komut = sys.argv[1] if len(sys.argv) > 1 else "kontrol"
    sonuc = kontrol() if komut == "kontrol" else durum_oku()
    print(json.dumps({k: v for k, v in sonuc.items() if k != "yuk_gecmisi"}, ensure_ascii=False))
