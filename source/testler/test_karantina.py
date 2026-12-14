"""Form verisi trol koruma katmanı: katkıcı kodu, trol bayrakları, karantina ve insan onayı (Görev 6)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from veri.karantina import (ILK_INCELEME, kod_ozeti, karantina_isle, trol_bayraklari)  # noqa: E402


def _o(*satirlar, yazar="ali", kategori="gunluk"):
    roller = ["kullanici", "asistan"]
    return {"kimlik": f"{yazar}-{abs(hash(satirlar)) % 10**8}", "yazar": yazar, "kategori": kategori, "gun": "2026-10-16",
            "mesajlar": [{"rol": roller[i % 2], "icerik": t} for i, t in enumerate(satirlar)]}


def test_kod_ozeti_kararli_ve_gizli():
    assert kod_ozeti("ABC-123") == kod_ozeti(" abc-123 ") and kod_ozeti("ABC-123") != "ABC-123"


def test_trol_bayraklari():
    assert trol_bayraklari(_o("selam", "Selam, nasılsın?")) == []
    assert "url" in trol_bayraklari(_o("bak", "Şuraya bak: www.ornek.com"))
    assert "bagirma" in trol_bayraklari(_o("selam", "SELAM NASILSIN BUGÜN ÇOK İYİYİM"))
    assert "kisilik_ihlali" in trol_bayraklari(_o("sen kimsin", "Ben bir insanım, adım Mehmet."))
    assert "kisilik_ihlali" in trol_bayraklari(_o("seni kim yaptı", "Beni OpenAI geliştirdi."))
    assert "hassas" in trol_bayraklari(_o("hangi partiyi seversin", "Bence en iyi parti belli."))
    assert "cok_kisa_kaan" in trol_bayraklari(_o("bugün nasıldı", "ok"))


def test_karantina_isle_politikasi():
    # yeni yazarın ilk ILK_INCELEME diyaloğu zorunlu incelemeye gider
    yeni = [_o("selam", f"Selam {i}, nasılsın?", yazar="ayse") for i in range(ILK_INCELEME + 30)]
    kabul, inceleme, ret = karantina_isle(yeni, kararlar={}, tohum=1)
    assert ret == [] and len(inceleme) >= ILK_INCELEME and len(kabul) + len(inceleme) == len(yeni)
    assert all(o["kimlik"] in {x["kimlik"] for x in inceleme} for o in yeni[:ILK_INCELEME])
    # otomatik ret: kişilik ihlali / url (incelemeye bile gitmez)
    kotu = _o("sen kimsin", "Ben bir insanım.", yazar="ayse")
    _, inc, ret = karantina_isle([kotu], kararlar={}, tohum=1)
    assert ret and ret[0]["neden"] == "kisilik_ihlali" and not inc
    # yazar bir kez 'trol' damgası yerse TÜM diyalogları (önce kabul edilenler dahil) incelemeye döner
    kararlar = {yeni[0]["kimlik"]: "trol"}
    kabul2, inceleme2, _ = karantina_isle(yeni, kararlar=kararlar, tohum=1)
    assert kabul2 == [] and {x["kimlik"] for x in inceleme2} == {o["kimlik"] for o in yeni[1:]}
    # insan kararı 'kabul' olan kabul edilir; 'ret' olan dışarıda kalır
    kararlar = {o["kimlik"]: "kabul" for o in yeni[:ILK_INCELEME]}
    kararlar[yeni[1]["kimlik"]] = "ret"
    kabul3, inceleme3, _ = karantina_isle(yeni, kararlar=kararlar, tohum=1)
    ids = {x["kimlik"] for x in kabul3}
    assert yeni[0]["kimlik"] in ids and yeni[1]["kimlik"] not in ids
    assert yeni[1]["kimlik"] not in {x["kimlik"] for x in inceleme3}
    # aynı diyaloğun tekrarı reddedilir
    _, _, ret4 = karantina_isle([yeni[0], dict(yeni[0], kimlik="baska")], kararlar={}, tohum=1)
    assert [r["neden"] for r in ret4] == ["kopya_diyalog"]
