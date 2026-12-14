"""kor_tablo: aynı senaryolar iki modelden karışık sırayla, anahtar ayrı; puan ortalaması modele göre doğru toplanır."""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from degerlendirme.kor_tablo import sonuc, yap  # noqa: E402


def _rapor(yol, cevap):
    s = [{"kategori": k, "mesajlar": [{"rol": "kullanici", "icerik": f"soru {i}"}], "cevap": f"{cevap} {i}"}
         for i, k in enumerate(["a", "a", "b", "b"])]
    yol.write_text(json.dumps({"sonuclar": s}), encoding="utf-8")
    return yol


def test_yap_ve_sonuc(tmp_path):
    a, b, cikti = _rapor(tmp_path / "a.json", "eski"), _rapor(tmp_path / "b.json", "yeni"), tmp_path / "t.csv"
    assert yap(a, b, cikti, kategori_basi=1) == {"satir": 4, "senaryo": 2}
    satirlar = list(csv.DictReader(open(cikti, encoding="utf-8-sig")))
    anahtar = json.loads((tmp_path / "t.anahtar.json").read_text())
    for r in satirlar:   # eski cevaplara 2, yenilere 4 puan
        r["puan_1_5"] = "4" if "yeni" in r["konusma_ve_kaan_cevabi"] else "2"
        assert anahtar["satirlar"][r["no"]]["model"] == ("b" if "yeni" in r["konusma_ve_kaan_cevabi"] else "a")
    with open(tmp_path / "dolu.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=satirlar[0].keys()); w.writeheader(); w.writerows(satirlar)
    assert sonuc(tmp_path / "t.anahtar.json", tmp_path / "dolu.csv")["ortalama"] == {str(a): 2.0, str(b): 4.0}
