"""Seçme-eleme turu (Görev 13 Step 3b, 2026-11-22): SFT-3 her bağlama 4 aday cevap üretir (Kaggle, bulut/aday_uret_kaggle.py), Gemma
hakem adayları puanlar (bulut/ogretmen_deneme_kaggle.py "uret" görevi), en iyi aday (puan ≥ 4, yazım/oyalama süzgecinden geçen) yeni
ince ayar örneği olur. Gemma kör puanında zayıf çıkan çok tur / tekrar eden / espri / günlük kategorileri ağırlıklı.
Bağlamlar eğitim diyaloglarından (Konuşma-Test senaryoları zaten süzülmüş) — test sızıntısı yok.

  PYTHONPATH=source python -m veri.secme_eleme baglamlar            # tmp/se/veri/{baglamlar.json,tokenizer.model} + aday girdisi
  PYTHONPATH=source python -m veri.secme_eleme hakem workspaces/se-aday-1/**/aday_gpu*.jsonl
  PYTHONPATH=source python -m veri.secme_eleme sec workspaces/se-hakem-1/**/uret_gpu*.jsonl --cikti workspaces/kaan-sohbet-se1/secilen.jsonl
"""
from __future__ import annotations

import argparse
import glob
import json
import random
import re
import shutil
from pathlib import Path

from cekirdek.kisilik import SISTEM_SOHBET_V2
from veri.ogretmen import SISTEM_OGRETMEN
from veri.oyalama import oyalama_mi

APP = Path(__file__).resolve().parents[2]
SE = APP / "tmp/se"
KAYNAKLAR = [APP / "workspaces/kaan-sohbet-v7" / f for f in
             ("sohbet5_temiz.jsonl", "sentetik_v04a.jsonl", "sentetik_v04b.jsonl", "sentetik_v04c.jsonl")]
ADET = {"cok_tur": 700, "tekrar_eden": 450, "espri": 350, "fikra": 200, "gunluk": 400, "duygu": 250, "selamlasma": 200,
        "vedalasma": 150, "bilmeme": 200, "anlamsiz": 100, "kimlik": 100, "hikaye": 100, "yetenek_genel": 100}
SON_TUR = {"cok_tur", "tekrar_eden"}          # bağlamın ta kendisi önemli: son kullanıcı mesajında kes
HAKEM_SISTEM = ("Sen Türkçe sohbet cevaplarını tarafsız puanlayan bir hakemsin. Kaan adlı yapay zekânın kuralları şunlar:\n"
                + SISTEM_OGRETMEN.split("Kaan'ın kimliği ve kuralları:\n", 1)[1])
HAKEM_SABLON = ("{konu}\n\nYukarıdaki sohbette son kullanıcı mesajına Kaan'ın verebileceği aday cevaplar var. Her adayı 1–5 arası "
                "puanla: bağlama ve son mesaja uygunluk, doğallık, Türkçe dil bilgisi ve yazım, Kaan'ın kurallarına uyma (istenen hikâye/"
                "fıkrayı oyalamadan anlatmak dahil). Uydurma bilgi, anlamsız cümle ya da bağlamı kaçırmak düşük puandır.\n"
                "Yalnızca şu biçimde yaz:\nA1: <puan>\nA2: <puan>\nA3: <puan>\nA4: <puan>\nEN İYİ: <numara>")


def baglamlar(tohum: int = 2046) -> list[dict]:
    rng = random.Random(tohum)
    havuz: dict[str, list] = {}
    for d in KAYNAKLAR:
        for s in open(d, encoding="utf-8"):
            o = json.loads(s)
            if o.get("kaynak") == "sentetik" and o.get("kategori") in ADET:
                havuz.setdefault(o["kategori"], []).append([m for m in o["mesajlar"] if m["rol"] != "sistem"])
    cikti = []
    for k, n in ADET.items():
        for m in rng.sample(havuz.get(k, []), min(n, len(havuz.get(k, [])))):
            kullanici = [i for i, x in enumerate(m) if x["rol"] == "kullanici"]
            kes = kullanici[-1] if k in SON_TUR else rng.choice(kullanici)
            cikti.append({"id": len(cikti), "kategori": k, "mesajlar": m[:kes + 1]})
    return cikti


def aday_girdisi(dakika: int = 330) -> dict:
    from bulut.kaggle_is import kod_paketi
    return {"kod": kod_paketi(), "sistem": SISTEM_SOHBET_V2, "n": 4, "sicaklik": 0.8, "tekrar_cezasi": 1.15, "token": 120,
            "uzun_token": 260, "uzun_kategori": ["hikaye"], "dakika": dakika}


def _sohbet_metni(mesajlar: list[dict]) -> str:
    return "\n".join(("Kullanıcı: " if m["rol"] == "kullanici" else "Kaan: ") + m["icerik"] for m in mesajlar)


def hakem_girdisi(aday_dosyalari: list[str], gpu: int = 2, dakika: int = 300) -> dict:
    b = {x["id"]: x for x in json.loads((SE / "veri/baglamlar.json").read_text(encoding="utf-8"))}
    konular, kimlik = [], []
    for d in aday_dosyalari:
        for s in open(d, encoding="utf-8"):
            o = json.loads(s)
            if len(o["adaylar"]) != 4:
                continue
            metin = _sohbet_metni(b[o["id"]]["mesajlar"]) + "\n\n" + "\n".join(f"A{i}: {a}" for i, a in enumerate(o["adaylar"], 1))
            konular.append(metin); kimlik.append(o)
    (SE / "hakem").mkdir(parents=True, exist_ok=True)
    (SE / "hakem/adaylar.json").write_text(json.dumps(kimlik, ensure_ascii=False), encoding="utf-8")
    (SE / "hakem/veri").mkdir(exist_ok=True)
    (SE / "hakem/veri/se_konular.json").write_text(json.dumps(konular, ensure_ascii=False), encoding="utf-8")
    parcalar = [[[0, k, 0, 2] for k in range(g, len(konular), gpu)] for g in range(gpu)]
    model = [{"model": "google/gemma-4-12B-it", "gorev": "uret"}]
    return {"sistem": HAKEM_SISTEM, "A": [], "B": [], "dakika": dakika,
            "uret": {"batch": 8, "kategoriler": ["hakem"], "aciklamalar": [""], "konular_dosyasi": "se_konular.json", "usluplar": [""],
                     "sablon": HAKEM_SABLON, "parcalar": parcalar, "sicaklik": 0.2},
            "gpu_isleri": [model for _ in range(gpu)]}


def puanlar(metin: str) -> tuple[list[int], int] | None:
    p = [re.search(rf"A{i}\s*[:=]\s*([1-5])", metin) for i in range(1, 5)]
    e = re.search(r"EN İYİ\s*[:=]\s*A?([1-4])", metin, re.I)
    if not all(p) or not e:
        return None
    return [int(x.group(1)) for x in p], int(e.group(1))


def sec(hakem_dosyalari: list[str], esik: int = 4) -> tuple[list[dict], dict]:
    from veri.yazim import SOZLUK_YOLU, sonlar_yukle, sozluk_yukle, supheli_sozcukler
    sozluk, sonlar = (sozluk_yukle(), sonlar_yukle()) if SOZLUK_YOLU.exists() else (None, None)
    b = {x["id"]: x for x in json.loads((SE / "veri/baglamlar.json").read_text(encoding="utf-8"))}
    adaylar = json.loads((SE / "hakem/adaylar.json").read_text(encoding="utf-8"))
    konu_id = {_sohbet_metni(b[o["id"]]["mesajlar"]) + "\n\n" + "\n".join(f"A{i}: {a}" for i, a in enumerate(o["adaylar"], 1)): o
               for o in adaylar}
    sayac = {"hakem": 0, "bicim": 0, "dusuk": 0, "bos": 0, "yazim": 0, "oyalama": 0, "secilen": 0}
    cikti = []
    for d in hakem_dosyalari:
        for s in open(d, encoding="utf-8"):
            h = json.loads(s); sayac["hakem"] += 1
            o, p = konu_id.get(h["konu"]), puanlar(h["diyalog"])
            if not o or not p:
                sayac["bicim"] += 1; continue
            skor, en_iyi = p
            i = en_iyi - 1 if skor[en_iyi - 1] == max(skor) else skor.index(max(skor))
            cevap = o["adaylar"][i]
            if max(skor) < esik:
                sayac["dusuk"] += 1; continue
            if len(cevap.split()) < 2:
                sayac["bos"] += 1; continue
            if sozluk and supheli_sozcukler(cevap, sozluk, sonlar):
                sayac["yazim"] += 1; continue
            mesajlar = b[o["id"]]["mesajlar"] + [{"rol": "asistan", "icerik": cevap}]
            if oyalama_mi(mesajlar):
                sayac["oyalama"] += 1; continue
            cikti.append({"mesajlar": [{"rol": "sistem", "icerik": SISTEM_SOHBET_V2}] + mesajlar, "kategori": b[o["id"]]["kategori"],
                          "kaynak": "secme_eleme_1", "hakem_puani": max(skor)})
            sayac["secilen"] += 1
    return cikti, sayac


def tekrar_ornegi(n: int = 6000, tohum: int = 2047) -> list[str]:
    """Unutmayı önlemek için SFT-3 verisinden (kaan-sohbet-v7: sohbet, RAG, ayrıntı, konu, hikâye, fıkra) rastgele n satır."""
    satirlar = [s for d in sorted((APP / "workspaces/kaan-sohbet-v7").glob("*.jsonl")) for s in open(d, encoding="utf-8") if s.strip()]
    return random.Random(tohum).sample(satirlar, min(n, len(satirlar)))


def main():
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="komut", required=True)
    alt.add_parser("baglamlar")
    h = alt.add_parser("hakem"); h.add_argument("dosyalar", nargs="+")
    s = alt.add_parser("sec"); s.add_argument("dosyalar", nargs="+"); s.add_argument("--cikti", required=True)
    a = p.parse_args()
    if a.komut == "baglamlar":
        bl = baglamlar()
        (SE / "veri").mkdir(parents=True, exist_ok=True)
        (SE / "veri/baglamlar.json").write_text(json.dumps(bl, ensure_ascii=False), encoding="utf-8")
        shutil.copy(APP / "data/tokenizer_v2/tokenizer.model", SE / "veri/tokenizer.model")
        (SE / "aday_girdi.json").write_text(json.dumps(aday_girdisi()), encoding="utf-8")
        print(len(bl), "bağlam →", SE / "veri")
    elif a.komut == "hakem":
        dosyalar = [f for d in a.dosyalar for f in glob.glob(d, recursive=True)]
        (SE / "hakem_girdi.json").write_text(json.dumps(hakem_girdisi(dosyalar), ensure_ascii=False), encoding="utf-8")
        print("hakem girdisi →", SE / "hakem_girdi.json")
    else:
        dosyalar = [f for d in a.dosyalar for f in glob.glob(d, recursive=True)]
        cikti, sayac = sec(dosyalar)
        Path(APP / a.cikti).parent.mkdir(parents=True, exist_ok=True)
        Path(APP / a.cikti).write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in cikti), encoding="utf-8")
        tekrar = tekrar_ornegi()
        (Path(APP / a.cikti).parent / "tekrar.jsonl").write_text("".join(s if s.endswith("\n") else s + "\n" for s in tekrar), encoding="utf-8")
        print(sayac, "→", a.cikti, f"+ tekrar.jsonl ({len(tekrar)})")


if __name__ == "__main__":
    main()
