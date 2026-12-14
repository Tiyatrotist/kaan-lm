"""Kısa günlük cümleler: Tatoeba (CC BY 2.0 FR) ve Common Voice gönüllü cümleleri (CC0) → ön eğitim için düz metin.

Kullanıcı onayı: 2026-10-15 (docs/veri/veri_lisanslari.md). Common Voice'tan YALNIZCA `sentence-collector.txt` alınır
(`wiki.tr.txt` Vikipedi tekrarı, `setimes.txt` lisansı ayrı). Tatoeba Türkçesinin ~%25'i İngilizceden çeviri artığı yabancı
yer tutucu adlar içerir (Tom, Mary, Sami, Layla, Boston…); bu cümleler atılır (Kaan'a yabancı adlarla konuşmayı öğretmesin).

Kullanım: PYTHONPATH=source runtime/venv/bin/python -m toplayicilar.kisa_cumleler   (data/ham/{tatoeba,commonvoice}/ okunur)
"""
from __future__ import annotations

import bz2
import re
from pathlib import Path

from degerlendirme.senaryo import KISISEL_VERI
from toplayicilar.kalite import YABANCI_ALFABE

KOK = Path(__file__).resolve().parents[2] / "data" / "ham"
YABANCI_ADLAR = re.compile(r"\b(Tom|Mary|John|Mari|Sami|Layla|Leyla|Boston|Alice|Bob|Jack|Jane|Ken|Muiriel|Yanni|Skura|Rima)\b")
EN_AZ_SOZCUK = 2


def cumle_uygun_mu(c: str) -> bool:
    c = c.strip()
    return (len(c.split()) >= EN_AZ_SOZCUK and not YABANCI_ADLAR.search(c) and not YABANCI_ALFABE.search(c)
            and not any(d.search(c) for d, _ in KISISEL_VERI))


def main():
    tatoeba = [s.split("\t", 2)[2].strip() for s in bz2.open(KOK / "tatoeba/tur_sentences.tsv.bz2", "rt", encoding="utf-8")
               if s.count("\t") >= 2]
    cv = [s.strip() for s in (KOK / "commonvoice/sentence-collector.txt").read_text(encoding="utf-8").splitlines()]
    for ad, liste, cikti in (("tatoeba", tatoeba, KOK / "tatoeba/tatoeba_tur_temiz.txt"),
                             ("commonvoice", cv, KOK / "commonvoice/commonvoice_tr_temiz.txt")):
        temiz = list(dict.fromkeys(c for c in liste if cumle_uygun_mu(c)))
        cikti.write_text("\n".join(temiz) + "\n", encoding="utf-8")
        print(f"{ad}: {len(liste)} → {len(temiz)} cümle ({len(temiz) / max(len(liste), 1):.0%}), "
              f"~{sum(len(c.split()) for c in temiz) / 1e6:.2f}M sözcük → {cikti.name}")


if __name__ == "__main__":
    main()
