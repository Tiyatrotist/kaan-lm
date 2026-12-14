"""Konu anlatımı diyalogları (v0.4 SFT-2, spec 2026-10-16 §5): öğretmen (Gemma-4-12B-it) MEB/OGM ders kitabı pasajına DAYANARAK,
öğrencinin sorduğu konuyu Kaan'ın sade dille anlattığı K:/A: sohbeti yazar. Kaynak: data/kaynak/meb/ayiklanmis/<ders>/<kitap>/ocr.jsonl
(kullanım izni: BENIOKU.md, kullanıcı beyanı 2026-10-18; kitap adı paylaşımda anılmaz — günlük [onay gerekir]).
Çıktı K:/A: biçiminde → `veri.sentetik` süzgecinden geçer.

  PYTHONPATH=source python -m veri.konu_uretim --adet 3000
  python source/bulut/kaggle_is.py --hesap 2 betik --slug kaan-konu-uretim-1 --dosya source/bulut/ogretmen_deneme_kaggle.py \
      --girdi tmp/konu/uretim_girdi.json --veri kaan-konu-pasajlar --hizlandirici NvidiaTeslaT4 --zaman-asimi 15000
"""
from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

from veri.ogretmen import SISTEM_OGRETMEN, USLUPLAR

APP = Path(__file__).resolve().parents[2]
MEB = APP / "data/kaynak/meb/ayiklanmis"
KLASOR = APP / "tmp/konu"
DERS = {"biyoloji": "biyoloji", "cografya": "coğrafya", "fizik": "fizik", "kimya": "kimya", "matematik": "matematik", "tarih": "tarih"}
SISTEM = SISTEM_OGRETMEN.replace("- Kısa, sıcak ve doğal: 1–3 cümle.",
                                 "- Kısa, sıcak ve doğal: 1–3 cümle (istisna: bir okul konusunu anlatması istenirse 3–6 cümle).")
SABLON = ("Kategori: kullanıcı bir okul konusunu anlamak istiyor. Aşağıdaki ders kitabı metni o konuyu anlatıyor:\n{konu}\n\n"
          "Bir kullanıcı ile Kaan arasında tam {satir} satırlık doğal bir Türkçe sohbet yaz. Kullanıcı {uslup} biri; bu metindeki konuyu "
          "kendi sözleriyle soruyor (metinden alıntı yapmadan). Kaan konuyu YALNIZCA metindeki bilgiyle, sade ve sıcak bir dille 3–6 "
          "cümlede anlatıyor, gerekirse metindeki bir örneği kullanıyor. Sonra kullanıcı kısa bir ek soru soruyor; Kaan yine metne "
          "dayanarak kısa cevap veriyor, metinde cevabı yoksa bunu dürüstçe söylüyor. Metinde olmayan bilgi, formül, sayı ya da tarih "
          "ekleme; kitaptan, sayfadan, etkinlikten söz etme. Her satır 'K:' (kullanıcı) ya da 'A:' (Kaan) ile başlasın, ilk satır K, son "
          "satır A olsun. Yalnızca diyaloğu yaz, başka hiçbir şey ekleme.")
_GURULTU = re.compile(r"etkinlik|karekod|eba|sayfa|soru(lar)?ı cevaplay|aşağıdaki|yukarıdaki|ünite|kazanım|değerlendirme|[☐□▢✓✔❑]", re.I)


def pasajlar(en_az: int = 450, en_cok: int = 1100) -> list[dict]:
    """Her sayfadaki düz yazı paragraflarını 450–1100 karakterlik parçalara birleştirir; alıştırma/ön kapak gibi gürültüyü atar."""
    cikti = []
    for ocr in sorted(MEB.glob("*/*/ocr.jsonl")):
        ders = DERS.get(ocr.parent.parent.name, ocr.parent.parent.name)
        sayfalar = [json.loads(s) for s in open(ocr, encoding="utf-8") if s.strip()]
        for s in sayfalar[8:-4]:
            parca = ""
            for p in re.split(r"\n\s*\n", s["metin"]):
                p = " ".join(p.replace("#", " ").replace("**", "").split())
                if len(p) < 120 or p.count(".") < 2 or _GURULTU.search(p) or sum(c.isdigit() for c in p) > len(p) * 0.08:
                    continue
                parca = f"{parca} {p}".strip()
                if len(parca) >= en_az:
                    cikti.append({"ders": ders, "kitap": ocr.parent.name, "sayfa": s["sayfa"], "metin": parca[:en_cok]})
                    parca = ""
    return cikti


def girdi(adet: int, tohum: int = 2044, gpu: int = 2, dakika: int = 220) -> dict:
    rng = random.Random(tohum)
    havuz = pasajlar()
    secilen = rng.sample(havuz, min(adet, len(havuz)))
    (KLASOR / "veri").mkdir(parents=True, exist_ok=True)
    (KLASOR / "pasajlar.json").write_text(json.dumps(secilen, ensure_ascii=False), encoding="utf-8")
    (KLASOR / "veri" / "konu_pasajlar.json").write_text(
        json.dumps([f"({p['ders']}) {p['metin']}" for p in secilen], ensure_ascii=False), encoding="utf-8")
    parcalar = [[[0, k, rng.randrange(len(USLUPLAR)), 4] for k in range(g, len(secilen), gpu)] for g in range(gpu)]
    model = [{"model": "google/gemma-4-12B-it", "gorev": "uret"}]
    return {"sistem": SISTEM, "A": [], "B": [], "dakika": dakika, "havuz": len(havuz),
            "uret": {"batch": 16, "kategoriler": ["konu"], "aciklamalar": [""], "konular_dosyasi": "konu_pasajlar.json",
                     "usluplar": USLUPLAR, "sablon": SABLON, "parcalar": parcalar, "sicaklik": 0.7, "ek_token": 220},
            "gpu_isleri": [model for _ in range(gpu)]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--adet", type=int, default=3000)
    p.add_argument("--cikti", default="tmp/konu/uretim_girdi.json")
    a = p.parse_args()
    g = girdi(a.adet)
    assert "istisna: bir okul konusunu" in g["sistem"], "SISTEM_OGRETMEN metni değişmiş"
    Path(APP / a.cikti).write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
    print(a.cikti, sum(len(x) for x in g["uret"]["parcalar"]), "istem; havuz", g["havuz"])


if __name__ == "__main__":
    main()
