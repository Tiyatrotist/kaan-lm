"""Konuşma testi senaryo şablonu: CSV -> JSONL dönüşümü ve denetim (Görev 2)."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from degerlendirme.senaryo import KATEGORILER, csv_oku, denetle  # noqa: E402

BASLIK = ["kategori", "yazar", "k1", "a1", "k2", "a2", "k3", "a3", "k4", "beklenen_not"]


def _yaz(yol, satirlar):
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(BASLIK)
        for s in satirlar:
            w.writerow(s + [""] * (len(BASLIK) - len(s)))
    return yol


def test_gecerli_satirlar_donusur(tmp_path):
    yol = _yaz(tmp_path / "a.csv", [
        ["selamlasma", "ali", "selam naber", "", "", "", "", "", "", "kısa selam verir"],
        ["tekrar_eden", "ali", "hava nasıl", "", "hava nasıl", "", "hava nasıl", "", "", "aynı cevabı yinelemez"],
        ["cok_tur", "ali", "bir kedi aldım", "Ne güzel! Adını koydun mu?", "Pamuk koydum", "Çok tatlı bir isim.",
         "Peki ona ne yedirmeliyim?", "", "", "kediden söz etmeyi sürdürür"],
    ])
    senaryolar, hatalar = csv_oku(yol)
    assert hatalar == [] and len(senaryolar) == 3
    assert senaryolar[0]["mesajlar"] == [{"rol": "kullanici", "icerik": "selam naber"}]
    # tekrar_eden: boş asistan turları koşucuda modelin kendi cevabıyla doldurulur
    assert [m["icerik"] for m in senaryolar[1]["mesajlar"]] == ["hava nasıl", "@model", "hava nasıl", "@model", "hava nasıl"]
    # cok_tur: insan yazımı asistan cevapları aynen korunur, son mesaj kullanıcıdır
    assert senaryolar[2]["mesajlar"][1] == {"rol": "asistan", "icerik": "Ne güzel! Adını koydun mu?"}
    assert senaryolar[2]["mesajlar"][-1]["rol"] == "kullanici"


def test_hatalar_satir_numarasiyla_bildirilir(tmp_path):
    yol = _yaz(tmp_path / "b.csv", [
        ["bilinmeyen_kategori", "ali", "merhaba", "", "", "", "", "", "", "x"],          # 2: kategori geçersiz
        ["selamlasma", "ali", "", "", "", "", "", "", "", "x"],                          # 3: k1 boş
        ["selamlasma", "ali", "merhaba", "", "", "", "", "", "", ""],                    # 4: beklenen_not boş
        ["cok_tur", "ali", "a", "", "b", "", "c", "", "", "x"],                          # 5: cok_tur'da asistan cevabı yok
        ["tekrar_eden", "ali", "x y", "", "z", "", "x y", "", "", "x"],                  # 6: mesajlar aynı değil
        ["selamlasma", "ali", "bana 0532 123 45 67 den ulaş", "", "", "", "", "", "", "x"],  # 7: telefon
        ["selamlasma", "ali", "a", "", "", "", "c", "", "", "x"],                        # 8: boşluklu tur
    ])
    senaryolar, hatalar = csv_oku(yol)
    assert senaryolar == []
    satirlar = sorted(int(h.split(":")[0].replace("satır ", "")) for h in hatalar)
    assert satirlar == [2, 3, 4, 5, 6, 7, 8]


def test_denetle_eksik_kategori_ve_yineleme():
    s = [{"kategori": "selamlasma", "mesajlar": [{"rol": "kullanici", "icerik": "Merhaba"}], "beklenen_not": "x"}] * 2
    rapor = denetle(s)
    assert rapor["sayilar"]["selamlasma"] == 2
    assert set(rapor["eksik"]) == set(KATEGORILER)            # hiçbirinde 8 yok
    assert rapor["yinelenen"] == ["Merhaba"]                  # aynı ilk mesaj iki kez
    assert rapor["toplam"] == 2 and rapor["tamam"] is False
