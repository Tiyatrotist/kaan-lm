"""secme_eleme: hakem çıktısı ayrıştırma (A1–A4 puanları + EN İYİ), bozuk biçim reddi."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from veri.secme_eleme import puanlar  # noqa: E402


def test_puanlar():
    assert puanlar("A1: 3\nA2: 5\nA3: 2\nA4: 4\nEN İYİ: 2") == ([3, 5, 2, 4], 2)
    assert puanlar("A1: 3\nA2: 5\nA3: 2\nA4: 4\nEn iyi: A4") == ([3, 5, 2, 4], 4)
    assert puanlar("A1: 3\nA2: 5\nEN İYİ: 2") is None
