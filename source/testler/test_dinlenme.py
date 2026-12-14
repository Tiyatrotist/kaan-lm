"""Sunucu dinlenme kararı: gece saatleri, sıcaklık (gecikmeli), uzun süreli yük."""
from datetime import time as saat

from hatlar.dinlenme import AYAR_VARSAYILAN, karar, saat_araliginda


def _k(**kw):
    girdi = {"simdi": saat(12, 0), "sicaklik": 50, "yuk_gecmisi": [1.0] * 10, "onceki": "normal"}
    girdi.update(kw)
    return karar(ayar=AYAR_VARSAYILAN, **girdi)


def test_gece_araligi_gece_yarisini_gecebilir():
    assert saat_araliginda(saat(3, 30), "03:00-07:00") and not saat_araliginda(saat(7, 0), "03:00-07:00")
    assert saat_araliginda(saat(23, 30), "23:00-02:00") and saat_araliginda(saat(1, 0), "23:00-02:00")
    assert not saat_araliginda(saat(12, 0), "23:00-02:00")


def test_normal_gunduz():
    assert _k()["durum"] == "normal" and not _k()["agir_dursun"] and not _k()["sohbet_dursun"]


def test_gece_agir_isler_durur_sohbet_acik():
    k = _k(simdi=saat(4, 0))
    assert k["durum"] == "gece" and k["agir_dursun"] and not k["sohbet_dursun"]


def test_sicaklik_gecikmeli():
    assert _k(sicaklik=86)["durum"] == "sicak" and _k(sicaklik=86)["sohbet_dursun"]
    assert _k(sicaklik=78, onceki="sicak")["durum"] == "sicak"        # 70'in altına inmeden bitmez
    assert _k(sicaklik=69, onceki="sicak")["durum"] == "normal"
    assert _k(sicaklik=78)["durum"] == "normal"                       # normalden sıcağa ancak 85'te


def test_yuk_suresi_dolunca_yogun():
    assert _k(yuk_gecmisi=[3.8] * 9)["durum"] == "normal"            # 9 dk: henüz değil
    k = _k(yuk_gecmisi=[3.8] * 10)
    assert k["durum"] == "yogun" and k["agir_dursun"] and not k["sohbet_dursun"]
    assert _k(yuk_gecmisi=[3.0] * 10, onceki="yogun")["durum"] == "yogun"   # 2.5 altına inmeden bitmez
    assert _k(yuk_gecmisi=[2.0] * 10, onceki="yogun")["durum"] == "normal"


def test_sicak_her_seyden_once_gelir():
    assert _k(simdi=saat(4, 0), sicaklik=90)["durum"] == "sicak"


def test_gece_kurali_bos_saatle_kapanir():
    ayar = {**AYAR_VARSAYILAN, "gece": {"saatler": "", "sohbet_kapali": False}}
    assert karar(ayar, saat(4, 0), 50.0, [0.5], "normal")["durum"] == "normal"
