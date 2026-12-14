"""Toplayıcıların ortak kalite ve Türkçelik süzgeci.

Kullanıcının tek kesin sınırı: veri kalitesi düşük olmayacak ve TAMAMEN Türkçe olacak.
Bu modül bunu paragraf düzeyinde uygular:
  * Türkçe işlev kelimeleri (ve, bir, bu, ile, için...) oranı yeterli mi?
  * Latin dışı alfabe (Kiril, Yunan, Arap, Çin...) neredeyse hiç yok mu?
  * Liste / tablo / tek kelimelik satır değil, gerçek bir cümle mi?
Ders: dersler/02-veri.md
"""

from __future__ import annotations

import re

# Türkçede çok sık geçen işlev kelimeleri: bir metnin Türkçe olduğunun en güçlü işareti.
ISLEV_KELIMELERI = set("""
ve bir bu da de ile için olarak olan gibi daha en çok ise ki ne o şu her kadar sonra önce
ama fakat ancak veya ya hem değil var yok olup oldu olduğu olduğunu olarak tarafından
üzerine arasında içinde göre kendi büyük yeni ilk iki üç sonra bunu bunun onun onlar
""".split())

# Türkçe metinde beklenmeyen alfabeler (Latin dışı).
YABANCI_ALFABE = re.compile(r"[Ͱ-ϿЀ-ӿ֐-׿؀-ۿ฀-๿぀-ヿ一-鿿가-힯]")
# Türkçede olmayan Latin harfleri (q, w, x Türkçe kelimelerde neredeyse hiç geçmez).
YABANCI_LATIN = re.compile(r"[qwxQWXäßåøæéèêàñ]")   # â Türkçedir (rüzgâr, hâlâ, kâr)
# Wiki/HTML işaretleme artıkları: şablon, bağlantı, referans, "alan=değer" kalıntıları
ISARET_ARTIGI = re.compile(r"\{\{|\}\}|\[\[|\]\]|\|\s*\w+\s*=|<ref|</?\w+>|&nbsp;|&amp;|&quot;")
KELIME = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüÂÎÛâîû]+")


def kelimeler(metin: str) -> list[str]:
    return KELIME.findall(metin)


def turkce_puani(metin: str) -> float:
    """0-1 arası: işlev kelimesi oranı (Türkçe düzyazıda tipik olarak 0.12-0.25)."""
    k = [w.lower().replace("I", "ı") for w in kelimeler(metin)]
    if not k:
        return 0.0
    return sum(1 for w in k if w in ISLEV_KELIMELERI) / len(k)


def turkce_mi(metin: str, en_az_puan: float = 0.06) -> bool:
    if not metin:
        return False
    if len(YABANCI_ALFABE.findall(metin)) > 0.002 * len(metin):
        return False
    k = kelimeler(metin)
    if not k:
        return False
    yabanci = sum(1 for w in k if YABANCI_LATIN.search(w))
    if yabanci / len(k) > 0.04:  # yabancı isimlere biraz tolerans
        return False
    ozel = sum(1 for h in metin if h in "çğıöşüÇĞİÖŞÜ")
    harf = sum(1 for h in metin if h.isalpha())
    if harf and ozel / harf < 0.02:  # Türkçe metinde bu harfler ~%7-10 civarıdır
        return False
    return turkce_puani(metin) >= en_az_puan


def cumle_paragrafi_mi(satir: str, en_az_kelime: int = 8) -> bool:
    """Liste maddesi, başlık, tablo satırı değil; noktalama ile biten gerçek bir paragraf mı?"""
    satir = satir.strip()
    if ISARET_ARTIGI.search(satir):
        return False
    if len(kelimeler(satir)) < en_az_kelime:
        return False
    if not satir.endswith((".", "!", "?", "…", ":", '"', "»", ")")):
        return False
    rakam = sum(1 for h in satir if h.isdigit())
    if rakam > 0.15 * len(satir):
        return False
    return True


def paragraflari_suz(metin: str) -> list[str]:
    """Metni satırlara bölüp yalnızca kaliteli, Türkçe paragrafları döndürür."""
    iyi = []
    for satir in metin.split("\n"):
        satir = re.sub(r"\s+", " ", satir).strip()
        if cumle_paragrafi_mi(satir) and turkce_mi(satir):
            iyi.append(satir)
    return iyi
