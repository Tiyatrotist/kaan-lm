"""ayrinti_uretim: SORU/CEVAP ayrıştırma ve uydurma süzgeci (cevabın sayı/özel ad izi pasajda olmalı)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from veri.ayrinti_uretim import ayristir, izler  # noqa: E402


def test_ayristir():
    assert ayristir("SORU: Ankara'nın nüfusu kaçtır?\nCEVAP: Ankara'nın nüfusu 5.910.320'dir.") == \
        ("Ankara'nın nüfusu kaçtır?", "Ankara'nın nüfusu 5.910.320'dir.")
    assert ayristir("Bu metinde ne anlatılıyor?") is None
    assert ayristir("SORU: Bu metinde kim geçiyor?\nCEVAP: Ali.") is None   # metne gönderme
    assert ayristir("SORU: Soru işareti yok\nCEVAP: x") is None


def test_izler_sorudakini_saymaz():
    assert izler("Annesi Zübeyde Hanım 1857'de doğdu.", "Atatürk'ün annesi kimdir?") >= {"Zübeyde", "1857"}
    assert "Ordu" not in izler("Ordu ihtiyaçlarının bir kısmı karşılanıyordu.", "Ne kadarı karşılanıyordu?")   # cümle başı ad değil
    assert "Atatürk" not in izler("Atatürk 1881'de doğdu.", "Atatürk ne zaman doğdu?")
