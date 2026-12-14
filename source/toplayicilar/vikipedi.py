"""Türkçe Vikipedi -> data/ham/vikipedi.jsonl

Kaynak: Hugging Face wikimedia/wikipedia (20231101.tr), lisans CC BY-SA 4.0.
Temizlik: kaynakça/dış bağlantı kuyruklarını at, yalnızca Türkçe cümle paragraflarını
tut, kısa (bot) maddeleri ve listeleri ele. En dolu maddeler önce gelecek şekilde sırala.

Kullanım: runtime/venv/bin/python source/toplayicilar/vikipedi.py [--en-fazla-mb 150]
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kalite import paragraflari_suz  # noqa: E402

KAYNAK = Path("/srv/apps/kaan/data/kaynak/vikipedi")
HEDEF = Path("/srv/apps/kaan/data/ham/vikipedi.jsonl")

KUYRUK = re.compile(
    r"^\s*(Kaynakça|Kaynaklar|Dış bağlantılar|Ayrıca bakınız|Notlar|Dipnotlar|Konuyla ilgili yayınlar|"
    r"İleri okumalar|Bibliyografya|Diskografi|Filmografi|Galeri|Eserleri|Kitapları)\s*$",
    re.MULTILINE,
)
ATLA_BASLIK = re.compile(r"(listesi|Listesi|\(anlam ayrımı\)|^\d+$|^Liste)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--en-fazla-mb", type=float, default=150, help="çıktı metninin üst sınırı")
    p.add_argument("--en-az-karakter", type=int, default=600)
    p.add_argument("--madde-basi-karakter", type=int, default=6000)
    a = p.parse_args()

    adaylar = []
    for dosya in sorted(KAYNAK.glob("*.parquet")):
        tablo = pq.read_table(dosya, columns=["title", "text"])
        for baslik, metin in zip(tablo["title"].to_pylist(), tablo["text"].to_pylist()):
            if ATLA_BASLIK.search(baslik):
                continue
            metin = KUYRUK.split(metin, maxsplit=1)[0]
            paragraflar = paragraflari_suz(metin)
            # Her maddeden en fazla ~6000 karakter: uzun maddeler bütçeyi yutmasın, konu çeşitliliği artsın.
            secilen, uz = [], 0
            for prg in paragraflar:
                if uz + len(prg) > a.madde_basi_karakter and secilen:
                    break
                secilen.append(prg)
                uz += len(prg) + 1
            govde = "\n".join(secilen)
            if len(govde) < a.en_az_karakter:
                continue
            adaylar.append((len(govde), baslik, govde))
        print(f"{dosya.name}: toplam aday {len(adaylar)}", flush=True)

    # Rastgele sıra: farklı konulardan dengeli örneklem (tohum sabit -> tekrarlanabilir).
    random.Random(1337).shuffle(adaylar)
    sinir, toplam, n = a.en_fazla_mb * 1e6, 0, 0
    HEDEF.parent.mkdir(parents=True, exist_ok=True)
    with open(HEDEF, "w", encoding="utf-8") as f:
        for uzunluk, baslik, govde in adaylar:
            if toplam + uzunluk > sinir:
                break
            f.write(json.dumps({"metin": f"{baslik}\n\n{govde}", "kaynak": "vikipedi"}, ensure_ascii=False) + "\n")
            toplam += uzunluk
            n += 1
    print(f"yazıldı: {n} madde, {toplam / 1e6:.1f} MB -> {HEDEF}")


if __name__ == "__main__":
    main()
