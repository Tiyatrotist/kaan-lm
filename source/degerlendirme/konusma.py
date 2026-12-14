"""Kaan-Konuşma-Test ölçüleri: döngü, tekrar, çeşitlilik ve senaryo koşucusu (yalnızca standart kütüphane + cekirdek.metin).

DIŞ KULLANICI: kapı yönetim paneli (products/kapi) `dongu_var_mi`, `tekrar_ngram_orani`, `rapor` adlarını salt-okunur içe
aktarır. Bu adları/imzaları değiştirirsen kapı (beta) sohbetine haber ver ve products/GERI_BILDIRIM_SOZLESMESI.md §7'yi güncelle.
"""
import re
from collections import Counter
from typing import Callable

MODEL_CEVABI = "@model"                    # senaryolarda modelin kendi cevabıyla doldurulacak asistan turu
_SOZCUK = re.compile(r"\w+", re.UNICODE)
_CUMLE_AYRAC = re.compile(r"[.!?;\n]+")


def _normalle(metin: str) -> str:
    from cekirdek.metin import normalize_et, turkce_kucuk
    return turkce_kucuk(normalize_et(metin))


def _sozcukler(metin: str) -> list[str]:
    return _SOZCUK.findall(_normalle(metin))


def _ngramlar(sozcukler: list[str], n: int) -> list[tuple]:
    return [tuple(sozcukler[i:i + n]) for i in range(len(sozcukler) - n + 1)]


def dongu_var_mi(metin: str) -> bool:
    """Aynı 4-gram ≥ 3 kez geçiyor ya da aynı (≥ 2 sözcüklü) cümle 2 kez geçiyorsa döngü sayılır."""
    if any(c >= 3 for c in Counter(_ngramlar(_sozcukler(metin), 4)).values()):
        return True
    cumleler = [" ".join(_sozcukler(c)) for c in _CUMLE_AYRAC.split(metin)]
    return any(c >= 2 for k, c in Counter(cumleler).items() if len(k.split()) >= 2)


def tekrar_ngram_orani(metin: str, n: int = 3) -> float:
    """Metindeki n-gram konumlarının kaçı daha önce görülmüş bir n-gramın tekrarıdır (0 = hiç tekrar yok)."""
    g = _ngramlar(_sozcukler(metin), n)
    return 1 - len(set(g)) / len(g) if g else 0.0


def distinct_n(metinler: list[str], n: int = 2) -> float:
    """Tüm metinlerdeki benzersiz n-gram / toplam n-gram (yüksek = çeşitli, düşük = kalıpçı)."""
    g = [x for m in metinler for x in _ngramlar(_sozcukler(m), n)]
    return len(set(g)) / len(g) if g else 0.0


def senaryo_kos(model_yolu: str, senaryolar: list[dict], uret: Callable[[list[dict]], str]) -> list[dict]:
    """Her senaryoyu koşar. `uret(mesajlar) -> cevap` son mesaj kullanıcıya ait bir geçmiş alır.
    "@model" asistan turları sırayla modelin kendi cevabıyla doldurulur; son kullanıcı mesajının cevabı `cevap`'tır.
    `cevaplar` modelin ürettiği tüm cevapları (ara turlar dahil) sırasıyla içerir."""
    sonuclar = []
    for s in senaryolar:
        mesajlar, cevaplar = [], []
        for m in s["mesajlar"]:
            if m["rol"] == "asistan" and m["icerik"] == MODEL_CEVABI:
                c = uret(list(mesajlar))
                cevaplar.append(c)
                m = {"rol": "asistan", "icerik": c}
            mesajlar.append(dict(m))
        son = uret(list(mesajlar))
        cevaplar.append(son)
        sonuclar.append({"kategori": s["kategori"], "beklenen_not": s.get("beklenen_not", ""), "model_yolu": model_yolu,
                         "mesajlar": mesajlar, "cevap": son, "cevaplar": cevaplar})
    return sonuclar


def rapor(sonuclar: list[dict]) -> dict:
    """Ölçüleri özetler. ort_token = cevap başına ortalama sözcük sayısı (token'a yakın bir gösterge)."""
    tum = [(s["kategori"], c) for s in sonuclar for c in s["cevaplar"]]
    if not tum:
        return {"cevap_sayisi": 0, "dongu_orani": 0.0, "tekrar_3gram": 0.0, "distinct_2": 0.0, "ort_token": 0.0,
                "kategori_dongu": {}, "tekrar_eden_ayni_cevap": 0.0}
    donguler = [(k, dongu_var_mi(c)) for k, c in tum]
    kategori = {}
    for k in dict.fromkeys(k for k, _ in tum):
        d = [v for kk, v in donguler if kk == k]
        kategori[k] = round(sum(d) / len(d), 4)
    metinler = [c for _, c in tum]
    tekrar_eden = [s for s in sonuclar if s["kategori"] == "tekrar_eden"]
    ayni = [len({_normalle(c) for c in s["cevaplar"]}) < len(s["cevaplar"]) for s in tekrar_eden]
    return {"cevap_sayisi": len(tum),
            "dongu_orani": round(sum(v for _, v in donguler) / len(tum), 4),
            "tekrar_3gram": round(sum(tekrar_ngram_orani(c, 3) for c in metinler) / len(tum), 4),
            "distinct_2": round(distinct_n(metinler, 2), 4),
            "ort_token": round(sum(len(_sozcukler(c)) for c in metinler) / len(tum), 2),
            "kategori_dongu": kategori,
            "tekrar_eden_ayni_cevap": round(sum(ayni) / len(ayni), 4) if ayni else 0.0}
