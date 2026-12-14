"""Türkçe Vikikaynak -> data/ham/vikikaynak.jsonl

Kaynak: dumps.wikimedia.org trwikisource (telifi dolmuş / kamu malı eserler: türküler,
maniler, ağıtlar, şiirler, tarihi belgeler, sözleşmeler). Lisans: kamu malı / CC BY-SA.
Yalnızca ana ad alanı (ns=0) alınır; taranmış "Sayfa:" OCR sayfaları, şablonlar, kategoriler atlanır.
Şiir satırları kısa olduğundan süzgeç belge düzeyinde uygulanır.

Kullanım: runtime/venv/bin/python source/toplayicilar/vikikaynak.py
"""

from __future__ import annotations

import bz2
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import mwparserfromhell

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kalite import YABANCI_ALFABE, turkce_mi  # noqa: E402

KAYNAK = Path("/srv/apps/kaan/data/kaynak/vikikaynak/trwikisource.xml.bz2")
HEDEF = Path("/srv/apps/kaan/data/ham/vikikaynak.jsonl")
# Gerçek kişiler hakkında suçlama içeren dava belgeleri ve siyasi savunmalar alınmaz:
# model gerçek insanlar hakkında iddia üretmeyi öğrenmesin.
DISLA = re.compile(r"iddianame|savunması|davası|gerekçeli karar|Araştırma Komisyonu|Kapatılması", re.IGNORECASE)


def temizle(wikimetin: str) -> str:
    kod = mwparserfromhell.parse(wikimetin)
    for sablon in kod.filter_templates(recursive=False):  # başlık/gezinti şablonları
        try:
            kod.remove(sablon)
        except ValueError:
            pass
    metin = kod.strip_code(normalize=True, collapse=True)
    metin = re.sub(r"\[\[(Kategori|Category|Dosya|File|Resim):[^\]]*\]\]", "", metin)
    metin = re.sub(r"<[^>]+>", "", metin)
    satirlar = [s.strip() for s in metin.split("\n")]
    satirlar = [s for s in satirlar if s and not s.startswith(("Kategori:", "thumb", "|", "{", "!"))]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(satirlar)).strip()


def main():
    ns_etiketi = None
    n, alinan, toplam = 0, 0, 0
    HEDEF.parent.mkdir(parents=True, exist_ok=True)
    with bz2.open(KAYNAK, "rb") as g, open(HEDEF, "w", encoding="utf-8") as f:
        for _, el in ET.iterparse(g, events=("end",)):
            if not el.tag.endswith("page"):
                continue
            ns_etiketi = ns_etiketi or el.tag[: -len("page")]
            n += 1
            ns = el.findtext(f"{ns_etiketi}ns")
            baslik = el.findtext(f"{ns_etiketi}title") or ""
            metin = el.findtext(f"{ns_etiketi}revision/{ns_etiketi}text") or ""
            el.clear()
            if DISLA.search(baslik):
                continue
            if ns != "0" or metin.lower().startswith("#yönlendirme") or metin.lower().startswith("#redirect"):
                continue
            govde = temizle(metin)
            if len(govde) < 200 or YABANCI_ALFABE.search(govde):
                continue
            if not turkce_mi(govde, en_az_puan=0.04):
                continue
            f.write(json.dumps({"metin": f"{baslik}\n\n{govde}", "kaynak": "vikikaynak"}, ensure_ascii=False) + "\n")
            alinan += 1
            toplam += len(govde)
    print(f"{n} sayfa tarandı, {alinan} eser alındı, {toplam / 1e6:.1f} MB -> {HEDEF}")


if __name__ == "__main__":
    main()
