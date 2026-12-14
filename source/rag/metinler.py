"""RAG ortak metin işlemleri: Türkçe normalizasyon, kök kesme (ilk 5 harf), soru sadeleştirme.

Neden kök kesme? Türkçe eklemeli olduğundan "Galatasaray'ın", "Galatasaraylıların" gibi biçimler arama terimiyle birebir
eşleşmez. Kelimeleri ilk 5 harfe indirgemek (Türkçe bilgi erişiminde bilinen basit bir yöntem) hem sorguda hem dizinde
uygulanınca ekler çoğunlukla ortadan kalkar. Ders: dersler/10-rag.md
"""
from __future__ import annotations

import re
import sys

sys.path.insert(0, "/srv/apps/kaan/source")
from cekirdek.metin import turkce_kucuk  # noqa: E402

KOK_UZUNLUGU = 5
KELIME = re.compile(r"[a-zçğıöşüâîû0-9]+")
# Soru kalıpları ve işlev sözcükleri: arama terimi olarak değersiz
DUR = set("""
nedir kimdir nerede nerededir neresi neresidir nereye nereden nasıl nasil neden niçin niye hangi hangisidir kaç kaçtır ne zaman kim kimin nelerdir ne
hangisi hangileri neresinde nasıldır mıdır midir mudur müdür mı mi mu mü hakkında hakkinda bilgi verir misin söyler anlatır kısaca açıkla acikla demek demektir
ve veya ile için gibi bir bu şu o da de ki en çok daha olan olarak ise ama fakat var yok
""".split())


# Soru fiilleri: "kim yazdı/icat etti/kurdu" — cevap fiilde değil, adda; pasaj sıralamasında rakamlı/ayrıntılı sözcüklerden az sayılır
SORU_FIILLERI = set("""yazdı yazmıştır etti oldu olmuştur yapıldı yapıldı yaptı buldu keşfetti icat ortaya attı kurdu kuruldu doğdu öldü yaşadı
başladı bitti çıktı geldi fethedildi ilan edildi ediliyor edildi""".split())


def kok(kelime: str) -> str:
    return kelime if kelime.isdigit() or len(kelime) <= KOK_UZUNLUGU else kelime[:KOK_UZUNLUGU]


EK_KESME = re.compile(r"(?<=\w)['’][^\W\d_]+")     # kesmeyle ayrılan ek: Safahat'ı, Çalıkuşu'nu, Türkiye'nin


def kelimeler(metin: str, ek_at: bool = False) -> list[str]:
    """ek_at: kesmeden sonraki ek atılır ("Safahat'ı" → "safahat"; yoksa "ı"/"nu"/"yi" gibi ek parçaları sorguda başlık/terim olur)."""
    if ek_at:
        metin = EK_KESME.sub("", metin)
    return KELIME.findall(turkce_kucuk(metin.replace("’", "'")))


def kok_dizgisi(metin: str) -> str:
    """Dizine yazılacak: kelimelerin kökleri boşlukla birleşik."""
    return " ".join(kok(k) for k in kelimeler(metin))


def sorgu_terimleri(soru: str) -> list[str]:
    """Sorudan arama kökleri (soru kalıpları atılır, tekrarlar silinir)."""
    gorulen, sonuc = set(), []
    for k in kelimeler(soru, ek_at=True):
        if k in DUR or len(k) < 2:
            continue
        r = kok(k)
        if r not in gorulen:
            gorulen.add(r)
            sonuc.append(r)
    return sonuc


def baslik_anahtari(baslik: str) -> str:
    return " ".join(kelimeler(baslik))


HAL_EKLERI = ("nin", "nın", "nun", "nün", "yi", "yı", "yu", "yü", "ni", "nı", "nu", "nü", "den", "dan", "ten", "tan", "ya", "ye",
              "de", "da", "te", "ta", "in", "ın", "un", "ün", "i", "ı", "u", "ü", "e", "a")
GENITIF = {"nin", "nın", "nun", "nün", "in", "ın", "un", "ün"}   # tamlayan: "dünyanın en yüksek dağı" konusu Dünya değil
YUMUSAMA = {"ğ": "k", "b": "p", "d": "t", "c": "ç"}      # ışığ(ın) → ışık, kitab(ı) → kitap


def ek_varyantlari(kelime: str, genitif: bool = True) -> list[str]:
    """Başlık araması için kelimenin olası yalın biçimleri (ekler atılmış; yumuşama geri alınmış), kendisi ilk: "penisilini" → penisilin,
    "ışığın" → ışık. genitif=False: ilgi eki atılmaz (ad tamlayansa konu o değildir). Yalnız aday üretir; başlık tablosunda bulunmayan her biçim zaten eşleşmez."""
    sonuc = [kelime]
    for ek in HAL_EKLERI:
        if not genitif and ek in GENITIF:
            continue
        govde = kelime[:-len(ek)]
        if kelime.endswith(ek) and len(govde) >= 4:
            sonuc.append(govde)
            if govde[-1] in YUMUSAMA:
                sonuc.append(govde[:-1] + YUMUSAMA[govde[-1]])
    return list(dict.fromkeys(sonuc))


BUYUK_KELIME = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüâîûÂÎÛ0-9]+")
TUR_SOZCUKLERI = set("""nehri nehir dağı dağ gölü göl çölü denizi deniz okyanusu boğazı körfezi adası yarımadası ovası şehri kenti ili ilçesi
cumhuriyeti devleti imparatorluğu krallığı savaşı muharebesi harekâtı üniversitesi kulesi köprüsü camii müzesi""".split())


def ozel_ad_kumeleri(soru: str) -> list[tuple[int, int]]:
    """kelimeler(soru, ek_at=True) sırasına göre büyük harfle yazılmış ardışık kelime kümeleri [başlangıç, bitiş). Cümle başı kelimesi
    yalnız ardından da büyük harfli kelime geliyorsa ya da kesmeli ekliyse ad sayılır: "Fatih Sultan Mehmet kimdir" → [(0, 3)]; "Atatürk nerede" → []."""
    metin = EK_KESME.sub(lambda m: "\0" * len(m.group(0)), soru)          # ek harfleri kelime olmasın, kesme yerinde dursun
    bayrak = [(m.group(0)[0].isupper(), metin[m.end():m.end() + 1] == "\0") for m in BUYUK_KELIME.finditer(metin)]
    if bayrak and bayrak[0][0] and not (len(bayrak) > 1 and bayrak[1][0] or bayrak[0][1]):
        bayrak[0] = (False, False)
    kumeler, bas = [], None
    for i, (b, _) in enumerate(bayrak + [(False, False)]):
        if b and bas is None:
            bas = i
        elif not b and bas is not None:
            kumeler.append((bas, i))
            bas = None
    return kumeler

# Eser türü / meslek sözcükleri (ek almış hâlleriyle önek): "kimin eseri", "romanının yazarı" — özel ad varken başlık adayı değil
TUR_ONEKLERI = ("eser", "roman", "kitab", "kitap", "şiir", "film", "yazar", "besteci", "beste", "yönetmen", "ressam", "şair", "oyun", "tablo",
                "yapıt", "şarkı", "opera", "heykel", "destan", "öykü", "hikâye", "hikaye")
