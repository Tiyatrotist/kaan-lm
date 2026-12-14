"""Kısa bilgi sorularında yanlış "Kaynaklara göre: …" cümlesi verilmez (2026-11-27). Gerçek dizin (bilgi.db) ve ağsız."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "products" / "api"))

import kaan_api  # noqa: E402
from rag.ara import DB, Arayici  # noqa: E402
from rag.dogrudan import dogrudan_cevap  # noqa: E402

pytestmark = pytest.mark.skipif(not DB.exists(), reason="RAG dizini yok")


@pytest.fixture(scope="module")
def ar():
    return Arayici()


def _cevap(ar, soru):
    """rag_istemi'nin doğrudan yolu + model 'bilgi yok' deyince devreye giren yedek cümle (uret_parcalar)."""
    sonuc = ar.ara(soru, k=3)
    d = dogrudan_cevap(soru, sonuc) or kaan_api.ayrinti_cevabi(soru, sonuc)[0]
    y = kaan_api.ilgili_cumle(soru, sonuc, kesin=True)
    return d, y


@pytest.mark.parametrize("soru", ["türkiyenin başkenti neresi", "İstanbul hangi yılda fethedildi?",
                                  "Atatürk nerede doğdu?", "dünyanın en büyük okyanusu hangisi"])
def test_yanlis_cumle_verilmez(ar, soru):
    assert _cevap(ar, soru) == (None, None)


@pytest.mark.parametrize("soru,beklenen", [("Mimar Sinan kimdir?", "başmimar"), ("fotosentez nedir", "ışık enerjisini")])
def test_tanim_dogrudan_korunur(ar, soru, beklenen):
    d, _ = _cevap(ar, soru)
    assert d and d[1] == "kaynak_cumlesi" and beklenen in d[0]


def test_sozluk_ne_demek_gozne_degil(ar):
    d, _ = _cevap(ar, "göz ne demek")
    assert d and d[1] == "sozluk" and "Görme organı" in d[0]
