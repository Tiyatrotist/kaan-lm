"""Görev 9c: güvenli hesap aracı + program üretimi adım adım matematik soruları (cevap Python'la kesin)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from veri.matematik import TURLER, hesapla, iyelik, soru_uret  # noqa: E402


@pytest.mark.parametrize("ifade,beklenen", [
    ("12*37", "444"), ("12 × 37", "444"), ("12x37", "444"), ("84 : 4", "21"), ("84 ÷ 4", "21"),
    ("7/2", "3,5"), ("3,5 + 1,25", "4,75"), ("1/3", "1/3"), ("2/6 + 1/6", "0,5"), ("1/6 + 1/6", "1/3"), ("-(3 - 10) * 2", "14"),
    ("2**10", "1024"), ("0.1 + 0.2", "0,3"), ("17 % 5", "2"), ("(1 + 2) * (3 + 4)", "21"),
])
def test_hesapla(ifade, beklenen):
    assert hesapla(ifade) == beklenen


@pytest.mark.parametrize("ifade", ["__import__('os')", "open('x')", "a + 1", "[1, 2]", "1 if 1 else 2", "2**100000",
                                    "10**10**10", "", "lambda: 1", "(1).__class__"])
def test_hesapla_reddeder(ifade):
    with pytest.raises(ValueError):
        hesapla(ifade)


def test_sifira_bolme_turkce_mesaj():
    with pytest.raises(ValueError, match="[Ss]ıfıra bölme"):
        hesapla("5 / (3 - 3)")


@pytest.mark.parametrize("tur", TURLER)
@pytest.mark.parametrize("zorluk", [1, 2, 3])
def test_sorular_kesin_ve_adimli(tur, zorluk):
    for tohum in range(40):
        s = soru_uret(tur, zorluk, tohum)
        assert set(s) >= {"soru", "cozum_adimlari", "cevap", "ifade"}
        assert hesapla(s["ifade"]) == hesapla(s["cevap"]), (tur, zorluk, tohum, s)
        assert len(s["cozum_adimlari"]) >= 2 and s["cevap"] in s["cozum_adimlari"][-1]
        assert s["soru"].strip() and all(a.strip() for a in s["cozum_adimlari"])


def test_belirlenimci_ve_cesitli():
    assert soru_uret("problem", 2, 7) == soru_uret("problem", 2, 7)
    assert len({soru_uret("carpma", 2, t)["soru"] for t in range(50)}) > 40


@pytest.mark.parametrize("n,ek,belirtme", [(30, "30'u", "30'unu"), (20, "20'si", "20'sini"), (40, "40'ı", "40'ını"),
                                         (25, "25'i", "25'ini"), (10, "10'u", "10'unu"), (100, "100'ü", "100'ünü"),
                                         (6, "6'sı", "6'sını"), (90, "90'ı", "90'ını"), (3, "3'ü", "3'ünü")])
def test_iyelik_eki(n, ek, belirtme):
    assert iyelik(n) == ek and iyelik(n, belirtme=True) == belirtme
