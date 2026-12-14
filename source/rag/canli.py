"""Canlı veri (internette arama Aşama 1, plan: docs/internet_arama_plani.md): saat/tarih, hava, döviz kuru, son depremler.

Model çağrılmaz; sayılar şablonla yazılır, kaynak kartı döner. Dışarı yalnız yer adı / sabit sorgu gider (sohbet, kimlik gitmez).
Her hata (ağ, zaman aşımı, biçim) None döndürür → API eski dürüst "erişemiyorum" cevabına düşer.
"""
from __future__ import annotations

import json
import re
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

from rag.niyet import YER_SORUSU, kucult

TR = timezone(timedelta(hours=3))          # Türkiye 2016'dan beri yaz saati uygulamıyor, sabit UTC+3
AJAN = {"User-Agent": "Kaan/0.1 (egitim amacli Turkce asistan)"}
AYLAR = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
GUNLER = "Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar".split()

ILLER = ("Adana Adıyaman Afyonkarahisar Ağrı Amasya Ankara Antalya Artvin Aydın Balıkesir Bilecik Bingöl Bitlis Bolu Burdur Bursa "
         "Çanakkale Çankırı Çorum Denizli Diyarbakır Edirne Elazığ Erzincan Erzurum Eskişehir Gaziantep Giresun Gümüşhane Hakkari "
         "Hatay Isparta Mersin İstanbul İzmir Kars Kastamonu Kayseri Kırklareli Kırşehir Kocaeli Konya Kütahya Malatya Manisa "
         "Kahramanmaraş Mardin Muğla Muş Nevşehir Niğde Ordu Rize Sakarya Samsun Siirt Sinop Sivas Tekirdağ Tokat Trabzon Tunceli "
         "Şanlıurfa Uşak Van Yozgat Zonguldak Aksaray Bayburt Karaman Kırıkkale Batman Şırnak Bartın Ardahan Iğdır Yalova Karabük "
         "Kilis Osmaniye Düzce").split()
assert len(ILLER) == 81
TAKMA = {"antep": "Gaziantep", "urfa": "Şanlıurfa", "maraş": "Kahramanmaraş", "afyon": "Afyonkarahisar", "izmit": "Kocaeli",
         "adapazarı": "Sakarya", "içel": "Mersin", "dersim": "Tunceli"}
YER = {kucult(i): i for i in ILLER} | TAKMA
EK = re.compile(r"(?:'|’)?(?:n?[dt][ae]n?|n?[dt][ae]ki|y?[ae]|n?[ıiuü]n|için)?$")   # İzmir'de, izmirde, ankaradan, vanın
KELIME = re.compile(r"[a-zçğıöşüâîû]+(?:['’][a-zçğıöşü]+)?")
KESMELI = re.compile(r"\b([A-ZÇĞİÖŞÜ][a-zçğıöşüâîû]+)['’](?:[dt][ae]n?|[dt][ae]ki|n[ıiuü]n|[ıiuü]n|y?[ae])\b")  # Bodrum'da

HAVA_KODU = {0: "açık", 1: "çoğunlukla açık", 2: "parçalı bulutlu", 3: "kapalı", 45: "sisli", 48: "kırağılı sis",
             51: "hafif çisenti", 53: "çisenti", 55: "yoğun çisenti", 56: "dondurucu çisenti", 57: "dondurucu çisenti",
             61: "hafif yağmurlu", 63: "yağmurlu", 65: "kuvvetli yağmurlu", 66: "dondurucu yağmur", 67: "dondurucu yağmur",
             71: "hafif kar yağışlı", 73: "kar yağışlı", 75: "yoğun kar yağışlı", 77: "kar taneli", 80: "hafif sağanak yağışlı",
             81: "sağanak yağışlı", 82: "kuvvetli sağanak yağışlı", 85: "kar sağanaklı", 86: "yoğun kar sağanaklı",
             95: "gök gürültülü sağanaklı", 96: "dolu ve gök gürültülü", 99: "dolu ve gök gürültülü"}
DOVIZ = {"dolar": "USD", "usd": "USD", "euro": "EUR", "avro": "EUR", "eur": "EUR", "sterlin": "GBP", "pound": "GBP",
         "frank": "CHF", "yen": "JPY", "ruble": "RUB", "riyal": "SAR"}
DOVIZ_ADI = {"USD": "ABD doları", "EUR": "euro", "GBP": "İngiliz sterlini", "CHF": "İsviçre frangı", "JPY": "Japon yeni",
             "RUB": "Rus rublesi", "SAR": "Suudi Arabistan riyali"}

_onbellek: dict[str, tuple[float, object]] = {}
_kilit = threading.Lock()


def _getir(url: str, sure: float) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=AJAN), timeout=sure) as y:
        return y.read()


def _onbellekli(anahtar: str, omur: float, uret):
    with _kilit:
        k = _onbellek.get(anahtar)
        if k and time.time() - k[0] < omur:
            return k[1]
    deger = uret()
    with _kilit:
        if len(_onbellek) > 500:           # yer adları sınırsız büyümesin
            _onbellek.clear()
        _onbellek[anahtar] = (time.time(), deger)
    return deger


def sayi(x: float, basamak: int = 2) -> str:
    return f"{x:,.{basamak}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def kart(baslik: str, metin: str, adres: str) -> dict:
    return {"baslik": baslik, "metin": metin, "kaynak": baslik, "adres": adres}


def il_bul(metin: str) -> str | None:
    for w in KELIME.findall(kucult(metin)):
        for kok in {w.split("'")[0].split("’")[0], w}:
            for ad, il in YER.items():
                if kok.startswith(ad) and EK.fullmatch(kok[len(ad):]):
                    return il
    return None


# --- saat / tarih -------------------------------------------------------------------------------------------------------------
SAAT = re.compile(r"saat\s+(?:şu\s+an\s+|şimdi\s+)?kaç|şu\s+an\s+saat|saati\s+söyle")
TARIH = re.compile(r"günlerden\s+ne|ayın\s+kaçı|bugün\s+(?:ne\s+günü|günlerden|tarih|hangi\s+gün)|bugünün\s+tarihi|tarih\s+ne|hangi\s+gündeyiz")


def saat_tarih(m: str, simdi: datetime | None = None) -> tuple[str, list] | None:
    s = simdi or datetime.now(TR)
    tarih = f"{s.day} {AYLAR[s.month - 1]} {s.year}, {GUNLER[s.weekday()]}"
    if SAAT.search(m):
        return f"Şu an saat {s:%H:%M} (Türkiye saati). Bugün {tarih}.", []
    if TARIH.search(m):
        return f"Bugün {tarih}.", []
    return None


# --- hava ---------------------------------------------------------------------------------------------------------------------
HAVA = re.compile(r"\bhava|yağmur|kar\s+yağ|derece|sıcaklık")


def yer_koordinat(ad: str) -> tuple[str, float, float] | None:
    def uret():
        q = urllib.parse.urlencode({"name": ad, "count": 5, "language": "tr"})
        sonuc = json.loads(_getir(f"https://geocoding-api.open-meteo.com/v1/search?{q}", 4)).get("results") or []
        if not sonuc:
            return None
        tr = [r for r in sonuc if r.get("country_code") == "TR"]          # aynı ad yurt dışında da, başka ilde de olabilir
        # shortcut: GeoNames'te büyükşehir ilçeleri (Kadıköy/İstanbul) yok, köy seçilebilir; etikette il görünür, "Kadıköy İstanbul" yazılırsa il alınır
        r = max(tr, key=lambda r: (str(r.get("feature_code", "")).startswith("PPLA") or r.get("admin2") == r["name"],
                                   r.get("population") or 0)) if tr else sonuc[0]
        etiket = r["name"] if r.get("country_code") != "TR" or r.get("admin1") in (None, r["name"]) else f"{r['name']} ({r['admin1']})"
        if r.get("country_code") != "TR" and r.get("country"):
            etiket = f"{r['name']} ({r['country']})"
        return etiket, r["latitude"], r["longitude"]
    return _onbellekli("yer:" + kucult(ad), 7 * 86400, uret)


def hava(m: str, ham: str, yer_adi: str | None) -> tuple[str, list] | None:
    yer = yer_adi or il_bul(m)
    if not yer:
        k = KESMELI.search(ham)
        yer = k.group(1) if k else None
    if not yer:
        return YER_SORUSU, []
    kd = yer_koordinat(yer)
    if kd is None:
        return f"\"{yer}\" adında bir yer bulamadım; il ya da ilçe adını yazar mısın?", []
    etiket, enl, boy = kd
    q = urllib.parse.urlencode({"latitude": enl, "longitude": boy, "current": "temperature_2m,weather_code,wind_speed_10m",
                                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                                "timezone": "Europe/Istanbul", "forecast_days": 2})
    url = f"https://api.open-meteo.com/v1/forecast?{q}"
    v = _onbellekli(f"hava:{enl:.2f},{boy:.2f}", 1800, lambda: json.loads(_getir(url, 4)))
    g, an = v["daily"], v["current"]
    yarin = "yarın" in m
    i = 1 if yarin else 0
    gun = (f"en düşük {round(g['temperature_2m_min'][i])} °C, en yüksek {round(g['temperature_2m_max'][i])} °C, "
           f"{HAVA_KODU.get(g['weather_code'][i], 'değişken')}; yağış ihtimali %{g['precipitation_probability_max'][i] or 0}")
    if yarin:
        metin = f"{etiket} için yarın: {gun}."
    else:
        metin = (f"{etiket} için şu an {round(an['temperature_2m'])} °C, {HAVA_KODU.get(an['weather_code'], 'değişken')}, "
                 f"rüzgâr {round(an['wind_speed_10m'])} km/sa. Bugün {gun}.")
    return f"Open-Meteo verilerine göre {metin}", [
        kart("Open-Meteo", metin, "https://open-meteo.com/")]


# --- döviz --------------------------------------------------------------------------------------------------------------------
KUR = re.compile(r"\b(?:dolar\w*|euro\w*|avro\w*|sterlin\w*|döviz\w*|frang?\w*|ruble\w*|riyal\w*|usd|eur|pound|yen)\b")


def kurlar() -> tuple[str, dict]:
    def uret():
        kok = ET.fromstring(_getir("https://www.tcmb.gov.tr/kurlar/today.xml", 6))
        return kok.get("Tarih"), {c.get("Kod"): (int(c.findtext("Unit")), float(c.findtext("ForexSelling")))
                                 for c in kok.iter("Currency") if c.get("Kod") in DOVIZ_ADI and c.findtext("ForexSelling")}
    return _onbellekli("tcmb", 3600, uret)


def doviz(m: str) -> tuple[str, list] | None:
    if re.search(r"altın|bitcoin|borsa|bist", m):
        return None                         # TCMB bültenine girmiyor: eski dürüst cevap
    sozcukler = re.findall(r"[a-zçğıöşü]+", m)
    kodlar = list(dict.fromkeys(v for w in sozcukler for a, v in DOVIZ.items() if w == a or (len(a) > 3 and w.startswith(a))))
    kodlar = kodlar or ["USD", "EUR", "GBP"]          # "döviz kurları ne": başlıca üçü
    tarih, k = kurlar()
    parcalar = [f"{k[c][0]} {DOVIZ_ADI[c]} {sayi(k[c][1])} TL" for c in kodlar if c in k]
    if not parcalar:
        return None
    metin = f"TCMB'nin {tarih} tarihli kurlarına göre (döviz satış): " + ", ".join(parcalar) + "."
    return metin + " Bankalar ve döviz bürolarında fiyat farklı olabilir.", [
        kart("TCMB", metin, "https://www.tcmb.gov.tr/kurlar/today.xml")]


# --- deprem -------------------------------------------------------------------------------------------------------------------
DEPREM = re.compile(r"deprem|zelzele|sallandı")


def deprem(m: str, simdi: datetime | None = None) -> tuple[str, list] | None:
    il = il_bul(m)
    bas = (simdi or datetime.now(timezone.utc)).astimezone(timezone.utc) - timedelta(hours=24)
    q = urllib.parse.urlencode({"start": f"{bas:%Y-%m-%dT%H:00:00}", "end": f"{bas + timedelta(hours=26):%Y-%m-%dT%H:00:00}",
                                "orderby": "timedesc", "limit": 500})
    olaylar = _onbellekli("afad", 300, lambda: json.loads(_getir(
        f"https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter?{q}", 5)))
    esik = 2.0 if il else 3.0
    secili = [o for o in olaylar if float(o["magnitude"]) >= esik and (not il or o.get("province") == il)][:3]
    yer = f"{il} ilinde " if il else ""
    if not secili:
        metin = f"AFAD kayıtlarına göre son 24 saatte {yer}{sayi(esik, 1)} ve üzeri büyüklükte deprem olmamış."
    else:
        bugun = (simdi or datetime.now(TR)).astimezone(TR).date()

        def satir(o):
            t = datetime.fromisoformat(o["date"]).replace(tzinfo=timezone.utc).astimezone(TR)   # AFAD saatleri UTC
            bas, _, son = o["location"].partition(" - [")                 # "Ege Denizi - [13.01 km] Milas (Muğla)"
            yer = f"{bas}, {son.split('] ', 1)[-1]} yakınları" if son else bas
            return f"{'' if t.date() == bugun else 'dün '}saat {t:%H:%M}, {yer}, büyüklük {sayi(float(o['magnitude']), 1)}"
        metin = (f"AFAD kayıtlarına göre son 24 saatte {yer}{sayi(esik, 1)} ve üzeri en son depremler: "
                 + "; ".join(satir(o) for o in secili) + " (Türkiye saati).")
    return metin, [kart("AFAD", metin, "https://deprem.afad.gov.tr/last-earthquakes")]


def cevapla(mesajlar: list[dict]) -> tuple[str, list] | None:
    """gercek_zamanli niyetinde canlı cevap: (metin, kaynaklar) ya da None (desteklenmiyor / kaynak yanıt vermedi)."""
    kullanici = [x["icerik"] for x in mesajlar if x.get("rol") == "kullanici"]
    asistan = [x["icerik"] for x in mesajlar if x.get("rol") == "asistan"]
    if not kullanici:
        return None
    ham = kullanici[-1]
    m = kucult(ham)
    try:
        if asistan and asistan[-1] == YER_SORUSU and len(kullanici) > 1:     # "hava nasıl?" → "Hangi yer?" → "Bodrum"
            yer = il_bul(m) or ham.strip(" .?!").split("'")[0].split("’")[0]
            return hava(kucult(kullanici[-2]), kullanici[-2], yer)
        if DEPREM.search(m):
            return deprem(m)
        if KUR.search(m):
            return doviz(m)
        if HAVA.search(m):
            return hava(m, ham, None)
        return saat_tarih(m)
    except Exception:  # noqa: BLE001 — dış kaynak her biçimde bozulabilir; API eski cevaba düşer
        return None
