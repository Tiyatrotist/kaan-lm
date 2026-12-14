"""Kod ölçümü: kod bloğu çıkarma ve kum havuzu."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from degerlendirme.kod_olc import kod_cikar, kumda_calistir  # noqa: E402

T = ["assert topla(1, 2) == 3", "assert topla(0, 0) == 0"]


def test_python_blogu_oncelikli():
    c = "Tabii:\n```\nx=1\n```\nsonra\n```python\ndef f(): pass\n```\n"
    assert kod_cikar(c) == ("def f(): pass\n", True)


def test_dilsiz_blok_ve_blok_yok_ve_kapanmamis():
    assert kod_cikar("a\n```\nx=1\n```")[0] == "x=1\n"
    assert kod_cikar("sadece metin") == ("sadece metin", False)
    assert kod_cikar("```python\ndef f():\n    return 1")[0].endswith("return 1")


def test_dogru_cozum_gecer():
    assert kumda_calistir("def topla(a, b):\n    return a + b", T)[0]


def test_yanlis_cozum_kalir():
    ok, h = kumda_calistir("def topla(a, b):\n    return a - b", T)
    assert not ok and "AssertionError" in h


def test_sonsuz_dongu_ve_bellek():
    assert "zaman" in kumda_calistir("while True: pass", [], zaman=2)[1]
    assert not kumda_calistir("x = bytearray(2 * 1024**3)", [])[0]


def test_ag_yok():
    kod = "import socket\ns = socket.socket()\ns.settimeout(2)\ns.connect(('1.1.1.1', 80))"
    assert not kumda_calistir(kod, [], yalitim=True)[0]
