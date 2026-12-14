"""Türkçe metin temizleme ve normalizasyon.

Neden ayrı bir modül? Çünkü Python'un .lower() fonksiyonu Türkçeyi BİLMEZ:
    "IŞIK".lower()  -> "işik"   (yanlış! doğrusu "ışık")
    "İstanbul".lower() -> "i̇stanbul" (gizli bir nokta karakteri ekler!)
Modeli bu hatalarla beslersek aynı kelimeyi iki farklı şekilde öğrenir.
Ders: dersler/02-veri.md
"""

from __future__ import annotations

import re
import unicodedata

_BUYUK_KUCUK = str.maketrans({"I": "ı", "İ": "i"})
_KUCUK_BUYUK = str.maketrans({"i": "İ", "ı": "I"})

# Görünmez / sorunlu karakterler: sıfır genişlikli boşluk, BOM, yumuşak tire vb.
_GORUNMEZ = re.compile("[​‌‍⁠﻿­]")
_COKLU_BOSLUK = re.compile(r"[ \t ]+")
_COKLU_SATIR = re.compile(r"\n{3,}")

# Tırnak ve tire birliği: aynı anlamdaki farklı karakterleri tek biçime indiriyoruz.
_ESDEGER = str.maketrans({
    "‘": "'", "’": "'", "‚": "'", "′": "'",
    "“": '"', "”": '"', "„": '"', "«": '"', "»": '"',
    "–": "-", "—": "-", "−": "-",
    "…": "...",
})


def turkce_kucuk(metin: str) -> str:
    """Türkçe kurallarıyla küçük harfe çevirir (I->ı, İ->i)."""
    return metin.translate(_BUYUK_KUCUK).lower()


def turkce_buyuk(metin: str) -> str:
    """Türkçe kurallarıyla büyük harfe çevirir (i->İ, ı->I)."""
    return metin.translate(_KUCUK_BUYUK).upper()


def normalize_et(metin: str) -> str:
    """Eğitime girecek her metne uygulanan temel temizlik.

    Büyük/küçük harfi DEĞİŞTİRMİYORUZ: model "Ankara" ile "ankara" farkını
    (özel isim / cins isim) öğrenebilmeli.
    """
    # NFC: "ş" harfi bazen "s + çengel" olarak iki karakterle yazılır; tek karaktere birleştir.
    metin = unicodedata.normalize("NFC", metin)
    metin = _GORUNMEZ.sub("", metin)
    metin = metin.translate(_ESDEGER)
    metin = metin.replace("\r\n", "\n").replace("\r", "\n")
    metin = _COKLU_BOSLUK.sub(" ", metin)
    metin = "\n".join(satir.strip() for satir in metin.split("\n"))
    metin = _COKLU_SATIR.sub("\n\n", metin)
    return metin.strip()


def turkce_orani(metin: str) -> float:
    """Metindeki Türkçeye özgü harflerin oranına bakan kaba bir dil kontrolü.

    SİZİN SIRANIZ: Bu çok basit bir sezgisel yöntem. Veri setiniz büyüdükçe daha iyi
    bir dil tespit yöntemiyle (ör. fastText lid modeli) değiştirebilirsiniz.
    """
    harfler = [h for h in metin if h.isalpha()]
    if not harfler:
        return 0.0
    ozel = sum(1 for h in harfler if h in "çğıöşüÇĞİÖŞÜ")
    return ozel / len(harfler)


def kaliteli_mi(metin: str, en_az_karakter: int = 50, en_az_turkce_orani: float = 0.02) -> bool:
    """Bir belgenin eğitime alınıp alınmayacağına karar veren basit süzgeç.

    SİZİN SIRANIZ: Eşikleri kendi verinize göre ayarlayın; yeni kurallar ekleyin
    (tekrar eden satırlar, reklam metinleri, çok fazla rakam vb.).
    """
    if len(metin) < en_az_karakter:
        return False
    if turkce_orani(metin) < en_az_turkce_orani:
        return False
    return True
