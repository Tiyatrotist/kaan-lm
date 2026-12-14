"""Dürüm Endeksi: Başlangıç ~ bir tavuk dürüm, Artı ~ bir et dürüm parası.

Fiyat, TÜİK TÜFE "Lokanta ve konaklama" aylık % değişimiyle zincirlenir;
yılda bir menü fiyatı ölçümü (en az 5 dükkân) tabanı yeniler.
"""
import argparse
import json
import math
import statistics
import sys
from datetime import date
from pathlib import Path
from typing import NamedTuple

VERI_YOLU = Path(__file__).resolve().parents[2] / "data" / "premium" / "durum_endeksi.json"
EN_AZ_DUKKAN = 5


class Endeks(NamedTuple):
    fiyat: float
    tahmini: bool  # bazı aylarda TÜFE değişimi yoktu, %0 sayıldı


def _ay_no(ay):
    y, m = ay.split("-")
    return int(y) * 12 + int(m) - 1


def _ay_yaz(no):
    return f"{no // 12:04d}-{no % 12 + 1:02d}"


def _zincir(veri, ilk, son):
    """(ilk, son] aylarının (çarpan, eksik_var). Eksik ay %0 sayılır."""
    tablo = {t["ay"]: t["yuzde"] for t in veri["tufe_aylik_degisim"]}
    carpan, eksik = 1.0, False
    for no in range(_ay_no(ilk) + 1, _ay_no(son) + 1):
        y = tablo.get(_ay_yaz(no))
        if y is None:
            eksik = True
        else:
            carpan *= 1 + y / 100
    return carpan, eksik


def endeks_hesapla(veri, plan, ay):
    bas = veri["baslangic_ayi"]
    if ay < bas:
        raise ValueError(f"{ay}, başlangıç ayından ({bas}) önce")
    p = veri["fiyatlar"][plan]
    taban, taban_ay = p["tl"], bas
    uygun = [o for o in veri["olcumler"] if bas <= o["ay"] <= ay]
    if uygun:
        son = max(uygun, key=lambda o: o["ay"])
        fiyatlar = [d["fiyatlar"][p["referans"]] for d in son["dukkanlar"]
                    if p["referans"] in d["fiyatlar"]]
        if len(fiyatlar) >= EN_AZ_DUKKAN:
            taban, taban_ay = float(statistics.median(fiyatlar)), son["ay"]
    carpan, eksik = _zincir(veri, taban_ay, ay)
    return Endeks(taban * carpan, eksik)


def endeks_fiyati(veri, plan, ay):
    return endeks_hesapla(veri, plan, ay).fiyat


def yuvarla(tl):
    """En yakın 5 TL'ye yukarı, 0,01 çıkar: 187,3 -> 189,99; 190 -> 189,99."""
    return round(math.ceil(tl / 5 - 1e-9) * 5 - 0.01, 2)


def _donem_basi(veri, ay):
    bas = veri["baslangic_ayi"]
    if ay < bas:
        raise ValueError(f"{ay}, başlangıç ayından ({bas}) önce")
    n = veri["ayar"].get("fiyat_donemi_ay", 3)
    fark = _ay_no(ay) - _ay_no(bas)
    return _ay_yaz(_ay_no(bas) + fark // n * n)


def abonelik_fiyati(veri, plan, ay):
    return yuvarla(endeks_fiyati(veri, plan, _donem_basi(veri, ay)))


def menu(veri, bugun_ay):
    bas = veri["baslangic_ayi"]
    gecmis = []
    for no in range(_ay_no(bas), _ay_no(bugun_ay) + 1):
        ay = _ay_yaz(no)
        carpan, _ = _zincir(veri, bas, ay)
        gecmis.append({
            "ay": ay,
            "baslangic": abonelik_fiyati(veri, "baslangic", ay),
            "arti": abonelik_fiyati(veri, "arti", ay),
            "tufe_kumulatif_yuzde": round((carpan - 1) * 100, 2),
            "tahmini": any(endeks_hesapla(veri, p, ay).tahmini for p in veri["fiyatlar"]),
        })
    if not gecmis:
        raise ValueError(f"{bugun_ay}, başlangıç ayından ({bas}) önce")
    donem = veri["ayar"].get("fiyat_donemi_ay", 3)
    return {
        "para_birimi": "TRY",
        "planlar": {p: {"referans": v["referans"], "guncel_fiyat": gecmis[-1][p]}
                    for p, v in veri["fiyatlar"].items()},
        "gecmis": gecmis,
        "dayanak": veri["dayanak"],
        "yontem": (
            "Başlangıç fiyatı bir tavuk dürüm, Artı fiyatı bir et dürüm parası civarındadır; "
            "tam bir dükkân ortancası değil, yaklaşık ortalama alınmıştır. "
            "Fiyat, TÜİK'in 'Lokanta ve konaklama' enflasyonuyla güncellenir ve "
            f"abonelik fiyatı {donem} ayda bir değişir. "
            "Kayma olmasın diye yılda bir menü fiyatları yeniden ölçülür. "
            "Google Play komisyonu ve KDV bu fiyatın içindedir."
        ),
    }


def _ana(argv=None):
    p = argparse.ArgumentParser(prog="premium.durum_endeksi")
    p.add_argument("komut", choices=["menu"])
    p.add_argument("--ay", default=date.today().strftime("%Y-%m"))
    a = p.parse_args(argv)
    try:
        veri = json.loads(VERI_YOLU.read_text(encoding="utf-8"))
        print(json.dumps(menu(veri, a.ay), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError) as h:
        print(f"Hata: Dürüm Endeksi menüsü üretilemedi ({h}). Veri: {VERI_YOLU}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(_ana())
