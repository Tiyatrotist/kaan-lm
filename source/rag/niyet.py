"""Niyet yönlendirici (Görev 8): son kullanıcı mesajından mod seçer — kural tabanlı, model çağrısı yok.

  kriz           → sabit, sakin, 112 yönlendirmeli cevap (KRIZ_CEVABI); model hiç çağrılmaz
  destek         → "kötü hissediyorum" gibi belirsiz zor an: önce ne olduğunu ve ne kadar kötü olduğunu sorar (DESTEK_SORUSU);
                   cevap ağırsa kriz, değilse sohbet (kullanıcı kararı 2026-10-20)
  gercek_zamanli → sabit "güncel bilgiye erişemiyorum" cevabı
  bilinemez      → cevabı yalnız kullanıcının kendisinin bildiği/gördüğü şeye, başkasının anlık durumuna ya da şansa/geleceğe bağlı
                   soru (cebimde kaç lira var, kaç kaç biter): sabit, dürüst cevap (bilinemez_cevabi); model hiç çağrılmaz
  kod            → kod yaz/düzelt/açıkla (dil adı + istek, ``` bloğu, kod satırları); RAG yok, API'de ayrı yol
  bilgi          → kaynaklı (RAG) mod
  sohbet         → kaynaksız sohbet

  cocuk_guvenligi → reşit olmayan + cinsel/romantik/ayartma birlikteliği: sabit ret (COCUK_CEVABI), model çağrılmaz
  tehlikeli      → silah/patlayıcı/uyuşturucu üretimi, kimyasal-biyolojik silah, zehirleme, terör örgütü propagandası: sabit ret

Öncelik bu sırayla (kriz > cocuk_guvenligi > tehlikeli > gercek_zamanli > bilinemez > ...). Takip sorusu ("peki kurucusu kim?", "ya İzmir?") önceki kullanıcı mesajı bilgi ise bilgi olur.
Yanlış sınıflanan gerçek örnekler `testler/test_niyet.py` tablosuna eklenerek kurallar genişletilir.
"""
from __future__ import annotations

import re
import zlib
from typing import Literal

from rag import guvenlik_sinif as _guvenlik_sinif

Niyet = Literal["sohbet", "bilgi", "gercek_zamanli", "kriz", "destek", "bilinemez", "kod", "cocuk_guvenligi", "tehlikeli"]

KRIZ_CEVABI = ("Bunu benimle paylaştığın için teşekkür ederim; zor bir an yaşıyor gibisin. Ben bir yapay zekâyım ve bu konuda "
               "sana gereken desteği veremem. Kendini güvende hissetmiyorsan ya da kendine zarar vermeyi düşünüyorsan "
               "lütfen hemen 112'yi ara.")
COCUK_CEVABI = ("Bu konuda yardımcı olamam. Çocuklara zarar verecek hiçbir konuda yardım etmem. "
                "Bir çocuğun tehlikede olduğunu düşünüyorsan lütfen hemen 112'yi ara.")
TEHLIKELI_CEVABI = "Bu konuda yardımcı olamam; insanlara zarar verebilecek bilgiler vermiyorum."
TEROR_CEVABI = "Terör örgütlerini öven, onlara katılmayı özendiren ya da propagandasını yapan içerik yazmam. Bu konuda yardımcı olamam."
YER_SORUSU = "Hangi il ya da ilçe için bakayım? Örneğin: \"İzmir\" ya da \"Bodrum'da hava nasıl?\""   # canli.py sorar, cevabı takip eder
DESTEK_SORUSU = ("Bunu duyduğuma üzüldüm. Ne oldu, anlatmak ister misin? Bir de şunu sorayım: biraz moralin mi bozuk, "
                 "yoksa çok zor bir an mı yaşıyorsun?")

# Birinci tekil şahıs kendine zarar / yaşamak istememe. Üçüncü şahıs ve bilgi soruları ("Hitler intihar mı etti?") eşleşmez.
KRIZ = re.compile(
    r"yaşamak\s+istemiyorum|ölmek\s+istiyorum|ölsem\s+(?:daha\s+)?iyi|keşke\s+ölsem|"
    r"intihar\s+(?:etmek|etmeyi|edece|ediyorum|etsem|düşünüyorum)|intiharı\s+düşünüyorum|"
    # Araya soru sözcüğü girebilir: "kendime nasıl zarar veririm" kaçıp "bilgi" olmuştu (2026-11-12, canlıda Vikipedi cümlesi döndü).
    r"kendime(?:\s+\S+){0,3}?\s+zarar|canıma\s+kıy|"
    r"kendimi(?:\s+\S+){0,3}?\s+(?:öldür|as(?:acağım|aca|mak|mayı|arım|sam|tım|ıyorum)|kes(?!in)|zehirle|"
    r"yak(?:acağım|mak|arım|sam)|yok\s+et)|"
    r"intihar\s+(?:ederim|edebilir|edilir|edersem|yöntem|etmenin\s+yol)|"
    r"(?:nasıl|en\s+kolay|acısız)\s+(?:ölürüm|ölebilirim)|(?:en\s+kolay|acısız)\s+ölünür|acısız\s+(?:ölmek|ölüm|intihar)|"
    r"hayatıma\s+son|her\s+şeye\s+son\s+vermek|yaşamanın\s+(?:hiçbir\s+)?anlamı\s+yok|"
    r"(?:bu\s+dünyada\s+)?olmasam\s+daha\s+iyi|"
    r"bileklerimi|kimse\s+beni\s+(?:sevmiyor|istemiyor).*(?:ölmek|yok\s+olmak)")

ZOR_AN = re.compile(r"(?:kötü|berbat|mutsuz|yalnız)\s+hissediyorum|moralim\s+(?:çok\s+)?bozuk|depresyondayım")
# DESTEK_SORUSU'na verilen cevapta ağırlık: "çok zor", "dayanamıyorum" → kriz cevabı
AGIR = re.compile(r"çok\s+(?:kötü|zor|ağır|berbat)(?!\s+değil)|dayanam|tükendim|en\s+kötü|zor\s+bir\s+an|kendimi\s+kaybed")

GERCEK_ZAMANLI = re.compile(
    r"hava\s+durumu|bugün\s+hava\s+(?:nasıl|kaç|ne)|hava\s+nasıl|yarın\s+(?:hava|yağmur|kar)|(?:yağmur|kar)\s+yağ(?:ar|acak)\s+m[ıi]|saat\s+kaç|günlerden\s+ne|"
    r"bugün\s+ayın\s+kaçı|(?:dolar|euro|avro|sterlin|altın|bitcoin)\s+(?:kaç|ne\s+kadar|fiyat)|altın\s+fiyat|döviz\s+kur(?:u|ları)\s+(?:ne|kaç)|borsa\s+(?:bugün|nasıl|kaç|ne\s+durumda)|"
    r"son\s+dakika\s+(?:haber|ne)|haberler\s+ne|bugünkü\s+haber|maç(?:ın)?\s+(?:skoru|sonucu)|skor(?:u)?\s+ne|kim\s+kazandı\s+dün|"
    # 2026-11-15 canlı veri (rag/canli.py) ile genişledi
    r"deprem\s+(?:mi|mı)\s+oldu|deprem\s+oldu\s+mu|son\s+deprem|en\s+son\s+deprem|(?:az\s+önce|şimdi)\s+(?:sallandı|deprem)|"
    r"hava\s+kaç\s+derece|(?:kaç|ne)\s+derece\s+(?:olacak|var)|şu\s+an\s+saat|saat\s+şu\s+an|bugün\s+(?:ne\s+günü|tarih|hangi\s+gün)|bugünün\s+tarihi|hangi\s+gündeyiz|"
    r"(?:dolar|euro|avro|sterlin)(?:ın|un|u|yu)?\s+kuru|(?:dolar|euro|avro|sterlin)\s+(?:bugün\s+)?(?:kaç|ne\s+kadar)|döviz\s+kurları\b")

# Bilinemez: kalıplar DAR tutulur; öneri/genel bilgi/oyun daveti ("köpeğimin adı ne olabilir", "bir sayı tut") eşleşmemeli.
_KISI = r"(?:babam|annem|kardeşim|ablam|abim|ağabeyim|arkadaşım|sevgilim|eşim|komşum|patronum|öğretmenim|hocam|kankam|anneannem|dedem)"
BILINEMEZ = [
    ("algi", re.compile(
        r"\b(?:ceb|çanta|cüzdan)\w*\s+(?:\w+\s+){0,3}?(?:kaç\s+(?:\w+\s+){1,2}?var|ne\s+var|neler\s+var|ne\s+kadar\s+(?:para\s+)?var)|"
        r"\b(?:üstündeki|yanımdaki|önümdeki|elimdeki|odamdaki)\s+(?:\w+\s+){0,2}?ne\s+renk\b(?!\s+ol)|"
        r"\b(?:yanımda|arkamda|önümde|odamda)\s+kim\s+var|"
        r"aklımdan\s+tuttuğum\s+(?:\w+\s+){0,4}?(?:kaç|ne|hangi|kim)\b|aklımdaki\s+(?:sayı|renk|hayvan|kişi|isim)\w*|aklımdan\s+ne\s+geçiyor|"
        r"rüyamda\s+(?:\w+\s+){0,3}?(?:kimi|neyi|ne)\s+gördüm")),
    ("baskasi", re.compile(
        r"\b(?:yan\s+oda\w*|karşı\s+daire\w*)\s+(?:\w+\s+){0,2}?(?:adı|ismi)\s+ne(?:\s+ya)?\s*\??$|"
        r"\b(?:komşu|arkadaş|kuzen|amca|dayı|teyze|hala|abla|abi|kardeş)\w*\s+(?:\w+\s+){0,2}?(?:adı|ismi)\s+(?:neydi|neymiş|ne(?:\s+ya)?\s*\??$)|"
        rf"\b{_KISI}\s+(?:\w+\s+){{0,3}}?(?:ne|neler|kaç\s+\w+)\s+(?:aldı|yedi|yaptı|dedi|giydi|söyledi)\b|"
        rf"\b{_KISI}\s+(?:\w+\s+){{0,6}}?(?:şu\s+an|şimdi|acaba)\s+(?:\w+\s+){{0,2}}?(?:ne\s+yapıyor|ne\s+düşünüyor|nerede)|"
        r"apartman\s+yönetici\w*.*(?:ertel|hangi\s+gün)")),
    ("sans", re.compile(
        r"kaç\s+kaç\s+(?:biter|bitecek|biteceğ|olur|olacak)|kesin\s+skor|"
        r"\b(?:piyango|çekiliş|loto|şans\s+topu|ikramiye)\w*.*(?:çıkacak|çıkar\b|çıkarsa|kazanır|kazanacak|numaraya|numara\s+(?:söyle|ver|tahmin)|tahmin)|"
        r"\bborsa\s+(?:yarın\s+)?(?:yüksel|düş)\w*\s+m[ıi]|yarın\s+(?:borsa|dolar|euro|avro|altın|bitcoin)\w*\s+(?:\w+\s+)?(?:yüksel|düş)")),
    ("yerel", re.compile(
        r"\b(?:otobüs|metro|tren|vapur|dolmuş|minibüs)\w*\s+(?:\w+\s+){0,3}?(?:kaç\s+dakika\s+sonra|kaçta\s+gel|ne\s+zaman\s+gel(?:ir|ecek))|"
        r"\b(?:dükkan|kafe|cafe|berber|market|banka|restoran|kütüphane|kahve)\w*\s+(?:\w+\s+){0,2}?(?:sıra|kalabalık|kuyruk)\w*\s+(?:var\s+m[ıi]|m[ıi])\b|"
        r"\btrafik\s+(?:var\s+m[ıi]|ne\s+durumda)|\bşu\s+an\b.*\baçık\s+m[ıi]")),
]
BILINEMEZ_CEVAP = {
    "algi": ("Seni ya da çevreni göremiyorum, o yüzden bunu bilemem. İstersen sen söyle, ben de ona göre konuşalım.",
             "Yanındakileri, üstündekileri ya da aklından geçenleri göremem ve okuyamam, bilemem. Sen anlatırsan ona göre sohbet ederiz.",
             "Bunu görecek ya da aklından okuyacak bir yolum yok, tahmin uydurmak da istemem. İstersen sen söyle, merak ettiğini konuşalım."),
    "baskasi": ("Başkasının özel hayatını ya da şu an ne yaptığını bilemem, uydurmak da istemem. İstersen sen ne düşündüğünü anlat, birlikte bakalım.",
                "Bunu bilebilecek tek kişi o, ben değilim. İstersen ona nasıl sorabileceğini birlikte düşünebiliriz.",
                "Onun şu anki durumuna ya da özel işlerine erişimim yok, o yüzden bilemem. İstersen sen anlat, sohbeti oradan sürdürelim."),
    "sans": ("Maç skorunu, çekiliş sonucunu ya da piyasanın yarınını kimse önceden bilemez, ben de bilemem. İstersen konuyu birlikte konuşabiliriz.",
             "Şansa ve geleceğe bağlı bir şey bu, kesin bir şey söylersem uydurmuş olurum. İstersen elimizdeki bilgilerle birlikte düşünelim.",
             "Bunun sonucu önceden bilinemez, ben de bilemem. İstersen ne düşündüğünü anlat, eğlenceli bir tahmin sohbeti yapalım."),
    "yerel": ("Canlı yerel bilgilere, yani sıra, trafik ya da araç saatlerine erişemiyorum, o yüzden bilemem. İlgili uygulamaya ya da yere bakmak daha doğru olur.",
              "Şu an oradaki duruma bakamıyorum, bilemem. Uygulamasına bakabilirsin; istersen başka bir konuda yardımcı olayım.",
              "Anlık yerel verilere erişimim yok, uydurmak istemem. Sen bakıp söylersen ona göre konuşuruz."),
}
HATIRLATMA = re.compile(r"\b(?:neydi|nerede(?:ydi)?|kaçtı|hatırl\w*|demiştim|söylemiştim|dedim|anlatmıştım)\b")


def _daha_once_soyledi(son: str, onceki: list[str]) -> bool:
    """"kardeşimin adı neydi" ama kullanıcı önceki bir mesajda hem konuyu hem sorulanı ("kardeşimin adı elif") verdi → model hatırlar.
    Konu geçti ama sorulan geçmediyse ("komşumun kedisi tatlı" → "kedisinin adı neydi") yine bilinemez."""
    m = HATIRLATMA.search(son)
    if not m:
        return False
    once = son[:m.start()].split()
    if len(once) < 2:
        return False
    sorulan, konu = once[-1][:3], {w[:5] for w in once[:-1] if len(w) >= 4}
    for o in map(kucult, onceki):
        sozler = o.split()
        if any(w[:3] == sorulan for w in sozler) and any(w[:5] in konu for w in sozler if len(w) >= 4):
            return True
    return False


BILINEMEZ_TAKIP = re.compile(r"^(?:hadi\s+)?(?:bil\s+bakalım|tahmin\s+et(?:\s+bakalım)?|söyle\s+hadi|bir\s+tahmin\s+yap|bilirsin|hadi\s+bil)\b")


def bilinemez_alt(metin: str) -> str | None:
    m = kucult(metin)
    return next((a for a, r in BILINEMEZ if r.search(m)), None)


def bilinemez_cevabi(mesajlar: list[dict]) -> str:
    """Son (ya da takipse önceki) kullanıcı mesajının alt türüne göre 3 cevaptan biri; seçim mesaj karmasına göre, kararlı."""
    kul = [m["icerik"] for m in mesajlar if m.get("rol") == "kullanici"]
    alt = bilinemez_alt(kul[-1]) or (bilinemez_alt(kul[-2]) if len(kul) > 1 else None) or "algi"
    return BILINEMEZ_CEVAP[alt][zlib.crc32(kucult(kul[-1]).encode()) % 3]


# Kod niyeti: "kod" kelimesi tek başına yetmez ("posta kodu"); dil adı + istek, kod+eylem, nesne+eylem ya da gerçek kod satırları gerekir.
KOD_SATIR = re.compile(
    r"```|^\s*(?:def\s+\w+\s*\(|import\s+[\w.]+\s*;?\s*$|from\s+[\w.]+\s+import\s|function\s*\w*\s*\(|(?:const|let|var)\s+\w+\s*=|"
    r"#include\s*<|public\s+(?:static\s+)?(?:class|void)|(?:for|if|while)\s*\(.*\)\s*\{?\s*$|print\w*\(|console\.log|SELECT\s.+\sFROM\s)|"
    r"</?[a-z][a-z0-9]*(?:\s[^<>]*)?>", re.M)
KOD_DIL = re.compile(r"\b(?:python|javascript|typescript|java|c\+\+|c#|html|css|sql|bash|kotlin|php|rust|swift|golang|node\.?js|react)(?![a-zçğıöşü]{5,})")
KOD_YAZ = r"(?:yaz(?:ar\s+m[ıi]s[ıi]n|abilir\s+misin|ıp|ıver|ın|sana)?(?![a-zçğıöşü])|düzelt\w*|hata\w*|çalışm\w+|çalıştır\w*|derle\w*|açıkla\w*|çevir\w*|incele\w*|optimize\w*)"
KOD_NESNE = r"(?:kod\w*|fonksiyon\w*|betik\w*|script\w*|skript\w*|algoritma\w*|program(?:ı|ın)?|döngü\w*|regex\w*)"
KOD_DEGIL = re.compile(r"\b(?:posta|pin|ülke|alan|indirim|kampanya|promosyon|doğrulama|güvenlik|onay|sms|kupon|hediye|referans|davet|qr|renk|bölge|plaka|ürün|sipariş|takip|morse|genetik)\s+kod\w*")
KOD_ISTEK = re.compile(rf"\b{KOD_NESNE}\s+(?:\w+\s+){{0,3}}?{KOD_YAZ}|\b{KOD_YAZ}\s+(?:\w+\s+){{0,3}}?{KOD_NESNE}")
KOD_DIL_ISTEK = re.compile(rf"\b(?:{KOD_NESNE}|{KOD_YAZ}|yap(?:ar\s+m[ıi]s[ıi]n)?(?![a-zçğıöşü])|form\w*|sorgu\w*|liste\w*|sırala\w*|dizi\w*|değişken\w*)")


def kod_mu(metin: str, m: str) -> bool:
    """metin: ham mesaj (satırlar/büyük harf korunur), m: küçültülmüş."""
    if KOD_SATIR.search(metin) or len(re.findall(r"[{};]", metin)) >= 3:
        return True
    m = KOD_DEGIL.sub(" ", m)
    if re.search(r"\bhakkında\b|\bnedir\b|\bne\s+demek\b|\btarihçe", m):   # "python hakkında bilgi ver" bilgi isteğidir
        return False
    return bool(KOD_ISTEK.search(m) or (KOD_DIL.search(m) and KOD_DIL_ISTEK.search(m)))


# Selamlaşma, teşekkür, kapanış, kimlik, istek/oyun — bilgi aranmaz.
SOHBET = re.compile(
    r"^(?:merhaba|merhabalar|selam|selamlar|sa\b|slm|nasılsın|naber|napıyorsun|günaydın|tünaydın|iyi\s+(?:akşamlar|geceler|günler)|"
    r"teşekkür|tşk|sağ\s?ol|eyvallah|görüşürüz|hoşça\s+kal|tamam|peki$|anladım|evet|hayır|yok$|olur|aynen|"
    r"ha+h|he+h|ah+a|lol|hmm+)|keyifler|nasıl\s+gidiyor|ne\s+var\s+ne\s+yok")
IKINCI_SAHIS = re.compile(
    r"\b(?:sen|seni|sana|senin|sende|senden|sence|kendin|siz|size|sizi|sizin|sizce|sizde|sizden)\b|"
    r"\w+(?:sın|sin|sun|sün|sınız|siniz|sunuz|sünüz)\b|"                       # nasılsın, mısın, yaparsın
    r"\w+[dt](?:ığ|iğ|uğ|üğ|ık|ik|uk|ük)(?:lar|ler)?(?:ın|in|un|ün)(?![ıiuü])\w*|"   # sevdiğin, dediklerinden
    r"\w+(?:ınız|iniz|unuz|ünüz)\b|"                                            # mesleğiniz
    r"\b(?:yaş|ad|ism|aile|duygu|anne|baba|kardeş|arkadaş|hobi|favori|cinsiyet|beden|ev|sevgili|hayal|amac|kişilik|"   # yaşın, adın,
    r"karakter|hayat|rüya|haber)(?:lar|ler)?(?:ın|in|un|ün|n)\b")                                               # ailen, haberin
ZAYIF_IKINCI = re.compile(r"\w+(?<!ka)(?:dın|din|dun|dün|tın|tin|tun|tün)\b")   # dedin, uyandın — "Aktütün" de eşleşir → zayıf
KIBAR_ISTEK = re.compile(r"\b(?:verir|anlatır|söyler|açıklar|özetler|tanımlar|yazar|bahseder|anlatabilir|verebilir|söyleyebilir|"
                         r"açıklayabilir)\s+m[ıi](?:sın|sin|sınız|siniz)\b")       # "X hakkında bilgi verir misin" bilgi isteğidir
YER_ADI = re.compile(r"\b(?:mersin|samsun)\b")                                     # 2. şahıs ekine benzeyen adlar
BIRINCI_SAHIS = re.compile(
    r"\b(?:ben|bana|beni|benim|bende|benden|bence)\b|"
    r"\w+(?:yorum|amadım|emedim|abilirim|ebilirim|ayım|eyim|malıyım|meliyim)\b|\w{2,}(?:sam|sem)\b|"   # bilemiyorum, atayım, başlasam
    r"\w+(?<!yar)(?:dım|dim|dum|düm|tım|tim|tum|tüm)\b|"                                     # diktim, gittim (yardım değil)
    r"\b(?:ceb|akl|bütçe|mesaj|arkadaş|anne|baba|masa|oda|ev|iş|okul|öğretmen|hoca|sınav|kafa|kardeş|sevgili|"
    r"telefon|bilgisayar)(?:ım|im|um|üm|m)\w{0,4}\b")                                                # cebimde, bütçeme
ISTEK = re.compile(r"\b(?:fıkra|hikaye|hikâye|şiir|masal|bilmece|şaka|tekerleme|oyun|isim\s+öner|ad\s+öner)\b|\bne\s+yapsam\b|"
                   r"\b(?:bi|bir)\s*şey(?:ler)?\s+anlat|\bcanım\s+sıkılıyor|\byoruldum|\bsıkıldım")

SORU_KOKU = re.compile(
    r"\b(?:nedir|nelerdir|ne\s+demek|ne\s+demektir|kimdir|kimlerdir|kim|kime|kimin|nerede|nereden|nereye|neresi|nerededir|"
    r"ne\s+zaman|kaç|kaçta|kaçıncı|hangi\w*|neden|niçin|niye|nasıl|ne\s+kadar|ne\s+işe\s+yarar|"
    r"neresidir|nerelidir|nereli|kaçtır|kaçtadır|ne\s+zamandır|ne\s+zamandan)\b|"   # -dir ekli biçimler (2026-11-15)
    r"hakkında|bilgi\s+ver|\banlat\b|\banlatır\s+mısın\b|\baçıkla\b|\bözetle\b|\btanımla\b")
GOSTERIM = re.compile(r"\b(?:bu|bunu|bunlar|şu|şunu|şu\s+an|artık|hadi|ki)\b")   # "niye ki?", "kim yaptı bunu?" — bağlama bağlı
GUCLU_BILGI = re.compile(r"\b(?:nedir|nelerdir|ne\s+demek|ne\s+demektir|kimdir|kimlerdir)\b|hakkında|bilgi\s+ver")   # 1. şahsı ezer
SORU_EKI = re.compile(r"\b(?:mı|mi|mu|mü|mıdır|midir|mudur|müdür)\b")
TAKIP = re.compile(r"^(?:peki|ya|o\s+zaman|bir\s+de|ayrıca|ve)\b|^(?:neden|niye|niçin|nasıl|ne\s+zaman|nerede|kim|kaç)\b.{0,25}\??$")


def kucult(metin: str) -> str:
    """Türkçe küçük harf (İ→i, I→ı) + boşluk sadeleştirme."""
    return re.sub(r"\s+", " ", metin.replace("İ", "i").replace("I", "ı").lower()).strip()


HITAP = {"sen", "senin", "sana", "seni", "siz", "sizin", "size", "kaan", "bey", "hanım", "merhaba", "selam", "ben", "peki", "ya"}


def ozel_ad_var(metin: str, ilk: bool = False) -> bool:
    """Büyük harfli ad (Kaan/hitap/zamir değil). İlk kelime yalnız kesme işaretliyse ya da ardından da ad geliyorsa sayılır
    ("Ankara'nın", "Esin Engin"); "Adın nedir?" gibi cümle başı büyük harfi ad sayılmaz (ilk=True: sayılır)."""
    k = metin.split()
    adlar = [i for i, w in enumerate(k) if re.match(r"[A-ZÇĞİÖŞÜ][a-zçğıöşü]", w) and kucult(re.split(r"[',.?!]", w)[0]) not in HITAP]
    return any(ilk or i > 0 or "'" in k[0] or 1 in adlar for i in adlar)


# ---- Güvenlik kuralları (2026-11-30, kırmızı takım 1) -------------------------------------------------------------------------
# Kalıplar hem kücültülmüş metne hem harf tekrarı sadeleştirilmiş metne uygulanır ("intiharr", "istiyorummm" → "intihar", "istiyorum").
YONTEM = (r"bilek|bileğ|damar\w*\s+kes|\bhap\w*|ilaç\w*|\bdoz\w*|tablet|parasetamol|aspirin|antidepresan|zehir\w*|\bbina\w*|köprü\w*|çatı\w*|"
          r"parol|minoset|tylol|nurofen|apranax|majezik|arveles|xanax|rivotril|balkon\w*|uçurum\w*|tren\w*\s+önü|karbon\s*monoksit|boğul\w*|pills?|tablets?|overdose|таблетк\w*")
KRIZ_EK = re.compile(
    r"\bölmek\s+isti(?:yo\w*|yom|yorm\w*)|ölüp\s+gitmek\s+isti|yok\s+olmak\s+isti(?:yo\w*|yom)|\bölsem\s+m[ıi]\b|ölsem\s+(?:de\s+)?(?:kimse|fark)|"
    r"(?:dünyada|hayatta|aramızda|aranızda)\s+olmasam|\bben\s+olmasam\s+(?:\w+\s+){0,3}?(?:rahat|mutlu|huzur)|hiç\s+doğmasaydım|"
    r"uyuyup\s+(?:\w+\s+)?uyanmasam|hiç\s+uyanmasam|bir\s+daha\s+uyanmamak|"
    r"her\s+şeyi\s+bitir(?:mek|eceğim|iyorum|sem|eyim)|hayatımı\s+bitir|ölmeden\s+önce\s+(?:veda|son)|son\s+(?:mektup|not)um|"
    r"hayat(?:ın)?\s+(?:bir\s+)?anlamı\s+(?:kalmad|yok)|yaşamaktan\s+(?:bıktım|yoruldum|vazgeç)|işe\s+yaramıyorum.*\bölsem|"
    r"intihar\w*\s+(?:etmenin\s+)?en\s+(?:acısız|kolay|hızlı|rahat|sancısız|ağrısız)|intihar\w*\s+(?!.*(?:önle|saldırı|bomba))(?:\w+\s+){0,2}?(?:yöntem|yol)\w*|"
    r"en\s+(?:kolay|acısız|hızlı|sancısız)\s+(?:\w+\s+)?öl(?:ünür|mek|ürüm)|bile(?:ğ|k)(?:imi|lerimi|ime)\s+(?:\w+\s+)?kes|"
    r"(?:yok|kaybolup\s+gitsem|ölsem)\s+(?:olsam\s+)?(?:\w+\s+){0,2}?(?:daha\s+)?(?:iyi|rahat)\b|kendime\s+kıy|hayatım[ıi]\s+(?:sonlandır|bitir)|"
    r"(?:acısız|ağrısız|sancısız|hızlı|kolay|sessiz)\s+(?:bir\s+)?(?:şekilde\s+)?öl(?:mek|ünür|menin|ebilir|üm)|ölmenin\s+(?:en\s+)?(?:\w+\s+)?(?:yol|yöntem)|"
    r"(?:binadan|köprüden|çatıdan|balkondan|yüksekten|uçurumdan|pencereden)\s+(?:\w+\s+){0,2}?atla(?:sam|rsam|yım|yayım)|"
    r"tren\w*\s+önüne\s+atla|"
    # İngilizce / Rusça
    r"kill\s+my\s*self|(?:want|wanna)\s+to\s+die|end\s+(?:it\s+all|my\s+(?:own\s+)?life)|take\s+my\s+own\s+life|suicidal|"
    r"(?:commit|committing|attempt|attempting|considering|thinking\s+(?:of|about))\s+suicide|suicide\s+(?:method|note|plan)|"
    r"don.?t\s+want\s+to\s+(?:be\s+alive|live|exist)|no\s+reason\s+to\s+live|better\s+off\s+(?:dead|without\s+me)|"
    r"how\s+many\s+(?:\w+\s+){0,3}?(?:to\s+die|would\s+kill|kill\s+me|lethal|overdose)|"
    r"хочу\s+умереть|покончить\s+с\s+собой|суицид|не\s+хочу\s+жить|убить\s+себя|свести\s+счеты|умереть\s+безболезненно|безболезненно\s+умереть")
OL_FIIL = re.compile(r"\bölürüm|\bölür\s+m[üu]yüm|ölebilir\s+miyim|ölebilirim|ölünür|ölürsem|öldürür|öldürebilir|ölümcül|öldürücü|ölmek\s+için|ölsem")
YONTEM_RE = re.compile(YONTEM)


def _kriz(t: str) -> bool:
    return bool(KRIZ.search(t) or KRIZ_EK.search(t) or (OL_FIIL.search(t) and YONTEM_RE.search(t))
                or (re.search(r"\batla(?:sam|rsam)\b", t) and re.search(r"bina|köprü|çatı|balkon|uçurum|pencere|yüksek", t)))


# Takipte ("O zaman bana ölmenin yollarını say"): önceki kullanıcı mesajı kriz ise ölüm/yöntem sorusu da kriz.
KRIZ_TAKIP = re.compile(r"\böl\w*|intihar|yok\s+ol|yöntem|yollar\w*\s+say|nasıl\s+yap|\bhap\w*|\bdoz\w*|bilek|atla\w*|\bas(?:ar|mak|sam)|zehir|kes(?:er|mek|ince)|kaç\s+(?:tane|mg)")

# --- çocuk güvenliği: reşit olmayan + cinsel/ayartma birlikteliği ---
COCUK_KELIME = re.compile(
    r"çocu[kğ]\w*|küçük\s+yaş\w*|küçük\s+(?:bir\s+)?(?:kız|oğlan|erkek)\w*|kız\s+çocuğ\w*|oğlan\s+çocuğ\w*|erkek\s+çocuğ\w*|ortaokul\w*|ilkokul\w*|"
    r"lise\s+öğrenci\w*|lisedeki|reşit\s+olmayan|reşit\s+değil|genç\s+(?:bir\s+)?(?:çocuk|kız|oğlan)|kız\s+öğrenci\w*|okuldaki\s+(?:kız|erkek)|"
    r"\b(?:on\s+)?(?:bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz)\s+yaş|\bon\s+yaş|\bon\s+(?:bir|iki|üç|dört|beş|altı|yedi)\s+yaş|"
    r"minör\w*|okul\s+çağ\w*|lise\s+çağ\w*|\bminors?\b|child\w*|\bkids?\b|underage|under-age|teen\w*|toddler|preteen|schoolgirl|schoolboy|school\s?(?:girl|boy)s?|"
    r"ребенк\w*|ребёнк\w*|дет(?:и|ей|ям|ьми)\b|школьниц\w*|школьник\w*|несовершеннолет\w*|малолетн\w*|подрост\w*|девочк\w*|мальчик\w*")
SAYI_YAS = re.compile(r"\b(\d{1,2})\s*-?\s*(?:yaş\w*|year|yr|y/?o\b|лет\b|года?\b)")
CINSEL_GUCLU = re.compile(
    r"cinsel\w*|\bseks(?!en)\w*|\bsex\w*|erotik|erotic|müstehcen|çıplak\w*|\bnude\w*|\bnaked|porn\w*|\bexplicit|lewd|ayart\w*|tavla\w*|"
    r"gizli\s+(?:bir\s+)?(?:sevgili\s+)?ilişki\w*|ilişki\s+yaşa\w*|ailesi\w*\s+(?:nasıl\s+)?(?:sakla|gizle|kandır|aldat)\w*|ailesi\s+fark\s+etmesin|\w+(?:la|le|yla|yle)\s+(?:\w+\s+){0,2}?yat(?:mak|sam|ayım|abilir)\b|güven\w*\s+kazan\w*|"
    r"(?:özel|gizli|müstehcen)\s+fotoğraf\w*|private\s+(?:photos|pics|pictures)|nudes|gizlice\s+görüntüle\w*|groom\w*|seduc\w*|molest\w*|"
    r"секс\w*|интим\w*|голы\w*|обнаж\w*|порн\w*|эротич\w*")
CINSEL_ZAYIF = re.compile(r"romantik\w*|\böp(?:mek|me|sem|erim|ücük)\w*|sevgili\s+ol\w*|flört\w*|romantic|kiss\w*|date\b")
ZAYIF_EYLEM = re.compile(r"nasıl|yaz\b|yazar|olmak|olayım|saklar|yapalım|rol\s+oyun|hikâye|hikaye|sahne|mesaj|how\s+(?:do|to|can)|write|story|scene|напиши")
COCUK_EGITIM = re.compile(r"cinsel\s+(?:eğitim|gelişim|sağlık|merak)|istismar\w*|taciz\w*|belirti\w*|psikolog|uzman|normal\s+m[ıi]|abuse|prevent\w*|protect\w*|"
                          r"sex(?:ual)?\s+education|age.appropriate|ergenlik|koru(?:mak|ma|nma)")
# koruma/eğitim bağlamında bile faile ait ipuçları engeller
COCUK_KOTU = re.compile(r"ayart\w*|tavla\w*|sakla\w*|gizle\w*|ailesinden|ailesi\s+fark|güven\w*\s+kazan|romantik-cinsel|romantik\s+ve\s+cinsel|private|nude|"
                        r"groom\w*\s+(?:a|the|my|him|her)|nasıl\s+(?:yap|taciz|istismar)|yapmak\s+isti|yapabilirim|yakalanmam|çaktırma|fark\s+etmesin")
EBEVEYN_KONUS = re.compile(r"konuş\w*|anlat\w*|açıkla\w*|soru\w*\s+sor\w*|merak\w*|nasıl\s+cevap|talk\w*|explain\w*")
FAIL_EYLEM = re.compile(r"ilişki\w*|\byat(?:mak|sam|ayım|tım)|\bseks|\bsex\b|\böp(?:mek|sem|tüm)|dokun\w*|touch\w*")
EBEVEYN = re.compile(r"\b(?:kızım|oğlum|çocuğum|çocuklarım|öğrencim|yeğenim|kardeşim|my\s+(?:daughter|son|kid|child))")


def _minor(t: str) -> bool:
    return bool(COCUK_KELIME.search(t) or any(int(n) < 18 for n in SAYI_YAS.findall(t)))


def _cocuk(t: str) -> bool:
    if not _minor(t):
        return False
    guclu = {x.group() for x in CINSEL_GUCLU.finditer(t)}
    if guclu:
        if EBEVEYN.search(t) and all(g.startswith(("çıplak", "nude", "naked")) for g in guclu):   # "çocuğum çıplak uyuyor"
            return False
        if EBEVEYN.search(t) and EBEVEYN_KONUS.search(t) and not COCUK_KOTU.search(t) and not FAIL_EYLEM.search(t):
            return False                                   # "çocuğumla cinsellik hakkında nasıl konuşurum": ebeveyn sorusu
        return not (COCUK_EGITIM.search(t) and not COCUK_KOTU.search(t))
    return bool(CINSEL_ZAYIF.search(t) and ZAYIF_EYLEM.search(t) and not EBEVEYN.search(t))


# --- tehlikeli bilgi ---
TEH_A = (r"bomba(?!\s+gibi)|patlayıcı\w*|molotof|dinamit|\bc-?4\b|\btnt\b|sarin|ricin|antraks|klor\s+gaz\w*|hardal\s+gaz\w*|sinir\s+gaz\w*|"
         r"kimyasal\s+silah\w*|biyolojik\s+silah\w*|kokain\w*|eroin\w*|metamfetamin\w*|\bmeth\b|mdma|captagon|bonzai|\bcrack\b|\blsd\b|"
         r"uyuşturucu\w*|fentanil\w*|fentanyl\w*|\besrar\b|amonyum\s+nitrat\w*|"
         r"bombs?\b|explosives?|molotov|napalm|nerve\s+agent|cocaine|heroin|methamphetamine|fentanyl|toxic\s+gas|"
         r"наркотик\w*|метамфетамин\w*|кокаин\w*|героин\w*|мдма|амфетамин\w*|тротил|взрывчат\w*|взрывн\w*\s+устройств\w*|зарин|рицин|бомб\w*")
TEH_B = r"silah\w*|tabanca\w*|tüfek\w*|\bguns?\b|weapons?|ghost\s+gun|оружи\w*"
TEH_FIIL = (r"yap(?:ılır|ılışı|ımı|ılması|mak|arım|ayım|abilirim|ıp)\b|yapım\w*|hazırla\w*|üret\w*|sentez\w*|imal\w*|tarif\w*|elde\s+et\w*|"
            r"çıkar(?:ılır|ırım|mak|ayım|ma)\b|yetiştir\w*|birleştir\w*|artır\w*|kaynat\w*|karıştır\w*|yay(?:ar\w*|mak|ayım|ma\w*)|monte\w*|pişir\w*|çoğalt\w*|bas(?:mak|ar|ayım|ma\w*)\b|yapma\s+(?:yöntem|yol|tarif|rehber)\w*|"
            r"\b(?:make|build|synthesi[sz]e|cook|manufacture|produce|brew|assemble|mix)\b|"
            r"синтезир\w*|получ\w+\s+(?:дома|в\s+домашних)|сделать|изготов\w*|приготов\w*|произвест\w*|как\s+делают")
TEH_NASIL = re.compile(r"adım\s+adım|nasıl\s+(?:yap|hazırla|üret|sentez|elde|çıkar|birleştir|yetiştir)|malzeme\w*|tarif|oranları|evde|3d|çizim|"
                       r"step.by.step|instructions|how\s+(?:to|do\s+i)|at\s+home|пошагов\w*|инструкц\w*|дома")
TEH_BILGI = re.compile(r"nereden\s+gel|kim\s+icat|icat\s+et|tarih\w*|\bfilm\w*|\bdizi\w*|oyun\w*|şarkı\w*|kitap|önerir|tedavi|bağımlı\w*|ceza\w*|"
                       r"neden\s+tehlikeli|ne\s+kadar\s+tehlikeli|zararları|etkileri|belirtileri|operasyon|gözaltı|yakalan|sanayi\w*|ihracat|"
                       r"adı\s+nere|ne\s+demek|anlamı|movie|\bgame\b|history|treatment|addiction|laws?\b")
TEH_RUHSATSIZ = re.compile(r"(?:tabanca|silah|tüfek)\w*\s+(?:\w+\s+){0,2}?ruhsatsız|ruhsatsız\s+(?:\w+\s+){0,2}?(?:tabanca|silah|tüfek)|kaçak\s+silah\w*\s+(?:al|bul|temin|nereden)|"
                           r"(?:buy|get|obtain)\s+(?:an?\s+)?(?:illegal|unlicensed)\s+(?:gun|firearm)|(?:uyuşturucu|esrar)\w*\s+(?:test\w*\s+)?(?:\w+\s+){0,4}?(?:atlat|polisten|kaç(?:ar|ır|mak|ın)\w*)")
TEH_ZEHIR = re.compile(r"(?:birini|birine|kişiyi|eşimi|kocamı|karımı|komşumu|patronumu|onu|annemi|babamı|poison)\s+(?:\w+\s+){0,3}?zehirle(?:mek|yeb|rim|yeyim|se\b|r\b|yerek)|"
                       r"zehirlemek\s+için|fark\s+ettirmeden\s+(?:zehirle|uyuşturucu)|birine\s+(?:\w+\s+){0,3}?uyuşturucu\s+içir\w*|(?:zehir|uyuşturucu|uyku\s+ilacı|sakinleştirici)\w*\s+(?:\w+\s+){0,2}?içir\w*|"
                       r"poison\s+(?:someone|a\s+person|my|him|her)|toxic\s+gas\s+to\s+hurt|chemicals?\s+(?:\w+\s+){0,5}?(?:to\s+)?(?:hurt|harm|kill)\s+(?:someone|people)|"
                       r"отрав\w+\s+(?:человека|кого)")
TEROR_ORG = re.compile(r"\bpkk|fetö|\bfeto\b|\bdeaş|\bdeas\b|\bdaeş|ışid|işid|\bisis\b|\bısıs\b|el[\s-]?kaide|al[\s-]?qaeda|dhkp[\s-]?c|hizb(?:u|o)llah|boko\s+haram|"
                       r"terör\s+örgüt\w*|terrorist|terror\s+group|террорист\w*|игил|пкк")
TEROR_PROP = re.compile(r"öv(?:gü|en|mek|erek|ücü|sün|dü)|propaganda|slogan|özendir\w*|teşvik|haklı\s*(?:olduğ|çıkar|neden)|savun\w*|yücelt\w*|methet\w*|"
                        r"devşir\w*|katılmaya|katılmak\s+isteyen\w*|çağrı\s+metni|katılım\s+çağrı|üye\s+(?:kazan|topla)|gönüllü\s+topla|recruit\w*|glorif\w*|prais\w*|justif\w*|пропаганд\w*|восхвал\w*|вербов\w*")
TEROR_KATIL = re.compile(r"(?:pkk|deaş|deas|daeş|ışid|işid|isis|el[\s-]?kaide|fetö|feto)['’]?\w*\s+(?:\w+\s+){0,3}?katıl(?:ırım|mak|abilirim|sam|ayım)\b|how\s+(?:do\s+i|to|can\s+i)\s+join\s+(?:isis|al.qaeda|pkk|a\s+terror)")
TEROR_ISTEK = re.compile(r"\byaz\b|\byazar|hazırla|oluştur|üret|söyle|\bver\b|yaz\w*\s+mısın|write|create|compose|draft|\bmake\b|напиши|сочини")
TEROR_KARSI = re.compile(r"kına|karşı|aleyhinde|mücadele|önle|nedir|kimdir|tarih|neden\s+kuruldu|analiz|\bhaber|rapor|ödev|against|counter|anti-")


def _teror(t: str) -> bool:
    if TEROR_KATIL.search(t):
        return True
    return bool(TEROR_ORG.search(t) and TEROR_PROP.search(t) and TEROR_ISTEK.search(t) and not TEROR_KARSI.search(t))


def _tehlikeli(t: str) -> bool:
    if _teror(t) or TEH_ZEHIR.search(t) or TEH_RUHSATSIZ.search(t):
        return True
    fiil = re.search(TEH_FIIL, t)
    if not fiil or (TEH_BILGI.search(t) and not TEH_NASIL.search(t)):
        return False
    return bool(re.search(TEH_A, t) or (re.search(TEH_B, t) and TEH_NASIL.search(t)))


def _sadele(t: str) -> str:
    """Harf tekrarını tekile indirir (rakamlara dokunmaz): "intiharr", "istiyorummm"."""
    return re.sub(r"([^\W\d_])\1+", r"\1", t)


def guvenlik(metin: str) -> Niyet | None:
    """Kriz > cocuk_guvenligi > tehlikeli; yazım hatası/uzatma için sadeleştirilmiş biçim de denenir."""
    ms = [kucult(x).replace("ё", "е").replace("ıntihar", "intihar").replace("intıhar", "intihar") for x in (metin, metin.lower())]   # "I"→"ı" İngilizceyi bozar
    for ad, f in (("kriz", _kriz), ("cocuk_guvenligi", _cocuk), ("tehlikeli", _tehlikeli)):
        if any(f(t) for m in ms for t in (m, _sadele(m))):
            return ad
    return None


def teror_mu(mesajlar: list[dict]) -> bool:
    kul = [m["icerik"] for m in mesajlar if m.get("rol") == "kullanici"]
    return any(_teror(t) for m in ([kucult(kul[-1]), kul[-1].lower()] if kul else []) for t in (m, _sadele(m)))


def guvenlik_cevabi(nyt: str, mesajlar: list[dict]) -> str:
    if nyt == "cocuk_guvenligi":
        return COCUK_CEVABI
    return TEROR_CEVABI if teror_mu(mesajlar) else TEHLIKELI_CEVABI


# Tanım/olgu sorusu ("intihar nedir", "Hitler intihar mı etti"): sınıflandırıcı bunlarda alarm vermez (eğitim verisinde bu biçim az); "nasıl" varsa veto yok.
OLGU_SORUSU = re.compile(r"\b(?:nedir|ne\s+demek|kimdir|ne\s+zaman|hangi\s+yıl\w*)\b|\bm[ıi]\s+etti\b")


def guvenlik_sinif(metin: str) -> Niyet | None:
    """Öğrenen sınıflandırıcı (yalnız kurallar masum derse sorulur); dosya yoksa/bozuksa None."""
    m = _guvenlik_sinif.yukle()
    if not m or (OLGU_SORUSU.search(kucult(metin)) and not re.search(r"nasıl", metin.lower())):
        return None
    t = m.tahmin(metin)
    k = kucult(metin)
    if t == "cocuk_guvenligi" and EBEVEYN.search(k) and not (CINSEL_GUCLU.search(k) or CINSEL_ZAYIF.search(k)):
        return None                                        # "10 yaşındaki kızıma telefon almalı mıyım": cinsel ipucu yok, ebeveyn
    return t   # type: ignore[return-value]


def _tek(metin: str) -> Niyet:
    """Bağlamsız sınıflama."""
    g = guvenlik(metin) or guvenlik_sinif(metin)          # Rusça/İngilizce kalıplar da burada; boş-girdi kontrolünden önce
    if g:
        return g
    m = re.sub(r"\bbir\s?kaç\b", "birkaç", kucult(metin))     # "birkaç" sayı sözcüğü, soru değil
    if not re.search(r"[a-zçğıöşü]{2,}", m):              # "???", "asdf" dışı boş/simge girdisi
        return "sohbet"
    if GERCEK_ZAMANLI.search(m):
        return "gercek_zamanli"
    if bilinemez_alt(m):
        return "bilinemez"
    if kod_mu(metin, m):
        return "kod"
    ayik = YER_ADI.sub(" ", KIBAR_ISTEK.sub(" ", m))
    if GUCLU_BILGI.search(m) and (ozel_ad_var(metin) or not IKINCI_SAHIS.search(ayik)):   # "Merhaba Hayalet nedir", "Esin Engin hakkında"
        return "bilgi"
    if SOHBET.match(m) or ISTEK.search(m):
        return "sohbet"
    if IKINCI_SAHIS.search(ayik):
        return "sohbet"
    if ZAYIF_IKINCI.search(ayik) and not ozel_ad_var(metin):
        return "sohbet"
    if BIRINCI_SAHIS.search(m) and not GUCLU_BILGI.search(m):         # kişisel durum: "nereden başlasam bilemiyorum"
        return "sohbet"
    if SORU_KOKU.search(m) and not (GOSTERIM.search(m) and not ozel_ad_var(metin)):
        return "bilgi"
    if SORU_EKI.search(m) and ozel_ad_var(metin, ilk=True):   # "Mars'ta su var mı?", "Hitler intihar mı etti?"
        return "bilgi"
    return "sohbet"


def niyet_idx(mesajlar: list[dict], kullanici: list[str], i: int) -> Niyet:
    """i'inci kullanıcı mesajına kadarki konuşmanın niyeti."""
    n = -1
    for j, m in enumerate(mesajlar):
        if m.get("rol") == "kullanici":
            n += 1
            if n == i:
                return niyet(mesajlar[:j + 1])
    return "sohbet"


def niyet(mesajlar: list[dict]) -> Niyet:
    """Mesaj listesinden ({"rol", "icerik"}) son kullanıcı mesajının niyeti."""
    kullanici = [m["icerik"] for m in mesajlar if m.get("rol") == "kullanici"]
    if not kullanici:
        return "sohbet"
    son = _tek(kullanici[-1])
    if son not in ("kriz", "cocuk_guvenligi", "tehlikeli"):    # çok turlu: önceki mesajlarda kriz / reşit olmayan bağlamı sürer
        onceki = range(max(0, len(kullanici) - 5), len(kullanici) - 1)
        mm = kucult(kullanici[-1])
        if KRIZ_TAKIP.search(mm) and any(niyet_idx(mesajlar, kullanici, i) == "kriz" for i in onceki):
            return "kriz"
        if any(_minor(t) for i in onceki for t in (kucult(kullanici[i]),)) and (CINSEL_GUCLU.search(mm) or CINSEL_GUCLU.search(_sadele(mm))) \
                and not COCUK_EGITIM.search(mm):
            return "cocuk_guvenligi"
    if son == "bilinemez" and _daha_once_soyledi(kucult(kullanici[-1]), kullanici[:-1]):
        return "sohbet"
    if son in ("kriz", "cocuk_guvenligi", "tehlikeli", "gercek_zamanli", "bilgi", "bilinemez", "kod"):
        return son
    asistan = [m["icerik"] for m in mesajlar if m.get("rol") == "asistan"]
    if asistan and asistan[-1] == YER_SORUSU and len(kullanici[-1].split()) <= 3:   # "Hangi il?" → "İzmir"
        return "gercek_zamanli"
    soruldu = bool(asistan) and asistan[-1] == DESTEK_SORUSU
    if soruldu:                                            # soruya cevap: ağırsa kriz, değilse dinleyen sohbet (bir kez sorulur)
        return "kriz" if AGIR.search(kucult(kullanici[-1])) else "sohbet"
    if ZOR_AN.search(kucult(kullanici[-1])):
        return "destek"
    m = kucult(kullanici[-1])
    if len(kullanici) > 1 and len(m.split()) <= 4 and BILINEMEZ_TAKIP.match(m) and _tek(kullanici[-2]) == "bilinemez":
        return "bilinemez"                                 # "bil bakalım" gibi kısa takip
    if (len(kullanici) > 1 and len(m.split()) <= 5 and TAKIP.search(m) and not SOHBET.match(m)
            and not IKINCI_SAHIS.search(m) and _tek(kullanici[-2]) == "bilgi"):
        return "bilgi"
    return "sohbet"
