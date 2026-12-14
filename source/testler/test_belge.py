"""Belge analizi: parçalama, bellek deposu (TTL/LRU/sınırlar), BM25, özet, özet niyeti ve API uç noktaları."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "products" / "api"))

import kaan_api  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from rag import belge  # noqa: E402
from rag.belge import BelgeBuyuk, BelgeDeposu, BelgeYok, ozet, ozet_niyeti, parcala, sayfali_parcala  # noqa: E402

METIN = ("Fotosentez bitkilerin ışık enerjisini kimyasal enerjiye çevirdiği süreçtir. Bu süreç yeşil yapraklardaki kloroplastlarda gerçekleşir. "
         "Fotosentez sırasında su ve karbondioksit kullanılır.\n\n"
         "Mitokondri hücrenin enerji santralidir. Hücresel solunum burada gerçekleşir ve ATP üretilir. "
         "Hayvan hücrelerinde de mitokondri bulunur.\n\n"
         "Fransız Devrimi 1789 yılında başlamıştır. Devrim monarşiyi sona erdirmiş ve cumhuriyeti getirmiştir.")


def test_parcala_sinirlar_ve_cumle_butunlugu():
    uzun = " ".join(f"Bu {i}. numaralı cümledir ve biraz uzundur." for i in range(80))
    p = parcala(uzun)
    assert len(p) > 1 and all(len(x) <= belge.KAYNAK_KARAKTER for x in p)
    assert all(x.endswith(".") for x in p)
    assert parcala("x" * 1000 + " yy")[0] and all(len(x) <= belge.KAYNAK_KARAKTER for x in parcala("kelime " * 500))
    assert parcala("") == []


def test_sayfa_numarasi():
    r = sayfali_parcala("Birinci sayfa cümlesi.\fİkinci sayfa cümlesi.\fÜçüncü.")
    assert [s for _, s in r] == [1, 2, 3]
    assert [s for _, s in sayfali_parcala("Sayfa bilgisi yok.")] == [None]


def _depo(monkeypatch, t):
    monkeypatch.setattr(BelgeDeposu, "_simdi", staticmethod(lambda: t[0]))
    return BelgeDeposu()


def test_depo_ttl_son_kullanimdan_sayilir(monkeypatch):
    t = [1000.0]
    d = _depo(monkeypatch, t)
    i = d.olustur("a", "Merhaba dünya.")["belge_id"]
    t[0] += belge.TTL_SN - 10
    d.al(i)                                  # kullanım süreyi tazeler
    t[0] += belge.TTL_SN - 10
    d.al(i)
    t[0] += belge.TTL_SN + 1
    with pytest.raises(BelgeYok):
        d.al(i)
    with pytest.raises(BelgeYok):
        d.hazirla("bilinmeyen")


def test_depo_lru_ve_sil(monkeypatch):
    t = [1.0]
    monkeypatch.setattr(belge, "EN_FAZLA_BELGE", 2)
    d = _depo(monkeypatch, t)
    a = d.olustur("a", "bir.")["belge_id"]
    t[0] += 1
    b = d.olustur("b", "iki.")["belge_id"]
    t[0] += 1
    d.al(a)                                  # a yeniden kullanıldı → en eski b
    c = d.olustur("c", "üç.")["belge_id"]
    with pytest.raises(BelgeYok):
        d.al(b)
    d.al(a), d.al(c)
    d.sil(a)
    with pytest.raises(BelgeYok):
        d.al(a)


def test_depo_boyut_sinirlari():
    d = BelgeDeposu()
    with pytest.raises(BelgeBuyuk):
        d.olustur("a", "x" * (belge.PARCA_KARAKTER + 1))
    with pytest.raises(ValueError):
        d.olustur("a", "   ")
    i = d.olustur("a", "x" * belge.PARCA_KARAKTER)["belge_id"]
    for _ in range(11):
        d.ekle(i, "x" * belge.PARCA_KARAKTER)
    with pytest.raises(BelgeBuyuk):
        d.ekle(i, "x" * belge.PARCA_KARAKTER)


def test_bm25_turkce_ekli_sozcuk_dogru_pasaj():
    d = BelgeDeposu()
    i = d.olustur("a", METIN)["belge_id"]
    d.hazirla(i)
    bulunan = d.ara(i, "fotosentezin amacı nedir?")
    assert bulunan and "Fotosentez" in bulunan[0]["metin"]
    assert "Mitokondri" in d.ara(i, "mitokondride ne olur")[0]["metin"]
    assert d.ara(i, "kuantum bilgisayar") == []


def test_ozet_belge_sirasinda():
    cumleler = [f"Birinci konu {k} hakkında önemli bir açıklama cümlesidir burada." for k in "abcdefgh"]
    o = ozet(cumleler, n=3)
    assert len(o) == 3 and o == sorted(o, key=cumleler.index)


def test_ozet_niyeti():
    for s in ("Bu belgeyi özetle", "özet", "Ne anlatıyor?", "kısaca anlat", "ana fikir nedir"):
        assert ozet_niyeti(s), s
    assert not ozet_niyeti("Fotosentez nedir?")


# --- API ---

class _Ayar:
    baglam_uzunlugu = 1024
    sozluk_boyutu = 100


class _Model:
    ayarlar = _Ayar()


class _Tok:
    def coz(self, x):
        return "Bitkiler ışığı kullanır."


@pytest.fixture
def api(monkeypatch):
    for k, v in {"model": _Model(), "tok": _Tok(), "dur": [0], "onerilen": {"sicaklik": 0.4}, "parametre": 1, "model_yolu": "v0.4",
                 "model_klasoru": "k", "aciklama": "", "baslangic": 0, "yuklenme_sn": 0, "ekler": {}}.items():
        monkeypatch.setitem(kaan_api.durum, k, v)
    cagrilar = []
    monkeypatch.setattr(kaan_api, "sohbet_istemi", lambda tok, m: [1] * 10)
    monkeypatch.setattr(kaan_api, "uret_akis", lambda *a, **k: cagrilar.append(1) or iter([5]))
    monkeypatch.setattr(kaan_api, "belgeler", BelgeDeposu())
    istemci = TestClient(kaan_api.app)
    istemci.cagrilar = cagrilar
    return istemci


def _sohbet(api, mesaj, belge_id, **ek):
    return api.post("/v1/sohbet", json={"mesajlar": [{"rol": "kullanici", "icerik": mesaj}], "belge_id": belge_id, **ek})


def _hazir_belge(api):
    i = api.post("/v1/belge", json={"ad": "ders.pdf", "metin": METIN[:200]}).json()["belge_id"]
    assert api.post(f"/v1/belge/{i}/ekle", json={"metin": METIN[200:]}).json()["karakter"] == len(METIN)
    h = api.post(f"/v1/belge/{i}/hazir").json()
    assert h["parca_sayisi"] >= 1 and h["ozet"]
    return i


def test_api_ozet_sohbeti_model_cagrilmaz(api):
    i = _hazir_belge(api)
    y = _sohbet(api, "Bu belgeyi özetle", i).json()
    assert y["cevap"].startswith("Belgenin öne çıkan noktaları:\n- ")
    assert y["gorevli"] == "belge" and y["istem_token"] == 0 and not api.cagrilar
    akis = _sohbet(api, "ne anlatıyor", i, akis=True).text
    assert "Belgenin öne çıkan noktaları" in akis and '"gorevli": "belge"' in akis and not api.cagrilar


def test_api_belge_sorusu_kaynaklar_ve_istem_token(api):
    i = _hazir_belge(api)
    y = _sohbet(api, "fotosentezin amacı nedir?", i).json()
    assert y["gorevli"] == "belge" and y["istem_token"] == 10 and api.cagrilar
    k = y["kaynaklar"][0]
    assert set(k) == {"parca", "sayfa", "metin"} and k["sayfa"] is None and len(k["metin"]) <= 160
    print(y["cevap"], y["kaynaklar"])


def test_api_belgede_yoksa_bilmiyor_modelsiz(api):
    i = _hazir_belge(api)
    y = _sohbet(api, "kuantum bilgisayar nasıl çalışır", i).json()
    assert y["cevap"] == "Bu bilgi belgede geçmiyor." and y["gorevli"] == "belge" and not api.cagrilar


def test_api_410_ve_413_ve_400(api):
    assert _sohbet(api, "merhaba", "yok").status_code == 410
    assert _sohbet(api, "merhaba", "yok").json()["hata"]["kod"] == "belge_yok"
    assert api.post("/v1/belge/yok/ekle", json={"metin": "a"}).status_code == 410
    assert api.post("/v1/belge/yok/hazir").status_code == 410
    assert api.post("/v1/belge", json={"ad": "a", "metin": "x" * 24001}).status_code == 413
    assert api.post("/v1/belge", json={"ad": "a", "metin": "  "}).status_code == 400
    i = _hazir_belge(api)
    assert api.delete(f"/v1/belge/{i}").status_code == 204
    assert _sohbet(api, "özetle", i).status_code == 410


def test_api_belge_hazir_degilse_409(api):
    i = api.post("/v1/belge", json={"ad": "a", "metin": "Bir cümle burada."}).json()["belge_id"]
    assert _sohbet(api, "özetle", i).status_code == 409


def test_saglik_ve_model_belge_ozelligini_bildirir(api):
    assert api.get("/v1/saglik").json()["belge"] is True
    assert api.get("/v1/model").json()["ozellikler"]["belge"] is True
