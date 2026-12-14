"""Bir klasörü seçili Kaggle hesaplarının HER BİRİNE aynı adla özel veri kümesi olarak yükler, boyutlar tutana dek bekler.
Paylaşım ("Can view") site işi olduğundan küçük kümeler (tavlama ~1 GB) her hesaba ayrı yüklenir → KAAN_VERI="{kullanici}/<ad>".

  runtime/venv/bin/python -I source/bulut/veri_kumesi_yukle.py --klasor workspaces/kaan-tavlama-v1 --ad kaan-tavlama-v1 --hesaplar 1,2,3,4
"""
import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_is as K  # noqa: E402


def yukle(klasor: Path, kimlik: str, bekle_dk: int = 90) -> bool:
    dosyalar = {p.name: str(p.stat().st_size) for p in klasor.iterdir() if p.name != "dataset-metadata.json"}

    def hazir() -> bool:
        satirlar = [s.split() for s in K.kaggle("datasets", "files", kimlik, kontrol=False).stdout.splitlines()]
        gorulen = {s[0]: s[1] for s in satirlar if len(s) >= 2}
        return all(gorulen.get(ad) == b for ad, b in dosyalar.items()) and \
            "ready" in K.kaggle("datasets", "status", kimlik, kontrol=False).stdout.lower()
    if hazir():
        return True
    (klasor / "dataset-metadata.json").write_text(json.dumps({"title": kimlik.split("/")[1], "id": kimlik, "licenses": [{"name": "other"}]}))
    for ad in dosyalar:   # eski yükleme jetonu → "Token not valid" 403 (yonetici.ckpt_yukle ile aynı sorun)
        (Path(tempfile.gettempdir()) / ".kaggle/uploads" / (str(klasor / ad).replace(os.sep, "_") + ".json")).unlink(missing_ok=True)
    r = K.kaggle("datasets", "create", "-p", str(klasor), "--dir-mode", "skip", "-q", kontrol=False)
    print(kimlik, r.returncode, (r.stdout + r.stderr).strip()[-300:], flush=True)
    for _ in range(bekle_dk):
        if hazir():
            return True
        time.sleep(60)
    return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--klasor", required=True)
    p.add_argument("--ad", required=True)
    p.add_argument("--hesaplar", type=lambda s: [int(x) for x in s.split(",")], default=[1, 2, 3, 4])
    a = p.parse_args()
    klasor = K.APP / a.klasor
    sonuc = {}
    for h in a.hesaplar:
        K.hesap_sec(h)
        sonuc[f"{K.KULLANICI}/{a.ad}"] = yukle(klasor, f"{K.KULLANICI}/{a.ad}")
        print(sonuc, flush=True)
    sys.exit(0 if all(sonuc.values()) else 1)


if __name__ == "__main__":
    main()
