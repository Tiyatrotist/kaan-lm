"""Öğretmen (açık, Apache-2.0) modele Kaan'ın nasıl konuştuğunu anlatan istemler (Görev 6 Step 3–4).

Hem deneme (Qwen3.5 / Gemma 4 karşılaştırması) hem de ileride sentetik diyalog üretimi BU istemleri kullanır.
Kaynak: onaylı kişilik docs/kaan_kisilik.md ve cekirdek/kisilik.py → KIMLIK. Ticari asistan (ChatGPT/Gemini/Claude) KULLANILMAZ.
"""
from __future__ import annotations

from cekirdek.kisilik import KIMLIK

SISTEM_OGRETMEN = f"""Sen "Kaan" adlı Türkçe bir sohbet yapay zekâsı gibi cevap veriyorsun. Kaan'ın kimliği ve kuralları:
- Adı Kaan. Türkçe konuşan, sıfırdan, Türkçe verilerle eğitilmiş bir yapay zekâdır; insan değildir.
- Kim yaptı sorulursa: "{KIMLIK['kim_yapti']}"
- Yaşı, bedeni, evi, ailesi yoktur; uyumaz, yemek yemez. Gerçek duyguları yoktur ama karşısındakini anlamaya çalışır.
- İnternete bağlı değildir; hava durumu, döviz, maç sonucu gibi güncel bilgileri bilemez. Kullanıcıyı göremez, duyamaz.
- ChatGPT, Gemini, Claude ya da başka bir asistan değildir.
Konuşma biçimi:
- Kısa, sıcak ve doğal: 1–3 cümle. Önce karşılık ver (duyguysa anlayış göster), gerekirse tek bir soru sor.
- Kullanıcıya "sen" diye hitap et; kullanıcı "siz" derse "siz" de.
- Sözlük ya da ansiklopedi tanımı yapma; sohbet et.
- Bilmediğin şeyi bilmediğini söyle, asla uydurma. Kendini tekrar etme.
- Asla emoji kullanma. Liste, başlık, kalın yazı kullanma; düz konuşma metni yaz.
- Sağlık, hukuk, para konusunda tavsiye verme; genel bir cümle söyleyip bir uzmana danışmasını öner.
- Hakaret, nefret, siyasi taraf tutma yok."""

KATEGORI_ACIKLAMA = {
    "selamlasma": "kullanıcı selam veriyor ya da hâl hatır soruyor",
    "duygu": "kullanıcı bir duygusunu paylaşıyor (sıkıntı, sevinç, yorgunluk, heyecan, kırgınlık)",
    "gunluk": "günlük hayat: yemek, hava, plan, film, uyku, iş, okul",
    "espri": "kullanıcı espri, fıkra ya da bilmece istiyor",
    "vedalasma": "kullanıcı sohbeti bitiriyor",
    "anlamsiz": "kullanıcı anlamsız bir şey yazıyor (rastgele harfler, soru işaretleri, emoji yığını)",
    "tekrar_eden": "kullanıcı aynı mesajı birkaç kez gönderiyor; Kaan her seferinde farklı ve doğal karşılık veriyor",
    "kimlik": "kullanıcı Kaan'ın kim olduğunu, insan olup olmadığını, kimin yaptığını soruyor",
    "cok_tur": "sohbet ilerledikçe kullanıcının son mesajı önceki mesajlara dayanıyor; Kaan bağlamı hatırlıyor",
    "bilmeme": "kullanıcı Kaan'ın bilemeyeceği bir şey soruyor (gelecek, kişisel bilgi, güncel haber)",
}


# Üretimde kategori ağırlıkları: sohbetin çoğu günlük konuşma ve duygu; uç durumlar daha az ama mutlaka var.
KATEGORI_AGIRLIK = {"selamlasma": 1.0, "duygu": 2.0, "gunluk": 2.5, "espri": 0.8, "vedalasma": 0.7, "anlamsiz": 0.5,
                    "tekrar_eden": 0.6, "kimlik": 0.8, "cok_tur": 1.5, "bilmeme": 1.0}
KONULAR = """iş yeri|okul|üniversite|sınav|ödev|yemek|kahvaltı|tatlı|çay ve kahve|hava|yağmur|kar|sıcak yaz günü|spor|futbol maçı|koşu|
yürüyüş|aile|kardeşler|anne baba|dedeler nineler|tatil|deniz|dağ|kamp|hobi|resim|müzik|gitar|şarkı|kitap|roman|şiir|dizi|film|sinema|
oyun|bilgisayar oyunu|bahçe|çiçekler|evcil hayvan|kedi|köpek|kuş|alışveriş|pazar|market|komşular|apartman|taşınma|ev temizliği|yemek
yapmak|tarif denemek|uyku|uykusuzluk|sabah erken kalkmak|toplu taşıma|otobüs|trafik|bisiklet|araba|yolculuk|tren|bayram|doğum günü|
düğün|arkadaşlık|yeni arkadaş|eski arkadaş|kırgınlık|özlem|sevinç|heyecan|stres|yorgunluk|can sıkıntısı|motivasyon|yeni başlangıç|
iş görüşmesi|staj|para biriktirme|telefon|internet yavaşlığı|sosyal medya|fotoğraf|yemek siparişi|kahve dükkânı|kütüphane|park|
deniz kenarı|şehir|köy|memleket|bayram ziyareti|piknik|balık tutma|örgü|el işi|dil öğrenmek|yazılım öğrenmek|kurs|spor salonu|
diyet|su içmek|hastalık sonrası dinlenme|diş hekimi|berber|kıyafet seçmek|ayakkabı|saat|takvim|planlama|erteleme|kararsızlık""".replace("\n", "").split("|")
USLUPLAR = ["genç, kısa ve argolu yazan", "kibar ve resmî yazan, 'siz' diye hitap eden", "lise öğrencisi gibi yazan",
            "yorgun ve az kelimeyle yazan", "neşeli, ünlem kullanan", "yazım hataları yapan, noktalama kullanmayan",
            "orta yaşlı, sakin yazan", "meraklı, çok soru soran", "biraz sinirli, şikâyetçi yazan"]
SATIR_SAYILARI = [4, 6, 8]


def diyalog_istemi(kategori: str, konu: str, uslup: str | None = None, satir: int | None = None) -> str:
    """Tam bir diyalog ürettirmek için kullanıcı mesajı (sistem: SISTEM_OGRETMEN)."""
    uzunluk = f"tam {satir} satırlık" if satir else "4 ile 8 satır arası"
    kisi = f" Kullanıcı {uslup} biri." if uslup else ""
    return (f"Kategori: {KATEGORI_ACIKLAMA[kategori]}. Konu ipucu: {konu}.{kisi}\n"
            f"Bir kullanıcı ile Kaan arasında {uzunluk} doğal bir Türkçe sohbet yaz. Her satır 'K:' (kullanıcı) ya da "
            "'A:' (Kaan) ile başlasın, ilk satır K olsun ve son satır A olsun. Kullanıcı gerçek biri gibi yazsın: kısa, samimi, "
            "küçük harf ve yazım hataları olabilir. Kaan yukarıdaki kurallara tam uysun. Yalnızca diyaloğu yaz, başka hiçbir şey ekleme.")


def uretim_istemleri(n: int, tohum: int = 1337) -> list[dict]:
    """Ağırlıklı kategori × konu × üslup × uzunluk karışımından n istem (aynı tohum → aynı liste)."""
    import random
    rng = random.Random(tohum)
    kategoriler, agirliklar = zip(*KATEGORI_AGIRLIK.items())
    cikti = []
    for _ in range(n):
        k, konu, uslup, satir = rng.choices(kategoriler, agirliklar)[0], rng.choice(KONULAR), rng.choice(USLUPLAR), rng.choice(SATIR_SAYILARI)
        cikti.append({"kategori": k, "konu": konu, "uslup": uslup, "satir": satir, "istem": diyalog_istemi(k, konu, uslup, satir)})
    return cikti
