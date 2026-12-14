"""Toplu OCR: parçalama, sayfa adları, biten/kalan hesabı, birleştirme."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from veri import ocr_toplu as o  # noqa: E402


def test_parcala_kitaplari_bolmeden_dengeler():
    kitaplar = [{"id": str(i), "sayfa": s} for i, s in enumerate([400, 350, 300, 250, 200, 150, 100, 50])]
    kovalar = o.parcala(kitaplar, 4)
    assert sorted(k["id"] for kova in kovalar for k in kova) == sorted(k["id"] for k in kitaplar)
    yuk = [sum(k["sayfa"] for k in kova) for kova in kovalar]
    assert max(yuk) - min(yuk) <= 100


def test_sayfa_adi_geri_cozulur():
    ad = o.sayfa_adi("cografya", "dc0c592e-079b-f111", 120)
    assert ad == "cografya_dc0c592e_120" and o.ad_coz(ad) == ("cografya", "dc0c592e", 120)


def test_kalanlar_hatali_ve_bos_sayfalari_yeniden_verir_birlestir_siralar(tmp_path, monkeypatch):
    monkeypatch.setattr(o, "IS", tmp_path / "is")
    monkeypatch.setattr(o, "INEN", tmp_path / "inen")
    monkeypatch.setattr(o, "AYIKLANMIS", tmp_path / "ayik")
    monkeypatch.setattr(o, "APP", tmp_path)
    sayfalar = [{"ad": f"tarih_aaaaaaaa_{n}", "ders": "tarih"} for n in (1, 2, 3, 10)]
    (tmp_path / "is/p1").mkdir(parents=True)
    (tmp_path / "is/p1/sayfalar.json").write_text(json.dumps(sayfalar))
    tur1 = tmp_path / "inen/p1/tur1/cikti"
    tur1.mkdir(parents=True)
    (tur1 / "gpu0.jsonl").write_text("\n".join(json.dumps(k) for k in [
        {"ad": "tarih_aaaaaaaa_10", "ders": "tarih", "metin": "On", "token": 1},
        {"ad": "tarih_aaaaaaaa_2", "ders": "tarih", "metin": "", "token": 0, "hata": "boş çıktı"}]) + "\n")
    (tur1 / "gpu1.jsonl").write_text(json.dumps({"ad": "tarih_aaaaaaaa_1", "ders": "tarih", "metin": "Bir", "token": 1}) + "\n")
    assert [s["ad"] for s in o.kalanlar(1)] == ["tarih_aaaaaaaa_2", "tarih_aaaaaaaa_3"]
    tur2 = tmp_path / "inen/p1/tur2/cikti"
    tur2.mkdir(parents=True)
    (tur2 / "gpu0.jsonl").write_text(json.dumps({"ad": "tarih_aaaaaaaa_2", "ders": "tarih", "metin": "İki", "token": 1}) + "\n")
    assert [s["ad"] for s in o.kalanlar(1)] == ["tarih_aaaaaaaa_3"]
    o.birlestir(None)
    satirlar = [json.loads(s) for s in open(tmp_path / "ayik/tarih/aaaaaaaa/ocr.jsonl")]
    assert [s["sayfa"] for s in satirlar] == [1, 2, 10] and satirlar[1]["metin"] == "İki"


def test_tekrar_temizle_dongu_artigini_atar_metni_korur():
    assert o.tekrar_temizle("Alıştırma 20\n" + "." * 300) == "Alıştırma 20\n..."
    assert o.tekrar_temizle("Soru 1\n" + "[?]\n" * 50) == "Soru 1"
    tablo = "| a | b |\n" + "| | |\n" * 6 + "Son."
    assert o.tekrar_temizle(tablo) == "| a | b |\n| | |\nSon."
    assert o.tekrar_temizle("Bir.\nİki.\nBir.") == "Bir.\nİki.\nBir."
