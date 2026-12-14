"""Dürüm Endeksi testleri (sentetik sayılar)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from premium import durum_endeksi as de  # noqa: E402


def olcum(ay, tavuk, et=None, adet=5):
    return {"ay": ay, "dukkanlar": [
        {"sehir": "Ankara", "ad": "GizliDurumcu", "fiyatlar": {"tavuk dürüm": tavuk, "et dürüm": et or 0},
         "kaynak": "x", "tarih": ay + "-01"} for _ in range(adet)]}


def veri(donem=3, tufe=(), olcumler=()):
    return {
        "baslangic_ayi": "2026-11",
        "dayanak": "dayanak notu",
        "fiyatlar": {"baslangic": {"referans": "tavuk dürüm", "tl": 249.99},
                     "arti": {"referans": "et dürüm", "tl": 449.99}},
        "tufe_aylik_degisim": [{"ay": a, "yuzde": y, "kaynak": "u"} for a, y in tufe],
        "olcumler": list(olcumler),
        "ayar": {"fiyat_donemi_ay": donem},
    }


def test_baslangic_ayinda_tam_fiyat():
    v = veri()
    assert de.abonelik_fiyati(v, "baslangic", "2026-11") == 249.99
    assert de.abonelik_fiyati(v, "arti", "2026-11") == 449.99


def test_baslangictan_once_hata():
    with pytest.raises(ValueError):
        de.abonelik_fiyati(veri(), "arti", "2026-10")
    with pytest.raises(ValueError):
        de.menu(veri(), "2026-10")


def test_zincirleme_yuzde_10():
    v = veri(tufe=[("2026-12", 10), ("2027-01", 10)])
    e = de.endeks_hesapla(v, "arti", "2027-01")
    assert e.fiyat == pytest.approx(449.99 * 1.21) and not e.tahmini


def test_eksik_ay_tahmini():
    v = veri(tufe=[("2027-01", 10)])  # 2026-12 yok
    e = de.endeks_hesapla(v, "baslangic", "2027-01")
    assert e.tahmini and e.fiyat == pytest.approx(249.99 * 1.1)


@pytest.mark.parametrize("tl,beklenen", [(187.3, 189.99), (190, 189.99), (190.01, 194.99), (1, 4.99)])
def test_yuvarlama(tl, beklenen):
    assert de.yuvarla(tl) == beklenen


def test_donem_3_ay():
    v = veri(3, tufe=[("2026-12", 10), ("2027-01", 10), ("2027-02", 10)])
    f = lambda a: de.abonelik_fiyati(v, "arti", a)
    assert f("2026-11") == f("2026-12") == f("2027-01") == 449.99
    assert f("2027-02") == de.yuvarla(449.99 * 1.331)  # dönem başı: 2027-02


def test_donem_12_ay():
    v = veri(12, tufe=[(f"2027-{m:02d}", 5) for m in range(1, 12)])
    assert de.abonelik_fiyati(v, "arti", "2027-10") == 449.99
    assert de.abonelik_fiyati(v, "arti", "2027-11") == de.yuvarla(449.99 * 1.05 ** 11)


def test_olcumle_yeniden_tabanlama():
    v = veri(olcumler=[olcum("2027-05", 300, 600)], tufe=[("2027-06", 10)])
    assert de.endeks_fiyati(v, "baslangic", "2027-04") == pytest.approx(249.99)  # ölçümden önce
    assert de.endeks_fiyati(v, "baslangic", "2027-05") == 300
    assert de.endeks_fiyati(v, "baslangic", "2027-06") == pytest.approx(330)
    assert de.endeks_fiyati(v, "arti", "2027-06") == pytest.approx(660)


def test_bes_dukkandan_az_taban_degismez():
    v = veri(olcumler=[olcum("2027-05", 300, 600, adet=4)])
    assert de.endeks_fiyati(v, "baslangic", "2027-05") == pytest.approx(249.99)


def test_menu_sekli_ve_dukkan_adi_yok():
    v = veri(tufe=[("2026-12", 10)], olcumler=[olcum("2026-12", 300, 600)])
    m = de.menu(v, "2026-12")
    assert "GizliDurumcu" not in json.dumps(m, ensure_ascii=False)
    assert m["para_birimi"] == "TRY" and len(m["gecmis"]) == 2 and m["dayanak"] == "dayanak notu"
    assert m["planlar"]["arti"] == {"referans": "et dürüm", "guncel_fiyat": 449.99}
    assert m["gecmis"][-1]["tufe_kumulatif_yuzde"] == 10.0
    assert "Google Play komisyonu ve KDV bu fiyatın içindedir" in m["yontem"]


@pytest.mark.skipif(not (Path(__file__).resolve().parents[2] / 'data/premium/durum_endeksi.json').exists(), reason='yayınlanmayan veri gerekir')
def test_gercek_veri_baslangic():
    m = de.menu(json.loads(de.VERI_YOLU.read_text(encoding="utf-8")), "2026-11")
    assert (m["planlar"]["baslangic"]["guncel_fiyat"], m["planlar"]["arti"]["guncel_fiyat"]) == (249.99, 449.99)


def test_bos_veri_cli_1(capsys, tmp_path, monkeypatch):
    p = tmp_path / "v.json"
    p.write_text("{}")
    monkeypatch.setattr(de, "VERI_YOLU", p)
    assert de._ana(["menu", "--ay", "2026-11"]) == 1
    assert "Hata" in capsys.readouterr().err
