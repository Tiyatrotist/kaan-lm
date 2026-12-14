"""Tavlama verisi (v0.4, Görev 12 sonu): ön eğitimin son ~%10'u kadar adımda (2.000 adım × 262k ≈ 524 M token) karışım yüksek
kaliteye kayar — spec: source/docs/superpowers/specs/2026-10-16-v04-genisletme.md (B). Öğrenme oranı config/kaan-orta-tavlama.yaml'da
sıfıra iner; eğitim kodu değişmez (on_egitim son.pt'den 21.500'den sürer).

Karışım ≈ yarı küçük/temiz kaynak (Vikipedi, Vikikaynak, Vikisözlük, diyalog, Tatoeba/CV, matematik; tekrarlı), yarı web
(derleme_v3 seçimi: konuşma biçimli belgeler önce). Belleten/TDK YOK (yasak kaynak).

  agir.sh tavlama-veri env PYTHONPATH=source runtime/venv/bin/python -m veri.tavlama   (-I olmaz: PYTHONPATH yok sayılır)
"""
from __future__ import annotations

import argparse
from pathlib import Path

from veri.derleme_v3 import APP, Kaynak, derle, istatistik_md

D = APP / "data"


def kaynaklar(matematik_adet: int = 100_000) -> list[Kaynak]:
    return [
        Kaynak("vikipedi", "jsonl", [str(D / "ham/vikipedi.jsonl")], tekrar=2),
        Kaynak("vikikaynak", "jsonl", [str(D / "ham/vikikaynak.jsonl")], tekrar=3),
        Kaynak("vikisozluk", "jsonl", [str(D / "ham/vikisozluk.jsonl")], tekrar=2),
        Kaynak("diyalog", "diyalog", [str(D / "diyalog/ham/sentetik.jsonl"), str(D / "diyalog/ham/sentetik_1.jsonl")], tekrar=3),
        Kaynak("tatoeba_cv", "cumle", [str(D / "ham/tatoeba/tatoeba_tur_temiz.txt"),
                                      str(D / "ham/commonvoice/commonvoice_tr_temiz.txt")], tekrar=2),
        Kaynak("matematik", "matematik", [], adet=matematik_adet, tekillestir=False),
        Kaynak("web", "web", [str(D / "ham/web.jsonl")]),
    ]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--derleme", default=str(D / "ham_tavlama/derleme"))
    p.add_argument("--islenmis", default=str(D / "islenmis_tavlama"))
    p.add_argument("--gecici", default=str(APP / "tmp/tavlama_derleme"))
    p.add_argument("--hedef", type=float, default=5.4e8)
    a = p.parse_args()
    ist = derle(kaynaklar(), Path(a.derleme), int(a.hedef), Path(a.gecici), isci=3)
    print(istatistik_md(ist), flush=True)      # derle ISTATISTIK.md'yi de yazar

    from cekirdek.tokenizer import Tokenizer
    from cekirdek.veri import veri_hazirla
    print(veri_hazirla(a.derleme, a.islenmis, Tokenizer(str(D / "tokenizer_v2/tokenizer.model")), dogrulama_orani=0.01), flush=True)


if __name__ == "__main__":
    main()
