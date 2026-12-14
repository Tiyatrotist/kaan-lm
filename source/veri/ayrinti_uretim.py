"""Kaynaklı AYRINTI soruları (v0.4 SFT-2, BLUEPRINT 6c-b): "X'in annesi / nüfusu / ne zaman / nerede" türü sorular, maddenin GİRİŞ
DIŞI pasajlarından. Öğretmen (Gemma-4-12B-it) pasajdan tek soru + kısa cevap yazar; burada RAG örneğine çevrilir.

1) girdi: bilgi_v2.db'den rastgele giriş-dışı Vikipedi pasajları → tmp/ayrinti/konular.json (Kaggle veri kümesi) + uretim girdisi.
   Ayrıntı ölçüsünün (data/degerlendirme/ayrinti_sorulari.jsonl) maddeleri DIŞARIDA bırakılır.
2) birlestir: Gemma çıktısı → SORU/CEVAP ayrıştır → cevabın sayı/özel adları pasajda mı (uydurma süzgeci) → kaynaklar = hedef pasaj +
   aynı maddeden 2 pasaj (karışık). %20 olumsuz: hedef çıkarılır, kalan kaynaklarda cevap izi yoksa "Verilen kaynaklarda bu bilgi yok."

  PYTHONPATH=source python -m veri.ayrinti_uretim girdi --adet 8000
  PYTHONPATH=source python -m veri.ayrinti_uretim birlestir workspaces/ayrinti-uretim-1/**/uret_gpu*.jsonl --cikti data/sohbet_rag/ayrinti_sft.jsonl
"""
from __future__ import annotations

import argparse
import glob
import json
import random
import re
import sqlite3
from pathlib import Path

from rag.komut_sablonu import BILMIYOR, SISTEM_RAG, kes, kullanici_mesaji

APP = Path(__file__).resolve().parents[2]
DB = APP / "data/rag/bilgi_v2.db"
KLASOR = APP / "tmp/ayrinti"
SISTEM_HAZIRLAYICI = "Sen dikkatli bir Türkçe veri hazırlayıcısısın. Yalnızca verilen metindeki bilgiyi kullanırsın, asla bilgi eklemezsin."
SABLON = ("Madde ve metin:\n{konu}\n\n"
          "Bu metne dayanarak bir kullanıcının sorabileceği TEK bir ayrıntı sorusu yaz. Cevabı metinde açıkça geçsin (kişi, yer, tarih, "
          "sayı ya da ad). Soru maddenin konusunu adıyla ansın ve metni görmeyen biri için de anlaşılır olsun ('bu metinde', "
          "'yukarıda' gibi sözler kullanma). Sonra cevabı metindeki bilgiyle tek kısa cümleyle yaz; metinde olmayan hiçbir şey ekleme.\n"
          "Yalnızca şu biçimde yaz:\nSORU: ...\nCEVAP: ...")
_IZ = re.compile(r"\d+|[A-ZÇĞİÖŞÜ][\wçğıöşü]{2,}")      # cevaptaki sayılar ve büyük harfle başlayan sözcükler


def _db():
    return sqlite3.connect(f"file:{DB}?mode=ro", uri=True)


def _test_basliklari() -> set[str]:
    sorular = [json.loads(s)["soru"] for s in open(APP / "data/degerlendirme/ayrinti_sorulari.jsonl", encoding="utf-8") if s.strip()]
    return {w.strip("?'’").split("'")[0] for s in sorular for w in s.split() if w[:1].isupper()}


def girdi(adet: int, tohum: int = 2042, gpu: int = 2, dakika: int = 240) -> dict:
    rng, c, yasak = random.Random(tohum), _db(), _test_basliklari()
    enbuyuk = c.execute("select max(id) from pasaj").fetchone()[0]
    secilen, gorulen = [], set()
    while len(secilen) < adet:
        for i, baslik, govde in c.execute(
                "select id, baslik, govde from pasaj where id in (%s) and kaynak='Vikipedi' and giris=0 and onem>=3000 "
                "and length(govde) between 220 and 700" % ",".join(str(rng.randint(1, enbuyuk)) for _ in range(2000))):
            if baslik in gorulen or any(y and y in baslik for y in yasak):
                continue
            gorulen.add(baslik)
            secilen.append({"id": i, "baslik": baslik, "govde": govde})
    secilen = secilen[:adet]
    KLASOR.mkdir(parents=True, exist_ok=True)
    (KLASOR / "pasajlar.json").write_text(json.dumps(secilen, ensure_ascii=False), encoding="utf-8")
    (KLASOR / "veri" / "ayrinti_konular.json").parent.mkdir(exist_ok=True)
    (KLASOR / "veri" / "ayrinti_konular.json").write_text(json.dumps([f"{p['baslik']}\n{p['govde']}" for p in secilen], ensure_ascii=False), encoding="utf-8")
    parcalar = [[[0, k, 0, 2] for k in range(g, adet, gpu)] for g in range(gpu)]   # [kategori, konu, üslup, satır]; satır 2 → 120 token
    model = [{"model": "google/gemma-4-12B-it", "gorev": "uret"}]
    return {"sistem": SISTEM_HAZIRLAYICI, "A": [], "B": [], "dakika": dakika,
            "uret": {"batch": 16, "kategoriler": ["ayrinti"], "aciklamalar": [""], "konular_dosyasi": "ayrinti_konular.json",
                     "usluplar": [""], "sablon": SABLON, "parcalar": parcalar, "sicaklik": 0.6},
            "gpu_isleri": [model for _ in range(gpu)]}


def ayristir(metin: str) -> tuple[str, str] | None:
    s = re.search(r"SORU:\s*(.+?)\s*\n+\s*CEVAP:\s*(.+)", metin, re.S)
    if not s:
        return None
    soru, cevap = s.group(1).strip(), s.group(2).strip().split("\n")[0].strip()
    if not soru.endswith("?") or len(soru) > 160 or len(cevap) > 300 or re.search(r"\bmetin|yukarıda", soru, re.I):
        return None
    return soru, cevap


def izler(cevap: str, soru: str) -> set[str]:
    """Cevabın soruda olmayan sayı/özel ad izleri (sorudaki adlar zaten kaynakta olacağından sayılmaz; cümle başı büyük harfi ad değildir)."""
    ilk = cevap.split(maxsplit=1)[0] if cevap.split() else ""
    return {w for w in _IZ.findall(cevap) if w not in soru and not (ilk.startswith(w) and not w.isdigit())}


def birlestir(dosyalar: list[str], tohum: int = 2043, olumsuz_orani: float = 0.2) -> tuple[list[dict], dict]:
    rng, c = random.Random(tohum), _db()
    pasajlar = {p["baslik"]: p for p in json.loads((KLASOR / "pasajlar.json").read_text(encoding="utf-8"))}
    sayac = {"ham": 0, "bicim": 0, "uydurma": 0, "olumlu": 0, "olumsuz": 0, "olumsuz_atlanan": 0}
    cikti = []
    for d in dosyalar:
        for satir in open(d, encoding="utf-8"):
            o = json.loads(satir)
            sayac["ham"] += 1
            baslik = o["konu"].split("\n", 1)[0]
            p, sc = pasajlar.get(baslik), ayristir(o["diyalog"])
            if not p or not sc:
                sayac["bicim"] += 1; continue
            soru, cevap = sc
            iz = izler(cevap, soru)
            if not iz or any(w not in kes(p["govde"]) for w in iz):   # model pasajın kes()'lenmiş hâlini görür
                sayac["uydurma"] += 1; continue
            digerleri = [{"baslik": b, "govde": g} for b, g in c.execute(
                "select baslik, govde from pasaj where id between ? and ? and baslik=? and id!=? order by giris desc, id limit 6",
                (p["id"] - 40, p["id"] + 40, baslik, p["id"]))]   # baslik'ta dizin yok; bir maddenin pasajları ardışık kimliklerde
            digerleri = rng.sample(digerleri, min(2, len(digerleri)))
            hedef = {"baslik": baslik, "govde": p["govde"]}
            if rng.random() < olumsuz_orani and digerleri:
                if any(w in k["govde"] for k in digerleri for w in iz):
                    sayac["olumsuz_atlanan"] += 1; continue
                kaynaklar, asistan = digerleri, BILMIYOR
                sayac["olumsuz"] += 1
            else:
                kaynaklar = digerleri + [hedef]
                rng.shuffle(kaynaklar)
                asistan = cevap
                sayac["olumlu"] += 1
            cikti.append({"kategori": "ayrinti", "mesajlar": [{"rol": "sistem", "icerik": SISTEM_RAG},
                          {"rol": "kullanici", "icerik": kullanici_mesaji(soru, kaynaklar)}, {"rol": "asistan", "icerik": asistan}]})
    return cikti, sayac


def main():
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="komut", required=True)
    g = alt.add_parser("girdi"); g.add_argument("--adet", type=int, default=8000); g.add_argument("--cikti", default="tmp/ayrinti/uretim_girdi.json")
    b = alt.add_parser("birlestir"); b.add_argument("dosyalar", nargs="+"); b.add_argument("--cikti", default="data/sohbet_rag/ayrinti_sft.jsonl")
    a = p.parse_args()
    if a.komut == "girdi":
        Path(APP / a.cikti).write_text(json.dumps(girdi(a.adet), ensure_ascii=False), encoding="utf-8")
        print(a.cikti, a.adet, "pasaj")
    else:
        dosyalar = [f for d in a.dosyalar for f in glob.glob(d, recursive=True)]
        cikti, sayac = birlestir(dosyalar)
        Path(APP / a.cikti).write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in cikti), encoding="utf-8")
        print(sayac, "→", a.cikti)


if __name__ == "__main__":
    main()
