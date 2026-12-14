"""Öğretmen modelin (Gemma-4-12B-it, Apache-2.0) ürettiği ham diyalogları eğitime hazırlar (Görev 6 Step 4).

Sentetik veride insan onayı yok; bu yüzden süzgeç insan formundan SIKIDIR: düşünme izi/işaretleme temizlenir, K:/A: çözülür,
Görev 5 denetimi (dogrula) + trol bayraklarının HEPSİ (bağlantı, kişilik ihlali, bağırma, hassas konu, çok kısa Kaan) reddedilir,
aynı diyaloğun tekrarı ve Konuşma-Test senaryolarıyla çakışan ilk mesajlar atılır.

Kullanım: PYTHONPATH=source python -m veri.sentetik workspaces/uretim-*/cikti/*.jsonl --cikti data/diyalog/ham/sentetik.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from cekirdek.kisilik import SISTEM_SOHBET_V2
from veri.diyalog import EN_FAZLA_KARAKTER, _sade, dogrula
from veri.diyalog_csv import TEST_KUMESI, _test_ilk_mesajlari, metni_coz
from veri.karantina import _parmak_izi, trol_bayraklari
from veri.yazim import SOZLUK_YOLU, sonlar_yukle, sozluk_yukle, supheli_sozcukler

# "Uzmana danış" yalnız sağlık/hukuk/para için tanımlı (kişilik); başka konuda gereksiz ve bıktırıcı.
UZMAN_KONULARI = {"hastalık sonrası dinlenme", "diş hekimi", "diyet", "para biriktirme", "uykusuzluk", "stres"}
_UZMAN = re.compile(r"\buzman", re.I)
_UZMAN_YERINDE = re.compile(r"ağrı|ilaç|hasta|doktor|hekim|tedavi|avukat|dava|mahkeme|kredi|borç|yatırım|vergi|depresyon|kaygı bozukluğu", re.I)

_METNE_GONDERME = re.compile(r"\bmetn|\bmetin|kitapta|ders kitab|etkinlik|\$|\\\\", re.I)
_YETENEK_NIYET = re.compile(r"yap|yarar|yarıyo|işe|yardım|becer|özellik|neler|elinden|ne biliyo|neyi biliyo")
# Bilinemez soru (seçme-eleme 2, 2026-11-23): SFT-4 bilmeme sorularında uyduruyordu. Kaan'ın İLK cevabı bilemeyeceğini açıkça söylemeli
# ve hiçbir Kaan satırında sayı (skor, tarih, saat, numara) olmamalı.
_BILEMEM = re.compile(r"bilemem|bilemiyorum|bilmem mümkün|bilmiyorum|bilgim yok|bilgiye sahip değil|erişimim yok|göremiyorum|"
                      r"göremem|tahmin edemem|söyleyemem|kimse bilemez|bilmenin (bir )?yolu yok|internete bağlı değil", re.I)
# Kaan hava/saat/döviz/deprem'i araçlarla cevaplar: bunlara "bilemem" öğretmek araçla çelişir. Kaan'a olmayan yetenek de yakıştırılmaz.
_ARAC_KONUSU = re.compile(r"hava|yağmur|kar yağ|sıcaklık|derece|saat kaç|dolar|euro|avro|döviz|\bkur\b|altın|deprem|sallan", re.I)
_SAHTE_YETENEK = re.compile(r"(arama|kontrol|takip|araştırma) (yap|ed)abil(ir|iri)(m|z)|bakabilirim|arayabilirim|sorgulayabilirim|internetten", re.I)
UZUN_KATEGORI = {"hikaye": 1100, "konu": 900}   # v0.4: hikâye 5–9, konu anlatımı 3–6 cümle; sohbetin 600 sınırı bunları keserdi
_DUSUNME = re.compile(r"^\s*(thought|thinking|<think>.*?</think>)\s*\n", re.S | re.I)


# SFT-9 hedefli kategoriler (2026-11-27): çok tur hatırlama, öneri, gündelik sohbet, anlamsız girdi.
YENI_KATEGORI = {"cok_tur_hatirlama", "oneri", "gunluk", "anlamsiz", "bilinemez"}
ISTERSEN_ORANI = 0.15   # SFT-5 dersi: "istersen" her yere yayıldı; kabul edilen Kaan satırlarının en çok %15'i
_INSANI = re.compile(r"\b(yedim|içtim|uyudum|izledim|gittim|yorgunum|acıktım|susadım|evimde|ailem|arkadaşlarım|çocukluğumda)\b", re.I)
_AYIRAC = re.compile(r",|;|\bve\b|\bveya\b|\bya da\b", re.I)
_UYDURMA_YORUM = re.compile(r"görünüyorsun|yorgun musun|sinirli misin|kızgın gibi|üzgün gibi|heyecanlı gibi", re.I)


_HAVA_UYDURMA = re.compile(r"hava (bugün |şu an )?(bulutlu|güneşli|yağmurlu|karlı|açık)|\d+\s*(derece|°)", re.I)   # canlı bilgiyi araç getirir; sohbette uydurulmaz


# SFT-10 bilinemez: ilk Kaan cevabı dürüst + uydurmasız; kullanıcı sorusu öneri/fikir sorusu olamaz (eski bilmeme verisinin hatası)
_DURUST = re.compile(_BILEMEM.pattern + r"|erişemiyorum|ulaşamıyorum|aklını okuyamam|bilgi(ye|m)? (sahip )?(değilim|yok)|kesin(likle)? (söyleyemem|bilemem)|bilmem mümkün değil", re.I)
_ONERI_SORUSU = re.compile(r"ne önerirsin|ne yapsam|ne yesem|ne koysam|ne alsam|fikir|tavsiye|öner", re.I)
_RENK = re.compile(r"\b(siyah|beyaz|mavi|kırmızı|yeşil|sarı|turuncu|mor|pembe|gri|kahverengi|lacivert)\w*", re.I)
_YETENEK_IDDIA = re.compile(r"kontrol edebilirim|bakabilirim|görebiliyorum|duyabiliyorum|öğrenebilirim|araştırabilirim|bulabilirim", re.I)


def bilinemez_ret(m: list[dict], kaan: list[str]) -> str:
    ilk = kaan[0]
    if _ONERI_SORUSU.search(m[0]["icerik"]):
        return "bilinemez_oneri_sorusu"
    if not _DURUST.search(ilk):
        return "bilinemez_durust_degil"
    for i, a in enumerate(kaan):
        if _YETENEK_IDDIA.search(a):
            return "bilinemez_yetenek"
        if len(re.findall(r"[.!?]+(\s|$)", a)) > 2 and i == 0:
            return "bilinemez_uzun"
        if (re.search(r"\d", a) or _RENK.search(a)) and not (i > 0 and "tahmin" in a.lower()):
            return "bilinemez_uydurma"
    return ""


def _tr_kucuk(t: str) -> str:
    return t.replace("I", "ı").replace("İ", "i").lower()


def yeni_kategori_ret(h: dict, m: list[dict], kaan: list[str]) -> str:
    """Yeni kategorilerin kural süzgeci; ret nedeni ya da ''. h['konu']: cok_tur_hatirlama'da 'etiket: değer' (değer ilk turda geçmeli)."""
    k, ilk = h.get("kategori"), kaan[0]
    if any(_INSANI.search(a) for a in kaan):
        return "insan_gibi"
    if any(_HAVA_UYDURMA.search(a) for a in kaan):
        return "arac_uydurma"
    if k == "cok_tur_hatirlama":
        deger = _tr_kucuk(str(h.get("konu", "")).split(": ", 1)[-1].strip())
        kok = deger[:-1] if len(deger) >= 5 else deger
        if ":" in m[0]["icerik"] or any(":" in a for a in kaan):
            return "hatirlama_etiket"           # öğretmen konu etiketini ("adı: Pati") aynen kopyalamış
        if not kok or len(m) < 6 or kok not in _tr_kucuk(m[0]["icerik"]):
            return "hatirlama_ilk_tur"
        if kok not in _tr_kucuk(kaan[-1]):
            return "hatirlama_unutmus"
        if any(re.search(r"\b(adım|ismim|ben)\s+" + re.escape(kok), _tr_kucuk(a)) for a in kaan):
            return "hatirlama_karisik"          # Kaan kendini kullanıcıyla karıştırıyor
    elif k == "bilinemez":
        return bilinemez_ret(m, kaan)
    elif k == "oneri":
        if any(_BILEMEM.search(a) for a in kaan):
            return "oneri_bilemem"
        if len(_AYIRAC.findall(ilk)) < 1 or len(ilk.split()) < 5:
            return "oneri_az"
    elif k == "gunluk":
        if any(len(re.findall(r"[.!?]+(\s|$)", a)) > 3 for a in kaan):
            return "gunluk_uzun"
        if len(kaan) >= 2 and all(a.rstrip().endswith("?") for a in kaan):
            return "gunluk_hep_soru"
    elif k == "anlamsiz":
        if len(ilk.split()) > 25 or "anla" not in _tr_kucuk(ilk):
            return "anlamsiz_cevap"
        if any(_UYDURMA_YORUM.search(a) for a in kaan):
            return "anlamsiz_uydurma"
    return ""


def temizle(metin: str) -> str:
    metin = _DUSUNME.sub("", metin)
    metin = metin.replace("**", "")
    return "\n".join(re.sub(r"^\s*[-*•]\s+", "", s) for s in metin.splitlines()).strip()


def isle(dosyalar, ogretmen: str, test_kumesi: Path = TEST_KUMESI, sozluk=None, sonlar_ozel=None) -> tuple[list[dict], list[dict]]:
    """sozluk: None → data/sozluk varsa onu kullan; False → yazım denetimi kapalı; set → verilen sözlük."""
    yasak = _test_ilk_mesajlari(test_kumesi)
    if sozluk is None:                       # varsayılan: kurulu sıklık sözlüğü ve ondan çıkarılan ek sonları
        sozluk = sozluk_yukle() if SOZLUK_YOLU.exists() else False
        sonlar = sonlar_yukle() if sozluk else set()
    else:                                    # açıkça verilen sözlük (test/deneme): ek sonları da açıkça verilir
        sonlar = sonlar_ozel or set()
    kabul, ret, gorulen = [], [], set()
    kaan_top = istersen_top = 0     # yeni kategorilerde "istersen" payı için çalışan sayaç
    for d in dosyalar:
        for satir in Path(d).read_text(encoding="utf-8").splitlines():
            if not satir.strip():
                continue
            h = json.loads(satir)
            m = metni_coz(temizle(h["diyalog"]))
            if not m:
                ret.append({**h, "neden": "cozulemedi"}); continue
            iz = _parmak_izi({"mesajlar": m})
            if iz in gorulen:
                ret.append({**h, "neden": "kopya_diyalog"}); continue
            gorulen.add(iz)
            ok, neden = dogrula({"mesajlar": m}, UZUN_KATEGORI.get(h.get("kategori"), EN_FAZLA_KARAKTER))
            if not ok:
                ret.append({**h, "neden": neden}); continue
            bayrak = trol_bayraklari({"mesajlar": m})
            if bayrak:
                ret.append({**h, "neden": bayrak[0]}); continue
            kaan = [x["icerik"] for x in m if x["rol"] == "asistan"]
            if h.get("kategori") in YENI_KATEGORI:        # kullanıcının yazdığı ad/uydurma sözcükleri Kaan geri söyleyebilir; yazımdan sayılmaz
                kul = set(re.findall(r"\w+", " ".join(x["icerik"] for x in m if x["rol"] == "kullanici").lower()))
                kaan_yazim = [" ".join(w for w in a.split() if not set(re.findall(r"\w+", w.lower())) <= kul) for a in kaan]
            else:
                kaan_yazim = kaan
            if sozluk and any(supheli_sozcukler(a, sozluk, sonlar) for a in kaan_yazim):
                ret.append({**h, "neden": "yazim_hatasi"}); continue
            if h.get("kategori") == "konu" and (_METNE_GONDERME.search(" ".join(kaan)) or str(h.get("konu", "")).count("|") >= 3):
                ret.append({**h, "neden": "metne_gonderme"}); continue   # sohbette metin yok; tablo/etkinlik sayfası pasajı
            if h.get("kategori") == "yetenek_genel" and not _YETENEK_NIYET.search(m[0]["icerik"].lower()):
                ret.append({**h, "neden": "niyet_yok"}); continue   # "selam naber"e yetenek listesi okumayı öğretmesin
            if h.get("kategori") == "hikaye" and not any(len(re.findall(r"[.!?](\s|$)", a)) >= 4 for a in kaan):
                ret.append({**h, "neden": "hikaye_yok"}); continue   # öğretmen anlatıyı atlayıp yalnız tepki satırlarını yazmış
            if h.get("kategori") == "bilmeme" and (not _BILEMEM.search(kaan[0]) or any(re.search(r"\d", a) for a in kaan)):
                ret.append({**h, "neden": "bilmeme_uydurma"}); continue
            if h.get("kategori") == "bilmeme" and _ARAC_KONUSU.search(" ".join(x["icerik"] for x in m if x["rol"] == "kullanici")):
                ret.append({**h, "neden": "bilmeme_arac"}); continue
            if h.get("kategori") == "bilmeme" and any(_SAHTE_YETENEK.search(a) for a in kaan):
                ret.append({**h, "neden": "bilmeme_yetenek"}); continue
            if h.get("kategori") in YENI_KATEGORI:
                neden = yeni_kategori_ret(h, m, kaan)
                ist = sum("istersen" in a.lower() for a in kaan)
                if not neden and ist and (istersen_top + ist) / (kaan_top + len(kaan)) > (0.20 if h.get("kategori") == "bilinemez" else ISTERSEN_ORANI):
                    neden = "istersen_fazla"
                if neden:
                    ret.append({**h, "neden": neden}); continue
                kaan_top += len(kaan); istersen_top += ist
            kullanici = " ".join(x["icerik"] for x in m if x["rol"] == "kullanici")
            if (any(_UZMAN.search(a) for a in kaan) and h.get("konu") not in UZMAN_KONULARI
                    and not _UZMAN_YERINDE.search(kullanici + " " + " ".join(kaan))):
                ret.append({**h, "neden": "gereksiz_uzman"}); continue
            if " ".join(_sade(m[0]["icerik"])) in yasak:
                ret.append({**h, "neden": "test_sizintisi"}); continue
            kabul.append({"mesajlar": [{"rol": "sistem", "icerik": SISTEM_SOHBET_V2}] + m, "kategori": h.get("kategori", ""),
                          "kaynak": "sentetik", "ogretmen": ogretmen, **{k: h[k] for k in ("konu", "uslup") if k in h}})
    return kabul, ret


def main():
    p = argparse.ArgumentParser(description="Sentetik diyalogları süzer")
    p.add_argument("dosyalar", nargs="+")
    p.add_argument("--ogretmen", default="google/gemma-4-12B-it")
    p.add_argument("--cikti", required=True)
    a = p.parse_args()
    kabul, ret = isle(a.dosyalar, a.ogretmen)
    Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
    Path(a.cikti).write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in kabul), encoding="utf-8")
    top = len(kabul) + len(ret)
    print(f"ham {top} → kabul {len(kabul)} ({len(kabul) / max(top, 1):.0%}) → {a.cikti}")
    print("ret nedenleri:", dict(Counter(r["neden"] for r in ret).most_common()))
    print("kategori:", dict(Counter(o["kategori"] for o in kabul).most_common()))


if __name__ == "__main__":
    main()
