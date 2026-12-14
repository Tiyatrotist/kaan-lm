"""Canlı Vikipedi (internette arama Aşama 2a, plan: docs/internet_arama_plani.md).

Yerel kopya (data/rag/bilgi.db, Ekim 2026) konuyu bulamadığında ya da yanlış maddeye düştüğünde ("Kuantum bilgisayar nedir?"
→ "Bilgisayar", "Artemis II" → tanrıça, "Zohran Mamdani …" → "Belediye başkanı") tr.wikipedia.org'da arar. Tek istek: arama +
madde girişleri + yönlendirme adları ("Kuantum bilgisayarı" → "Kuantum hesaplama").
Dışarı yalnız sorunun konu sözcükleri gider (soru kalıpları atılır); kişisel veri izi varsa hiç gitmez. Hata → [] (yerel sonuç kalır).
"""
from __future__ import annotations

import json
import re
import urllib.parse

from rag import canli  # canli._getir testte sahtesiyle değişir
from rag.ara import katla
from rag.metinler import DUR, kelimeler, kok_dizgisi, sorgu_terimleri

KISISEL = re.compile(r"\S+@\S+\.\S+|(?:\d[\s-]?){10,}")      # e-posta, telefon, TC kimlik no gibi uzun sayılar
# Kişisel bağlam (Türkçe küçük harfte aranır): bunlardan biri varsa soru kişinin kendi hayatıyla ilgilidir, dışarı hiç gitmez.
# "Diyabet nedir?" gider; "annemin diyabeti var" gitmez. Yerel arama yine çalışır.
HASSAS = re.compile(
    r"\btr\s?\d{2}(?:\s?\d{4}){5}"                                                   # IBAN
    r"|\b(?:0[1-9]|[1-7]\d|8[01])\s?[a-zçğıöşü]{1,3}\s?\d{2,4}\b"                     # araç plakası
    r"|\b(?:mahalle|mah\.|sokak|sokağı|sok\.|cadde|cad\.|bulvar|apartman)\w*\b.{0,40}?(?:\bno\s*[:.]?\s*\d|\d+\s*/\s*\d+|\bdaire)"  # açık adres
    r"|\b(?:benim\s+adım|ismim|soyadım|doğum\s+tarihim|adresim|telefonum|numaram|şifrem|parolam|tc\s*(?:kimlik)?\s*no|\d+\s+yaşındayım)\b"
    r"|\b(?:hastalığım|hastayım|teşhis\w*\s+kon\w*|tanı(?:sı)?\s+kon\w*|ilacım|ilaçlarım|ilaç\s+kullanıyorum|hamileyim|gebeyim"
    r"|depresyondayım|kanserim|ameliyat\s+oldum|tedavi\s+görüyorum|doktorum|psikiyatristim|terapistim|reçetem|tahlil\s+sonucum)"
    r"|\b(?:annem|babam|kardeşim|ablam|abim|eşim|sevgilim|arkadaşım|oğlum|kızım|dedem|ninem|anneannem|babaannem"
    r"|öğretmenim|komşum|patronum)")
AD_SOYLE = re.compile(r"\b[Aa]dım\s+[A-ZÇĞİÖŞÜ]")                              # "Adım Ayşe" ("adım adım" değil)


def kisisel_iz(metin: str) -> bool:
    k = re.sub(r"\s+", " ", metin.replace("İ", "i").replace("I", "ı").lower())
    return bool(KISISEL.search(metin) or HASSAS.search(k) or AD_SOYLE.search(metin))
ANLAM_AYRIMI = re.compile(r"anlamlara\s+(?:da\s+)?gel|anlam\s+ayrımı", re.I)
PARANTEZ = re.compile(r"\s*\([^)]*\)")
OZEL_AD = re.compile(r"[A-ZÇĞİÖŞÜ][a-zçğıöşüâîû]+")


def kokler(ad: str) -> set[str]:
    return set(katla(kok_dizgisi(PARANTEZ.sub("", ad))).split())     # şapka katlanır: Mevlânâ = Mevlana


def ad_kokleri(soru: str) -> set[str]:
    """Özel adların kökleri: cümle başı yalnız kesmeliyse ya da ardından da ad geliyorsa ("Zohran Mamdani …", "Ankara'nın")."""
    k = soru.split()
    adlar = [i for i, w in enumerate(k) if OZEL_AD.match(w)]
    secili = [re.split(r"['’]", k[i])[0] for i in adlar if i > 0 or "'" in k[0] or "’" in k[0] or 1 in adlar]   # Ankara'nın → Ankara
    return {r for ad in secili for r in kokler(ad)} - set(DUR)


def puan(soru: str, adlar: list[str], tam: bool = True) -> tuple[int, int] | None:
    """(özel ad kapsamı, konu kapsamı) — adlardan en iyisi. tam: madde adı soruda bütünüyle anılmalı (canlı sonuçlar için)."""
    konu, ozel = {katla(t) for t in sorgu_terimleri(soru)}, ad_kokleri(soru)
    en_iyi = None
    for ad in adlar:
        b = kokler(ad)
        if b and (not tam or b <= konu):
            p = (len(ozel & b), len(konu & b))
            en_iyi = max(en_iyi or p, p)
    return en_iyi


def sorgu(soru: str) -> str:
    return " ".join(w for w in kelimeler(soru, ek_at=True) if w not in DUR and len(w) >= 2)


def ara(soru: str, k: int = 3) -> list[dict]:
    """Ara.ara() biçiminde sonuçlar: {baslik, govde, kaynak:"Vikipedi", neden:"baslik"|"canli", adlar}."""
    q = sorgu(soru)
    if not q or kisisel_iz(soru):
        return []
    adres = "https://tr.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "generator": "search", "gsrsearch": q, "gsrlimit": k, "prop": "extracts|redirects", "exintro": 1,
        "explaintext": 1, "exlimit": k, "rdlimit": "max", "rdprop": "title", "redirects": 1, "format": "json", "formatversion": 2})
    try:
        sayfalar = canli._onbellekli("viki:" + q, 6 * 3600, lambda: json.loads(canli._getir(adres, 4)).get("query", {}).get("pages", []))
    except Exception:  # noqa: BLE001 — ağ/biçim hatası: yerel sonuçla devam
        return []
    sonuc = []
    for s in sorted(sayfalar, key=lambda s: s.get("index", 99)):
        govde = (s.get("extract") or "").strip()
        if len(govde) < 40 or ANLAM_AYRIMI.search(s["title"] + " " + govde[:300]):
            continue
        adlar = [s["title"]] + [r["title"] for r in s.get("redirects", [])]
        sonuc.append({"baslik": s["title"], "govde": govde, "kaynak": "Vikipedi", "adlar": adlar,
                      "neden": "baslik" if puan(soru, [a for a in adlar if "(" not in a]) else "canli"})   # "Galatasaray (erkek kürek takımı)" ≠ Galatasaray
    return sonuc


def gerekli(soru: str, yerel: list[dict], tanim: bool) -> bool:
    """Canlı arama gerekli mi: yerelde başlık eşleşmesi yok; soruda anılan özel ad başlıkta yok; tanım sorusunda başlık konuyu
    tam karşılamıyor ("Kuantum bilgisayar" → "Bilgisayar")."""
    basliklar = [r["baslik"] for r in yerel if r["neden"] == "baslik"]
    if not basliklar:
        return True
    if not ad_kokleri(soru) <= set().union(*map(kokler, basliklar)):
        return True
    return tanim and puan(soru, basliklar[:1], tam=False)[1] < len({katla(t) for t in sorgu_terimleri(soru)})


def birlestir(soru: str, yerel: list[dict], canli: list[dict]) -> list[dict]:
    """Canlı başlık eşleşmesi konuyu yereldekinden iyi karşılıyorsa canlı; yerel boşsa canlı; değilse yerel."""
    yb = next((r for r in yerel if r["neden"] == "baslik"), None)
    cb = next((r for r in canli if r["neden"] == "baslik"), None)
    if cb and (yb is None or (cb["baslik"] != yb["baslik"] and puan(soru, cb["adlar"]) > puan(soru, [yb["baslik"]], tam=False))):
        return [cb] + [r for r in canli if r is not cb]
    return yerel or canli


def ayrinti(baslik: str, terimler: set[str], sinir: int = 3000) -> str:
    """Maddenin TAM metninden (yerel kopyada yalnız ilk paragraflar var) terimleri anan paragraflar; yoksa/hata → ""."""
    adres = "https://tr.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "query", "prop": "extracts", "explaintext": 1, "titles": baslik, "redirects": 1, "format": "json", "formatversion": 2})
    try:
        metin = canli._onbellekli("viki-tam:" + baslik, 6 * 3600, lambda: (json.loads(canli._getir(adres, 5)).get("query", {})
                                                                          .get("pages", [{}])[0].get("extract") or ""))
    except Exception:  # noqa: BLE001
        return ""
    secili = [p for p in metin.split("\n") if not p.startswith("=") and terimler & {katla(r) for r in kok_dizgisi(p).split()}]
    return "\n".join(secili)[:sinir]
