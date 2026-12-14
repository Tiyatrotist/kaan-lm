"""Sentetik verideki yazım hatalarını yakalamak için sıklık sözlüğü (kullanıcı üslubu "yazım hatalı" olunca Kaan'a da bulaşıyor).

Sözlük: data/sozluk/kelime_sikligi.txt (sözcük<TAB>sayı; web + Tatoeba + Common Voice + Vikipedi örneğinden, en az ESIK kez görülen
küçük harfli biçimler). Türkçe eklemeli olduğu için nadir ama doğru biçimler de "bilinmeyen" çıkabilir: bu bir RET değil, sentetik
veride (bol olduğu için) temkinli bir eleme ölçüsüdür. İnsan verisinde kullanılmaz.

Kurulum: PYTHONPATH=source python -m veri.yazim kur
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

from cekirdek.metin import turkce_kucuk

APP = Path(__file__).resolve().parents[2]
SOZLUK_YOLU = APP / "data" / "sozluk" / "kelime_sikligi.txt"
ESIK = 3
_SOZCUK = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+")


def bilinmeyen_sozcukler(metin: str, sozluk: set[str]) -> list[str]:
    """Sözlükte olmayan ≥ 4 harfli sözcükler. Cümle ortasında büyük harfle başlayan sözcük özel ad sayılır, denetlenmez."""
    cikti = []
    for e in _SOZCUK.finditer(metin):
        s = e.group()
        if len(s) < 4:
            continue
        onceki = metin[:e.start()].rstrip()
        cumle_basi = not onceki or onceki[-1] in ".!?…:\n\"'"
        if s[0].isupper() and not cumle_basi:
            continue
        if turkce_kucuk(s) not in sozluk:
            cikti.append(turkce_kucuk(s))
    return cikti


# Öğretmen modelin (4-bit) sistemli bozulması: ünlüyle biten köke kaynaştırmasız -in/-ın/-un/-ün ("kahvein", "zihniin", "sonraın").
_BOZULMA = re.compile(r"[aeıioöuüâî](in|ın|un|ün)$")
_CIFT_UNLU = re.compile(r"(aa|ee|ıı|ii|oo|öö|uu|üü)")      # Türkçe sözcükte aynı ünlü yan yana çok nadir (saat, şiir sözlükte zaten var)


_KALIN, _UNLU = set("aıou"), "aeıioöuü"
_DAR = {"a": "ı", "ı": "ı", "o": "u", "u": "u", "e": "i", "i": "i", "ö": "ü", "ü": "ü"}
_ZARF_IYELIK = re.compile(r"(ken|erek|arak|ten|tan|den|dan)(n?[ıiuü]n)$")     # "gerçektenin", "izlerkenin"
_UC_TAMLAYAN = re.compile(r"n([ıiuü])n\1n$")                                   # "ağacınının", "güninin", "dinlenmeninin"


def ek_bozuk(k: str, sozluk) -> bool:
    """2026-11-19 (Gemma 4-bit hikâyeleri): sözlükte olmayan sözcükte en uzun bilinen kökten sonraki ekin ilk ünlüsü kökün son ünlüsüyle
    uyumsuzsa ("insanler", "çadırin", "gününin"), k ile biten çok heceli köke ünlüyle başlayan ek yumuşamasız gelmişse ("köpekin"),
    zarf + tamlayan ya da üçlü tamlayan eki varsa bozuk sayılır. Yalnız BİLİNMEYEN sözcüklere uygulanır (saati, kadınının sözlükte)."""
    if _ZARF_IYELIK.search(k) or _UC_TAMLAYAN.search(k):
        return True
    if any(k[:i] in sozluk and k[i - 1] == "k" and k[i] in _UNLU and sum(c in _UNLU for c in k[:i]) > 1 for i in range(4, len(k) - 1)):
        return True   # yumuşamasız k: "çocukinin", "çiçekinin" (en uzun kök bozuk bir sözlük girdisi olsa da yakalanır)
    for i in range(len(k) - 1, 2, -1):
        kok, ek = k[:i], k[i:]
        if kok not in sozluk:
            continue
        kok_unlu = [c for c in kok if c in _UNLU]
        ek_unlu = [c for c in ek if c in _UNLU]
        if not kok_unlu or not ek_unlu:
            return False
        v, w = kok_unlu[-1], ek_unlu[0]
        if w in "ıiuü" and w != _DAR[v]:
            return True
        if w in "ae" and w != ("a" if v in _KALIN else "e"):
            return True
        return kok[-1] == "k" and len(kok_unlu) > 1 and ek[0] in _UNLU
    return False


def supheli_sozcukler(metin: str, sozluk, sonlar) -> list[str]:
    """Yazım hatası şüphesi: bozulma kalıbına uyan YA DA sözlükte olmayıp kök + bilinen ek sonuyla da açıklanamayan sözcükler."""
    cikti = []
    for k in bilinmeyen_sozcukler(metin, sozluk):
        if _BOZULMA.search(k) or _CIFT_UNLU.search(k) or ek_bozuk(k, sozluk):
            cikti.append(k)
            continue
        aciklanir = any(k[:i] in sozluk and k[i:] in sonlar for i in range(len(k) - 1, 3, -1) if len(k) - i <= 8)
        if not aciklanir:
            cikti.append(k)
    return cikti


@lru_cache(maxsize=1)
def sonlar_yukle() -> frozenset[str]:
    """Sözlükteki sık sözcüklerin (≥ 20 kez) 2–8 harflik son ekleri: Türkçe ek zincirlerinin yaklaşık bir listesi."""
    sonlar = set()
    for s in SOZLUK_YOLU.read_text(encoding="utf-8").splitlines():
        sozcuk, sayi = s.split("\t")
        if int(sayi) >= 20:
            sonlar.update(sozcuk[-n:] for n in range(2, 9) if len(sozcuk) > n + 2)
    return frozenset(sonlar)


@lru_cache(maxsize=1)
def sozluk_yukle() -> frozenset[str]:
    return frozenset(s.split("\t", 1)[0] for s in SOZLUK_YOLU.read_text(encoding="utf-8").splitlines() if s)


def kur(web_satir: int = 1_500_000):
    import bz2
    sayac = Counter()

    def ekle(metin):
        sayac.update(turkce_kucuk(s) for s in _SOZCUK.findall(metin))
    ham = APP / "data" / "ham"
    with open(ham / "web.jsonl", encoding="utf-8") as f:
        for i, satir in enumerate(f):
            if i >= web_satir:
                break
            ekle(json.loads(satir).get("metin", "") if satir.startswith("{") else satir)
    for yol in (ham / "tatoeba" / "tatoeba_tur_temiz.txt", ham / "commonvoice" / "commonvoice_tr_temiz.txt"):
        ekle(yol.read_text(encoding="utf-8"))
    with open(ham / "vikipedi.jsonl", encoding="utf-8") as f:
        for i, satir in enumerate(f):
            if i >= 200_000:
                break
            ekle(json.loads(satir).get("metin", ""))
    SOZLUK_YOLU.parent.mkdir(parents=True, exist_ok=True)
    tut = [(k, v) for k, v in sayac.most_common() if v >= ESIK]
    SOZLUK_YOLU.write_text("".join(f"{k}\t{v}\n" for k, v in tut), encoding="utf-8")
    print(f"{len(sayac)} biçim görüldü, {len(tut)} tanesi ≥{ESIK} → {SOZLUK_YOLU}")


if __name__ == "__main__" and sys.argv[1:] == ["kur"]:
    kur()
