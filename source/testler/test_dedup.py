"""Yaklaşık tekrar eleme (Görev 9): MinHash + LSH, ilk görülen korunur."""
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from veri.dedup import bant_sec, imzala, kopya_maskesi, tekillestir  # noqa: E402

random.seed(0)
SOZ = ("ev okul kitap deniz güneş yol araba kedi köpek ağaç şehir köy masa kalem defter öğretmen öğrenci bilgi "
       "zaman gün gece sabah akşam yemek su ekmek çay kahve müzik film oyun spor futbol").split()


def belge(n=120):
    return " ".join(random.choice(SOZ) for _ in range(n))


def test_kopyalar_elenir_farklilar_kalir():
    a, b, c = belge(), belge(), belge()
    a_kucuk_fark = a.replace(a.split()[5], "zürafa", 1)          # tek kelime farkı: yaklaşık kopya
    sonuc = list(tekillestir([a, b, a, c, a_kucuk_fark, b + " "]))
    assert sonuc == [a, b, c]


def test_bos_girdi_ve_kisa_belgeler():
    assert list(tekillestir([])) == []
    assert list(tekillestir(["", "merhaba", "merhaba", "selam"])) == ["", "merhaba", "selam"]   # kısa belge: tam eşleşme


def test_buyuk_harf_ve_bosluk_farki_kopya_sayilir():
    a = belge()
    assert list(tekillestir([a, "  " + a.upper().replace(" ", "  ")])) == [a]


def test_yari_benzer_belgeler_korunur():
    a = belge(200)
    yarisi = " ".join(a.split()[:100]) + " " + belge(100)
    assert len(list(tekillestir([a, yarisi], esik=0.85))) == 2


def test_bant_secimi_esige_yakin():
    for esik in (0.7, 0.8, 0.85, 0.9):
        b, r = bant_sec(esik)
        assert b * r <= 128 and abs((1 / b) ** (1 / r) - esik) < 0.05


def test_imza_belirlenimci_ve_maske_onceki_kumeyle_calisir():
    metinler = [belge() for _ in range(5)]
    i1, i2 = imzala(metinler), imzala(metinler)
    assert i1.dtype == np.uint64 and np.array_equal(i1, i2)
    onceki = imzala(metinler[:2])                                  # ör. Vikipedi'de zaten olan belgeler
    maske = kopya_maskesi(imzala(metinler), onceki=onceki)
    assert maske.tolist() == [True, True, False, False, False]   # ilk ikisi zaten öncekinde var
