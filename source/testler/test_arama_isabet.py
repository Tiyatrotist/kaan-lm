"""Kısa bilgi aramasının isabeti (2026-11-29): kesme eki, ek almış başlık, özel adın parçası, madde içi pasaj sırası. Gerçek dizin, ağsız."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "products" / "api"))

import kaan_api  # noqa: E402
from rag import canli, vikipedi_canli as v  # noqa: E402
from rag.ara import DB, Arayici, baslik_anahtarlari  # noqa: E402
from rag.metinler import ek_varyantlari, kelimeler, ozel_ad_kumeleri, sorgu_terimleri  # noqa: E402

ARAMA = pytest.mark.skipif(not DB.exists(), reason="RAG dizini yok")


@pytest.fixture(scope="module")
def ar():
    return Arayici()


def test_kesme_eki_sorguda_terim_olmaz():
    assert kelimeler("Safahat'ı kim yazdı?", ek_at=True) == ["safahat", "kim", "yazdı"]
    assert "nu" not in sorgu_terimleri("Çalıkuşu'nu kim yazdı?")
    assert kelimeler("'merhaba' dedi", ek_at=True) == ["merhaba", "dedi"]       # tırnak olarak kullanılan kesme ek sayılmaz


def test_ek_varyantlari():
    assert "penisilin" in ek_varyantlari("penisilini")
    assert "ışık" in ek_varyantlari("ışığın")                                    # yumuşama geri alınır
    assert "dünya" not in ek_varyantlari("dünyanın", genitif=False)              # tamlayan tek başına konu değildir
    assert "ışık hızı" in baslik_anahtarlari(["ışığın", "hızı"])


def test_ozel_ad_kumeleri():
    assert ozel_ad_kumeleri("Fatih Sultan Mehmet kimdir?") == [(0, 3)]
    assert ozel_ad_kumeleri("Atatürk nerede doğdu?") == []                       # cümle başı tek kelime ad sayılmaz
    assert ozel_ad_kumeleri("Çalıkuşu'nu kim yazdı?") == [(0, 1)]                # kesmeli ek: ad


@ARAMA
@pytest.mark.parametrize("soru,baslik", [("Penisilini kim buldu?", "Penisilin"), ("Çalıkuşu'nu kim yazdı?", "Çalıkuşu (roman)"),
                                         ("Einstein nerede doğdu?", "Albert Einstein")])
def test_ek_almis_ya_da_kismi_ad_dogru_maddeye_gider(ar, soru, baslik):
    assert ar.ara(soru, k=3)[0]["baslik"] == baslik


@ARAMA
def test_ozel_adin_yalniz_bir_parcasi_baslik_sayilmaz(ar):
    """"Fatih Sultan Mehmet" ≠ "Fatih" (ilçe): yerelde başlık eşleşmesi olmaz, canlı Vikipedi devreye girer."""
    assert all(r["neden"] != "baslik" for r in ar.ara("Fatih Sultan Mehmet kimdir?", k=3))
    assert v.gerekli("Fatih Sultan Mehmet kimdir?", ar.ara("Fatih Sultan Mehmet kimdir?", k=3), tanim=True)


@ARAMA
@pytest.mark.parametrize("soru,beklenen", [("Japonya'nın başkenti neresi?", "Tokyo"), ("Fransa'nın başkenti neresi?", "Paris"),
                                           ("Ankara ne zaman başkent oldu?", "1923"), ("Safahat'ı kim yazdı?", "Âkif")])
def test_cevabi_anan_pasaj_basta(ar, soru, beklenen):
    """Madde bulunsa da cevap giriş pasajında olmayabilir: madde içinde ya da maddenin ayrıntıyı anmadığı durumda başka maddede ilk sırada."""
    assert beklenen in ar.ara(soru, k=3)[0]["govde"]


@ARAMA
def test_dinamit_icat_sorusu_alakasiz_pasaja_kaymaz(ar):
    """"dinamit" yerine "dinamo/dinamik" geçen pasaj (kök 5 harf çakışması) öne alınmaz."""
    assert ar.ara("Dinamiti kim icat etti?", k=3)[0]["baslik"] == "Dinamit"


@ARAMA
def test_fiil_tek_basina_kanit_degil(ar):
    """"nerede doğdu": "Atatürk'ün doğduğu ev…" sıfat-fiil cümlesi cevap sayılmaz."""
    sonuc = [{"baslik": "Mustafa Kemal Atatürk", "kaynak": "Vikipedi", "neden": "baslik",
              "govde": "Ferhat Babür, Atatürk'ün doğduğu ev olarak bilinen evin gerçekte başka bir ev olduğunu öne sürer."}]
    assert kaan_api.ilgili_cumle("Atatürk nerede doğdu?", sonuc, kesin=True) is None


def test_ad_basta():
    assert kaan_api.ad_basta("")                                    # cümle başı: "Başkenti Canberra, …"
    assert kaan_api.ad_basta("Ülkenin ")                            # "Ülkenin başkenti Berlin"
    assert not kaan_api.ad_basta("Dini ")                           # "Dini başkent Gniezno'dur" başka bir şeyin başkenti
    assert not kaan_api.ad_basta("İstilacılar Mısır'daki hanedanı kuran ve ")


def test_parantezli_canli_baslik_konu_sayilmaz(monkeypatch):
    """"Galatasaray (erkek kürek takımı)" Galatasaray sorusunun maddesi değildir; yönlendirme adı eşleşirse sayılır."""
    canli._onbellek.clear()
    sayfalar = [{"index": 1, "title": "Galatasaray (erkek kürek takımı)", "extract": "Galatasaray SK'nin erkek kürek takımı, Türkiye Kürek Şampiyonası'nda mücadele etmektedir."},
                {"index": 2, "title": "Galatasaray SK", "redirects": [{"title": "Galatasaray"}],
                 "extract": "Galatasaray Spor Kulübü, İstanbul'da 1905 yılında kurulan spor kulübüdür."}]
    monkeypatch.setattr(canli, "_getir", lambda url, sure: json.dumps({"query": {"pages": sayfalar}}).encode())
    sonuc = v.ara("Galatasaray ne zaman kuruldu?")
    assert [(s["baslik"], s["neden"]) for s in sonuc] == [("Galatasaray (erkek kürek takımı)", "canli"), ("Galatasaray SK", "baslik")]


@ARAMA
@pytest.mark.parametrize("soru,beklenen", [("Safahat'ı kim yazdı?", "Safahat, Mehmet Âkif Ersoy'un eseridir."),
                                           ("Çalıkuşu'nu kim yazdı?", "Çalıkuşu, Reşat Nuri Güntekin'in eseridir.")])
def test_eser_yazari_dogrudan(ar, soru, beklenen):
    from rag.dogrudan import dogrudan_cevap
    assert dogrudan_cevap(soru, ar.ara(soru, k=3)) == ("Kaynaklara göre: " + beklenen, "kaynak_cumlesi")


@ARAMA
def test_eser_cevabi_yazar_yoksa_verilmez(ar):
    from rag.dogrudan import dogrudan_cevap
    assert dogrudan_cevap("İstiklal Marşı'nı kim yazdı?", ar.ara("İstiklal Marşı'nı kim yazdı?", k=3)) is None


def test_yalniz_fiil_icin_canli_ayrinti_cekilmez(monkeypatch):
    """"kim yazdı": tam metinde "yazdı" geçen paragraf giriş pasajının önüne geçmez (canlıda Safahat 'bilgi yok' olmuştu)."""
    monkeypatch.setattr(kaan_api.vikipedi_canli, "ayrinti", lambda *a, **k: pytest.fail("çağrılmamalı"))
    sonuc = [{"baslik": "Safahat", "govde": "Safahat, bir kitaptır.", "kaynak": "Vikipedi", "neden": "baslik"}]
    assert kaan_api.ayrinti_cevabi("Safahat'ı kim yazdı?", sonuc) == (None, sonuc)


@ARAMA
@pytest.mark.parametrize("soru,baslik", [("Çalıkuşu kimin eseri", "Çalıkuşu (roman)"), ("Çalıkuşu romanının yazarı kim", "Çalıkuşu (roman)"),
                                         ("Çalıkuşu yazarı kimdir", "Çalıkuşu (roman)"), ("Safahat kitabının yazarı kim", "Safahat"),
                                         ("Nutuk kimin eseri?", "Nutuk (Mustafa Kemal Atatürk)")])
def test_tur_sozcugu_baslik_adayi_degil(ar, soru, baslik):
    """Soruda özel ad varken "eser/roman/yazar" başlık olmaz ("Eser", "Yazar" maddelerine düşmüyordu)."""
    assert ar.ara(soru, k=3)[0]["baslik"] == baslik


@ARAMA
@pytest.mark.parametrize("soru", ["Çalıkuşu kimin eseri", "Çalıkuşu romanının yazarı kim", "Çalıkuşu yazarı kimdir"])
def test_eser_yazar_soylesisleri_dogrudan(ar, soru):
    from rag.dogrudan import dogrudan_cevap
    assert dogrudan_cevap(soru, ar.ara(soru, k=3))[0] == "Kaynaklara göre: Çalıkuşu, Reşat Nuri Güntekin'in eseridir."


@ARAMA
def test_eser_turu_uyusmazsa_cevap_yok(ar):
    """"Çalıkuşu filminin yönetmeni": giriş cümlesi roman anlatıyor, yönetmen adı vermez."""
    from rag.dogrudan import dogrudan_cevap
    s = "Çalıkuşu filminin yönetmeni kim"
    assert dogrudan_cevap(s, ar.ara(s, k=3)) is None


@ARAMA
@pytest.mark.parametrize("soru,beklenen", [("Nutuk kimin eseri?", "Kaynaklara göre: Nutuk, Gazi Mustafa Kemal'in eseridir."),
                                           ("Nutuk'u kim yazdı?", "Kaynaklara göre: Nutuk, Gazi Mustafa Kemal'in eseridir."),
                                           ("Safahat'ı kim yazdı?", "Kaynaklara göre: Safahat, Mehmet Âkif Ersoy'un eseridir.")])
def test_eser_unvanli_ad_ve_tam_ad(ar, soru, beklenen):
    """Giriş cümlesinde unvan/sıfat arada olsa da ("…olan Gazi Mustafa Kemal'in … konuşmasının metni") ad dizisi başından alınır."""
    from rag.dogrudan import dogrudan_cevap
    assert dogrudan_cevap(soru, ar.ara(soru, k=3))[0] == beklenen


@ARAMA
@pytest.mark.parametrize("soru", ["İstiklal Marşı'nı kim yazdı?", "Mesnevi'yi kim yazdı?"])
def test_kurum_ya_da_ulke_yazar_sayilmaz(ar, soru):
    """"Türkiye ve Kıbrıs Türk Cumhuriyeti'nin millî marşı": ülke yazar değildir; giriş cümlesinde yazar yoksa cevap verilmez."""
    from rag.dogrudan import dogrudan_cevap
    assert dogrudan_cevap(soru, ar.ara(soru, k=3)) is None
