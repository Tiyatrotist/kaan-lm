import sys
sys.path.insert(0, "/srv/apps/kaan/source/degerlendirme")
import sizinti_tara as s


def test_normalle_turkce_ve_noktalama():
    assert s.normalle("Türkiye'nin  Başkenti NERESİ?") == s.normalle("türkiyenin başkenti neresi")
    assert s.normalle("IŞIK") == "ışık"


def test_metinler_ve_ortusme():
    egitim = {"mesajlar": [{"rol": "sistem", "icerik": "x"}, {"rol": "kullanici", "icerik": "Fransa'nın başkenti neresi?"}]}
    kume = {n for n in map(s.normalle, s.metinler(egitim))}
    assert s.normalle("fransanın BAŞKENTİ neresi") in kume
    assert s.normalle("Almanya'nın başkenti neresi") not in kume
