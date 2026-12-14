"""Model çağrılmadan, kaynaktan DOĞRUDAN verilen cevaplar (RAG ince ayarında görülmeyen biçimler için).

  * Sözlük girdisi ("göz ne demek?"): Vikisözlük girdisinin ilk anlamları (tür etiketleri ve örnekler çıkarılır).
  * Eser metni ("… türküsünün sözleri"): Vikikaynak eserinin başı.
  * Tanım ("X kimdir/nedir"): Vikipedi maddesinin ilk cümlesi (tur "kaynak_cumlesi").
Yalnızca arama ilk sonuçta BAŞLIK eşleşmesi bulduysa devreye girer; aksi hâlde None (model cevaplar).
"""
from __future__ import annotations

import re

from rag.ara import SOZLUK_SORUSU, TANIM_SORUSU, katla
from rag.metinler import DUR, TUR_SOZCUKLERI, kelimeler, kok, kok_dizgisi

TANIM_BOL = re.compile(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ0-9\"'])")
BOS_PARANTEZ = re.compile(r"\s*\((?:[^()]*:\s*|\s[^()]*)\)")   # "(Farsça: )", "( ile gösterilir)": dökümden kalan boş ayraçlar
METIN_SORUSU = re.compile(r"(sözleri|sözlerini|metni|metnini|maddesi|maddesini)", re.I)
ANLAM_SATIRI = re.compile(r"^\s*(\d+)\.\s*(.+)$")
BASTAKI_PARANTEZLER = re.compile(r"^(\([^)]*\)\s*)+")      # "(ad) (organlar)" gibi tür/alan etiketleri
EN_FAZLA_ANLAM = 3
EN_FAZLA_METIN = 600
EK_KESME = re.compile(r"['’]\w+")                        # Atatürk'ün → Atatürk
PARANTEZ = re.compile(r"\s*\([^)]*\)")


ESER_SORUSU = re.compile(r"(?:\bkim(?:in)?\s+(?:tarafından\s+)?(?:yazdı|yazmış|yazmıştır|besteledi|bestelemiş|yaptı|çizdi|çekti|kaleme\s+aldı)|"
                         r"\bkimin\s+(?:eseri|romanı|şiiri|bestesi|yapıtı|filmi|tablosu|söylevi|konuşması|marşı|senfonisi|heykeli|mesnevisi|divanı|destanı|hikâyesi|öyküsü|oyunu|kitabı)|\b(?:yazarı|bestecisi|yönetmeni|ressamı|şairi)\s+kim)", re.I)
ADI = r"((?:[A-ZÇĞİÖŞÜÂÎÛ][\w.âîûÂÎÛ]*\s+){0,2}[A-ZÇĞİÖŞÜÂÎÛ][\w.âîûÂÎÛ]*)['’](?:n)?(?:ın|in|un|ün)\s"
ESER_ADLARI = (r"(?i:eser|roman|şiir|kitap|yapıt|beste|tablo|film|oyun|opera|şarkı|heykel|destan|hikâye|öykü|söylev|konuşma|nutuk|marş|senfoni|mesnevi|divan|metin)")
# "X, <Ad>'ın … eseri/konuşmasının metni": ad, girişin ilk virgülünden sonra (arada unvan/sıfat olabilir: "…olan Gazi Mustafa Kemal'in") ve eser adı aynı cümlede
ESER_CUMLESI = re.compile(r"^[^.]{0,80}?,\s*(?:[^.]{0,160}?\s)?" + ADI + r"[^.]{0,200}?\b(?:" + ESER_ADLARI + r")\w*")


ESER_TURU = {"yazi": r"eser|roman|şiir|kitap|yapıt|destan|hikâye|öykü|oyun|söylev|konuşma|nutuk|mesnevi|divan|metin", "muzik": r"beste|şarkı|opera|eser|marş|senfoni",
             "film": r"film|eser", "resim": r"tablo|heykel|eser"}
SORU_TURU = [("film", re.compile(r"film|yönetmen|çekti", re.I)), ("muzik", re.compile(r"beste|opera|şarkı|marş|senfoni", re.I)),
             ("resim", re.compile(r"ressam|çizdi|tablo|heykel|heykeltıraş", re.I)), ("yazi", re.compile(r"yazar|yazdı|yazmış|roman|şiir|kitap|şair|kaleme|söylev|konuşma|nutuk|mesnevi|divan|destan", re.I))]


def eser_cevabi(soru: str, sonuclar: list[dict]) -> str | None:
    """"Safahat'ı kim yazdı?": maddenin giriş cümlesi "X, <Ad>'(n)(ı|i|u|ü)n … eseri/romanı…" kalıbındaysa "X, <Ad>'in eseridir." (kaynaktan; model yok)."""
    if not ESER_SORUSU.search(soru):
        return None
    tur = next((t for t, d in SORU_TURU if d.search(soru)), None)      # "filminin yönetmeni" → cümledeki eser türü de film olmalı ("roman" olmaz)
    for r in sonuclar:
        if r["neden"] != "baslik" or r["kaynak"] != "Vikipedi":
            continue
        cumle = TANIM_BOL.split(r["govde"].split("\n")[0])[0]
        cumle = re.sub(r"\s+,", ",", cumle)
        m = ESER_CUMLESI.match(cumle)
        if m and tur and not re.search(ESER_TURU[tur], m.group(0), re.I):
            continue
        if not m:
            continue
        bas = m.start(1)
        while (g := re.search(r"([A-ZÇĞİÖŞÜÂÎÛ][\w.âîûÂÎÛ]*)\s$", cumle[:bas])) and cumle[:bas].count(",") >= 1:   # ad dizisinin başına kadar geri
            bas = g.start(1)
        ad = cumle[bas:m.end(1)]
        # Yazar kişi olmalı: en az iki sözcük ("Mehmet Âkif Ersoy"), kurum/ülke değil ("Kıbrıs Türk Cumhuriyeti'nin millî marşı")
        if len(ad.split()) < 2 or ad.split()[-1].lower() in TUR_SOZCUKLERI or not re.match(r"[A-ZÇĞİÖŞÜÂÎÛ]", ad):
            continue
        if kok_dizgisi(PARANTEZ.sub("", r["baslik"])).split()[0] in kok_dizgisi(cumle[:bas]):
            ek = re.search(r"['’](\w+)", cumle[m.end(1):]).group(1)
            return f"Kaynaklara göre: {PARANTEZ.sub('', r['baslik']).strip()}, {ad}'{ek} eseridir."
    return None


def artan_terimler(soru: str, adlar: list[str]) -> set[str]:
    """Sorunun konusundan madde adı dışında kalan kökler (şapka katlanmış): "Atatürk'ün annesi kimdir?" → {"annes"},
    "Atatürk kimdir?" → boş. Boş değilse soru maddenin tanımını değil bir ayrıntısını soruyordur."""
    b = {katla(r) for ad in adlar for r in kok_dizgisi(PARANTEZ.sub("", ad)).split()}
    sozcukler = [w for w in kelimeler(EK_KESME.sub("", soru)) if w not in DUR and len(w) >= 2]
    if len(sozcukler) == 2 and len(sozcukler[0]) < 5 and katla(kok("".join(sozcukler))) in b:   # "yer çekimi" → Yerçekimi
        return set()
    return {katla(kok(w)) for w in sozcukler} - b


def sozluk_anlamlari(govde: str, en_fazla: int = EN_FAZLA_ANLAM) -> tuple[str, list[str]]:
    satirlar = govde.split("\n")
    anlamlar = []
    for s in satirlar[1:]:
        m = ANLAM_SATIRI.match(s)
        if m:
            temiz = BASTAKI_PARANTEZLER.sub("", m.group(2)).strip()
            if temiz:
                anlamlar.append(temiz[0].upper() + temiz[1:] if temiz[0].islower() and temiz[0] not in "ıi" else temiz)
    return satirlar[0].strip(), anlamlar[:en_fazla]


def dogrudan_cevap(soru: str, sonuclar: list[dict]) -> tuple[str, str] | None:
    """(cevap_metni, tur) veya None. tur: "sozluk" | "metin"."""
    if not sonuclar:
        return None
    ilk = sonuclar[0]
    if ilk["neden"] != "baslik":
        return None
    if (e := eser_cevabi(soru, sonuclar)):
        return e, "kaynak_cumlesi"
    if ilk["kaynak"] == "Vikisözlük" and SOZLUK_SORUSU.search(soru):
        baslik, anlamlar = sozluk_anlamlari(ilk["govde"])
        if anlamlar:
            return f"{baslik} sözcüğünün anlamları: " + " ".join(f"{i}) {a}" for i, a in enumerate(anlamlar, 1)), "sozluk"
    if ilk["kaynak"] == "Vikikaynak" and METIN_SORUSU.search(soru):
        return f"{ilk['baslik']} (Vikikaynak):\n{ilk['govde'][:EN_FAZLA_METIN].strip()}", "metin"
    # Ayrıntı sorusu ("Atatürk'ün annesi kimdir?") tanım değildir: maddenin ilk cümlesi yanlış cevap olur (2026-11-15)
    if ilk["kaynak"] == "Vikipedi" and TANIM_SORUSU.search(soru) and not artan_terimler(soru, ilk.get("adlar") or [ilk["baslik"]]):
        # "X kimdir/nedir": maddenin ilk cümlesi tanımdır. Küçük model ikinci cümlede uydurdu ("Yunus Emre ... ilk Türk
        # cumhuriyeti", 2026-11-13) → kaynaktan aynen ver.
        cumleler = [BOS_PARANTEZ.sub("", c).strip() for c in TANIM_BOL.split(ilk["govde"].split("\n")[0])]
        tanim = cumleler[0] + (" " + cumleler[1] if len(cumleler) > 1 and len(cumleler[0]) < 80 else "")
        if len(tanim) >= 25:
            return f"Kaynaklara göre: {tanim[:EN_FAZLA_METIN]}", "kaynak_cumlesi"
    return None
