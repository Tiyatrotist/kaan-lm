"""Kör puanlama tablosu: iki Konuşma-Test raporundan (ör. yayındaki v0.3.3 ↔ v0.4 adayı) aynı senaryoların cevaplarını karışık sırayla
tek CSV'ye koyar; hangi cevabın hangi modelden geldiği ayrı anahtar dosyasında (puanlayan görmez). Biçim önceki tablolarla aynı
(no, kategori, konusma_ve_kaan_cevabi, puan_1_5, not). Puanlar dolunca `--anahtar … --dolu …` ortalamaları model başına verir.

  python -I source/degerlendirme/kor_tablo.py yap --a raporlar/kaan-konusma-v0.3.3-sicaklik0.7.json \
      --b raporlar/kaan-konusma-orta-sft3-sicaklik0.7.json --cikti data/degerlendirme/v04_kor_puanlama.csv --kategori-basi 3
  python -I source/degerlendirme/kor_tablo.py sonuc --anahtar data/degerlendirme/v04_kor_puanlama.anahtar.json \
      --dolu data/degerlendirme/v04_kor_puanlama_dolu.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path


def metin(sonuc: dict) -> str:
    satirlar = []
    for m in sonuc["mesajlar"]:
        satirlar.append(("K: " if m["rol"] == "kullanici" else "KAAN: ") + m["icerik"])
    return "\n".join(satirlar + ["→ KAAN: " + sonuc["cevap"]])


def yap(a_yol: Path, b_yol: Path, cikti: Path, kategori_basi: int, tohum: int = 2045) -> dict:
    a, b = (json.loads(Path(y).read_text(encoding="utf-8"))["sonuclar"] for y in (a_yol, b_yol))
    assert len(a) == len(b) and all(x["mesajlar"][0] == y["mesajlar"][0] for x, y in zip(a, b)), "raporlar aynı senaryo listesinden değil"
    rng = random.Random(tohum)
    kategoriler = defaultdict(list)
    for i, s in enumerate(a):
        kategoriler[s["kategori"]].append(i)
    secilen = [i for k in sorted(kategoriler) for i in rng.sample(kategoriler[k], min(kategori_basi, len(kategoriler[k])))]
    satirlar = [(i, "a", a[i]) for i in secilen] + [(i, "b", b[i]) for i in secilen]
    rng.shuffle(satirlar)
    anahtar = {"a": str(a_yol), "b": str(b_yol), "satirlar": {}}
    with open(cikti, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["no", "kategori", "konusma_ve_kaan_cevabi", "puan_1_5", "not"])
        for no, (i, hangi, s) in enumerate(satirlar, 1):
            w.writerow([no, s["kategori"], metin(s), "", ""])
            anahtar["satirlar"][str(no)] = {"model": hangi, "senaryo": i}
    Path(str(cikti).replace(".csv", ".anahtar.json")).write_text(json.dumps(anahtar, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"satir": len(satirlar), "senaryo": len(secilen)}


def sonuc(anahtar_yol: Path, dolu: Path) -> dict:
    anahtar = json.loads(anahtar_yol.read_text(encoding="utf-8"))
    puanlar, kategori = defaultdict(list), defaultdict(lambda: defaultdict(list))
    with open(dolu, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if not r["puan_1_5"].strip():
                continue
            m = anahtar["satirlar"][r["no"]]["model"]
            puanlar[m].append(float(r["puan_1_5"].replace(",", ".")))
            kategori[r["kategori"]][m].append(puanlar[m][-1])
    ort = {anahtar[m]: round(sum(v) / len(v), 2) for m, v in puanlar.items()}
    return {"ortalama": ort, "adet": {anahtar[m]: len(v) for m, v in puanlar.items()},
            "kategori": {k: {anahtar[m]: round(sum(v) / len(v), 2) for m, v in d.items()} for k, d in kategori.items()}}


def main():
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="komut", required=True)
    y = alt.add_parser("yap"); y.add_argument("--a", required=True); y.add_argument("--b", required=True)
    y.add_argument("--cikti", required=True); y.add_argument("--kategori-basi", type=int, default=3)
    s = alt.add_parser("sonuc"); s.add_argument("--anahtar", required=True); s.add_argument("--dolu", required=True)
    a = p.parse_args()
    if a.komut == "yap":
        print(yap(Path(a.a), Path(a.b), Path(a.cikti), a.kategori_basi))
    else:
        print(json.dumps(sonuc(Path(a.anahtar), Path(a.dolu)), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
