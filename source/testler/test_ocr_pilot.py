"""OGM sayfa OCR pilotu: ölçüm yardımcıları ve Kaggle betiğinin sayfa bölücüsü."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from veri.ocr_pilot import dongu_var, kelimeler, levenshtein, olc_sayfa, sade

KOK = Path(__file__).resolve().parents[1]


def test_sade_birlestirir_ve_isaretleri_atar():
    assert sade("tepki -\nmeler $x^2$ | **Baş**") == "tepkimeler x^2 Baş"
    assert kelimeler("Krebs döngüsü 1937'de") == ["krebs", "döngüsü", "de"]


def test_levenshtein_ve_dongu():
    assert levenshtein("kitap", "kitab") == 1 and levenshtein("", "abc") == 3
    assert dongu_var(" ".join(["bir iki üç dört beş altı yedi sekiz"] * 5))
    assert not dongu_var("bu sayfada her cümle farklı ve döngü yok " * 1)


def test_olc_sayfa_olcu_metniyle():
    o = olc_sayfa({"ad": "olcu_x", "mod": "tam_280", "metin": "Popülasyonlar dinamik yapıdadır."}, "Popülasyonlar dinamik bir yapıdadır.")
    assert o["kelime_yakalama"] == 0.75 and o["fazla_kelime"] == 0.0 and 0 < o["cer"] < 0.2


def test_bol_bos_satirdan_keser():
    metin = (KOK / "bulut/ocr_pilot_kaggle.py").read_text(encoding="utf-8")   # betik girdisiz içe aktarılamaz → yalnız bol()
    ad = {}
    exec(metin[metin.index("def bol("):metin.index("def isci(")], ad)
    r = Image.new("RGB", (200, 400), "white")
    d = ImageDraw.Draw(r)
    for y in list(range(0, 190, 10)) + list(range(215, 400, 10)):   # 190–215 arası boş
        d.line([(0, y), (200, y)], fill="black", width=3)
    ust, alt = ad["bol"](r)
    assert 190 <= ust.size[1] <= 215 and ust.size[1] + alt.size[1] == 400

