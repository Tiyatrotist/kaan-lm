"""Görev 7: 110M sohbet SFT v5 karışımı (diyalog + kaynaklı soru-cevap + kısa tanım) → tek JSONL.

Oranlar (2026-10-16, plandan sapma): diyalog %60, RAG %25, kısa tanım %15. Planın "%5 kimlik/genel" payı diyaloğa verildi:
eski `kimlik.jsonl` onaylı kişilikle çelişiyor ("bir ekip", "başka modeller de katılacak", "Size nasıl yardımcı olabilirim") ve
`kimlik_genel.jsonl` ile birlikte ticari asistan (Claude) yazımı → proje kuralı gereği yeni eğitime alınmaz. Kimlik, Gemma'nın
ürettiği ~1.400 kimlik diyaloğuyla kapsanır. TDK yasak (veri.diyalog.YASAK_KAYNAKLAR).
Sohbet ve tanım örneklerinin sistem komutu SISTEM_SOHBET_V2'ye çevrilir (bu model yayına girince API de V2'ye geçer); RAG komutu korunur.

Kullanım: PYTHONPATH=source python -m veri.sft_karisim --hedef 40000 --cikti data/sohbet5/sohbet5.jsonl
"""
from __future__ import annotations

import argparse
import json
import tempfile
from collections import Counter
from pathlib import Path

from cekirdek.kisilik import SISTEM_SOHBET_V2
from rag.komut_sablonu import SISTEM_RAG
from veri.diyalog import karistir

APP = Path(__file__).resolve().parents[2]
VARSAYILAN = {
    "diyalog": ([APP / "data/diyalog/ham/sentetik.jsonl", APP / "data/diyalog/ham/insan.jsonl"], 0.60),
    "rag": ([APP / "data/sohbet_rag/rag_sft.jsonl"], 0.25),
    "tanim": ([APP / "data/sohbet/vikipedi_soru.jsonl", APP / "data/sohbet/vikisozluk_30k.jsonl"], 0.15),
}


def kalip_sinirla(ornekler: list[dict], oran: float = 0.02, n: int = 4, tohum: int = 1337, muaf=("kimlik",)) -> list[dict]:
    """Kaan satırlarında diyalogların `oran`ından fazlasında geçen n-gramlar (öğretmenin kalıpları) "aşırı" sayılır; aşırı bir
    kalıbı içeren diyaloglar, o kalıp için kabul sayısı oran×N'ye ulaşınca atılır. Kimlik diyalogları muaf (orada tutarlılık istenir).
    v0.3.3 ölçümü: "seninle sohbet etmek için buradayım" gibi kalıplar distinct-2'yi 0.82 → 0.65 düşürdü."""
    import random
    from degerlendirme.konusma import _ngramlar, _sozcukler

    def kaliplar(o):
        return {g for m in o["mesajlar"] if m["rol"] == "asistan" for g in _ngramlar(_sozcukler(m["icerik"]), n)}
    adaylar = [o for o in ornekler if o.get("kategori") not in muaf]
    df = Counter(g for o in adaylar for g in kaliplar(o))
    sinir = max(1, int(oran * len(ornekler)))
    asiri = {g for g, c in df.items() if c > sinir}
    sira = list(range(len(ornekler)))
    random.Random(tohum).shuffle(sira)
    kabul, sayac = set(), Counter()
    for i in sira:
        o = ornekler[i]
        if o.get("kategori") in muaf:
            kabul.add(i); continue
        g = kaliplar(o) & asiri
        if any(sayac[x] >= sinir for x in g):
            continue
        sayac.update(g)
        kabul.add(i)
    return [o for i, o in enumerate(ornekler) if i in kabul]


def _sistemi_cevir(o: dict) -> dict:
    m = o["mesajlar"]
    if m and m[0]["rol"] == "sistem" and m[0]["icerik"] == SISTEM_RAG:
        return o
    govde = m[1:] if m and m[0]["rol"] == "sistem" else m
    return {**o, "mesajlar": [{"rol": "sistem", "icerik": SISTEM_SOHBET_V2}] + govde}


def karisim_uret(kaynaklar: dict[str, tuple[list[Path], float]], hedef: int, cikti: Path, tohum: int = 1337,
                 kalip_orani: float = 0.0) -> list[dict]:
    """Her grup birden çok dosyadan oluşabilir: dosyalar önce birleştirilir, sonra veri.diyalog.karistir ile ağırlıklı karıştırılır."""
    with tempfile.TemporaryDirectory() as gecici:
        tek = {}
        for ad, (dosyalar, w) in kaynaklar.items():
            satirlar = [s for d in dosyalar if Path(d).exists() for s in Path(d).read_text(encoding="utf-8").splitlines() if s.strip()]
            if ad == "diyalog" and kalip_orani:
                once = len(satirlar)
                satirlar = [json.dumps(o, ensure_ascii=False) for o in kalip_sinirla([json.loads(x) for x in satirlar], oran=kalip_orani)]
                print(f"kalıp sınırı: diyalog {once} → {len(satirlar)}")
            yol = Path(gecici) / f"{ad}.jsonl"
            yol.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
            tek[ad] = (yol, w)
        ornekler = [_sistemi_cevir(o) for o in karistir(tek, hedef, tohum=tohum)]
    Path(cikti).parent.mkdir(parents=True, exist_ok=True)
    Path(cikti).write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in ornekler), encoding="utf-8")
    return ornekler


def main():
    p = argparse.ArgumentParser(description="SFT v5 karışımı")
    p.add_argument("--hedef", type=int, default=40000)
    p.add_argument("--cikti", default=str(APP / "data/sohbet5/sohbet5.jsonl"))
    p.add_argument("--kalip-orani", type=float, default=0.0, help="0.02: Kaan kalıpları diyalogların en çok %%2'sinde (kimlik muaf)")
    a = p.parse_args()
    o = karisim_uret(VARSAYILAN, a.hedef, Path(a.cikti), kalip_orani=a.kalip_orani)
    print(f"{len(o)} örnek → {a.cikti}")
    print("grup:", dict(Counter(x["_kaynak"] for x in o)))
    print("kategori (diyalog):", dict(Counter(x.get("kategori", "-") for x in o if x["_kaynak"] == "diyalog").most_common()))


if __name__ == "__main__":
    main()
