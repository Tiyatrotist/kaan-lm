#!/usr/bin/env python3
"""Kaggle arka ucu: eğitim işini gönder, izle, çıktısını indir, kotayı sor.

Kimlik bilgileri /srv/secrets/kaan/.env'den, bulut/kaggle.sh sarmalayıcısıyla okunur (komut satırında görünmez).

  kaggle_is.py kota
  kaggle_is.py gonder --slug kaan-egitim-test --ayar config/kaan-kucuk.yaml --dakika 12 [--onceki kaan-egitim]
  kaggle_is.py durum  --slug kaan-egitim-test
  kaggle_is.py indir  --slug kaan-egitim-test --hedef workspaces/kaan-kucuk-test

Not: Sürüm numarası/slug Kaggle'da küçük harf ve tire ile olmalı. Veri kümesi: buradere/kaan-veri-v3 (tokenizer v2 içinde).
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path

import yaml

APP = Path("/srv/apps/kaan")
SARMALAYICI = str(APP / "source/bulut/kaggle.sh")
KULLANICI = "buradere"
GIZLI = Path("/srv/secrets/kaan")   # ek hesaplar: .env.kaggle2, .env.kaggle3, .env.kaggle4 (KAGGLE_USERNAME + KAGGLE_API_TOKEN)


def hesap_sec(no: int):
    """--hesap N (2–4): ek Kaggle hesapları (kullanıcının yazılı izniyle). Kullanıcı adı .env.kaggleN'den okunur; anahtar kaggle.sh'de."""
    global KULLANICI
    import os
    os.environ["KAAN_KAGGLE_HESAP"] = str(no)
    KULLANICI = "buradere"   # yönetici hesaplar arasında döner: 1'e dönünce önceki hesabın adı kalmasın
    if no > 1:
        dosya = GIZLI / f".env.kaggle{no}"
        ad = next((s.split("=", 1)[1].strip() for s in dosya.read_text().splitlines() if s.startswith("KAGGLE_USERNAME=")), "") if dosya.exists() else ""
        if not ad:
            sys.exit(f"Hesap {no} tanımsız: {dosya} içine KAGGLE_USERNAME ve KAGGLE_API_TOKEN yazılmalı.")
        KULLANICI = ad
VERI = os.environ.get("KAAN_VERI", "buradere/kaan-veri-v3")   # hesap 1'in; hesap 2–4 sitede ortak eklenerek görür
# KAAN_VERI="{kullanici}/kaan-tavlama-v1": her hesabın kendi kopyası (tavlama; paylaşım site işi olduğundan 4 hesaba ayrı yüklendi)


def kaggle(*arg, kontrol=True) -> subprocess.CompletedProcess:
    return subprocess.run([SARMALAYICI, *arg], capture_output=True, text=True, check=kontrol)


def kota() -> dict:
    cikti = kaggle("quota", "--format", "json").stdout
    return json.loads(cikti[cikti.index("["):]) if "[" in cikti else {}


def kod_paketi() -> str:
    tampon = io.BytesIO()
    with tarfile.open(fileobj=tampon, mode="w:gz") as t:
        for yol in sorted((APP / "source/cekirdek").glob("*.py")):
            t.add(yol, arcname=f"cekirdek/{yol.name}")
        t.add(APP / "source/kaan_cli.py", arcname="kaan_cli.py")
    return base64.b64encode(tampon.getvalue()).decode()


def gonder(a):
    ayar = yaml.safe_load(open(APP / a.ayar, encoding="utf-8"))
    e = ayar.setdefault("egitim", {})
    deney = a.deney or e.get("deney_adi", "kaan-kucuk")
    e["deney_adi"] = deney
    e["en_fazla_dakika"] = a.dakika
    if a.adim:
        e["en_fazla_adim"] = a.adim
    for k, v in (a.ayarla or []):
        e[k] = yaml.safe_load(v)
    ayar.setdefault("veri", {}).update(islenmis_klasor="data/islenmis", tokenizer_klasor="data/tokenizer")   # şablon veriyi buraya bağlar
    sablon = (APP / "source/bulut/kaggle_kos_sablon.py").read_text(encoding="utf-8")
    betik = (sablon.replace("__KOD_B64__", kod_paketi()).replace("__DENEY__", deney).replace("__MOD__", a.mod).replace("__TEMEL_AD__", a.temel_ad)
             .replace("__AYAR__", yaml.safe_dump(ayar, allow_unicode=True)))
    klasor = APP / "tmp" / f"kaggle_is_{a.slug}"
    klasor.mkdir(parents=True, exist_ok=True)
    (klasor / "kos.py").write_text(betik, encoding="utf-8")
    meta = {"id": f"{KULLANICI}/{a.slug}", "title": a.slug, "code_file": "kos.py", "language": "python",
            "kernel_type": "script", "is_private": "true", "enable_gpu": "true", "enable_tpu": "false",
            "enable_internet": "true", "dataset_sources": [VERI.format(kullanici=KULLANICI)] + [d if "/" in d else f"{KULLANICI}/{d}" for d in (a.veri_ek or [])], "competition_sources": [],
            "kernel_sources": [f"{KULLANICI}/{a.onceki}"] if a.onceki else [], "model_sources": []}
    if a.hizlandirici:
        meta["machine_shape"] = a.hizlandirici
    (klasor / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    arg = ["kernels", "push", "-p", str(klasor), "-t", str(a.zaman_asimi)]
    if a.hizlandirici:
        arg += ["--accelerator", a.hizlandirici]
    r = kaggle(*arg, kontrol=False)
    print(r.stdout + r.stderr)
    return r.returncode


def betik(a):
    """Eğitim dışı, kendi kendine yeten bir betiği (ör. öğretmen model denemesi) GPU + internetle gönderir.
    Betikteki "__GIRDI_B64__" yer tutucusu --girdi JSON dosyasının base64'üyle doldurulur."""
    metin = (APP / a.dosya).read_text(encoding="utf-8")
    if a.girdi:
        metin = metin.replace("__GIRDI_B64__", base64.b64encode((APP / a.girdi).read_bytes()).decode())
    klasor = APP / "tmp" / f"kaggle_is_{a.slug}"
    klasor.mkdir(parents=True, exist_ok=True)
    (klasor / "kos.py").write_text(metin, encoding="utf-8")
    meta = {"id": f"{KULLANICI}/{a.slug}", "title": a.slug, "code_file": "kos.py", "language": "python",
            "kernel_type": "script", "is_private": "true", "enable_gpu": "true", "enable_tpu": "false",
            "enable_internet": "true", "dataset_sources": [f"{KULLANICI}/{d}" for d in (a.veri or [])],
            "competition_sources": [], "kernel_sources": [], "model_sources": []}
    if a.hizlandirici:
        meta["machine_shape"] = a.hizlandirici
    (klasor / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    arg = ["kernels", "push", "-p", str(klasor), "-t", str(a.zaman_asimi)]
    if a.hizlandirici:
        arg += ["--accelerator", a.hizlandirici]
    r = kaggle(*arg, kontrol=False)
    print(r.stdout + r.stderr)
    return r.returncode


def durum(a):
    r = kaggle("kernels", "status", f"{KULLANICI}/{a.slug}", kontrol=False)
    print((r.stdout + r.stderr).strip())


def indir(a):
    hedef = APP / a.hedef
    hedef.mkdir(parents=True, exist_ok=True)
    r = kaggle("--py", str(APP / "source/bulut/cikti_indir.py"), f"{KULLANICI}/{a.slug}", str(hedef), kontrol=False)   # akışlı: CLI 3 GB'ı belleğe alıyor
    print((r.stdout + r.stderr).strip()[-600:])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hesap", type=int, default=1, choices=[1, 2, 3, 4], help="1 = buradere, 2–4 = ek hesaplar (.env.kaggle2/3/4)")
    alt = p.add_subparsers(dest="komut", required=True)
    alt.add_parser("kota")
    g = alt.add_parser("gonder")
    g.add_argument("--slug", required=True)
    g.add_argument("--ayar", default="config/kaan-kucuk.yaml")
    g.add_argument("--deney")
    g.add_argument("--dakika", type=float, default=540, help="eğitim bu kadar dakika sonra temiz kapanır")
    g.add_argument("--adim", type=int, default=0)
    g.add_argument("--onceki", help="devam edilecek önceki kernel slug'ı")
    g.add_argument("--mod", default="egit", choices=["egit", "ince-ayar"])
    g.add_argument("--temel-ad", default="en_iyi.pt", choices=["en_iyi.pt", "son.pt"], help="ince ayarın temel checkpoint dosyası")
    g.add_argument("--veri-ek", action="append", help="ek Kaggle veri kümesi (buradere/ altındaki ad)")
    g.add_argument("--hizlandirici", help="Kaggle machine_shape/accelerator adı (boşsa varsayılan GPU)")
    g.add_argument("--zaman-asimi", type=int, default=12 * 3600)
    g.add_argument("--ayarla", nargs=2, action="append", metavar=("ANAHTAR", "DEGER"), help="egitim ayarını geçersiz kıl")
    b = alt.add_parser("betik", help="eğitim dışı kendi kendine yeten betik (ör. öğretmen model denemesi)")
    b.add_argument("--slug", required=True)
    b.add_argument("--dosya", required=True, help="APP'e göre betik yolu")
    b.add_argument("--girdi", help="betiğe gömülecek JSON (APP'e göre; büyük dosyalar --veri ile — Kaggle ~MB'lık betiği 400 ile reddeder)")
    b.add_argument("--veri", action="append", help="bağlanacak Kaggle veri kümesi (seçili hesabın altındaki ad)")
    b.add_argument("--hizlandirici")
    b.add_argument("--zaman-asimi", type=int, default=3 * 3600)
    for ad in ("durum", "indir"):
        s = alt.add_parser(ad)
        s.add_argument("--slug", required=True)
        if ad == "indir":
            s.add_argument("--hedef", required=True)
    a = p.parse_args()
    hesap_sec(a.hesap)
    if a.komut == "kota":
        print(json.dumps(kota(), indent=1))
    else:
        sys.exit(globals()[a.komut](a) or 0)


if __name__ == "__main__":
    main()
