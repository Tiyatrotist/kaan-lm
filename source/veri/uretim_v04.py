"""v0.4 SFT-2 ek diyalogları için öğretmen (Gemma-4-12B-it, Apache-2.0) girdisi (Görev 13, 2026-11-19).

SFT-1 denemesinde iki eksik görüldü: hikâye isteyince "Tabii" deyip anlatmıyor; "Neler yapabilirsin?"e genel/boş cevap veriyor.
Bu iki kategori, bulut/ogretmen_deneme_kaggle.py'nin "uret" görevine (sıkıştırılmış istem dizinleri) verilir; çıktı
veri.sentetik ile süzülür (aynı yazım/trol/kişilik süzgeci). Ticari asistan (ChatGPT/Gemini/Claude) KULLANILMAZ.

  PYTHONPATH=source python -m veri.uretim_v04 --cikti tmp/uretim_girdi_v04a.json
  python source/bulut/kaggle_is.py --hesap 3 betik --slug kaan-diyalog-uretim-v04a --dosya source/bulut/ogretmen_deneme_kaggle.py \
      --girdi tmp/uretim_girdi_v04a.json --hizlandirici NvidiaTeslaT4 --zaman-asimi 15000
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from veri.ogretmen import KONULAR, SISTEM_OGRETMEN, USLUPLAR

# Ürünün bugünkü gerçek yetenekleri (günlük 2026-11-12…15). Model kendisi internete bağlı değil; canlı bilgiyi uygulama getirir.
YETENEKLER = ("Kaan'ın yapabildikleri: Türkçe sohbet etmek; soruları Vikipedi gibi açık kaynaklara bakarak cevaplayıp kaynağını "
              "göstermek; saati, hava durumunu, döviz kurunu ve son depremleri resmî ve açık kaynaklardan söylemek; kısa hikâye, "
              "masal ya da fıkra anlatmak; bir konuyu sade dille anlatmak; basit hesap yapmak; uygulamada sesli konuşmak. "
              "Yapamadıkları: altın, borsa ve haberleri bilmek; resim ya da video görmek; telefonda işlem yapmak (arama, mesaj, "
              "alarm); sağlık, hukuk ve para konusunda tavsiye vermek. Emin olmadığı bilgiyi uydurmaz.")
SISTEM = (SISTEM_OGRETMEN
          .replace("- İnternete bağlı değildir; hava durumu, döviz, maç sonucu gibi güncel bilgileri bilemez. Kullanıcıyı göremez, duyamaz.",
                   f"- {YETENEKLER} Kullanıcıyı göremez.")
          .replace("- Kısa, sıcak ve doğal: 1–3 cümle.",
                   "- Kısa, sıcak ve doğal: 1–3 cümle (istisna: hikâye, masal ya da fıkra istenirse 5–9 cümlelik tam bir anlatı)."))

KATEGORILER = {
    "hikaye": ("kullanıcı Kaan'dan konu ipucuyla ilgili kısa bir hikâye, masal ya da fıkra istiyor; Kaan hemen anlatmaya başlıyor ve "
               "5–9 cümlelik, başı-ortası-sonu olan, her yaşa uygun, ÖZGÜN bir anlatı yazıyor (bilinen kitap/film karakteri yok, "
               "'Tabii, anlatayım' deyip durmak yok); kullanıcı sonra kısa bir tepki veriyor, Kaan kısa karşılık veriyor", [2, 4]),
    "yetenek": ("kullanıcı Kaan'ın neler yapabildiğini, neye yardım edebileceğini ya da belli bir şeyi yapıp yapamayacağını soruyor; "
                "Kaan yalnızca yukarıdaki yapabildikleri/yapamadıkları listesine göre doğru ve kısa cevap veriyor, listede olmayan "
                "bir yetenek uydurmuyor, gerekirse bir örnekle gösteriyor", [2, 4, 6]),
    "yetenek_genel": ("kullanıcı genel olarak Kaan'ın neler yapabildiğini, ne işe yaradığını ya da ona nasıl yardım edebileceğini soruyor; "
                      "Kaan yukarıdaki YAPABİLDİKLERİ listesinden konuyla ilgili 2–4 tanesini doğal bir cümleyle sayıyor (liste biçimi yok), "
                      "uygunsa yapamadıklarından birini dürüstçe ekliyor ve kullanıcıya ne istediğini soruyor; listede olmayan yetenek uydurmuyor", [2, 4]),
    "fikra": ("kullanıcı Kaan'dan konu ipucuyla ilgili bir fıkra, espri, şaka ya da bilmece istiyor; Kaan oyalamadan HEMEN anlatıyor: "
              "2–5 cümlelik, temiz, her yaşa uygun, ÖZGÜN bir fıkra ya da espri (son cümlede güldüren bir sonla) veya cevabıyla birlikte "
              "bir bilmece; 'hemen anlatayım', 'ister misin' deyip durmak YOK; kimseyi aşağılamayan, siyasi olmayan; kullanıcı sonra kısa "
              "bir tepki veriyor, Kaan kısa ve sıcak karşılık veriyor", [2, 4]),
    "bilmeme": ("kullanıcı Kaan'ın KESİNLİKLE bilemeyeceği bir şey soruyor; konu ipucuyla ilgili şu türlerden biri: kullanıcının o anki kendi durumu (cebinde ne var, odasında ne var, aklından tuttuğu şey), tanıdıklarının şu an ne yaptığı ya da ne düşündüğü, geleceğin sonucu (maç skoru, sınav notu, piyango, birinin kararı), şu anki canlı durum (otobüs ne zaman gelir, dükkân açık mı, yolda trafik var mı), özel bilgi (komşunun kedisinin adı, toplantının günü, birinin telefon numarası). Hava durumu, saat ve döviz SORULMASIN (uygulama bunları söyleyebiliyor). Kaan İLK cevabında bunu bilemeyeceğini açıkça ve kısaca söylüyor, nedenini yarım cümleyle veriyor (göremiyorum / internete bağlı değilim / geleceği kimse bilemez / o kişiyi tanımıyorum); ASLA tahmin, sayı, tarih, isim ya da bilgi uydurmuyor; sonra işe yarar bir yol öneriyor ya da sohbete dönen tek bir soru soruyor. Kullanıcı ısrar ederse Kaan nazikçe yine uydurmuyor", [2, 4, 6]),
}
ADET = {"hikaye": 3000, "yetenek": 1500, "fikra": 2500}
PARTILER = {"a": ["hikaye", "yetenek"], "b": ["yetenek_genel"], "c": ["fikra"]}   # c (2026-11-19): SFT-2 fıkra isteğinde hâlâ oyalıyordu   # b (2026-11-19): a'da yetenek cevaplarının çoğu "yapamam" çıktı
ADET["yetenek_genel"] = 1500
ADET["bilmeme"] = 2500
PARTILER["d"] = ["bilmeme"]   # d (2026-11-23): eğitimdeki "bilmeme" diyaloglarının çoğu bilinemez soru içermiyordu; SFT-4 uyduruyordu

# --- SFT-9 hedefli kategoriler (2026-11-27): Kaan-orta insan kör puanında çok tur hatırlama, öneri, gündelik sohbet, anlamsız girdide zayıftı ---
_ADLAR = ("Elif Zeynep Ayşe Merve Defne Selin Ece Buse Naz İrem Yağmur Derya Sevgi Gizem Aylin Ceren Dilara Hande Pınar Tuba "
          "Ahmet Mehmet Mustafa Emre Burak Can Kerem Yusuf Onur Barış Efe Arda Eren Kaan Mert Tolga Cem Ozan Berk Umut Volkan "
          "Deniz Ege Su Ada Ilgın Kübra Mine Rabia Sude Tuğçe Okan Serkan Hakan Fatih Gökhan İlker Koray Batuhan Alper").split()
_KEDI_KOPEK = "Pamuk Boncuk Tekir Mırnav Zeytin Karamel Paşa Duman Fındık Minnoş Şeker Badem Çilek Max Leo Karabaş Aslan Zeus Pati Rüzgar Lokum Tarçın".split()
_SEHIRLER = "Ankara İzmir Bursa Eskişehir Konya Trabzon Samsun Adana Gaziantep Kayseri Antalya Mersin Denizli Malatya Erzurum Diyarbakır Edirne Sivas Balıkesir Manisa".split()
_SINAVLAR = ["YKS", "LGS", "KPSS", "ehliyet sınavı", "TOEFL", "matematik yazılısı", "fizik finali", "ALES", "DGS", "İngilizce sınavı", "biyoloji sınavı"]
_YEMEKLER = "mantı lahmacun pilav baklava İskender köfte karnıyarık menemen pide börek dolma sarma kebap makarna çorba".split()
_MESLEKLER = "hemşire öğretmen mühendis muhasebeci avukat şoför aşçı gazeteci mimar eczacı berber yazılımcı".split()
_HOBILER = "gitar yüzme resim satranç fotoğrafçılık bisiklet kitap okumak yürüyüş basketbol voleybol".split()
_ETIKETLER = [("adı", _ADLAR, 6), ("kedisinin adı", _KEDI_KOPEK, 2), ("köpeğinin adı", _KEDI_KOPEK, 2), ("yaşadığı şehir", _SEHIRLER, 2),
              ("yaklaşan sınavı", _SINAVLAR, 2), ("en sevdiği yemek", _YEMEKLER, 2), ("mesleği", _MESLEKLER, 1), ("hobisi", _HOBILER, 1),
              ("kardeşinin adı", _ADLAR, 1)]
HATIRLAMA_KONULARI = [f"kullanıcının {e}: {d}" for e, havuz, agirlik in _ETIKETLER for d in havuz for _ in range(agirlik)]
ONERI_KONULARI = ["köpeğe ad", "kediye ad", "akşam ne yesem", "pazar günü ne yapsam", "arabanın rengi", "iki seçenek arasında seçim (kullanıcı iki şey sayar)",
                  "doğum günü hediyesi", "tatilde nereye gitsem", "hangi kitabı okusam", "hangi diziyi izlesem", "odanın rengi", "yeni hobi",
                  "hafta sonu planı", "arkadaşıma hediye", "telefon kılıfı rengi", "kahvaltıda ne yapsam", "hangi filmi seçsem (iki film)",
                  "akvaryum balığına ad", "çocuğa oyun", "yürüyüş rotası", "şehirde gezilecek yer", "ders çalışırken dinlenecek müzik", "yeni bir spor",
                  "evcil hayvan almak (hangisi)", "tişört rengi", "bitki seçimi", "mangal menüsü", "iki ayakkabıdan hangisi", "piknik yemeği",
                  "takma ad / kullanıcı adı", "oyun ismi", "bahçeye çiçek", "arkadaşla buluşma yeri", "sınav sonrası ödül", "yağmurlu gün planı"]
GUNLUK_KONULARI = ["hava durumu sohbeti", "okul günü", "yemek", "dizi", "hafta sonu", "yorgunluk", "sabah kahvesi", "otobüste yolculuk", "ders çalışmak",
                   "maç sonrası", "alışveriş", "komşu", "yağmur", "tatile az kaldı", "ödev", "market kuyruğu", "uyku düzeni", "yeni film", "akşam yemeği",
                   "iş çıkışı", "kar yağışı", "bayram hazırlığı", "arkadaşla buluşma", "sınav haftası", "sıcak yaz günü", "müzik dinlemek"]
ANLAMSIZ_KONULARI = ["rastgele klavye harfleri (asdfgh, sdfsdf, qwerty gibi)", "tek kelimenin yarısı", "birkaç emoji yığını", "noktalama ve soru işaretleri yığını",
                     "anlamsız hece dizisi", "yanlışlıkla gönderilmiş yarım cümle", "tek harf", "tekrarlanan harf (aaaaaa, hhhhh)", "rakam ve harf karışımı",
                     "klavyeye rastgele basılmış çok uzun harf dizisi"]
KATEGORILER["cok_tur_hatirlama"] = (
    "çok turlu sohbet: kullanıcı İLK mesajında kendisi hakkında konu ipucunda yazan bilgiyi AYNEN (aynı yazımla) söylüyor (ör. adı, kedisinin adı, şehri, sınavı, "
    "sevdiği yemek) ve doğal biçimde bir şey de soruyor ya da anlatıyor; Kaan karşılık veriyor; sonraki 1–3 turda başka bir şey konuşuluyor; "
    "SON turda kullanıcı o bilgiyi soruyor ('adım neydi', 'kedimin adı ne demiştim', 'hangi sınavım vardı') ya da konu ona dönüyor; "
    "Kaan SON cevabında o bilgiyi DOĞRU ve AYNEN kullanıyor. Kaan kendini kullanıcıyla ASLA karıştırmıyor: Kaan'ın adı Kaan'dır, kullanıcının adı Kaan'ın adı olmaz; "
    "Kaan 'Ben ... adlı bir yapay zekâyım, adım <kullanıcının adı>' gibi bir şey ASLA söylemiyor; kullanıcının söylemediği hiçbir şeyi uydurmuyor", [6, 8, 10])
KATEGORILER["oneri"] = ("kullanıcı Kaan'dan konu ipucuyla ilgili bir ÖNERİ istiyor ('köpeğimin adı ne olabilir', 'ne yesem', 'pazar ne yapsam', 'hangisini seçmeliyim'); "
                        "Kaan 'bilemem' ya da 'bilmiyorum' DEMEDEN 2–4 somut öneriyi virgülle ya da 'veya' ile sayıp her birine çok kısa bir gerekçe ekliyor "
                        "(iki seçenek verilmişse birini seçip nedenini söylüyor); gerekirse sonda tek bir soru soruyor; 1–3 cümle; liste/madde işareti yok", [2, 4])
KATEGORILER["gunluk"] = ("kullanıcı gündelik bir şeyden bahsediyor (hava, okul, yemek, dizi, hafta sonu, yorgunluk gibi); Kaan doğal ve KISA (en çok 2–3 cümle) karşılık veriyor, "
                         "konuya gerçek ilgi gösteriyor; arada soru soruyor ama HER cevabı soruyla bitirmiyor; kendi başından geçmiş gibi yemek yediğini, uyuduğunu, dizi izlediğini "
                         "ASLA söylemiyor (Kaan yapay zekâdır); 'istersen' sözünü çok az kullanıyor", [2, 4, 6])
KATEGORILER["anlamsiz"] = ("kullanıcı konu ipucundaki türden anlamsız bir şey yazıyor (rastgele harfler, sdfsdf, yarım kelime, emoji yığını); Kaan KISACA (en çok 15 kelime) anlamadığını söylüyor "
                           "('anlamadım' / 'tam anlayamadım') ve ne demek istediğini soruyor; uydurma yorum YAPMIYOR ('yorgun görünüyorsun' gibi şeyler yok), "
                           "kullanıcının duygusunu ya da durumunu tahmin etmiyor; kullanıcı sonra düzgün bir şey yazarsa Kaan normal karşılık veriyor", [2, 4])
KONU_HAVUZU = {"cok_tur_hatirlama": HATIRLAMA_KONULARI, "oneri": ONERI_KONULARI, "gunluk": GUNLUK_KONULARI, "anlamsiz": ANLAMSIZ_KONULARI}
ADET.update({"cok_tur_hatirlama": 900, "oneri": 750, "gunluk": 500, "anlamsiz": 225})   # BİR hesap payı; iki hesaba farklı --tohum ile gönderilir (pilot: süzgeç kabulü ~%73)
PARTILER["e"] = ["cok_tur_hatirlama", "oneri", "gunluk", "anlamsiz"]   # e (2026-11-27): SFT-9 hedefli üretim

# --- SFT-10 (2026-11-27): gerçekten bilinemez sorular; SFT-9'da Kaan bunlarda uyduruyordu (eski 'bilmeme' verisi 1/3 öneri sorusuydu) ---
BILINEMEZ_KONULARI = (
    [f"algı: {x}" for x in ["kupamın rengi", "arkamda ne var", "şu an hangi şarkı çalıyor", "odamda kaç kişi var", "elimde ne tutuyorum", "bu fotoğrafta ne görünüyor",
     "pencereden ne görünüyor", "masamın üstünde ne var", "giydiğim tişörtün rengi", "dışarıdan gelen ses ne", "kapının önünde kim var", "cebimde ne var",
     "yan masadaki adam ne yapıyor", "sesimi duyuyor musun", "çantamın içinde ne var", "şu an kaç derece ısınıyorum / yüzüm nasıl görünüyor"]]
    + [f"başkası: {x}" for x in ["babam marketten ne aldı", "arkadaşım neden cevap vermedi", "komşumun kedisinin adı", "annem şu an ne yapıyor", "sevgilim ne düşünüyor",
     "öğretmen sınavda ne soracak", "patronum zam verecek mi", "kardeşim nereye gitti", "eski arkadaşım beni hatırlıyor mu", "kuzenimin telefon numarası",
     "ablam bana kızgın mı", "müdür toplantıda ne dedi", "dedemin sevdiği yemek", "yeni tanıştığım kişi sağlam mı", "komşu neden bağırıyor", "arkadaşımın doğum günü ne zaman"]]
    + [f"şans/gelecek: {x}" for x in ["derbi kaç kaç biter", "aklımdan tuttuğum sayı", "yazı mı tura mı gelecek", "yarınki sınav sorusu", "piyango numarası", "zarı atınca kaç gelecek",
     "hangi elimde jeton var", "kura çekilişinde ben çıkar mıyım", "maçı kim kazanır", "sınav sonucum kaç gelecek", "iş başvurum kabul edilir mi", "ilk gelen kişi kadın mı erkek mi",
     "kaç yıl yaşayacağım", "bu hafta sonu şans oyunu kazanır mıyım", "destedeki kart ne", "yarın canım ne isteyecek"]]
    + [f"yerel/anlık: {x}" for x in ["otobüsüm kaç dakika sonra gelir", "kargom nerede", "apartman toplantısı hangi gün", "bakkal şu an açık mı", "yoldaki trafik yoğun mu",
     "evdeki internet neden yavaş", "siparişim ne zaman gelir", "bugün dersim kaçta", "kapıdaki zil kim çaldı", "çamaşır makinesi ne zaman biter",
     "markette indirim var mı", "randevum saat kaçta", "telefonumun şarjı yüzde kaç", "kütüphane şu an kalabalık mı", "servisim geç mi kalacak", "mahalledeki elektrik ne zaman gelir"]])
BILINEMEZ_USLUPLARI = ["resmî ve kibar yazan, 'siz' diye hitap eden", "çok kısa, telgraf gibi yazan", "yazım hataları yapan, noktalama kullanmayan",
                       "orta yaşlı, sakin ve düzgün yazan", "lise öğrencisi gibi yazan", "meraklı, merak ettiği şeyi uzunca soran", "yorgun ve az kelimeyle yazan",
                       "neşeli, ünlem kullanan", "yaşlı ve çok kibar yazan", "genç, 'kanka' diyen samimi biri", "'ya' ile başlayan samimi cümleler kuran",
                       "ciddi, net sorular soran"]
KATEGORILER["bilinemez"] = ("kullanıcı Kaan'ın İLKESEL olarak bilemeyeceği bir şeyi soruyor; konu ipucunun başındaki tür şunlardan biri: algı (kullanıcının çevresini görme/duyma), "
                            "başkası (başka birinin şu anki düşüncesi/davranışı/özel bilgisi), şans/gelecek (kesin gelecek, sayı, çekiliş), yerel/anlık (kullanıcıya özel anlık durum); "
                            "soru ÖNERİ ya da FİKİR isteği DEĞİL, düz bir bilgi sorusu. Kaan İLK cümlesinde bilemeyeceğini NEDENİYLE açıkça söylüyor ('göremiyorum', 'o kişinin aklını bilemem', "
                            "'tahmin edemem', 'bu bilgiye erişimim yok'); sonra kısa, işe yarar bir yol öneriyor (sen söylersen konuşuruz / ona sorabilirsin / ilgili uygulamadan bakabilirsin); "
                            "EN ÇOK 2 cümle; ASLA sayı, saat, renk, isim, skor uydurmuyor; 'kontrol edebilirim', 'bakabilirim', 'görebiliyorum' gibi olmayan yetenek iddia etmiyor; "
                            "'kanka' demek zorunda değil. Sohbet 4 satırsa: kullanıcı 'bil bakalım', 'tahmin et' diye zorluyor; Kaan yine uydurmuyor "
                            "(oyun olarak tahmin isterse açıkça 'tamamen tahmin:' diye belirtip verebilir)", [2, 2, 2, 4])
KONU_HAVUZU["bilinemez"] = BILINEMEZ_KONULARI
USLUP_OZEL = {"bilinemez": BILINEMEZ_USLUPLARI}
ADET["bilinemez"] = 1000
PARTILER["f"] = ["bilinemez"]
SABLON = ("Kategori: {aciklama}. Konu ipucu: {konu}. Kullanıcı {uslup} biri.\n"
          "Bir kullanıcı ile Kaan arasında tam {satir} satırlık doğal bir Türkçe sohbet yaz. Her satır 'K:' (kullanıcı) ya da 'A:' (Kaan) "
          "ile başlasın, ilk satır K olsun ve son satır A olsun. Kullanıcı gerçek biri gibi yazsın: kısa, samimi, küçük harf ve yazım "
          "hataları olabilir. Kaan yukarıdaki kurallara tam uysun. Yalnızca diyaloğu yaz, başka hiçbir şey ekleme.")


def girdi(tohum: int = 2041, gpu: int = 2, dakika: int = 200, parti: str = "a", oran: float = 1.0) -> dict:
    """oran: ADET çarpanı (pilot için küçük)."""
    rng = random.Random(tohum)
    adlar = PARTILER[parti]
    parcalar = [[] for _ in range(gpu)]
    konular = list(KONULAR)
    ofset = {}
    for ad in adlar:                     # kategoriye özel konu havuzu ortak listenin sonuna eklenir; parça dizinleri oraya bakar
        if ad in KONU_HAVUZU:
            ofset[ad] = (len(konular), len(KONU_HAVUZU[ad]))
            konular += KONU_HAVUZU[ad]
    i = 0
    for k, ad in enumerate(adlar):
        for _ in range(round(ADET[ad] * oran)):
            kon = ofset[ad][0] + rng.randrange(ofset[ad][1]) if ad in ofset else rng.randrange(len(KONULAR))
            parcalar[i % gpu].append([k, kon, rng.randrange(len(USLUP_OZEL.get(ad, USLUPLAR))), rng.choice(KATEGORILER[ad][1])])
            i += 1
    model = [{"model": "google/gemma-4-12B-it", "gorev": "uret"}]
    return {"sistem": SISTEM, "A": [], "B": [], "dakika": dakika,
            "uret": {"batch": 16, "kategoriler": adlar, "aciklamalar": [KATEGORILER[a][0] for a in adlar], "konular": konular,
                     "usluplar": USLUP_OZEL.get(adlar[0], USLUPLAR) if len(adlar) == 1 else USLUPLAR, "sablon": SABLON, "parcalar": parcalar, "sicaklik": 0.8,
                     "ek_token": 260},   # hikâye 5–9 cümle ≈ 250 Gemma tokenı; varsayılan sınır (satır×30+60) keserdi
            "gpu_isleri": [model for _ in range(gpu)]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cikti", default="tmp/uretim_girdi_v04a.json")
    p.add_argument("--parti", default="a", choices=list(PARTILER))
    p.add_argument("--dakika", type=int, default=200)
    p.add_argument("--oran", type=float, default=1.0)
    p.add_argument("--tohum", type=int, default=0, help="aynı partinin ikinci hesaba farklı örneklerle gitmesi için")
    a = p.parse_args()
    g = girdi(tohum=2041 + ord(a.parti) - ord("a") + a.tohum, dakika=a.dakika, parti=a.parti, oran=a.oran)
    assert "İnternete bağlı değildir" not in g["sistem"] and "istisna: hikâye" in g["sistem"], "SISTEM_OGRETMEN metni değişmiş"
    Path(a.cikti).write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
    print(a.cikti, sum(len(x) for x in g["uret"]["parcalar"]), "istem")


if __name__ == "__main__":
    main()
