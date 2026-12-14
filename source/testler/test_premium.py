"""Premium: plan düşüşü, erişim kuralı, upsert/olay, jeton gizliliği, test modu, Play çevirisi."""
import base64
import json
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from premium import abonelik, planlar  # noqa: E402
from premium.play import durum_cevir, rtdn_coz  # noqa: E402

SIMDI = datetime(2026, 6, 1, tzinfo=timezone.utc)
GELECEK = (SIMDI + timedelta(days=10)).isoformat()
GECMIS = (SIMDI - timedelta(days=1)).isoformat()


@pytest.fixture(autouse=True)
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("KAAN_PREMIUM_DB", str(tmp_path / "a.sqlite3"))
    monkeypatch.delenv("KAAN_PREMIUM_TEST", raising=False)
    return tmp_path / "a.sqlite3"


def test_plan_dususu_ve_degerler():
    assert planlar.plan("yok") is planlar.PLANLAR["ucretsiz"]
    assert (planlar.plan("ucretsiz").pencere_sinir, planlar.plan("ucretsiz").hafta_sinir) == (8000, 40000)
    p = planlar.plan("arti")
    assert (p.pencere_sinir, p.hafta_sinir, p.ceren_cozunurluk, p.orkestra, p.yetenek_secimi, p.erken_erisim) == (60000, 300000, 720, True, True, True)
    b = planlar.plan("baslangic")
    assert (b.gorunen_ad, b.seviye, b.pencere_sinir, b.hafta_sinir, b.orkestra, b.yetenek_secimi, b.erken_erisim) == ("Kaan Başlangıç", 1, 24000, 120000, False, True, False)


@pytest.mark.parametrize("durum,bitis,beklenen", [
    ("aktif", GELECEK, "arti"),
    ("odeme_sorunu", GELECEK, "arti"),
    ("iptal", GELECEK, "arti"),
    ("iptal", GECMIS, "ucretsiz"),
    ("aktif", GECMIS, "ucretsiz"),
    ("odeme_sorunu", GECMIS, "ucretsiz"),
    ("askida", GELECEK, "ucretsiz"),
    ("duraklatildi", GELECEK, "ucretsiz"),
    ("beklemede", GELECEK, "ucretsiz"),
    ("bitti", GELECEK, "ucretsiz"),
])
def test_erisim_kurali(durum, bitis, beklenen):
    abonelik.kaydet("u1", "play", "kaan_arti_aylik", "jeton", durum, bitis)
    assert abonelik.etkin_plan("u1", SIMDI) == beklenen
    assert abonelik.etkin_plan("baska", SIMDI) == "ucretsiz"


def test_upsert_ve_olay(db):
    abonelik.kaydet("u1", "play", "p", "j", "aktif", GELECEK)
    abonelik.kaydet("u1", "play", "p", "j", "askida", GELECEK, onaylandi=True)
    c = sqlite3.connect(db)
    assert c.execute("select count(*) from abonelikler").fetchone()[0] == 1
    assert c.execute("select durum, onaylandi from abonelikler").fetchone() == ("askida", 1)
    assert [r[0] for r in c.execute("select durum from olaylar order by id")] == ["aktif", "askida"]


def test_onay_bekleyenler():
    abonelik.kaydet("u1", "play", "p", "j1", "aktif", GELECEK, onaylandi=False)
    abonelik.kaydet("u2", "play", "p", "j2", "aktif", GELECEK, onaylandi=True)
    abonelik.kaydet("u3", "play", "p", "j3", "bitti", GELECEK, onaylandi=False)
    assert [r["kullanici_id"] for r in abonelik.onay_bekleyenler(SIMDI)] == ["u1"]


def test_ham_jeton_saklanmaz(db):
    abonelik.kaydet("u1", "play", "p", "COK-GIZLI-JETON-123", "aktif", GELECEK)
    assert b"COK-GIZLI-JETON-123" not in Path(db).read_bytes()


def test_test_modu(monkeypatch):
    with pytest.raises(PermissionError):
        abonelik.test_satin_al("u1")
    assert abonelik.etkin_plan("u1") == "ucretsiz"
    monkeypatch.setenv("KAAN_PREMIUM_TEST", "1")
    abonelik.test_satin_al("u1")
    assert abonelik.etkin_plan("u1") == "arti"


def test_durum_cevir_aktif():
    v2 = {"subscriptionState": "SUBSCRIPTION_STATE_ACTIVE",
          "acknowledgementState": "ACKNOWLEDGEMENT_STATE_ACKNOWLEDGED",
          "lineItems": [{"expiryTime": "2026-07-01T10:00:00.123456789Z"}, {"expiryTime": "2026-08-01T10:00:00Z"}]}
    assert durum_cevir(v2) == ("aktif", "2026-08-01T10:00:00+00:00", True)


def test_durum_cevir_grace_onaysiz():
    v2 = {"subscriptionState": "SUBSCRIPTION_STATE_IN_GRACE_PERIOD",
          "acknowledgementState": "ACKNOWLEDGEMENT_STATE_PENDING",
          "lineItems": [{"expiryTime": "2026-07-01T10:00:00Z"}]}
    assert durum_cevir(v2) == ("odeme_sorunu", "2026-07-01T10:00:00+00:00", False)


def test_durum_cevir_bilinmeyen_ve_eslemeler():
    assert durum_cevir({"subscriptionState": "X"}) == ("beklemede", None, False)
    for ad, bizim in [("ON_HOLD", "askida"), ("PAUSED", "duraklatildi"), ("CANCELED", "iptal"),
                      ("EXPIRED", "bitti"), ("PENDING", "beklemede")]:
        assert durum_cevir({"subscriptionState": f"SUBSCRIPTION_STATE_{ad}"})[0] == bizim


def _govde(veri):
    return {"message": {"data": base64.b64encode(json.dumps(veri).encode()).decode()}}


def test_rtdn():
    s = rtdn_coz(_govde({"subscriptionNotification": {"version": "1.0", "notificationType": 4, "purchaseToken": "T"}}))
    assert s == {"purchaseToken": "T", "subscriptionId": None, "notificationType": 4}
    assert rtdn_coz(_govde({"testNotification": {"version": "1.0"}})) is None


def test_bitissiz_beklemede_kaydedilir_erisim_vermez(tmp_path, monkeypatch):
    monkeypatch.setenv("KAAN_PREMIUM_DB", str(tmp_path / "a.sqlite3"))
    from premium import abonelik, play
    durum, bitis, onay = play.durum_cevir({"subscriptionState": "SUBSCRIPTION_STATE_PENDING"})
    abonelik.kaydet("k9", "play", "kaan_premium_aylik", "j9", durum, bitis, onay)
    assert abonelik.etkin_plan("k9") == "ucretsiz"


def test_ozet(tmp_path, monkeypatch):
    monkeypatch.setenv("KAAN_PREMIUM_DB", str(tmp_path / "o.sqlite3"))
    from premium import abonelik
    assert abonelik.ozet("yok") == {"plan": "ucretsiz", "gorunen_ad": "Ücretsiz", "urun_id": None, "durum": None, "bitis": None, "saglayici": None}
    abonelik.kaydet("k1", "play", "kaan_premium_aylik", "j1", "iptal", "2999-01-01T00:00:00Z", True)
    o = abonelik.ozet("k1")
    assert o["plan"] == "arti" and o["gorunen_ad"] == "Kaan Artı" and o["urun_id"] == "kaan_premium_aylik" and o["durum"] == "iptal" and o["saglayici"] == "play"


def test_en_yuksek_seviye_secilir():
    abonelik.kaydet("u1", "play", "kaan_arti_aylik", "j1", "aktif", GELECEK)
    abonelik.kaydet("u1", "play", "kaan_baslangic_aylik", "j2", "aktif", "2999-01-01T00:00:00Z")  # bitişi daha geç ama seviyesi düşük
    assert abonelik.etkin_plan("u1", SIMDI) == "arti"
    o = abonelik.ozet("u1", SIMDI)
    assert (o["plan"], o["urun_id"], o["bitis"]) == ("arti", "kaan_arti_aylik", GELECEK)


def test_ayni_seviyede_en_gec_bitis():
    abonelik.kaydet("u1", "play", "kaan_arti_aylik", "j1", "aktif", GELECEK)
    abonelik.kaydet("u1", "test", "test_arti", "j2", "aktif", "2999-01-01T00:00:00Z")
    assert abonelik.ozet("u1", SIMDI)["urun_id"] == "test_arti"


def test_bilinmeyen_urun_baslangic_sayilir():
    abonelik.kaydet("u1", "play", "tuhaf_urun", "j", "aktif", GELECEK)
    assert abonelik.etkin_plan("u1", SIMDI) == "baslangic"


def test_premium_takma_adi():
    assert planlar.plan("premium") is planlar.PLANLAR["arti"]
    abonelik.kaydet("u1", "test", "test_premium", "j", "aktif", GELECEK)
    assert abonelik.etkin_plan("u1", SIMDI) == "arti"


def test_ozellikler_hazir_alani():
    o = {x["alan"]: x for x in planlar.ozellikler("baslangic")}
    assert {a for a, x in o.items() if x["hazir"]} == planlar.HAZIR
    assert o["pencere_sinir"]["deger"] == 24000 and o["hafta_sinir"]["deger"] == 120000 and o["orkestra"]["hazir"] is False
    assert planlar.ozellikler("yok") == planlar.ozellikler("ucretsiz")


def test_test_satin_al_plan_parametresi(monkeypatch):
    monkeypatch.setenv("KAAN_PREMIUM_TEST", "1")
    abonelik.test_satin_al("u1", "baslangic")
    assert abonelik.etkin_plan("u1") == "baslangic"
    abonelik.test_satin_al("u1", "arti")   # ayrı jeton: öncekini ezmez
    assert abonelik.etkin_plan("u1") == "arti"
    assert abonelik.ozet("u1")["urun_id"] == "test_arti"
    with pytest.raises(ValueError):
        abonelik.test_satin_al("u1", "premium")


def test_modeller_ve_sayac_alanlari():
    assert [(m["kimlik"], m["carpan"]) for m in planlar.MODELLER] == [("kaan", 3), ("kaan-0.3.3", 1), ("kaanq-1", 10)]
    assert (planlar.PENCERE_SN, planlar.HAFTA_SN) == (18000, 604800)
    assert "sıfırdan" not in planlar.MODELLER[2]["aciklama"].lower() and not hasattr(planlar.plan("arti"), "gunluk_token")
