"""Üretim sırası: adil (FIFO) sıra ve akışta {"sira": N} olayları (tasarım isteği 2026-10-16)."""
import json
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "products" / "api"))

import kaan_api  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


def test_sira_fifo_konum_vazgec():
    s = kaan_api.UretimSirasi()
    a, b, c = s.gir(), s.gir(), s.gir()
    assert not s.dene(b) and s.dene(a) and s.locked()           # sırası gelmeyen alamaz; baştaki alır
    assert s.konum(b) == 1 and s.konum(c) == 2                    # önündeki istek sayısı (üretilen dahil)
    s.vazgec(b)                                                   # bağlantısı kopan sıradan düşer
    assert s.konum(c) == 1 and not s.dene(c)
    s.birak()
    assert not s.locked() and s.konum(c) == 0 and s.dene(c)


def _hazirla(monkeypatch):
    monkeypatch.setitem(kaan_api.durum, "model", object())
    monkeypatch.setattr(kaan_api, "istem_hazirla", lambda i: {"ids": [1], "kaynaklar": [], "ham": [], "soru": "x", "rag": False})

    def sahte(i, plan, durdur=None):
        yield "Merhaba!", None
        yield None, {"token_sayisi": 2, "istem_token": 1, "sure_ms": 1, "bitis_nedeni": "dur", "tur": "model", "tam_metin": "Merhaba!"}
    monkeypatch.setattr(kaan_api, "uret_parcalar", sahte)
    yeni = kaan_api.UretimSirasi()
    monkeypatch.setattr(kaan_api, "sira", yeni)
    return yeni


def _olaylar(yanit):
    for satir in yanit.iter_lines():
        if satir.startswith("data: "):
            yield json.loads(satir[6:])


def test_akis_sira_olaylari(monkeypatch):
    """Not: TestClient akışı parça parça değil yanıt bitince verir; bu yüzden önceki üretim bir zamanlayıcıyla bitirilir."""
    s = _hazirla(monkeypatch)
    onde = s.gir(); assert s.dene(onde)                           # başka bir üretim sürüyor
    threading.Timer(1.0, s.birak).start()                         # ~1 sn sonra önceki üretim biter
    with TestClient(kaan_api.app).stream("POST", "/v1/sohbet", json={"mesajlar": [{"rol": "kullanici", "icerik": "selam"}], "akis": True}) as y:
        gelen = list(_olaylar(y))
    assert gelen[0] == {"sira": 1} and gelen[1] == {"sira": 0}    # beklerken önündeki sayı, sıra gelince 0
    assert "parca" in gelen[2] and gelen[-1].get("bitti") is True and not s.locked()


def test_akis_beklemeden_sira_olayi_yok(monkeypatch):
    s = _hazirla(monkeypatch)
    with TestClient(kaan_api.app).stream("POST", "/v1/sohbet", json={"mesajlar": [{"rol": "kullanici", "icerik": "selam"}], "akis": True}) as y:
        gelen = list(_olaylar(y))
    assert not any("sira" in o for o in gelen) and gelen[-1].get("bitti") is True


def test_akis_bekleme_suresi_asilinca_mesgul(monkeypatch):
    s = _hazirla(monkeypatch)
    monkeypatch.setattr(kaan_api, "BEKLEME_SN", 1)
    onde = s.gir(); assert s.dene(onde)
    with TestClient(kaan_api.app).stream("POST", "/v1/sohbet", json={"mesajlar": [{"rol": "kullanici", "icerik": "selam"}], "akis": True}) as y:
        olaylar = list(_olaylar(y))
    assert olaylar[0] == {"sira": 1} and olaylar[-1]["hata"]["kod"] == "mesgul"
    assert s.konum(onde) == 0 and len(s._bekleyen) == 0           # zaman aşımında sıradan düşer


def test_oncelik_gec_gelen_yuksek_once_alir():
    s = kaan_api.UretimSirasi()
    dusuk, yuksek = s.gir(0), s.gir(2)
    assert not s.dene(dusuk) and s.dene(yuksek)


def test_esit_oncelikte_fifo_ve_varsayilan_gir():
    s = kaan_api.UretimSirasi()
    a, b, c = s.gir(1), s.gir(1), s.gir()                         # gir() = öncelik 0
    assert s.dene(a); s.birak()
    assert s.dene(b); s.birak()
    assert s.dene(c)


def test_yaslanma(monkeypatch):
    t = [1000.0]
    monkeypatch.setattr(kaan_api.time, "time", lambda: t[0])
    s = kaan_api.UretimSirasi()
    eski = s.gir(0)
    t[0] += 2 * kaan_api.YASLANMA_SN                              # eski bilet 2 puan kazanır
    yeni = s.gir(1)
    assert s.konum(eski) == 0 and s.konum(yeni) == 1              # 2 > 1: eski öne geçti
    assert not s.dene(yeni) and s.dene(eski)


def test_konum_onceligi_ve_uretimi_sayar():
    s = kaan_api.UretimSirasi()
    d1, d2, y = s.gir(0), s.gir(0), s.gir(2)
    assert (s.konum(y), s.konum(d1), s.konum(d2)) == (0, 1, 2)
    assert s.dene(y)
    assert (s.konum(d1), s.konum(d2)) == (1, 2)                   # üretim sürüyor: +1


def test_plan_basligi_oncelik_ve_kirpma(monkeypatch):
    s = _hazirla(monkeypatch)
    verilen, tokenlar = [], []
    gercek = s.gir
    monkeypatch.setattr(s, "gir", lambda o=0: (verilen.append(o), gercek(o))[1])
    monkeypatch.setattr(kaan_api, "istem_hazirla", lambda i: (tokenlar.append(i.en_fazla_token), {"ids": [1], "kaynaklar": [], "ham": [], "soru": "x", "rag": False})[1])
    c = TestClient(kaan_api.app)
    govde = {"mesajlar": [{"rol": "kullanici", "icerik": "selam"}], "en_fazla_token": 600}
    for baslik, akis in [({}, False), ({"X-Kaan-Plan": "arti"}, False), ({"X-Kaan-Plan": "baslangic"}, True), ({"X-Kaan-Plan": "premium"}, True)]:
        y = c.post("/v1/sohbet", json={**govde, "akis": akis}, headers=baslik)
        assert y.status_code == 200
    assert tokenlar == [300, 600, 450, 600] and verilen == [0, 2, 1, 2]
    assert c.post("/v1/sohbet", json={**govde, "en_fazla_token": 601}).status_code == 422
