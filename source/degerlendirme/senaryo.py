"""Kaan-Konuşma-Test senaryo şablonu: CSV (insanların doldurduğu) -> JSONL, ve denetim.

Kullanım:
    python -m degerlendirme.senaryo data/degerlendirme/senaryolar.csv --cikti data/degerlendirme/konusma_v1.jsonl
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

KATEGORILER = ["selamlasma", "duygu", "gunluk", "espri", "vedalasma",
               "anlamsiz", "tekrar_eden", "kimlik", "cok_tur", "bilmeme"]
EN_AZ_KATEGORI_BASINA = 8
EN_FAZLA_KARAKTER = 300
MODEL_CEVABI = "@model"          # boş asistan turu: koşucu modelin kendi cevabını koyar

# k1..k4 kullanıcı, a1..a3 asistan sütunları
_KULLANICI = ["k1", "k2", "k3", "k4"]
_ASISTAN = ["a1", "a2", "a3"]
KISISEL_VERI = [   # telefon, e-posta, T.C. kimlik benzeri; veri/diyalog.py de kullanır

    (re.compile(r"\b0?\s?5\d{2}[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}\b"), "telefon numarası"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "e-posta adresi"),
    (re.compile(r"\b\d{11}\b"), "11 haneli numara (T.C. kimlik?)"),
]


def _norm(metin: str) -> str:
    from cekirdek.metin import normalize_et, turkce_kucuk
    return " ".join(turkce_kucuk(normalize_et(metin)).split())


def _satir_coz(s: dict) -> tuple[dict | None, str | None]:
    """Tek CSV satırı -> (senaryo, hata)."""
    kategori = (s.get("kategori") or "").strip()
    if kategori not in KATEGORILER:
        return None, f"kategori geçersiz: '{kategori}' (olması gerekenler: {', '.join(KATEGORILER)})"
    k = [(s.get(c) or "").strip() for c in _KULLANICI]
    a = [(s.get(c) or "").strip() for c in _ASISTAN]
    if not k[0]:
        return None, "k1 (ilk kullanıcı mesajı) boş"
    n = sum(1 for x in k if x)
    if any(not k[i] for i in range(n)):
        return None, "kullanıcı turları boşluklu (k1, k2, k3 sırayla dolu olmalı)"
    if any(a[i] and not k[i + 1] for i in range(3)):
        return None, "asistan cevabından sonra kullanıcı mesajı yok (son mesaj kullanıcıya ait olmalı)"
    if not (s.get("beklenen_not") or "").strip():
        return None, "beklenen_not boş (iyi cevap nasıl olmalı, bir cümle yaz)"
    metinler = k + a
    for m in metinler:
        if len(m) > EN_FAZLA_KARAKTER:
            return None, f"mesaj {EN_FAZLA_KARAKTER} karakterden uzun"
        for desen, ad in KISISEL_VERI:
            if desen.search(m):
                return None, f"kişisel veri olabilir: {ad}"
    if kategori == "tekrar_eden":
        if n < 3 or len({_norm(x) for x in k[:n]}) != 1:
            return None, "tekrar_eden: aynı kullanıcı mesajı en az 3 kez, birebir aynı yazılmalı"
    if kategori == "cok_tur":
        if n < 3:
            return None, "cok_tur: en az 3 kullanıcı turu gerekir"
        if any(not a[i] for i in range(n - 1)):
            return None, "cok_tur: araya giren asistan cevapları (a1, a2) yazılmalı"
    mesajlar = []
    for i in range(n):
        mesajlar.append({"rol": "kullanici", "icerik": k[i]})
        if i < n - 1:
            mesajlar.append({"rol": "asistan", "icerik": a[i] or MODEL_CEVABI})
    return {"kategori": kategori, "yazar": (s.get("yazar") or "").strip(),
            "mesajlar": mesajlar, "beklenen_not": s["beklenen_not"].strip()}, None


def csv_oku(yol) -> tuple[list[dict], list[str]]:
    """CSV'yi okur. Hata varsa senaryo listesi boş döner; hatalar 'satır N: …' biçimindedir."""
    senaryolar, hatalar = [], []
    with open(yol, newline="", encoding="utf-8-sig") as f:
        for no, satir in enumerate(csv.DictReader(f), start=2):      # 1. satır başlık
            if not any((v or "").strip() for v in satir.values()):
                continue
            sen, hata = _satir_coz(satir)
            if hata:
                hatalar.append(f"satır {no}: {hata}")
            else:
                senaryolar.append(sen)
    return ([], hatalar) if hatalar else (senaryolar, [])


def denetle(senaryolar: list[dict]) -> dict:
    sayilar = {k: 0 for k in KATEGORILER}
    gorulen, yinelenen = set(), []
    for s in senaryolar:
        sayilar[s["kategori"]] += 1
        ilk = s["mesajlar"][0]["icerik"]
        anahtar = (s["kategori"], _norm(ilk))
        if anahtar in gorulen and ilk not in yinelenen:
            yinelenen.append(ilk)
        gorulen.add(anahtar)
    eksik = [k for k, n in sayilar.items() if n < EN_AZ_KATEGORI_BASINA]
    return {"toplam": len(senaryolar), "sayilar": sayilar, "eksik": eksik, "yinelenen": yinelenen,
            "tamam": not eksik and not yinelenen and len(senaryolar) >= 120}


def main():
    p = argparse.ArgumentParser(description="Senaryo CSV'sini denetler ve JSONL'e çevirir")
    p.add_argument("csv")
    p.add_argument("--cikti", help="yazılacak JSONL (yalnızca hata yoksa)")
    a = p.parse_args()
    senaryolar, hatalar = csv_oku(a.csv)
    if hatalar:
        print("HATALAR (düzeltin, sonra yeniden çalıştırın):")
        for h in hatalar:
            print("  -", h)
        sys.exit(1)
    r = denetle(senaryolar)
    print(f"Toplam {r['toplam']} senaryo (hedef ≥ 120)")
    for k, n in r["sayilar"].items():
        print(f"  {k:12s} {n:3d} {'✓' if n >= EN_AZ_KATEGORI_BASINA else f'(en az {EN_AZ_KATEGORI_BASINA} olmalı, {EN_AZ_KATEGORI_BASINA - n} eksik)'}")
    if r["yinelenen"]:
        print("Aynı kategoride yinelenen ilk mesajlar:", "; ".join(r["yinelenen"]))
    if a.cikti:
        with open(a.cikti, "w", encoding="utf-8") as f:
            for s in senaryolar:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")
        print("Yazıldı:", a.cikti)
    print("DURUM:", "tamam" if r["tamam"] else "eksikler var")


if __name__ == "__main__":
    main()
