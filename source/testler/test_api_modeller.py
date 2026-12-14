"""Model seçici: /v1/modeller listesi ve istekte `model` alanı (kullanıcı 2026-10-16: eski sürüm seçilebilsin)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "products" / "api"))

import kaan_api  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


class _Ayar:
    baglam_uzunlugu = 1024


class _Model:
    ayarlar = _Ayar()


class _Tok:
    def coz(self, x):
        return "selam"


def _ek(surum, sicaklik=0.4, sistem="ESKİ KOMUT"):
    return {"model": _Model(), "tok": _Tok(), "dur": [0], "onerilen": {"sicaklik": sicaklik}, "sistem": sistem,
            "parametre": 1, "surum": surum, "klasor": f"kaan-kucuk-{surum}", "aciklama": ""}


def _hazirla(monkeypatch):
    for k, v in {"model": _Model(), "tok": _Tok(), "dur": [0], "onerilen": {"sicaklik": 0.7}, "parametre": 2,
                 "model_yolu": "v0.4", "model_klasoru": "kaan-kucuk-v0.4", "aciklama": "yeni"}.items():
        monkeypatch.setitem(kaan_api.durum, k, v)
    monkeypatch.setitem(kaan_api.durum, "ekler", {"v0.3.3": _ek("v0.3.3")})
    monkeypatch.setattr(kaan_api, "sohbet_istemi", lambda tok, mesajlar: [1])
    monkeypatch.setattr(kaan_api, "uret_akis", lambda *a, **k: iter(()))


def test_modeller_listesi_varsayilan_ilk(monkeypatch):
    _hazirla(monkeypatch)
    y = TestClient(kaan_api.app).get("/v1/modeller").json()
    assert y["varsayilan"] == "v0.4"
    assert [m["surum"] for m in y["modeller"]] == ["v0.4", "v0.3.3"]
    assert y["modeller"][0]["varsayilan"] is True and y["modeller"][1]["varsayilan"] is False
    assert y["modeller"][1]["onerilen"] == {"sicaklik": 0.4}


def test_bilinmeyen_model_422(monkeypatch):
    _hazirla(monkeypatch)
    y = TestClient(kaan_api.app).post("/v1/sohbet", json={"mesajlar": [{"rol": "kullanici", "icerik": "selam"}], "model": "v9"})
    assert y.status_code == 422 and y.json()["hata"]["kod"] == "bilinmeyen_model"


def test_secili_model_komutu_ve_sicakligi_kullanilir(monkeypatch):
    _hazirla(monkeypatch)
    yakalanan = {}

    def sahte_uret(model, ids, n, sicaklik, *a, **k):
        yakalanan.update(model=model, sicaklik=sicaklik)
        return iter(())
    monkeypatch.setattr(kaan_api, "uret_akis", sahte_uret)
    monkeypatch.setattr(kaan_api, "sohbet_istemi", lambda tok, mesajlar: yakalanan.setdefault("sistem", mesajlar[0]["icerik"]) and [1])
    i = kaan_api.SohbetIstegi(mesajlar=[{"rol": "kullanici", "icerik": "selam"}], model="v0.3.3")
    plan = kaan_api.istem_hazirla(i)
    ozet = [o for _, o in kaan_api.uret_parcalar(i, plan) if o][0]
    assert yakalanan["sistem"] == "ESKİ KOMUT"
    assert yakalanan["model"] is kaan_api.durum["ekler"]["v0.3.3"]["model"] and yakalanan["sicaklik"] == 0.4
    assert ozet["model"] == "v0.3.3"


def test_model_verilmezse_varsayilan(monkeypatch):
    _hazirla(monkeypatch)
    y = TestClient(kaan_api.app).post("/v1/sohbet", json={"mesajlar": [{"rol": "kullanici", "icerik": "slm"}]})
    assert y.status_code == 200 and y.json()["model"] == "v0.4"


def test_dinlenme_sohbeti_durdurur_bayat_dosya_durdurmaz(monkeypatch, tmp_path):
    import json
    import time
    _hazirla(monkeypatch)
    dosya = tmp_path / "dinlenme.json"
    monkeypatch.setattr(kaan_api, "DINLENME", dosya)
    istek = {"mesajlar": [{"rol": "kullanici", "icerik": "selam"}]}
    dosya.write_text(json.dumps({"durum": "sicak", "sohbet_dursun": True, "zaman": time.time()}))
    y = TestClient(kaan_api.app).post("/v1/sohbet", json=istek)
    assert y.status_code == 503 and y.json()["hata"]["kod"] == "dinleniyor"
    dosya.write_text(json.dumps({"durum": "gece", "sohbet_dursun": True, "zaman": time.time(), "gece_saatleri": "03:00-07:00"}))
    assert "07:00" in TestClient(kaan_api.app).post("/v1/sohbet", json=istek).json()["hata"]["mesaj"]
    dosya.write_text(json.dumps({"durum": "sicak", "sohbet_dursun": True, "zaman": time.time() - 600}))   # denetçi ölmüş
    assert TestClient(kaan_api.app).post("/v1/sohbet", json=istek).status_code == 200
