"""İnsan yazımı diyalog formu (CSV) -> eğitim JSONL dönüştürücüsü (Görev 6 Step 1)."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cekirdek.kisilik import SISTEM_SOHBET_V2  # noqa: E402
from veri.diyalog_csv import BASLIK, csv_oku, metni_coz  # noqa: E402


def test_metni_coz():
    m = metni_coz("K: selam naber\nA: Selam! İyiyim, senden naber?\nK: iyi ya\nkeyifler yerinde\nA: Sevindim.")
    assert [x["rol"] for x in m] == ["kullanici", "asistan", "kullanici", "asistan"]
    assert m[2]["icerik"] == "iyi ya\nkeyifler yerinde"                       # çok satırlı mesaj birleşir
    assert metni_coz("Kullanıcı: selam\nKaan: Selam!")[1]["icerik"] == "Selam!"   # uzun etiketler de kabul
    assert metni_coz("selam naber") == []                                      # etiketsiz metin: çözülemez


def _yaz(yol, satirlar):
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(BASLIK)
        w.writerows(satirlar)
    return yol


def test_csv_oku_donusturur_ve_reddeder(tmp_path):
    test_kumesi = tmp_path / "konusma_v1.jsonl"
    test_kumesi.write_text('{"kategori":"duygu","mesajlar":[{"rol":"kullanici","icerik":"Canım çok sıkıldı"}]}\n', encoding="utf-8")
    yol = _yaz(tmp_path / "d.csv", [
        ["duygu", "ali", "kendim", "evet", "K: bugün işte çok yoruldum\nA: Geçmiş olsun, zor bir gün olmuş. Biraz dinlenebildin mi?\nK: daha yeni geldim\nA: O zaman önce bir çay koy kendine, sonra anlatırsın."],
        ["gunluk", "ali", "kendim", "hayır", "K: ne yesem\nA: Makarna nasıl?"],                       # izin yok -> atlanır
        ["gunluk", "ornek", "kendim", "evet", "K: selam\nA: Selam!"],                             # şablon örneği -> atlanır
        ["duygu", "ayse", "kendim", "evet", "K: canım çok sıkıldı\nA: Anlıyorum, anlatmak ister misin?"],  # test kümesiyle çakışır
        ["selamlasma", "ayse", "yapay zekâ (Qwen3.5)", "evet", "K: selam\nA: Selam! 😊"],         # emoji -> ret
        ["selamlasma", "ayse", "kendim", "evet", "selam naber"],                                  # etiketsiz -> ret
    ])
    ornekler, hatalar = csv_oku(yol, test_kumesi=test_kumesi)
    assert len(ornekler) == 1
    o = ornekler[0]
    assert o["mesajlar"][0] == {"rol": "sistem", "icerik": SISTEM_SOHBET_V2}               # onaylı yeni komutla
    assert o["kategori"] == "duygu" and o["yazar"] == "ali" and o["kaynak"] == "insan"
    nedenler = {h.split(": ", 1)[1].split(" ")[0] for h in hatalar}
    assert {"test_sizintisi", "emoji", "cozulemedi"} <= nedenler
    assert not any("satır 3" in h or "satır 4" in h for h in hatalar)                       # izinsiz/örnek satırlar hata değil, sessizce atlanır
    # yapay zekâ yardımıyla yazılan kabul edilse bile insan verisi sayılmaz
    yol2 = _yaz(tmp_path / "e.csv", [["selamlasma", "ayse", "yapay zekâ (Qwen3.5)", "evet", "K: selam\nA: Selam, hoş geldin!"]])
    o2, _ = csv_oku(yol2, test_kumesi=test_kumesi)
    assert o2[0]["kaynak"] == "yz_yardimli" and o2[0]["yz_notu"] == "yapay zekâ (Qwen3.5)"
