"""Türkçe Vikisözlük -> data/ham/vikisozluk.jsonl + data/sohbet/vikisozluk_tanimlar.jsonl

Kaynak: dumps.wikimedia.org trwiktionary (CC BY-SA 4.0). Vikisözlük'te birçok dilin
maddesi vardır; yalnızca "==Türkçe==" bölümleri alınır. Tanım satırları (# ...),
örnek cümleler (#* {{örnek|...}}, {{kt|...|tanıklık=...}}) ve eş anlamlılar çıkarılır.
Çıktı biçimi tdk_metne.py ile aynıdır (25 maddelik "sözlük sayfaları" + soru-cevap örnekleri).

Kullanım: runtime/venv/bin/python source/toplayicilar/vikisozluk.py
"""

from __future__ import annotations

import bz2
import json
import random
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import mwparserfromhell

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kalite import YABANCI_ALFABE  # noqa: E402
from kalite import ISARET_ARTIGI  # noqa: E402
from tdk_metne import ORNEK_SORULARI, SISTEM, TANIM_SORULARI, nokta  # noqa: E402

KAYNAK = Path("/srv/apps/kaan/data/kaynak/vikisozluk/trwiktionary.xml.bz2")
HAM = Path("/srv/apps/kaan/data/ham/vikisozluk.jsonl")
SOHBET = Path("/srv/apps/kaan/data/sohbet/vikisozluk_tanimlar.jsonl")

TURKCE_BOLUM = re.compile(r"^==\s*Türkçe\s*==\s*$(.*?)(?=^==[^=].*==\s*$|\Z)", re.MULTILINE | re.DOTALL)
TUR_BASLIGI = re.compile(r"^===\s*([^=]+?)\s*===\s*$")
SOZCUK_TURLERI = {"Ad", "Fiil", "Sıfat", "Zarf", "Zamir", "Bağlaç", "Edat", "Ünlem", "Özel ad",
                  "Deyim", "Atasözü", "Sonek", "Önek", "Ek", "Sayı", "İlgeç", "Kısaltma", "Ad öbeği"}


def sablon_coz(metin: str) -> str:
    """Vikisözlük şablonlarını düz metne çevirir; tanınmayanları siler."""
    kod = mwparserfromhell.parse(metin)
    for s in kod.filter_templates(recursive=False):
        ad = str(s.name).strip().lower()
        konum = [str(p.value).strip() for p in s.params if not p.showkey]
        try:
            if ad == "t":  # {{t|dil=tr|alan1|alan2}} -> (alan1, alan2)
                deger = f"({', '.join(konum)})" if konum else ""
            elif ad == "örnek":
                deger = konum[0] if konum else ""
            elif ad == "kt" and s.has("tanıklık"):
                deger = str(s.get("tanıklık").value).strip()
            elif ad in {"eş anlamlılar", "zıt anlamlılar"}:
                deger = ("Eş anlamlıları: " if ad.startswith("eş") else "Zıt anlamlıları: ") + ", ".join(konum[1:])
            elif ad in {"b", "bağ", "l"}:
                deger = konum[-1] if konum else ""
            else:
                deger = ""
            kod.replace(s, deger)
        except ValueError:
            pass
    duz = kod.strip_code(normalize=True, collapse=True)
    duz = duz.replace("'''", "").replace("''", "")
    return re.sub(r"\s+", " ", duz).strip(" ;,")


def sablonlari_birlestir(bolum: str) -> str:
    """Birden çok satıra yayılan {{...}} şablonlarını tek satıra indirir (süslü parantezler dengelenene dek)."""
    cikti, tampon, derinlik = [], [], 0
    for satir in bolum.split("\n"):
        if derinlik > 0:
            tampon.append(satir.strip())
        else:
            tampon = [satir]
        derinlik += satir.count("{{") - satir.count("}}")
        if derinlik <= 0:
            derinlik = 0
            cikti.append(" ".join(tampon))
            tampon = []
    if tampon:  # dengelenmemiş (bozuk) şablon: olduğu gibi bırak, süzgeç atar
        cikti.append(" ".join(tampon))
    return "\n".join(cikti)


def turkce_bolumu_isle(baslik: str, bolum: str) -> tuple[str, list[tuple[str, list[str]]]]:
    satirlar, anlamlar, tur = [], [], None
    for satir in sablonlari_birlestir(bolum).split("\n"):
        t = TUR_BASLIGI.match(satir.strip())
        if t:
            tur = t.group(1).strip() if t.group(1).strip() in SOZCUK_TURLERI else None
            continue
        if tur is None:
            continue
        if satir.startswith("#") and not satir.startswith(("#*", "#:")):  # tanım
            anlam = sablon_coz(satir.lstrip("#").strip())
            if ISARET_ARTIGI.search(anlam):
                continue
            if len(anlam.split()) < 2 and not anlam.startswith("("):
                continue
            if len(re.sub(r"^\([^)]*\)\s*", "", anlam).split()) < 1:
                continue
            anlamlar.append((anlam, [], tur))
            satirlar.append(f"{len(anlamlar)}. ({tur.lower()}) {nokta(anlam)}")
        elif satir.startswith("#*") and anlamlar:  # örnek / eş anlamlılar
            ornek = sablon_coz(satir[2:].strip()).strip('"“” -')
            if ISARET_ARTIGI.search(ornek):
                continue
            ornek = re.sub(r'"\s*-\s*[^"]+$', "", ornek).strip('"“” ')  # "...cümle" - Yazar
            if len(ornek.split()) < 2:
                continue
            if ornek.startswith(("Eş anlamlıları", "Zıt anlamlıları")):
                satirlar.append(f"   {nokta(ornek)}")
            else:
                satirlar.append(f"   Örnek: \"{ornek}\"")
                anlamlar[-1][1].append(ornek)
    metin = baslik + "\n" + "\n".join(satirlar) if anlamlar else ""
    return metin, [(re.sub(r"^\([^)]*\)\s*", "", a), o) for a, o, _ in anlamlar]


def main():
    rnd = random.Random(42)
    n_sayfa = n_madde = n_sohbet = 0
    sayfa: list[str] = []
    HAM.parent.mkdir(parents=True, exist_ok=True)
    with bz2.open(KAYNAK, "rb") as g, open(HAM, "w", encoding="utf-8") as f_ham, \
            open(SOHBET, "w", encoding="utf-8") as f_soh:
        etiket = None
        for _, el in ET.iterparse(g, events=("end",)):
            if not el.tag.endswith("page"):
                continue
            etiket = etiket or el.tag[: -len("page")]
            n_sayfa += 1
            ns = el.findtext(f"{etiket}ns")
            baslik = el.findtext(f"{etiket}title") or ""
            wiki = el.findtext(f"{etiket}revision/{etiket}text") or ""
            el.clear()
            if ns != "0" or YABANCI_ALFABE.search(baslik) or re.search(r"[qwxQWX]", baslik):
                continue
            bolum = TURKCE_BOLUM.search(wiki)
            if not bolum:
                continue
            metin, anlamlar = turkce_bolumu_isle(baslik, bolum.group(1))
            anlamlar = [(a, o) for a, o in anlamlar if a]
            if not metin or not anlamlar or YABANCI_ALFABE.search(metin):
                continue
            n_madde += 1
            sayfa.append(metin)
            if len(sayfa) == 25:
                f_ham.write(json.dumps({"metin": "\n\n".join(sayfa), "kaynak": "vikisozluk"}, ensure_ascii=False) + "\n")
                sayfa = []
            anlam = anlamlar[0][0]
            if len(anlam.split()) >= 2:
                cevap = nokta(anlam[0].upper() + anlam[1:]) if anlam[0].islower() and anlam[0] not in "ıi" else nokta(anlam)
                f_soh.write(json.dumps({"mesajlar": [
                    {"rol": "sistem", "icerik": SISTEM},
                    {"rol": "kullanici", "icerik": rnd.choice(TANIM_SORULARI).format(k=baslik)},
                    {"rol": "asistan", "icerik": cevap}]}, ensure_ascii=False) + "\n")
                n_sohbet += 1
            ornekler = [o for _, oo in anlamlar for o in oo]
            if ornekler and rnd.random() < 0.5:
                f_soh.write(json.dumps({"mesajlar": [
                    {"rol": "sistem", "icerik": SISTEM},
                    {"rol": "kullanici", "icerik": rnd.choice(ORNEK_SORULARI).format(k=baslik)},
                    {"rol": "asistan", "icerik": nokta(rnd.choice(ornekler))}]}, ensure_ascii=False) + "\n")
                n_sohbet += 1
        if sayfa:
            f_ham.write(json.dumps({"metin": "\n\n".join(sayfa), "kaynak": "vikisozluk"}, ensure_ascii=False) + "\n")
    print(f"{n_sayfa} sayfa tarandı, {n_madde} Türkçe madde -> {HAM}\n{n_sohbet} sohbet örneği -> {SOHBET}")


if __name__ == "__main__":
    main()
