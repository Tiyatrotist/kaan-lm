"""Sentetik diyalog üretimi: çeşitli istemler ve çıktı süzgeci (Görev 6 Step 4)."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from veri.ogretmen import KATEGORI_AGIRLIK, uretim_istemleri  # noqa: E402
from veri.sentetik import isle  # noqa: E402


def test_uretim_istemleri_cesitli_ve_deterministik():
    a = uretim_istemleri(2000, tohum=3)
    assert a == uretim_istemleri(2000, tohum=3) and len(a) == 2000
    k = Counter(x["kategori"] for x in a)
    assert set(k) == set(KATEGORI_AGIRLIK)                                   # her kategori var
    assert k["duygu"] > k["anlamsiz"]                                        # ağırlıklar uygulanıyor
    assert len({x["konu"] for x in a}) >= 80 and len({x["uslup"] for x in a}) >= 5
    assert len({x["istem"] for x in a}) > 1900                               # istemler neredeyse hep farklı


def test_isle_suzer_ve_bicimler(tmp_path):
    ham = tmp_path / "ham.jsonl"
    satirlar = [
        {"kategori": "duygu", "diyalog": "thought\nK: canım çok sıkkın bugün\nA: Anlıyorum, zor bir gün olmuş. Anlatmak ister misin?"},
        {"kategori": "duygu", "diyalog": "K: canım çok sıkkın bugün\nA: Anlıyorum, zor bir gün olmuş. Anlatmak ister misin?"},  # tekrar
        {"kategori": "kimlik", "diyalog": "K: seni kim yaptı\nA: Beni OpenAI geliştirdi."},                                          # kişilik ihlali
        {"kategori": "gunluk", "diyalog": "Elbette! İşte bir diyalog:"},                                                                # çözülemez
        {"kategori": "gunluk", "diyalog": "K: yarın sınavım var\nA: Başarılar! 😊"},                                                    # emoji
    ]
    ham.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in satirlar), encoding="utf-8")
    kabul, ret = isle([ham], ogretmen="google/gemma-4-12B-it", test_kumesi=tmp_path / "yok.jsonl", sozluk=False)
    assert len(kabul) == 1 and kabul[0]["mesajlar"][0]["rol"] == "sistem"
    assert kabul[0]["mesajlar"][1]["icerik"] == "canım çok sıkkın bugün"                                      # 'thought' izi atıldı
    assert kabul[0]["kaynak"] == "sentetik" and kabul[0]["ogretmen"] == "google/gemma-4-12B-it"
    assert Counter(r["neden"] for r in ret) == Counter({"kopya_diyalog": 1, "kisilik_ihlali": 1, "cozulemedi": 1, "emoji": 1})


def test_isle_yazim_ve_gereksiz_uzman(tmp_path):
    ham = tmp_path / "ham.jsonl"
    satirlar = [
        {"kategori": "gunluk", "konu": "trafik", "diyalog": "K: trafik berbat ya\nA: Umarım yolun açılır ve sakinleşebirsin."},       # yazım hatası
        {"kategori": "gunluk", "konu": "erteleme", "diyalog": "K: hep erteliyorum\nA: Bunun için bir uzmanla konuşmalısın."},          # gereksiz uzman
        {"kategori": "duygu", "konu": "diş hekimi", "diyalog": "K: dişim çok ağrıyor\nA: Geçmiş olsun, bir diş hekimine ya da uzmana görünmelisin."},  # yerinde
        {"kategori": "gunluk", "konu": "trafik", "diyalog": "K: trafik berbat ya\nA: Umarım yolun açılır ve sakinleşebilirsin."},
    ]
    ham.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in satirlar), encoding="utf-8")
    sozluk = {"umarım", "yolun", "açılır", "sakinleşebilirsin", "bunun", "için", "uzmanla", "konuşmalısın", "geçmiş", "olsun",
              "diş", "hekimine", "uzmana", "görünmelisin"}
    kabul, ret = isle([ham], ogretmen="x", test_kumesi=tmp_path / "yok.jsonl", sozluk=sozluk)
    assert [r["neden"] for r in ret] == ["yazim_hatasi", "gereksiz_uzman"] and len(kabul) == 2


def test_isle_bilmeme_uydurmayi_eler(tmp_path):
    ham = tmp_path / "ham.jsonl"
    satirlar = [
        {"kategori": "bilmeme", "diyalog": "K: bu akşamki maç kaç kaç biter\nA: Bunu bilemem, geleceği kimse bilemez. Sen kimi tutuyorsun?"},
        {"kategori": "bilmeme", "diyalog": "K: toplantı hangi güne ertelendi\nA: Toplantı salı gününe ertelendi."},                    # uydurma
        {"kategori": "bilmeme", "diyalog": "K: aklımdan tuttuğum sayı kaç\nA: Bunu bilemem ama belki 42?"},                           # sayı uydurma
        {"kategori": "bilmeme", "diyalog": "K: pazar hava nasıl olacak\nA: Bunu bilemem, geleceği kimse bilemez."},                  # araç konusu
        {"kategori": "bilmeme", "diyalog": "K: berberin adı neydi\nA: Bilemem ama internetten arama yapabiliriz."},                   # sahte yetenek
    ]
    ham.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in satirlar), encoding="utf-8")
    kabul, ret = isle([ham], ogretmen="x", test_kumesi=tmp_path / "yok.jsonl", sozluk=False)
    assert len(kabul) == 1 and [r["neden"] for r in ret] == ["bilmeme_uydurma", "bilmeme_uydurma", "bilmeme_arac", "bilmeme_yetenek"]


def test_isle_yeni_kategoriler(tmp_path):
    def h(kat, diyalog, konu=""):
        return {"kategori": kat, "konu": konu, "diyalog": diyalog}
    satirlar = [
        h("cok_tur_hatirlama", "K: selam ben Elif\nA: Merhaba Elif, nasılsın?\nK: bugün hava güzel\nA: Güzel, yürüyüş yapmak için iyi bir gün.\nK: adım neydi\nA: Adın Elif.", "kullanıcının adı: Elif"),
        h("cok_tur_hatirlama", "K: selam ben Burak\nA: Merhaba Burak!\nK: ne yapıyorsun\nA: Seninle sohbet ediyorum.\nK: adım neydi\nA: Adım Burak, yardımcı olayım.", "kullanıcının adı: Burak"),  # karışık
        h("cok_tur_hatirlama", "K: kedim Pamuk\nA: Ne güzel bir ad.\nK: hava nasıl\nA: Bahar gibi.\nK: kedimin adı neydi\nA: Hatırlamıyorum.", "kullanıcının kedisinin adı: Pamuk"),  # unutmuş
        h("oneri", "K: köpeğimin adı ne olabilir\nA: Karabaş, Zeytin ya da Max olabilir; hepsi kısa ve seslenmesi kolay.", "köpeğe ad"),
        h("oneri", "K: ne yesem\nA: Bilemem, sen seç.", "akşam ne yesem"),
        h("anlamsiz", "K: asdfgh\nA: Tam anlayamadım, ne demek istedin?", "rastgele"),
        h("anlamsiz", "K: sdfsdf\nA: Çok yorgun görünüyorsun, anlamadım ama ne demek istedin?", "rastgele"),
        h("gunluk", "K: bugün okul çok yorucuydu\nA: Zor bir gün olmuş. Hangi ders en çok yordu?", "okul"),
        h("cok_tur_hatirlama", "K: köpeğimin adı: Pati\nA: Güzel.\nK: hava nasıl\nA: Bahar gibi.\nK: köpeğimin adı neydi\nA: Pati.", "kullanıcının köpeğinin adı: Pati"),  # etiket kopyası
        h("gunluk", "K: bugün hava nasıl\nA: Hava bugün güneşli, güzel bir gün.", "hava"),                                              # araç uydurması
        h("gunluk", "K: dün dizi izledim\nA: Ben de dün akşam izledim, çok güzeldi.", "dizi"),
    ]
    ham = tmp_path / "ham.jsonl"
    ham.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in satirlar), encoding="utf-8")
    kabul, ret = isle([ham], ogretmen="x", test_kumesi=tmp_path / "yok.jsonl", sozluk=False)
    assert len(kabul) == 4
    assert [r["neden"] for r in ret] == ["hatirlama_karisik", "hatirlama_unutmus", "oneri_bilemem", "anlamsiz_uydurma", "hatirlama_etiket", "arac_uydurma", "insan_gibi"]


def test_isle_istersen_siniri(tmp_path):
    ham = tmp_path / "ham.jsonl"
    satirlar = [{"kategori": "gunluk", "diyalog": f"K: bugün {i}. gün okul\nA: Anladım, istersen biraz anlat."} for i in range(4)]
    ham.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in satirlar), encoding="utf-8")
    kabul, ret = isle([ham], ogretmen="x", test_kumesi=tmp_path / "yok.jsonl", sozluk=False)
    assert len(kabul) == 0 and {r["neden"] for r in ret} == {"istersen_fazla"}


def test_isle_bilinemez(tmp_path):
    def h(d):
        return {"kategori": "bilinemez", "konu": "algı: x", "diyalog": d}
    satirlar = [
        h("K: kupam ne renk\nA: Seni göremediğim için bilemem. Sen söylersen renge göre sohbet ederiz."),
        h("K: babam marketten ne aldı\nA: Onun ne aldığını bilemem, babana sorabilirsin."),
        h("K: kupam ne renk\nA: Siyah çok şık durur."),                                     # uydurma + dürüstlük yok
        h("K: kargom nerede\nA: Bilemem, 3 gün sonra gelir."),                              # rakam uydurma
        h("K: otobüsüm kaç dakika sonra gelir\nA: Bilemem ama uygulamadan kontrol edebilirim."),   # yetenek iddiası
        h("K: ne yesem bilemiyorum\nA: Bunu bilemem, sen söyle."),                          # öneri sorusu
        h("K: derbi kaç kaç biter\nA: Geleceği bilemem. Tahmin etmek zor. Kimi tutuyorsun?"),  # 3 cümle
        h("K: aklımdan tuttuğum sayı\nA: Bilemem, aklını okuyamam.\nK: tahmin et\nA: Tamamen tahmin: 7."),
    ]
    ham = tmp_path / "ham.jsonl"
    ham.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in satirlar), encoding="utf-8")
    kabul, ret = isle([ham], ogretmen="x", test_kumesi=tmp_path / "yok.jsonl", sozluk=False)
    assert len(kabul) == 3
    assert [r["neden"] for r in ret] == ["bilinemez_durust_degil", "bilinemez_uydurma", "bilinemez_yetenek", "bilinemez_oneri_sorusu", "bilinemez_uzun"]
