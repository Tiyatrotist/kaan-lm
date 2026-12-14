"""OGM kitap sayfalarının toplu OCR'ı (pilot: veri/ocr_pilot.py → seçilen mod tam@1120; Kaggle betiği bulut/ocr_toplu_kaggle.py).

Kitaplar sayfa sayısına göre dengeli PARCA'ya bölünür; her parça bir Kaggle hesabının özel veri kümesi olur ve o hesabın
sürücüsü 11 saatlik oturumlarla parçayı bitirir (kalan sayfalar bir sonraki oturuma).

  PYTHONPATH=source python -m veri.ocr_toplu hazirla                 # tmp/ocr_toplu/p<k>/resim + sayfalar.json
  PYTHONPATH=source python -m veri.ocr_toplu surucu --parca 1 --hesap 1   # veri kümesi → oturum → indir → kalan → tekrar
  PYTHONPATH=source python -m veri.ocr_toplu durum                   # parça başına biten/kalan
  PYTHONPATH=source python -m veri.ocr_toplu birlestir               # → data/kaynak/meb/ayiklanmis/<ders>/<kitap>/ocr.jsonl
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from veri.ocr_pilot import ISTEM, MODEL, dongu_var

APP = Path("/srv/apps/kaan")
PAKETLER = APP / "data/kaynak/meb/acik/PDFOGM"
KATALOG = APP / "data/kaynak/meb/ayiklanmis/katalog.csv"
AYIKLANMIS = APP / "data/kaynak/meb/ayiklanmis"
IS = APP / "tmp/ocr_toplu"
INEN = APP / "workspaces/ocr-toplu"
PARCA = 4
SAYFA_RE = re.compile(r"files/pages/(\d+)\.webp$")
PY = str(APP / "runtime/venv/bin/python")
KAGGLE_IS = str(APP / "source/bulut/kaggle_is.py")
SARMALAYICI = str(APP / "source/bulut/kaggle.sh")


def sayfa_adi(ders: str, kitap_id: str, n: int) -> str:
    return f"{ders}_{kitap_id[:8]}_{n}"


def ad_coz(ad: str) -> tuple[str, str, int]:
    ders, kitap, n = ad.rsplit("_", 2)
    return ders, kitap, int(n)


def parcala(kitaplar: list[dict], parca: int) -> list[list[dict]]:
    """Kitapları bölmeden, sayfa toplamı dengeli parçalara dağıtır (büyükten küçüğe, en hafif parçaya)."""
    kovalar = [[] for _ in range(parca)]
    yuk = [0] * parca
    for k in sorted(kitaplar, key=lambda k: -k["sayfa"]):
        j = yuk.index(min(yuk))
        kovalar[j].append(k)
        yuk[j] += k["sayfa"]
    return kovalar


def hazirla(a) -> None:
    kitaplar = [{"ders": r["ders"], "id": r["kitap_id"], "paket": r["paket"], "sayfa": int(r["sayfa_resmi"])}
                for r in csv.DictReader(open(KATALOG, encoding="utf-8"))]
    for no, kova in enumerate(parcala(kitaplar, a.parca), 1):
        klasor = IS / f"p{no}"
        (klasor / "resim").mkdir(parents=True, exist_ok=True)
        sayfalar = []
        for k in kova:
            with zipfile.ZipFile(PAKETLER / k["paket"]) as z:
                for bilgi in z.infolist():
                    m = SAYFA_RE.match(bilgi.filename)
                    if not m:
                        continue
                    ad = sayfa_adi(k["ders"], k["id"], int(m.group(1)))
                    hedef = klasor / "resim" / f"{ad}.webp"
                    if not hedef.exists():
                        hedef.write_bytes(z.read(bilgi))
                    sayfalar.append({"ad": ad, "ders": k["ders"]})
        sayfalar.sort(key=lambda s: ad_coz(s["ad"])[1:])
        (klasor / "sayfalar.json").write_text(json.dumps(sayfalar, ensure_ascii=False), encoding="utf-8")
        print(f"p{no}: {len(kova)} kitap, {len(sayfalar)} sayfa ({', '.join(k['ders'] for k in kova)})")


def bitenler(parca: int) -> dict[str, dict]:
    """İndirilmiş bütün oturumlardan hatasız, boş olmayan sayfa kayıtları (son gelen kazanır)."""
    sonuc = {}
    for yol in sorted((INEN / f"p{parca}").glob("*/cikti/gpu*.jsonl")):
        for satir in open(yol, encoding="utf-8"):
            k = json.loads(satir)
            if "hata" not in k and k.get("metin"):
                sonuc[k["ad"]] = k
    return sonuc


def kalanlar(parca: int) -> list[dict]:
    hepsi = json.loads((IS / f"p{parca}/sayfalar.json").read_text(encoding="utf-8"))
    biten = bitenler(parca)
    return [s for s in hepsi if s["ad"] not in biten]


def kaggle_is(hesap: int, *arg) -> str:
    r = subprocess.run([PY, KAGGLE_IS, "--hesap", str(hesap), *arg], capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


def kullanici(hesap: int) -> str:
    if hesap == 1:
        return "buradere"
    dosya = Path(f"/srv/secrets/kaan/.env.kaggle{hesap}")
    return next(s.split("=", 1)[1].strip() for s in dosya.read_text().splitlines() if s.startswith("KAGGLE_USERNAME="))


def veri_kumesi(parca: int, hesap: int) -> str:
    """Parçanın resimlerini hesabın özel veri kümesi yapar (zaten varsa dokunmaz); hazır olunca adını döner."""
    import os
    ad = f"kaan-ocr-toplu-p{parca}"
    kimlik = f"{kullanici(hesap)}/{ad}"
    ortam = dict(os.environ, KAAN_KAGGLE_HESAP=str(hesap))
    durum = subprocess.run([SARMALAYICI, "datasets", "status", kimlik], capture_output=True, text=True, env=ortam)
    if "ready" not in durum.stdout.lower():
        # Tek zip: 1.400 ayrı dosyada CreateDataset 504 veriyor (2026-10-20). Kaggle zip'i açarsa da açmazsa da betik bulur.
        klasor = IS / f"p{parca}/veri"
        klasor.mkdir(parents=True, exist_ok=True)
        arsiv = klasor / "sayfalar.zip"
        if not arsiv.exists():
            with zipfile.ZipFile(arsiv.with_suffix(".tmp"), "w", zipfile.ZIP_STORED) as z:   # webp zaten sıkıştırılmış
                for r in sorted((IS / f"p{parca}/resim").glob("*.webp")):
                    z.write(r, r.name)
            arsiv.with_suffix(".tmp").rename(arsiv)
        (klasor / "dataset-metadata.json").write_text(json.dumps({"title": ad, "id": kimlik, "licenses": [{"name": "other"}]}))
        r = subprocess.run([SARMALAYICI, "datasets", "create", "-p", str(klasor), "--dir-mode", "skip", "-q"],
                           capture_output=True, text=True, env=ortam)
        print(f"veri kümesi {kimlik}: {(r.stdout + r.stderr).strip()[-300:]}", flush=True)
        for _ in range(60):
            time.sleep(60)
            durum = subprocess.run([SARMALAYICI, "datasets", "status", kimlik], capture_output=True, text=True, env=ortam)
            if "ready" in durum.stdout.lower():
                break
        else:
            sys.exit(f"veri kümesi hazır olmadı: {durum.stdout.strip()}")
    return ad


def gpu_kalan_saat(hesap: int) -> float:
    cikti = kaggle_is(hesap, "kota")
    try:
        veri = json.loads(cikti[cikti.index("["):])
        return float(next(x["remaining"] for x in veri if x["resource"] == "GPU").rstrip("h"))
    except (ValueError, StopIteration):
        return 0.0


def surucu(a) -> None:
    ad = veri_kumesi(a.parca, a.hesap)
    # yeniden başlatmada numara sürer: 1'den başlarsa indirme eski turun çıktısını ezer (2026-10-24, Kaggle sürüm 1'den kurtarıldı)
    ilk = 1 + max((int(y.name[3:]) for y in (INEN / f"p{a.parca}").glob("tur*")), default=0)
    for tur in range(ilk, ilk + a.en_cok_tur):
        kalan = kalanlar(a.parca)
        print(f"{time.strftime('%F %H:%M')} p{a.parca} tur {tur}: {len(kalan)} sayfa kaldı", flush=True)
        if not kalan:
            break
        saat = gpu_kalan_saat(a.hesap)
        if saat < 1.5:
            print(f"hesap {a.hesap} GPU kotası bitti ({saat} sa); kota yenilenince sürücüyü yeniden başlat", flush=True)
            break
        dakika = int(min(a.dakika, (saat - 0.5) * 60))
        girdi = {"model": MODEL, "istem": ISTEM, "sayfalar": kalan, "dakika": dakika, "batch": a.batch,
                 "butce": 1120, "en_cok_token": 1600}
        girdi_yol = IS / f"p{a.parca}/girdi_{tur}.json"
        girdi_yol.write_text(json.dumps(girdi, ensure_ascii=False), encoding="utf-8")
        slug = f"kaan-ocr-isle-p{a.parca}"     # veri kümesiyle aynı ad olursa SaveKernel 409
        print(kaggle_is(a.hesap, "betik", "--slug", slug, "--dosya", "source/bulut/ocr_toplu_kaggle.py",
                        "--girdi", str(girdi_yol.relative_to(APP)), "--veri", ad, "--hizlandirici", "NvidiaTeslaT4",
                        "--zaman-asimi", str(min(43200, dakika * 60 + 3600)))[-300:], flush=True)
        time.sleep(120)
        while True:
            s = kaggle_is(a.hesap, "durum", "--slug", slug).splitlines()[-1:] or [""]
            if any(x in s[0].upper() for x in ("COMPLETE", "ERROR", "CANCEL")):
                break
            time.sleep(300)
        print(f"{time.strftime('%F %H:%M')} oturum bitti: {s[0]}", flush=True)
        hedef = INEN / f"p{a.parca}/tur{tur}"
        print(kaggle_is(a.hesap, "indir", "--slug", slug, "--hedef", str(hedef.relative_to(APP)))[-200:], flush=True)
        if len(kalanlar(a.parca)) >= len(kalan):
            print(f"oturum hiç sayfa bitirmedi ({s[0]}); sürücü duruyor, {hedef.relative_to(APP)} içindeki bilgi/log'a bak", flush=True)
            break
    print(f"p{a.parca}: {len(kalanlar(a.parca))} sayfa kaldı, sürücü bitti", flush=True)


def durum(a) -> None:
    for yol in sorted(IS.glob("p*/sayfalar.json")):
        p = int(yol.parent.name[1:])
        hepsi = len(json.loads(yol.read_text(encoding="utf-8")))
        b = bitenler(p)
        dongu = sum(dongu_var(k["metin"]) for k in b.values())
        sn = [k["sn"] for k in b.values() if "sn" in k]
        print(f"p{p}: {len(b)}/{hepsi} bitti, döngü şüphesi {dongu}, ort {sum(sn) / max(len(sn), 1):.0f} sn/sayfa")


def tekrar_temizle(metin: str) -> str:
    """Model döngüsünün artığı: art arda ≥3 aynı satır → bir satır, uzun nokta dizisi → "...", sondaki "[?]" satırları atılır."""
    metin = re.sub(r"\.{8,}", "...", metin)
    metin = re.sub(r"(?m)^([^\n]*)(?:\n\1){2,}$", r"\1", metin)
    return re.sub(r"(?:\s*\[\?\])+\s*$", "", metin).strip()


def birlestir(a) -> None:
    kitaplar: dict[tuple[str, str], list[dict]] = {}
    for yol in sorted(IS.glob("p*/sayfalar.json")):
        for k in bitenler(int(yol.parent.name[1:])).values():
            ders, kitap, n = ad_coz(k["ad"])
            kitaplar.setdefault((ders, kitap), []).append({"sayfa": n, "metin": tekrar_temizle(k["metin"]), "token": k["token"],
                                                           "dongu": dongu_var(k["metin"])})
    for (ders, kitap), sayfalar in sorted(kitaplar.items()):
        hedef = AYIKLANMIS / ders / kitap / "ocr.jsonl"
        hedef.parent.mkdir(parents=True, exist_ok=True)
        with open(hedef, "w", encoding="utf-8") as f:
            for s in sorted(sayfalar, key=lambda s: s["sayfa"]):
                f.write(json.dumps(s, ensure_ascii=False) + "\n")
        print(f"{ders}/{kitap}: {len(sayfalar)} sayfa → {hedef.relative_to(APP)}")


def main() -> None:
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="komut", required=True)
    h = alt.add_parser("hazirla")
    h.add_argument("--parca", type=int, default=PARCA)
    s = alt.add_parser("surucu")
    s.add_argument("--parca", type=int, required=True)
    s.add_argument("--hesap", type=int, required=True)
    s.add_argument("--dakika", type=int, default=640, help="oturum başına (Kaggle sınırı 12 sa)")
    s.add_argument("--batch", type=int, default=2)
    s.add_argument("--en-cok-tur", type=int, default=4)
    alt.add_parser("durum")
    alt.add_parser("birlestir")
    a = p.parse_args()
    {"hazirla": hazirla, "surucu": surucu, "durum": durum, "birlestir": birlestir}[a.komut](a)


if __name__ == "__main__":
    main()
