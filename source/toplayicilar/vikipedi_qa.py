"""Vikipedi madde girişlerinden olgusal soru-cevap (sohbet ince ayar) verisi.

Her madde için: "X nedir?" / "X kimdir?" -> maddenin tanım cümlesi (ilk cümle; bazen ilk iki cümle).
Güvenlik/kalite:
  * Sağ olduğu anlaşılan kişilerin maddeleri ALINMAZ (yalnızca ölüm yılı belli kişiler "kimdir?" sorusuna girer).
  * İşaretleme artığı, Latin dışı alfabe, Türkçe olmayan cümleler elenir; liste/anlam ayrımı sayfaları atlanır.
  * Cevaplar kısa tutulur (motto: az sözle çok şey).
Çıktı: data/sohbet/vikipedi_soru.jsonl
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kalite import ISARET_ARTIGI, YABANCI_ALFABE, kelimeler, turkce_mi  # noqa: E402

KAYNAK = Path("/srv/apps/kaan/data/kaynak/vikipedi")
HEDEF = Path("/srv/apps/kaan/data/sohbet/vikipedi_soru.jsonl")
SISTEM = "Sen Kaan'sın. Türkçe, kısa, öz ve doğru cevap verirsin."
EN_FAZLA = 110_000        # toplam örnek sınırı
OZEL_PAY = 0.08           # az bilinen madde türlerinin (köy, bitki, böcek...) en fazla payı
EN_AZ_MADDE_UZUNLUGU = 2500   # kısa maddeler (bot üretimi, taslak) genelde az bilinen şeylerdir

SORU_NEDIR = ["{t} nedir?", "{t} nedir, kısaca anlatır mısın?", "{t} hakkında bilgi verir misin?", "{t} nedir? Kısaca açıkla."]
SORU_KIMDIR = ["{t} kimdir?", "{t} kimdir, kısaca anlatır mısın?", "{t} hakkında bilgi verir misin?", "{t} kimdir? Kısaca açıkla."]
ATLA_BASLIK = re.compile(r"(listesi|Listesi|anlam ayrımı|^\d+$|^Liste|:|,|\bYılı\b|\(\d{3,4}\))")
# Genel bilgi için az değerli, çok sayıda otomatik üretilmiş madde türleri
AZ_BILINEN = re.compile(r"(köyüdür|köydür|mahalledir|beldedir|mezrasıdır|cinsine|cinsidir|familyasına|türüdür|böcek|yengeç|kelebek|"
                        r"mantar|bitki türü|balık türü|ilçesine bağlı|ilinin|bucağına|nüfus|asteroit|gezegenimsi|krater)", re.I)
BOZUK_NOKTALAMA = re.compile(r"[,;:][A-Za-zÇĞİÖŞÜçğıöşü]")
CUMLE_BOL = re.compile(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ\"'])")
YIL = re.compile(r"\b(\d{3,4})\b")
PARANTEZ = re.compile(r"\s*\([^()]*\)")
KISALTMA_SONU = re.compile(r"(Dr|Prof|Doç|Yrd|St|Bkz|vb|vs|örn|No|Mah|Cad|Sok|Gen|Alb|Bnb|Müh|Av)\.$")


def giris_cumleleri(metin: str) -> list[str]:
    para = next((p.strip() for p in metin.split("\n") if len(p.strip()) > 40), "")
    cumleler, tampon = [], ""
    for parca in CUMLE_BOL.split(para):
        tampon = (tampon + " " + parca).strip() if tampon else parca
        if not KISALTMA_SONU.search(tampon.split()[-1] if tampon.split() else ""):
            cumleler.append(tampon)
            tampon = ""
    return cumleler[:3]


def kisi_durumu(ilk_cumle: str) -> str:
    """'kisi_olu' (ölüm yılı belli), 'kisi_sag' (yalnız doğum yılı) veya 'diger'."""
    m = re.match(r"^[^()]{1,90}\(([^)]{0,140})\)", ilk_cumle)
    if not m:
        return "diger"
    ic = m.group(1)
    yillar = YIL.findall(ic)
    if len(yillar) >= 2 or re.search(r"\bö\.|ölüm", ic):
        return "kisi_olu"
    if len(yillar) == 1 and re.search(r"\bd\.|doğ", ic):
        return "kisi_sag"
    return "diger"


def temizle(c: str) -> str:
    c = PARANTEZ.sub("", c)
    c = re.sub(r"\s+", " ", c).strip().replace(" ,", ",")
    return c


def sag_kisi_mi(baslik: str, ilk: str) -> bool:
    return kisi_durumu(ilk) == "kisi_sag"


def main():
    rnd = random.Random(2026)
    adaylar, n_toplam = [], 0
    for dosya in sorted(KAYNAK.glob("*.parquet")):
        tablo = pq.read_table(dosya, columns=["title", "text"])
        for baslik, metin in zip(tablo["title"].to_pylist(), tablo["text"].to_pylist()):
            n_toplam += 1
            if ATLA_BASLIK.search(baslik) or len(baslik) > 60 or len(baslik.split()) > 6:
                continue
            c = giris_cumleleri(metin)
            if not c:
                continue
            durum = kisi_durumu(c[0])
            if durum == "kisi_sag":
                continue                      # sağ kişiler alınmaz
            ham = [x for x in c if not ISARET_ARTIGI.search(x)]
            if not ham:
                continue
            ilk = temizle(ham[0])
            if not (45 <= len(ilk) <= 330) or len(kelimeler(ilk)) < 7 or YABANCI_ALFABE.search(ilk):
                continue
            if not turkce_mi(ilk, en_az_puan=0.02):
                continue
            # tanım cümlesi başlıkla ilgili olmalı (başlığın ilk kelimesi cümlede geçmeli)
            ilk_kelime = baslik.split()[0].lower()
            if ilk_kelime not in ilk.lower():
                continue
            cevap = ilk
            if len(ham) > 1 and rnd.random() < 0.3:
                ikinci = temizle(ham[1])
                if 40 <= len(ikinci) <= 220 and not YABANCI_ALFABE.search(ikinci) and len(cevap) + len(ikinci) < 420 \
                        and turkce_mi(ikinci, en_az_puan=0.02):
                    cevap = cevap + " " + ikinci
            if BOZUK_NOKTALAMA.search(cevap) or len(metin) < EN_AZ_MADDE_UZUNLUGU:
                continue
            adaylar.append((baslik, cevap, durum == "kisi_olu", len(metin), bool(AZ_BILINEN.search(cevap))))
        print(f"{dosya.name}: {n_toplam} madde tarandı, {len(adaylar)} aday", flush=True)
    # Önem göstergesi: madde uzunluğu. Genel bilgi maddeleri uzunluğa göre seçilir; az bilinen türler küçük bir payla eklenir.
    genel = sorted((a for a in adaylar if not a[4]), key=lambda a: -a[3])
    ozel = [a for a in adaylar if a[4]]
    rnd.shuffle(ozel)
    n_ozel = int(EN_FAZLA * OZEL_PAY)
    secilen = genel[: EN_FAZLA - n_ozel] + ozel[:n_ozel]
    print(f"genel aday {len(genel)}, az bilinen aday {len(ozel)} -> seçilen {len(secilen)} (az bilinen {min(n_ozel, len(ozel))})", flush=True)
    rnd.shuffle(secilen)
    adaylar = [(b, c, k) for b, c, k, _, _ in secilen]
    HEDEF.parent.mkdir(parents=True, exist_ok=True)
    with open(HEDEF, "w", encoding="utf-8") as f:
        for baslik, cevap, kisi in adaylar:
            soru = rnd.choice(SORU_KIMDIR if kisi else SORU_NEDIR).format(t=baslik)
            f.write(json.dumps({"mesajlar": [
                {"rol": "sistem", "icerik": SISTEM},
                {"rol": "kullanici", "icerik": soru},
                {"rol": "asistan", "icerik": cevap}]}, ensure_ascii=False) + "\n")
    print(f"yazıldı: {len(adaylar)} örnek -> {HEDEF}")


if __name__ == "__main__":
    main()
