"""İnsan yazımı diyalog formu (Google Form/E-Tablo → CSV) → eğitim JSONL (Görev 6 Step 1).

Form sütunları (BASLIK): kategori, yazar, nasil_yazildi ("kendim" ya da "yapay zekâ (model adı)"), egitim_izni ("evet"),
diyalog (satırlar "K: …" kullanıcı, "A: …" Kaan; etiketsiz satır bir öncekinin devamıdır). Rehber: docs/diyalog_toplama_rehberi.md

Kullanım: PYTHONPATH=source python -m veri.diyalog_csv <form.csv ...> --cikti data/diyalog/ham/insan.jsonl
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Callable

from cekirdek.kisilik import SISTEM_SOHBET_V2
from degerlendirme.senaryo import KATEGORILER
from veri.diyalog import _sade, dogrula

BASLIK = ["kategori", "yazar", "nasil_yazildi", "egitim_izni", "diyalog"]
EK_KATEGORILER = ["diger"]
TEST_KUMESI = Path(__file__).resolve().parents[2] / "data" / "degerlendirme" / "konusma_v1.jsonl"
_ETIKET = re.compile(r"^\s*(K|Kullanıcı|Kullanici|Sen|A|Kaan|Asistan)\s*:\s*(.*)$", re.I)
_ROL = {"k": "kullanici", "kullanıcı": "kullanici", "kullanici": "kullanici", "sen": "kullanici",
        "a": "asistan", "kaan": "asistan", "asistan": "asistan"}


def metni_coz(metin: str) -> list[dict]:
    """'K: …' / 'A: …' satırlarını mesaj listesine çevirir; ilk dolu satır etiketsizse [] döner."""
    mesajlar = []
    for satir in metin.replace("\r\n", "\n").split("\n"):
        e = _ETIKET.match(satir)
        if e:
            mesajlar.append({"rol": _ROL[e.group(1).lower()], "icerik": e.group(2).strip()})
        elif satir.strip():
            if not mesajlar:
                return []
            mesajlar[-1]["icerik"] = (mesajlar[-1]["icerik"] + "\n" + satir.strip()).strip()
    return mesajlar


def _test_ilk_mesajlari(yol: Path) -> set[str]:
    if not Path(yol).exists():
        return set()
    return {" ".join(_sade(json.loads(s)["mesajlar"][0]["icerik"]))
            for s in Path(yol).read_text(encoding="utf-8").splitlines() if s.strip()}


def csv_oku(yol, test_kumesi: Path = TEST_KUMESI,
            yazar_bul: Callable[[dict], str | None] | None = None) -> tuple[list[dict], list[str]]:
    """(kabul edilen örnekler, hatalar 'satır N: neden …'). İzni 'evet' olmayan ve yazar='ornek' satırlar sessizce atlanır.
    yazar_bul verilirse yazar satırdan (ör. katkıcı kodundan) bulunur; None dönerse satır 'kod_gecersiz' ile reddedilir."""
    yasak = _test_ilk_mesajlari(test_kumesi)
    ornekler, hatalar = [], []
    with open(yol, newline="", encoding="utf-8-sig") as f:
        for no, s in enumerate(csv.DictReader(f), start=2):
            s = {k.strip(): (v or "").strip() for k, v in s.items() if k}
            if s.get("egitim_izni", "").lower() != "evet" or s.get("yazar", "").lower() == "ornek":
                continue
            if yazar_bul is not None:
                yazar = yazar_bul(s)
                if not yazar:
                    hatalar.append(f"satır {no}: kod_gecersiz (katkıcı kodu tanınmadı)")
                    continue
                s["yazar"] = yazar
            kategori = s.get("kategori", "")
            if kategori not in KATEGORILER + EK_KATEGORILER:
                hatalar.append(f"satır {no}: kategori geçersiz '{kategori}'")
                continue
            mesajlar = metni_coz(s.get("diyalog", ""))
            if not mesajlar:
                hatalar.append(f"satır {no}: cozulemedi (satırlar 'K:' ve 'A:' ile başlamalı)")
                continue
            ornek = {"mesajlar": [{"rol": "sistem", "icerik": SISTEM_SOHBET_V2}] + mesajlar}
            ok, neden = dogrula(ornek)
            if not ok:
                hatalar.append(f"satır {no}: {neden} (Görev 5 denetimi)")
                continue
            if " ".join(_sade(mesajlar[0]["icerik"])) in yasak:
                hatalar.append(f"satır {no}: test_sizintisi (ilk mesaj Konuşma-Test senaryosuyla aynı; başka cümle yazın)")
                continue
            nasil = s.get("nasil_yazildi", "")
            insan = nasil.lower() in ("", "kendim")
            zaman = next((v for k, v in s.items() if k.lower().startswith(("zaman", "timestamp"))), "")
            gun = re.search(r"(\d{4})-(\d{2})-(\d{2})", zaman) or re.search(r"(\d{1,2})[./](\d{1,2})[./](\d{4})", zaman)
            ornek.update({"kategori": kategori, "yazar": s.get("yazar", ""), "kaynak": "insan" if insan else "yz_yardimli",
                          "kimlik": hashlib.sha256((s.get("yazar", "") + "\n" + s.get("diyalog", "")).encode()).hexdigest()[:12],
                          "gun": "-".join(gun.groups()) if gun else ""})
            if not insan:
                ornek["yz_notu"] = nasil
            ornekler.append(ornek)
    return ornekler, hatalar


def main():
    p = argparse.ArgumentParser(description="Diyalog formu CSV'sini denetler ve JSONL'e çevirir")
    p.add_argument("csv", nargs="+")
    p.add_argument("--cikti")
    a = p.parse_args()
    tum = []
    for c in a.csv:
        ornekler, hatalar = csv_oku(c)
        for h in hatalar:
            print(f"  {Path(c).name} {h}")
        tum += ornekler
    print(f"kabul: {len(tum)}  ·  kaynak: {dict(Counter(o['kaynak'] for o in tum))}")
    print("kategori:", dict(Counter(o["kategori"] for o in tum)))
    if a.cikti:
        Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
        Path(a.cikti).write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in tum), encoding="utf-8")
        print("yazıldı:", a.cikti)


if __name__ == "__main__":
    main()
