"""Tatoeba / Common Voice kısa cümle süzgeci."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from toplayicilar.kisa_cumleler import cumle_uygun_mu  # noqa: E402


def test_cumle_suzgeci():
    assert cumle_uygun_mu("Bugün hava çok güzel.")
    assert cumle_uygun_mu("O ses de ne?")
    assert not cumle_uygun_mu("Tom davet edildi.")                 # çeviri artığı yabancı ad
    assert not cumle_uygun_mu("Sami, Layla'yı aradı.")
    assert not cumle_uygun_mu("Boston'a gittim.")
    assert not cumle_uygun_mu("Ok")                                # çok kısa
    assert not cumle_uygun_mu("Привет")                            # yabancı alfabe
    assert not cumle_uygun_mu("Beni 0532 123 45 67'den ara.")      # kişisel veri kalıbı
