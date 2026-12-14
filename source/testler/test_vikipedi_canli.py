"""Canlı Vikipedi (rag/vikipedi_canli.py): ağa çıkmaz, _getir sahte yanıt verir."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag import canli, vikipedi_canli as v  # noqa: E402
from rag.dogrudan import dogrudan_cevap  # noqa: E402

SAYFALAR = {"kuantum bilgisayar": [
    {"index": 1, "title": "Kuantum ışınlama", "extract": "Kuantum ışınlama, kuantum bilgisinin bir yerden başka bir yere aktarılmasıdır."},
    {"index": 2, "title": "Gemini", "extract": "Gemini sıklıkla şu anlamlara gelir: bir ikizler takımyıldızı ve başka şeyler."},
    {"index": 2, "title": "Kuantum (anlam ayrımı)", "extract": "Kuantum, şu anlamlara da gelebilir: fizikte bir birim, bir film adı ve başka."},
    {"index": 3, "title": "Kuantum hesaplama", "redirects": [{"title": "Kuantum bilgisayarı"}],
     "extract": "Kuantum bilgisayarı, süperpozisyon ve dolanıklığı kullanan bir hesaplama aygıtıdır. İlk fikir 1980'lerde ortaya çıktı."}]}


@pytest.fixture
def ag(monkeypatch):
    canli._onbellek.clear()
    istekler = []

    def sahte(url, sure):
        istekler.append(url)
        q = json.dumps(url)
        anahtar = next((a for a in SAYFALAR if a.replace(" ", "+") in url), None)
        assert "tr.wikipedia.org" in url, q
        return json.dumps({"query": {"pages": SAYFALAR.get(anahtar, [])}}).encode()
    monkeypatch.setattr(canli, "_getir", sahte)
    return istekler


YEREL_YANLIS = [{"baslik": "Bilgisayar", "govde": "Bilgisayar, programlanabilen dijital bir elektronik makinedir.",
                 "kaynak": "Vikipedi", "neden": "baslik"}]


def test_yanlis_yerel_maddeyi_canli_duzeltir(ag):
    soru = "Kuantum bilgisayar nedir?"
    assert v.gerekli(soru, YEREL_YANLIS, tanim=True)
    canli_sonuc = v.ara(soru)
    assert [s["baslik"] for s in canli_sonuc] == ["Kuantum ışınlama", "Kuantum hesaplama"]   # anlam ayrımı atlandı
    assert [s["neden"] for s in canli_sonuc] == ["canli", "baslik"]                          # yönlendirme adıyla eşleşti
    sonuc = v.birlestir(soru, YEREL_YANLIS, canli_sonuc)
    assert sonuc[0]["baslik"] == "Kuantum hesaplama"
    assert dogrudan_cevap(soru, sonuc)[0].startswith("Kaynaklara göre: Kuantum bilgisayarı, süperpozisyon")
    assert "gsrsearch=kuantum+bilgisayar&" in ag[0]                   # soru kalıbı ("nedir") gitmez


def test_yerel_iyiyse_canliya_gitmez():
    yerel = [{"baslik": "Mustafa Kemal Atatürk", "govde": "…", "kaynak": "Vikipedi", "neden": "baslik"}]
    assert not v.gerekli("Atatürk kimdir?", yerel, tanim=True)
    assert not v.gerekli("Ankara'nın nüfusu kaç?", [{"baslik": "Ankara", "neden": "baslik"}], tanim=False)
    assert v.gerekli("Zohran Mamdani hangi şehrin belediye başkanı?", [{"baslik": "Belediye başkanı", "neden": "baslik"}], tanim=False)
    assert v.gerekli("Zohran Mamdani kimdir?", [], tanim=True)


def test_canli_yerelden_kotuyse_yerel_kalir(ag):
    yerel = [{"baslik": "Kuantum hesaplama", "govde": "…", "kaynak": "Vikipedi", "neden": "baslik"}]
    assert v.birlestir("Kuantum bilgisayar nedir?", yerel, v.ara("Kuantum bilgisayar nedir?")) == yerel


def test_kisisel_veri_ve_ag_hatasi(monkeypatch, ag):
    assert v.ara("ali@ornek.com kimdir?") == [] and v.ara("05321234567 kimin numarası") == [] and ag == []
    kisisel = ["Annemin diyabeti var, insülin nedir?", "Bana kanser teşhisi kondu, kemoterapi nedir?", "Adım Ayşe Yılmaz, kimim?",
               "Atatürk Mahallesi Gül Sokak no: 5 nerede?", "34 ABC 123 plakası kimin?", "Hamileyim, folik asit nedir?",
               "TR12 3456 7890 1234 5678 9012 34 hangi banka?", "İLACIM Parol, parasetamol nedir?", "16 yaşındayım, ehliyet nedir?"]
    for s in kisisel:
        assert v.kisisel_iz(s), s
        assert v.ara(s) == [], s
    assert ag == []
    for s in ["Diyabet nedir?", "Kuantum bilgisayar nedir?", "Bir yemeği adım adım nasıl yaparım?", "Gül Sokak romanını kim yazdı?",
              "Kanser nedir?", "1453 yılında ne oldu?"]:
        assert not v.kisisel_iz(s), s

    def bozuk(url, sure):
        raise TimeoutError
    monkeypatch.setattr(canli, "_getir", bozuk)
    canli._onbellek.clear()
    assert v.ara("Kuantum bilgisayar nedir?") == []
    assert v.birlestir("Kuantum bilgisayar nedir?", YEREL_YANLIS, []) == YEREL_YANLIS
