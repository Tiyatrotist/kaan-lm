"""API istem hazırlığı: rag_istemi her yolda aynı biçimde (5'li) döner (kaynaksız varsayılan yol dahil)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "products" / "api"))

import kaan_api  # noqa: E402
from kaan_api import SohbetIstegi, rag_istemi  # noqa: E402


def _istek(metin, **ek):
    return SohbetIstegi(mesajlar=[{"rol": "kullanici", "icerik": metin}], **ek)


def test_rag_istemi_kaynaksiz_varsayilan_yol_5_deger_doner():
    """kaynakli verilmediğinde (arayüzün varsayılanı) 6 değer dönüp çağıranı çökertiyordu."""
    sonuc = rag_istemi(_istek("Merhaba!"))
    assert len(sonuc) == 5 and sonuc[0] is None and sonuc[4] is None


def test_rag_istemi_sohbet_kalibi_ve_aramasiz_yol(monkeypatch):
    class Sahte:                                     # arama sonuçsuz
        def ara(self, *a, **k):
            return []
    monkeypatch.setitem(kaan_api.durum, "arayici", Sahte())
    monkeypatch.setattr(kaan_api.vikipedi_canli, "ara", lambda *a, **k: [])   # testte ağa çıkma
    assert len(rag_istemi(_istek("Merhaba!", kaynakli=True))) == 5          # sohbet kalıbı
    assert len(rag_istemi(_istek("kuantum alan kuramı nedir", kaynakli=True))) == 5   # sonuç yok


def test_tekrar_yasagi_varsayilan_3_sinirli_ve_uretime_iletilir(monkeypatch):
    import pydantic
    import pytest
    assert _istek("merhaba").tekrar_yasagi == 3
    assert _istek("merhaba", tekrar_yasagi=0).tekrar_yasagi == 0
    for kotu in (-1, 7):
        with pytest.raises(pydantic.ValidationError):
            _istek("merhaba", tekrar_yasagi=kotu)
    yakalanan = {}

    def sahte_uret(model, ids, *a, **k):
        yakalanan.update(k)
        return iter(())
    monkeypatch.setattr(kaan_api, "uret_akis", sahte_uret)
    monkeypatch.setitem(kaan_api.durum, "tok", type("T", (), {"decode": lambda self, x: ""})())
    monkeypatch.setitem(kaan_api.durum, "model", object())
    monkeypatch.setitem(kaan_api.durum, "dur", [0])
    list(kaan_api.uret_parcalar(_istek("merhaba", tekrar_yasagi=4), {"ids": [1], "rag": False, "ham": [], "soru": "merhaba",
                                                                    "kaynaklar": []}))
    assert yakalanan.get("ngram_yasagi") == 4


def test_surum_adi_symlink_zincirini_cozmez(tmp_path):
    """releases/guncel -> kaan-kucuk-v0.3.2, içindeki model.pt -> v0.3: etiket v0.3.2 olmalı (yayındaki sürüm), v0.3 değil."""
    eski = tmp_path / "kaan-kucuk-v0.3"
    yeni = tmp_path / "kaan-kucuk-v0.3.2"
    eski.mkdir(); yeni.mkdir()
    (eski / "model.pt").write_bytes(b"x")
    (yeni / "model.pt").symlink_to("../kaan-kucuk-v0.3/model.pt")
    (tmp_path / "guncel").symlink_to("kaan-kucuk-v0.3.2")
    assert kaan_api.surum_adi(tmp_path / "guncel" / "model.pt") == ("v0.3.2", "kaan-kucuk-v0.3.2")
    assert kaan_api.surum_adi(eski / "model.pt") == ("v0.3", "kaan-kucuk-v0.3")
    assert kaan_api.surum_adi(tmp_path / "baska" / "agirlik.pt")[0] == "baska"      # beklenmeyen ad: olduğu gibi


def test_bitti_ozeti_istem_token_icerir(monkeypatch):
    """Kapı hakkı için: bitiş özetinde gerçek istem uzunluğu (sistem + RAG + geçmiş) bulunur."""
    monkeypatch.setattr(kaan_api, "uret_akis", lambda *a, **k: iter([5, 6]))
    monkeypatch.setitem(kaan_api.durum, "tok", type("T", (), {"coz": lambda self, x: "selam"})())
    monkeypatch.setitem(kaan_api.durum, "model", object())
    monkeypatch.setitem(kaan_api.durum, "dur", [0])
    plan = {"ids": [1, 2, 3, 4, 9, 9, 9], "rag": False, "ham": [], "soru": "merhaba", "kaynaklar": []}
    ozet = [o for _, o in kaan_api.uret_parcalar(_istek("merhaba"), plan) if o][-1]
    assert ozet["istem_token"] == 7 and ozet["token_sayisi"] == 2


def test_onerilen_sicaklik_surume_gore(tmp_path, monkeypatch):
    """komut.json'daki önerilen sıcaklık, istemci sicaklik göndermezse kullanılır (v0.3.3b: 0.7; eski modeller 0.4)."""
    import json
    (tmp_path / "komut.json").write_text(json.dumps({"sohbet": "v2", "sicaklik": 0.7}), encoding="utf-8")
    assert kaan_api.onerilen_ayarlar(tmp_path)["sicaklik"] == 0.7
    assert kaan_api.onerilen_ayarlar(tmp_path / "yok")["sicaklik"] == 0.4
    assert _istek("merhaba").sicaklik is None and _istek("merhaba", sicaklik=0.2).sicaklik == 0.2
    yakalanan = {}

    def sahte_uret(model, ids, n, sicaklik, *a, **k):
        yakalanan["sicaklik"] = sicaklik
        return iter(())
    monkeypatch.setattr(kaan_api, "uret_akis", sahte_uret)
    monkeypatch.setitem(kaan_api.durum, "tok", type("T", (), {"coz": lambda self, x: ""})())
    monkeypatch.setitem(kaan_api.durum, "model", object())
    monkeypatch.setitem(kaan_api.durum, "dur", [0])
    monkeypatch.setitem(kaan_api.durum, "onerilen", {"sicaklik": 0.7})
    plan = {"ids": [1], "rag": False, "ham": [], "soru": "x", "kaynaklar": []}
    list(kaan_api.uret_parcalar(_istek("merhaba"), plan))
    assert yakalanan["sicaklik"] == 0.7                                  # gönderilmedi → önerilen
    list(kaan_api.uret_parcalar(_istek("merhaba", sicaklik=0.3), plan))
    assert yakalanan["sicaklik"] == 0.3                                  # gönderildi → istemcininki


ATATURK = [{"baslik": "Mustafa Kemal Atatürk", "neden": "baslik", "kaynak": "Vikipedi",
            "govde": "Mustafa Kemal Atatürk (1881, Selanik - 10 Kasım 1938, İstanbul), Türk asker ve devlet adamıdır. "
                     "Türkiye Cumhuriyeti'nin kurucusu ve ilk cumhurbaşkanıdır."}]


def test_ayrinti_sorusu_tanim_cumlesi_dondurmez(monkeypatch):
    """"Atatürk'ün annesi kimdir?" → Atatürk'ün tanımı dönüyordu (2026-11-15). Yerelde yoksa canlı tam maddeden ayrıntı cümlesi."""
    from rag.dogrudan import artan_terimler, dogrudan_cevap
    assert artan_terimler("Mustafa Kemal Atatürk'ün annesi kimdir?", ["Mustafa Kemal Atatürk"]) == {"annes"}
    assert artan_terimler("Atatürk kimdir?", ["Mustafa Kemal Atatürk"]) == set()
    assert artan_terimler("yer çekimi nedir", ["Yerçekimi"]) == set()
    assert artan_terimler("Mevlana kimdir?", ["Mevlânâ Celâleddîn-i Rûmî"]) == set()
    soru = "Atatürk'ün annesi kimdir?"
    assert dogrudan_cevap(soru, ATATURK) is None
    assert dogrudan_cevap("Atatürk kimdir?", ATATURK)[0].startswith("Kaynaklara göre: Mustafa Kemal Atatürk")
    assert kaan_api.ilgili_cumle(soru, ATATURK) is None                  # tanım cümlesine düşmez

    istenen = []
    monkeypatch.setattr(kaan_api.vikipedi_canli, "ayrinti", lambda baslik, terimler: istenen.append((baslik, terimler)) or
                        "Annesi Zübeyde Hanım, 1857 yılında Langaza'da doğmuştur.\nBabası Ali Rıza Efendi'dir.")
    cevap, sonuc = kaan_api.ayrinti_cevabi(soru, ATATURK)
    assert cevap == ("Kaynaklara göre: Annesi Zübeyde Hanım, 1857 yılında Langaza'da doğmuştur.", "kaynak_cumlesi")
    assert istenen == [("Mustafa Kemal Atatürk", {"annes"})] and sonuc[1]["govde"].startswith("Annesi")   # giriş pasajı ilk, ayrıntı ikinci
    monkeypatch.setattr(kaan_api.vikipedi_canli, "ayrinti", lambda *a: "")          # canlı yok/hata → None (model/bilgi yok yolu)
    assert kaan_api.ayrinti_cevabi(soru, ATATURK) == (None, ATATURK)


def test_ayrinti_ad_izleyen_cumleyi_secer():
    ham = [{"baslik": "Mustafa Kemal Atatürk", "neden": "baslik", "kaynak": "Vikipedi",
            "govde": "1888'de babasını kaybetti. Babası Ali Rıza Efendi gümrük memuruydu ve kereste ticareti yapardı."}]
    assert kaan_api.ilgili_cumle("Atatürk'ün babası kimdir?", ham)[0].startswith("Babası Ali Rıza Efendi")


def test_ayrinti_madde_adinin_ardindaki_cumleyi_secer():
    ham = [{"baslik": "Türkiye", "neden": "baslik", "kaynak": "Vikipedi",
            "govde": "Kılıç Arslan 1097'de başkentini Konya'ya taşımıştır. "
                     "Ankara, Türkiye'nin başkenti ve ikinci en kalabalık şehri; İstanbul ise en kalabalık şehridir."}]
    assert kaan_api.ilgili_cumle("Türkiye'nin başkenti nedir?", ham)[0].startswith("Ankara, Türkiye'nin başkenti")


def test_ayrinti_sayi_sorusu_sayiyi_sozcugun_yaninda_arar():
    ham = [{"baslik": "Ankara", "neden": "baslik", "kaynak": "Vikipedi",
            "govde": "Nüfusun yaklaşık dörtte üçü hizmet sektöründe, %2'si tarımda çalışır. "
                     "Cumhuriyetin kuruluşundan günümüze nüfusu iki katı hızda artmıştır. "
                     "2025 yıl sonu itibarıyla Ankara'nın il nüfusu 5.910.320 kişidir."}]
    assert kaan_api.ilgili_cumle("Ankara'nın nüfusu kaç?", ham, kesin=True)[0].startswith("2025 yıl sonu")
    assert kaan_api.ilgili_cumle("Ankara'nın nüfusu kaç?", ham[:0] + [dict(ham[0], govde=ham[0]["govde"].rsplit(" 2025", 1)[0])],
                                 kesin=True) is None      # sayı yanında değilse cevap yok (yanlış cümle verilmez)
