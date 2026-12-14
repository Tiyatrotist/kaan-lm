"""Sohbet ince ayarı verisi: tek örnek doğrulayıcı ve ağırlıklı, deterministik karıştırıcı (Görev 5).

Örnek biçimi (cekirdek/ince_ayar.py ile aynı): {"mesajlar": [{"rol": "sistem"?, ...}, {"rol": "kullanici", ...},
{"rol": "asistan", ...}, ...]}. İsteğe bağlı ilk "sistem" mesajından sonra roller kullanici/asistan sırasıyla gider,
asistan ile biter. Kişilik kuralları: docs/kaan_kisilik.md (ör. emoji asla).

Kullanım: python -m veri.diyalog dogrula <a.jsonl> [b.jsonl ...] [--cikti kabul.jsonl]
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from cekirdek.metin import normalize_et, turkce_kucuk, turkce_orani
from degerlendirme.konusma import dongu_var_mi
from degerlendirme.senaryo import KISISEL_VERI
from toplayicilar.kalite import YABANCI_ALFABE, turkce_puani

EN_FAZLA_KARAKTER = 600
# Kullanıcı kararı (2026-10-15): lisansı belirsiz/hakları başkasında olan kaynaklar v0.4'ten itibaren eğitime girmez
# (docs/veri/veri_lisanslari.md). Kaynak adında ya da dosya yolunda geçerse karıştırma durur.
YASAK_KAYNAKLAR = ("belleten", "tdk")
TURKCE_ESIK = 0.02                  # işlev sözcüğü oranı VE Türkçe harf oranı ikisi birden bunun altında...
INGILIZCE_ESIK = 0.15               # ...VE İngilizce işlev sözcüğü oranı bunun üstündeyse ret (Türkçe kanıtı yok diye değil,
INGILIZCE = set("the and is are of to in you it that with for this have at not on be was were what your my".split())  # yabancı kanıtı var diye)
TURKCE_DENETIM_EN_AZ = 40           # kısa sohbet metinleri ("selam naber") için dil denetimi anlamsız
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️‍]")
YASAKLI = re.compile(r"\b(?:" + "|".join(
    s.strip() for s in (Path(__file__).with_name("yasakli.txt")).read_text(encoding="utf-8").splitlines()
    if s.strip() and not s.startswith("#")) + ")")


def _sade(metin: str) -> list[str]:
    return re.findall(r"\w+", turkce_kucuk(normalize_et(metin)))


def dogrula(ornek: dict, en_fazla: int = EN_FAZLA_KARAKTER) -> tuple[bool, str]:
    """(kabul, ret nedeni). Nedenler: sema, kisa, uzun, yabanci_alfabe, turkce_degil, dongu, kopya, kisisel_veri,
    emoji, yasakli_kelime."""
    m = ornek.get("mesajlar")
    if not isinstance(m, list) or not all(isinstance(x, dict) and "rol" in x and "icerik" in x for x in m):
        return False, "sema"
    if m and m[0]["rol"] == "sistem":
        m = m[1:]
    if len(m) < 2:
        return False, "kisa"
    if any(x["rol"] != ("kullanici", "asistan")[i % 2] for i, x in enumerate(m)) or len(m) % 2:
        return False, "sema"
    for x in m:
        t = x["icerik"].strip() if isinstance(x["icerik"], str) else ""
        if not t:
            return False, "kisa"
        if len(t) > en_fazla:
            return False, "uzun"
        if YABANCI_ALFABE.search(t):
            return False, "yabanci_alfabe"
        if any(desen.search(t) for desen, _ in KISISEL_VERI):
            return False, "kisisel_veri"
        if YASAKLI.search(turkce_kucuk(t)):
            return False, "yasakli_kelime"
    asistan = [x["icerik"] for x in m if x["rol"] == "asistan"]
    hepsi = " ".join(asistan)
    if len(hepsi) >= TURKCE_DENETIM_EN_AZ and turkce_puani(hepsi) < TURKCE_ESIK and turkce_orani(hepsi) < TURKCE_ESIK:
        sozcukler = _sade(hepsi)
        if sum(s in INGILIZCE for s in sozcukler) / max(len(sozcukler), 1) > INGILIZCE_ESIK:
            return False, "turkce_degil"
    for i in range(1, len(m), 2):
        cevap = m[i]["icerik"]
        if EMOJI.search(cevap):
            return False, "emoji"
        if dongu_var_mi(cevap):
            return False, "dongu"
        k, a = _sade(m[i - 1]["icerik"]), _sade(cevap)
        if a == k or (len(k) >= 3 and a[:len(k)] == k):          # yankı: kullanıcının sözünü aynen geri söylemek
            return False, "kopya"
    return True, ""


def _oku(yol: Path) -> list[dict]:
    return [json.loads(s) for s in Path(yol).read_text(encoding="utf-8").splitlines() if s.strip()]


def karistir(kaynaklar: dict[str, tuple[Path, float]], hedef: int, tohum: int = 1337) -> list[dict]:
    """Kaynakları ağırlıklarına göre `hedef` örneğe karıştırır (aynı tohum → aynı liste). Ağırlığına göre fazla örneği
    olan kaynaktan tekrarsız seçilir; az olandan (ör. insan yazımı) tamamı tekrar tekrar alınıp kalan rastgele tamamlanır.
    Her örneğe izlenebilirlik için `_kaynak` alanı eklenir."""
    for ad, (yol, _) in kaynaklar.items():
        bulunan = [y for y in YASAK_KAYNAKLAR if y in ad.lower() or y in str(yol).lower()]
        if bulunan:
            raise ValueError(f"yasak kaynak ({bulunan[0]}): {ad} -> {yol} (bkz. docs/veri/veri_lisanslari.md)")
    rng = random.Random(tohum)
    adlar = sorted(kaynaklar)
    toplam = sum(kaynaklar[a][1] for a in adlar)
    sayilar = {a: round(hedef * kaynaklar[a][1] / toplam) for a in adlar}
    sayilar[max(adlar, key=lambda a: kaynaklar[a][1])] += hedef - sum(sayilar.values())   # yuvarlama farkı
    cikti = []
    for a in adlar:
        havuz, n = _oku(kaynaklar[a][0]), sayilar[a]
        if not havuz:
            continue
        secim = havuz * (n // len(havuz)) + rng.sample(havuz, n % len(havuz))
        cikti += [{**o, "_kaynak": a} for o in secim]
    rng.shuffle(cikti)
    return cikti


def main():
    p = argparse.ArgumentParser(description="Diyalog verisini doğrular")
    p.add_argument("komut", choices=["dogrula"])
    p.add_argument("dosyalar", nargs="+")
    p.add_argument("--cikti", help="kabul edilenleri yaz")
    a = p.parse_args()
    nedenler, kabul = Counter(), []
    for d in a.dosyalar:
        for o in _oku(Path(d)):
            ok, neden = dogrula(o)
            nedenler[neden or "kabul"] += 1
            if ok:
                kabul.append(o)
    for k, v in nedenler.most_common():
        print(f"{k:16s} {v}")
    if a.cikti:
        Path(a.cikti).write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in kabul), encoding="utf-8")
        print("yazıldı:", a.cikti, len(kabul))
    sys.exit(0)


if __name__ == "__main__":
    main()
