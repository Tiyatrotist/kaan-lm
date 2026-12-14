"""Canlı veri (rag/canli.py): ağa çıkmaz, _getir sahte yanıt verir."""
import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag import canli  # noqa: E402
from rag.niyet import niyet  # noqa: E402

TCMB = """<?xml version="1.0" encoding="UTF-8"?><Tarih_Date Tarih="13.11.2026">
<Currency Kod="USD"><Unit>1</Unit><Isim>ABD DOLARI</Isim><ForexSelling>50.2830</ForexSelling></Currency>
<Currency Kod="EUR"><Unit>1</Unit><Isim>EURO</Isim><ForexSelling>55.6012</ForexSelling></Currency>
<Currency Kod="GBP"><Unit>1</Unit><Isim>İNGİLİZ STERLİNİ</Isim><ForexSelling>66.65</ForexSelling></Currency>
<Currency Kod="JPY"><Unit>100</Unit><Isim>JAPON YENİ</Isim><ForexSelling>33.1</ForexSelling></Currency>
<Currency Kod="XDR"><Unit>1</Unit><Isim>SDR</Isim><ForexSelling/></Currency></Tarih_Date>"""
YER = {"results": [{"name": "Kadıköy", "latitude": 40.6, "longitude": 29.2, "country_code": "TR", "admin1": "Yalova", "population": 900},
                   {"name": "Kadıköy", "latitude": 40.99, "longitude": 29.03, "country_code": "TR", "admin1": "İstanbul",
                    "population": 480000}]}
HAVA = {"current": {"temperature_2m": 17.6, "weather_code": 3, "wind_speed_10m": 7.2},
        "daily": {"weather_code": [3, 61], "temperature_2m_max": [19.4, 15], "temperature_2m_min": [13.6, 9.2],
                  "precipitation_probability_max": [50, None]}}
AFAD = [{"location": "Ege Denizi - Gökova Körfezi - [13.01 km] Milas (Muğla)", "magnitude": "3.8", "province": "Muğla",
         "date": "2026-11-15T02:46:04"},
        {"location": "Ovacık (Tunceli)", "magnitude": "3.3", "province": "Tunceli", "date": "2026-11-14T15:22:42"},
        {"location": "Sındırgı (Balıkesir)", "magnitude": "1.0", "province": "Balıkesir", "date": "2026-11-15T15:23:21"}]


@pytest.fixture
def ag(monkeypatch):
    """URL'ye göre sahte yanıt; çağrılan adresleri kaydeder."""
    canli._onbellek.clear()
    istekler = []

    def sahte(url, sure):
        istekler.append(url)
        if "tcmb" in url:
            return TCMB.encode()
        if "geocoding" in url:
            return json.dumps(YER if "Kad" in url else {"results": []}).encode()
        if "forecast" in url:
            return json.dumps(HAVA).encode()
        if "afad" in url:
            return json.dumps(AFAD).encode()
        raise AssertionError(url)
    monkeypatch.setattr(canli, "_getir", sahte)
    return istekler


def k(*metinler):
    return [{"rol": "kullanici" if i % 2 == 0 else "asistan", "icerik": m} for i, m in enumerate(metinler)]


@pytest.mark.parametrize("metin, il", [("İzmir'de hava nasıl", "İzmir"), ("izmirde hava", "İzmir"), ("Ankaradan haber", "Ankara"),
                                       ("urfada hava", "Şanlıurfa"), ("vanilya kaç derece", None), ("hava nasıl", None),
                                       ("İSTANBUL'DA", "İstanbul")])
def test_il_bul(metin, il):
    assert canli.il_bul(metin) == il


def test_doviz(ag):
    metin, kaynak = canli.cevapla(k("dolar kaç"))
    assert "13.11.2026" in metin and "1 ABD doları 50,28 TL" in metin and kaynak[0]["kaynak"] == "TCMB"
    assert "1 euro 55,60 TL" in canli.cevapla(k("euronun kuru ne"))[0]
    tum = canli.cevapla(k("döviz kurları ne"))[0]
    assert all(s in tum for s in ("ABD doları", "euro", "İngiliz sterlini"))
    assert "100 Japon yeni 33,10 TL" in canli.cevapla(k("yen kaç lira"))[0]
    assert canli.cevapla(k("altın fiyatı ne kadar")) is None          # TCMB'de yok → eski dürüst cevap
    assert sum("tcmb" in u for u in ag) == 1                           # önbellek: TCMB bir kez


def test_hava_ve_takip(ag):
    assert canli.cevapla(k("bugün hava nasıl"))[0] == canli.YER_SORUSU
    gecmis = k("yarın hava nasıl", canli.YER_SORUSU, "Kadıköy")
    assert niyet(gecmis) == "gercek_zamanli"
    metin, kaynak = canli.cevapla(gecmis)
    assert metin.startswith("Open-Meteo verilerine göre Kadıköy (İstanbul) için yarın: en düşük 9 °C, en yüksek 15 °C, hafif yağmurlu")
    assert "%0" in metin and kaynak[0]["adres"].startswith("https://open-meteo.com")
    bugun = canli.cevapla(k("Kadıköy'de hava kaç derece"))[0]
    assert "şu an 18 °C, kapalı, rüzgâr 7 km/sa" in bugun
    assert "bulamadım" in canli.cevapla(k("hava nasıl", canli.YER_SORUSU, "Xyzabad"))[0]
    assert niyet(k("hava nasıl", canli.YER_SORUSU, "boşver sen bana bir fıkra anlat")) != "gercek_zamanli"


def test_deprem(ag):
    simdi = datetime.fromisoformat("2026-11-15T19:00:00+03:00")
    metin, kaynak = canli.deprem("deprem mi oldu", simdi)
    assert "saat 05:46, Ege Denizi - Gökova Körfezi, Milas (Muğla) yakınları, büyüklük 3,8" in metin
    assert "dün saat 18:22, Ovacık (Tunceli)" in metin and "Sındırgı" not in metin and kaynak[0]["kaynak"] == "AFAD"
    assert "İzmir ilinde 2,0 ve üzeri büyüklükte deprem olmamış" in canli.deprem("izmirde deprem oldu mu", simdi)[0]


def test_saat_tarih():
    s = datetime.fromisoformat("2026-11-15T08:05:00+03:00")
    assert canli.saat_tarih("saat kaç", s)[0] == "Şu an saat 08:05 (Türkiye saati). Bugün 15 Kasım 2026, Pazar."
    assert canli.saat_tarih("bugün günlerden ne", s)[0] == "Bugün 15 Kasım 2026, Pazar."


def test_ag_hatasi_eski_cevaba_duser(monkeypatch):
    canli._onbellek.clear()

    def bozuk(url, sure):
        raise TimeoutError
    monkeypatch.setattr(canli, "_getir", bozuk)
    for soru in ("dolar kaç", "İzmir'de hava nasıl", "deprem mi oldu"):
        assert canli.cevapla(k(soru)) is None
