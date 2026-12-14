#!/usr/bin/env python3
"""Kaan komut satırı aracı — tüm adımlar tek yerden.

Sıra (her biri bir ders dosyasına karşılık gelir):
  1. tokenizer-egit   data/ham          -> data/tokenizer/tokenizer.model     (ders 01)
  2. tokenizer-incele "bir metin"       -> metnin nasıl bölündüğünü göster    (ders 01)
  3. veri-hazirla     data/ham          -> data/islenmis/*.bin                (ders 02)
  4. bilgi            modelin boyutunu/parametre sayısını göster              (ders 03)
  5. egit             *.bin             -> workspaces/<deney>/en_iyi.pt       (ders 04)
  6. degerlendir      checkpoint'in doğrulama kaybı ve perplexity'si          (ders 04)
  7. uret             checkpoint + başlangıç metni -> devamı                  (ders 05)
  8. ince-ayar        data/sohbet/*.jsonl + temel model -> sohbet modeli      (ders 06)
  9. sohbet           ince ayarlı modelle etkileşimli konuşma                 (ders 06)

Kullanım:  ./kaan.sh <komut> --help
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
from pathlib import Path

VARSAYILAN_AYAR = os.environ.get("KAAN_AYAR", str(Path(__file__).resolve().parent.parent / "config/kaan-mini.yaml"))


def _gunlukcu(ayarlar, komut: str):
    """Hem ekrana hem logs/<deney>-<komut>.log dosyasına yazan fonksiyon döndürür."""
    klasor = ayarlar.kok / "logs"
    klasor.mkdir(parents=True, exist_ok=True)
    dosya = open(klasor / f"{ayarlar.egitim.deney_adi}-{komut}.log", "a", encoding="utf-8")

    def gunluk(mesaj: str):
        satir = f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {mesaj}"
        print(satir, flush=True)
        dosya.write(satir + "\n")
        dosya.flush()

    return gunluk


def k_tokenizer_egit(a, ayarlar):
    from cekirdek.tokenizer import tokenizer_egit
    from cekirdek.veri import temiz_belgeler

    hedef = ayarlar.yol(ayarlar.veri.tokenizer_klasor)
    yol = tokenizer_egit(
        temiz_belgeler(ayarlar.yol(ayarlar.veri.ham_klasor)), hedef,
        sozluk_boyutu=ayarlar.model.sozluk_boyutu, en_fazla_cumle=a.en_fazla_cumle,
        tohum=ayarlar.egitim.tohum,
    )
    print(f"Tokenizer kaydedildi: {yol}")


def k_tokenizer_incele(a, ayarlar):
    from cekirdek.metin import normalize_et
    from cekirdek.tokenizer import Tokenizer

    tok = Tokenizer(ayarlar.yol(ayarlar.veri.tokenizer_klasor))
    metin = normalize_et(a.metin)
    parcalar = tok.parcalar(metin)
    print(f"sözlük boyutu : {tok.sozluk_boyutu}")
    print(f"kelime sayısı : {len(metin.split())}")
    print(f"token sayısı  : {len(parcalar)}  (kelime başına {len(parcalar) / max(1, len(metin.split())):.2f})")
    print("parçalar      : " + " | ".join(parcalar))


def k_veri_hazirla(a, ayarlar):
    from cekirdek.tokenizer import Tokenizer
    from cekirdek.veri import veri_hazirla

    tok = Tokenizer(ayarlar.yol(ayarlar.veri.tokenizer_klasor))
    sayac = veri_hazirla(ayarlar.yol(ayarlar.veri.ham_klasor), ayarlar.yol(ayarlar.veri.islenmis_klasor),
                         tok, ayarlar.veri.dogrulama_orani)
    print(json.dumps(sayac, ensure_ascii=False, indent=2))


def k_bilgi(a, ayarlar):
    from cekirdek.model import GPT

    m = GPT(ayarlar.model)
    n = m.parametre_sayisi()
    e = ayarlar.egitim
    adim_basina = e.toplu_boyut * e.birikim_adimi * ayarlar.model.baglam_uzunlugu
    print(f"model         : {ayarlar.model_adi} ({a.ayar})")
    print(f"parametre     : {n / 1e6:.2f} M  (float32 ile ~{n * 4 / 1e6:.0f} MB)")
    print(f"adım başı token: {adim_basina:,}  | toplam: {adim_basina * e.en_fazla_adim / 1e6:.1f} M token")
    print(f"Chinchilla kuralı (~20 token/parametre) için ideal veri: {20 * n / 1e6:.0f} M token")


def k_egit(a, ayarlar):
    from cekirdek.egitim import on_egitim

    bilgi = ayarlar.yol(ayarlar.veri.islenmis_klasor) / "bilgi.json"
    if bilgi.exists():
        tok_boyut = json.loads(bilgi.read_text())["sozluk_boyutu"]
        if tok_boyut > ayarlar.model.sozluk_boyutu:
            sys.exit(f"Tokenizer sözlüğü ({tok_boyut}) model sözlüğünden ({ayarlar.model.sozluk_boyutu}) büyük!")
    on_egitim(ayarlar, devam=not a.sifirdan, gunluk=_gunlukcu(ayarlar, "egit"))


def k_degerlendir(a, ayarlar):
    from cekirdek.degerlendirme import kayip_tahmin
    from cekirdek.egitim import checkpoint_yukle, cihaz_sec
    from cekirdek.veri import TokenVerisi

    cihaz = cihaz_sec(ayarlar.egitim.cihaz)
    model, ckpt = checkpoint_yukle(a.checkpoint, cihaz)
    veri = TokenVerisi(ayarlar.yol(ayarlar.veri.islenmis_klasor) / "dogrulama.bin", model.ayarlar.baglam_uzunlugu)
    kayip = kayip_tahmin(model, lambda: veri.toplu_al(ayarlar.egitim.toplu_boyut, cihaz), a.adim)
    print(f"checkpoint adımı: {ckpt['adim']} | doğrulama kaybı: {kayip:.4f} | perplexity: {math.exp(min(kayip, 20)):.2f}")


def k_uret(a, ayarlar):
    from cekirdek.egitim import checkpoint_yukle, cihaz_sec
    from cekirdek.metin import normalize_et
    from cekirdek.tokenizer import Tokenizer
    from cekirdek.uretim import uret

    model, _ = checkpoint_yukle(a.checkpoint, cihaz_sec(ayarlar.egitim.cihaz))
    tok = Tokenizer(ayarlar.yol(ayarlar.veri.tokenizer_klasor))
    ids = tok.kodla(normalize_et(a.metin), bos=True)
    for i in range(a.ornek):
        yeni = uret(model, ids, a.uzunluk, a.sicaklik, a.top_k, a.top_p, tekrar_cezasi=a.tekrar_cezasi)
        # Tüm diziyi birlikte çöz: yalnızca yeni parçaları çözersek baştaki '▁' (boşluk) kaybolur.
        print(f"--- örnek {i + 1} ---\n{tok.coz(ids[1:] + yeni)}\n")


def k_ince_ayar(a, ayarlar):
    from cekirdek.ince_ayar import ince_ayar

    ince_ayar(ayarlar, a.temel, gunluk=_gunlukcu(ayarlar, "ince-ayar"))


def k_dpo(a, ayarlar):
    from cekirdek.dpo import dpo

    dpo(ayarlar, a.temel, gunluk=_gunlukcu(ayarlar, "dpo"))


def k_sohbet(a, ayarlar):
    from cekirdek.egitim import checkpoint_yukle, cihaz_sec
    from cekirdek.ince_ayar import SON_TOKENI, sohbet_istemi
    from cekirdek.tokenizer import EOS_ID, Tokenizer
    from cekirdek.uretim import uret

    model, _ = checkpoint_yukle(a.checkpoint, cihaz_sec(ayarlar.egitim.cihaz))
    tok = Tokenizer(ayarlar.yol(ayarlar.veri.tokenizer_klasor))
    dur = {EOS_ID, tok.token_kimligi(SON_TOKENI)}
    mesajlar = [{"rol": "sistem", "icerik": a.sistem}] if a.sistem else []
    print("Sohbet başladı. Çıkmak için 'çık' yazın.\n")
    while True:
        try:
            soru = input("Siz  : ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if soru.lower() in {"çık", "cik", "q", "exit"}:
            break
        mesajlar.append({"rol": "kullanici", "icerik": soru})
        cevap = tok.coz(uret(model, sohbet_istemi(tok, mesajlar), a.uzunluk, a.sicaklik, a.top_k, a.top_p, dur, a.tekrar_cezasi))
        print(f"{ayarlar.model_adi.capitalize():5}: {cevap.strip()}\n")
        mesajlar.append({"rol": "asistan", "icerik": cevap})


def ayristirici() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Kaan — Türkçe dil modeli araçları", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("--ayar", default=VARSAYILAN_AYAR, help=f"YAML ayar dosyası (varsayılan: {VARSAYILAN_AYAR})")
    alt = p.add_subparsers(dest="komut", required=True, metavar="komut")

    s = alt.add_parser("tokenizer-egit", help="data/ham'dan Türkçe tokenizer eğit")
    s.add_argument("--en-fazla-cumle", type=int, default=2_000_000, help="RAM için örneklenecek en fazla satır")
    s.set_defaults(f=k_tokenizer_egit)

    s = alt.add_parser("tokenizer-incele", help="bir metnin nasıl parçalandığını göster")
    s.add_argument("metin")
    s.set_defaults(f=k_tokenizer_incele)

    s = alt.add_parser("veri-hazirla", help="ham metni tokenize edip .bin dosyalarına yaz")
    s.set_defaults(f=k_veri_hazirla)

    s = alt.add_parser("bilgi", help="model boyutu ve veri ihtiyacı özeti")
    s.set_defaults(f=k_bilgi)

    s = alt.add_parser("egit", help="ön eğitim (varsa son.pt'den devam eder)")
    s.add_argument("--sifirdan", action="store_true", help="son.pt olsa bile baştan başla")
    s.set_defaults(f=k_egit)

    s = alt.add_parser("degerlendir", help="checkpoint'in doğrulama kaybı/perplexity'si")
    s.add_argument("checkpoint")
    s.add_argument("--adim", type=int, default=50)
    s.set_defaults(f=k_degerlendir)

    for ad, yardim, fonk in (("uret", "başlangıç metninin devamını üret", k_uret),
                             ("sohbet", "ince ayarlı modelle konuş", k_sohbet)):
        s = alt.add_parser(ad, help=yardim)
        s.add_argument("checkpoint")
        if ad == "uret":
            s.add_argument("metin")
            s.add_argument("--ornek", type=int, default=1)
        else:
            s.add_argument("--sistem", default="", help="sistem mesajı (kişilik tanımı)")
        s.add_argument("--uzunluk", type=int, default=150)
        s.add_argument("--sicaklik", type=float, default=0.8)
        s.add_argument("--top-k", type=int, default=50)
        s.add_argument("--top-p", type=float, default=0.95)
        s.add_argument("--tekrar-cezasi", type=float, default=1.15, help="tekrarı azaltır (1.0=kapalı)")
        s.set_defaults(f=fonk)

    s = alt.add_parser("ince-ayar", help="sohbet verisiyle ince ayar (SFT)")
    s.add_argument("--temel", required=True, help="ön eğitilmiş checkpoint (ör. workspaces/kaan-mini/en_iyi.pt)")
    s.set_defaults(f=k_ince_ayar)

    s = alt.add_parser("dpo", help="tercih çiftleriyle DPO (referans önbelleği + eğitim)")
    s.add_argument("--temel", required=True, help="başlangıç = referans model (SFT checkpoint'i)")
    s.set_defaults(f=k_dpo)
    return p


def main(argv=None):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    a = ayristirici().parse_args(argv)
    from cekirdek.ayarlar import ayarlari_yukle

    ayarlar = ayarlari_yukle(a.ayar)
    # Göreli checkpoint yollarını uygulama köküne göre çöz (ör. workspaces/kaan-mini/en_iyi.pt)
    for alan in ("checkpoint", "temel"):
        if getattr(a, alan, None):
            setattr(a, alan, str(ayarlar.yol(getattr(a, alan))))
    a.f(a, ayarlar)


if __name__ == "__main__":
    main()
