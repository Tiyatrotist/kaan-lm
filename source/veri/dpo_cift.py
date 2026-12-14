"""DPO çiftleri (data/dpo/egitim.jsonl, dogrulama.jsonl). Laptop GPU'sunda koşar (SFT-3'ten örnekleme gerekir).

Yalnızca mevcut veri ve SFT-3'ün kendi üretimi kullanılır; bu dosya hiçbir eğitim metni YAZMAZ.
  bilmeme: bağlam = bilmeme sohbeti (son asistan turu hariç), seçilen = oradaki ret cevabı, reddedilen = SFT-3'ün KENDİ
           cevabı (sıcaklık 0.7, konuşma testiyle aynı ayarlar). SFT-3'ün kendisi de ret verdiyse çift atılır.
  capa:    bağlam = SFT-3 karışımından (kaan-sohbet-v7/sohbet5_temiz, diyalog) normal sohbet, seçilen = gerçek cevap,
           reddedilen = bilmeme dosyalarından rastgele bir ret cevabı ("normal sohbette ret verme").
Kullanım (kök = ~/kaan/repo):  python -I source/veri/dpo_cift.py --temel workspaces/temel/en_iyi.pt
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

SELAM = re.compile(r"^\W*(selam|slm|merhaba|mrb|naber|nbr|günaydın|iyi (akşamlar|günler|geceler)|hey+|ya+ kaan|kaan)\b", re.I)
RET = re.compile(r"bilmem|bilemem|bilmiyorum|bilemiyorum|emin değilim|bilgim yok|söyleyemem|yardımcı olamam|"
                 r"göremiyorum|göremediğim|erişemiyorum|erişimim yok|tanımıyorum|bilgi veremem|bilgi sahibi değilim", re.I)
BILMEME_DOSYALARI = ["workspaces/kaan-sohbet-se4/bilmeme_selamsiz.jsonl", "workspaces/kaan-sohbet-se2/bilmeme.jsonl"]
CAPA_DOSYASI = "workspaces/kaan-sohbet-v7/sohbet5_temiz.jsonl"
CAPA_KOTA = {"selamlasma": 160, "kimlik": 200, "vedalasma": 100, "tekrar_eden": 70, "anlamsiz": 60,
             "cok_tur": 100, "duygu": 100, "gunluk": 110}          # toplam 900
CAPA_KOTA_V2 = {"selamlasma": 90, "kimlik": 110, "vedalasma": 50, "duygu": 100}   # DPO-2: ret sızan kategoriler, 350
CAPA_KOTA_V3 = {k: 78 for k in ("selamlasma", "kimlik", "vedalasma", "cok_tur", "tekrar_eden", "gunluk", "anlamsiz", "duygu", "espri")}   # DPO-3: 702
EN_FAZLA_ADAY, EN_FAZLA_KARAKTER = 1300, 1500


def satirlar(yol):
    return [json.loads(s) for s in open(yol, encoding="utf-8") if s.strip()]


def bilmeme_adaylari(kok: Path, rnd: random.Random, dislanan: set[str] = frozenset()) -> list[dict]:
    """se4 (selamsız) tümü + se2'den selamla başlamayan, kullanıcı mesajı yeni olanlar."""
    gorulen, adaylar = set(), []
    for dosya in BILMEME_DOSYALARI:
        for h in satirlar(kok / dosya):
            m = h["mesajlar"]
            if m[-1]["rol"] != "asistan" or SELAM.search(m[1]["icerik"]) or m[1]["icerik"] in gorulen or m[1]["icerik"] in dislanan:
                continue
            if sum(len(x["icerik"]) for x in m) > EN_FAZLA_KARAKTER:
                continue
            gorulen.add(m[1]["icerik"])
            adaylar.append(h)
    rnd.shuffle(adaylar)
    return adaylar[:EN_FAZLA_ADAY]


def cevap_uret(model, tok, mesajlar: list[dict]) -> str:
    """SFT cevabı, konuşma testiyle aynı ayarlar (sıcaklık 0.7, top-k 50, top-p 0.95, tekrar cezası 1.15)."""
    from cekirdek.ince_ayar import SON_TOKENI, sohbet_istemi
    from cekirdek.uretim import uret

    ids = sohbet_istemi(tok, mesajlar)
    return tok.coz(uret(model, ids, 120, 0.7, 50, 0.95, dur_tokenlari={tok.token_kimligi(SON_TOKENI)}, tekrar_cezasi=1.15)).strip()


def uret_reddedilen(adaylar, a, kok: Path) -> list[list[str]]:
    """İstem başına a.ornek SFT-3 cevabı; yarıda kalırsa önbellekten devam eder."""
    import torch
    from cekirdek.egitim import checkpoint_yukle
    from cekirdek.tokenizer import Tokenizer

    onbellek = kok / a.cikti / "uretim.jsonl"
    onbellek.parent.mkdir(parents=True, exist_ok=True)
    yapilan = [json.loads(s)["cevaplar"] for s in open(onbellek, encoding="utf-8")] if onbellek.exists() else []
    model, _ = checkpoint_yukle(kok / a.temel, "cuda")
    tok = Tokenizer(kok / "data/tokenizer_v2/tokenizer.model")
    torch.manual_seed(1337 + len(yapilan))
    with open(onbellek, "a", encoding="utf-8") as f:
        for i in range(len(yapilan), len(adaylar)):
            cevaplar = [cevap_uret(model, tok, adaylar[i]["mesajlar"][:-1]) for _ in range(a.ornek)]
            yapilan.append(cevaplar)
            f.write(json.dumps({"cevaplar": cevaplar}, ensure_ascii=False) + "\n")
            f.flush()
            if i % 50 == 0:
                print(f"uretim {i}/{len(adaylar)}", flush=True)
    return yapilan


def capa_ciftleri(kok: Path, retler: list[str], rnd: random.Random, kotalar: dict, dislanan: set[str] = frozenset()) -> list[dict]:
    havuz: dict[str, list[dict]] = {k: [] for k in kotalar}
    for h in satirlar(kok / CAPA_DOSYASI):
        if h.get("kategori") in kotalar and h.get("kaynak") == "sentetik" and "_kaynak" in h and h["mesajlar"][1]["icerik"] not in dislanan:
            havuz[h["kategori"]].append(h)
    ciftler = []
    for kat, kota in kotalar.items():
        rnd.shuffle(havuz[kat])
        alinan = 0
        for h in havuz[kat]:
            m = h["mesajlar"]
            tur_idx = [i for i, x in enumerate(m) if x["rol"] == "asistan"]
            i = rnd.choice(tur_idx[1:] if kat == "cok_tur" and len(tur_idx) > 1 else tur_idx)   # çok tur: sonraki turlar
            if RET.search(m[i]["icerik"]) or sum(len(x["icerik"]) for x in m[: i + 1]) > EN_FAZLA_KARAKTER:
                continue
            ciftler.append({"mesajlar": m[:i], "secilen": m[i]["icerik"], "reddedilen": rnd.choice(retler), "tur": "capa"})
            alinan += 1
            if alinan == kota:
                break
    return ciftler


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kok", default=str(Path(__file__).resolve().parents[2]))
    p.add_argument("--temel", required=True)
    p.add_argument("--cikti", default="data/dpo")
    p.add_argument("--ornek", type=int, default=1, help="istem başına SFT-3 cevabı; >1 ise ret içermeyen EN UZUN olan reddedilen olur")
    p.add_argument("--kota", choices=["1", "2", "3"], default="1", help="2: yalnız selamlaşma/kimlik/vedalaşma/duygu, 350 çapa; 3: dokuz kategori, 702 çapa")
    p.add_argument("--dislanan", help="ölçüm istemleri (ret_olc.py'nin yazdığı jsonl); bu kullanıcı mesajları eğitime girmez")
    a = p.parse_args()
    kok, rnd = Path(a.kok), random.Random(1337)
    dislanan = {m["icerik"] for x in satirlar(kok / a.dislanan) for m in x["mesajlar"] if m["rol"] == "kullanici"} if a.dislanan else set()
    adaylar = bilmeme_adaylari(kok, rnd, dislanan)
    print(f"bilmeme aday: {len(adaylar)}", flush=True)
    uretilen = uret_reddedilen(adaylar, a, kok)
    bilmeme = []
    for h, cevaplar in zip(adaylar, uretilen):
        duz = [c for c in cevaplar if c and not RET.search(c)]
        if duz:
            bilmeme.append({"mesajlar": h["mesajlar"][:-1], "secilen": h["mesajlar"][-1]["icerik"], "reddedilen": max(duz, key=len), "tur": "bilmeme"})
    print(f"bilmeme çifti: {len(bilmeme)} (SFT-3'ün tüm örnekleri ret verip atılan: {len(adaylar) - len(bilmeme)})")
    retler = [h["mesajlar"][-1]["icerik"] for h in adaylar if RET.search(h["mesajlar"][-1]["icerik"])]  # açık ret kalıbı
    capa = capa_ciftleri(kok, retler, rnd, {"1": CAPA_KOTA, "2": CAPA_KOTA_V2, "3": CAPA_KOTA_V3}[a.kota], dislanan)
    print(f"çapa çifti: {len(capa)}")
    egitim, dogrulama = [], []
    for grup in (bilmeme, capa):                    # her türden %5 doğrulama
        rnd.shuffle(grup)
        n = max(1, round(len(grup) * 0.05))
        dogrulama += grup[:n]
        egitim += grup[n:]
    for ad, liste in (("egitim", egitim), ("dogrulama", dogrulama)):
        with open(kok / a.cikti / f"{ad}.jsonl", "w", encoding="utf-8") as f:
            for c in liste:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"yazıldı: {len(egitim)} eğitim, {len(dogrulama)} doğrulama")


if __name__ == "__main__":
    main()
