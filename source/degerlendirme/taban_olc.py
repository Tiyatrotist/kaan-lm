"""İki taban modeli (ör. ön eğitim sonu ↔ tavlama sonu) İKİSİNİN DE görmediği aynı metinlerde karşılaştırır.

Görülmemiş metin: belge özeti (cekirdek.veri._dogrulamaya_mi) 0,005'in altındaysa v3'te de (oran 0,005) tavlamada da (0,01)
doğrulamaya düşmüştür → hiçbir eğitimde yoktur. Kaynak başına (vikipedi, diyalog, web…) tavlama derlemesinden, ayrıca v3 doğrulamasının
başından aynı pencereler ölçülür. Ağırlıklar mmap + assign ile açılır (3 GB sınırında 600M fp32 sığsın diye).

  agir.sh taban-olc env PYTHONPATH=source runtime/venv/bin/python -m degerlendirme.taban_olc \
      --model on_egitim=arsiv/kilometre-tasi/kaan-orta-on-egitim/son.pt --model tavlama=arsiv/kilometre-tasi/kaan-orta-tavlama/son.pt
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import torch

from cekirdek.metin import kaliteli_mi, normalize_et
from cekirdek.model import GPT, ModelAyarlari
from cekirdek.tokenizer import EOS_ID, Tokenizer
from cekirdek.uretim import uret
from cekirdek.veri import _dogrulamaya_mi

APP = Path(__file__).resolve().parents[2]
ISTEMLER = ["Türkiye'nin başkenti", "Bir varmış bir yokmuş,", "Kullanıcı: Merhaba, nasılsın?\nAsistan:",
            "Fotosentez, bitkilerin", "Osmanlı İmparatorluğu"]


def gorulmemis_tokenler(derleme: Path, tok: Tokenizer, butce: int) -> dict[str, np.ndarray]:
    """Kaynak başına, hiçbir eğitimde olmayan belgelerden en fazla `butce` token (belge + EOS, sırayla)."""
    kova: dict[str, list[int]] = {}
    gorulen = set()
    for parca in sorted(derleme.glob("parca_*.parquet")):
        t = pq.read_table(parca).to_pydict()
        for metin, kaynak in zip(t["metin"], t["kaynak"]):
            belge = normalize_et(metin)
            if belge in gorulen or not kaliteli_mi(belge) or not _dogrulamaya_mi(belge, 0.005):
                continue
            gorulen.add(belge)
            k = kova.setdefault(kaynak, [])
            if len(k) < butce:
                k.extend(tok.kodla(belge) + [EOS_ID])
    return {k: np.asarray(v[:butce], dtype=np.int64) for k, v in kova.items()}


def model_ac(yol: Path) -> tuple[GPT, int]:
    ck = torch.load(yol, map_location="cpu", mmap=True, weights_only=False)
    model = GPT(ModelAyarlari(**ck["model_ayarlari"]))
    model.load_state_dict(ck["model"], assign=True)
    return model.float().eval(), ck["adim"]


@torch.no_grad()
def kayip(model: GPT, ids: np.ndarray, pencere: int) -> float:
    """Çakışmayan pencerelerde token ağırlıklı ortalama kayıp (her iki model için aynı pencereler)."""
    toplam, sayi = 0.0, 0
    for i in range(0, len(ids) - 1, pencere):
        parca = torch.from_numpy(ids[i:i + pencere + 1])
        if len(parca) < 2:
            break
        _, k = model(parca[:-1][None], parca[1:][None])
        toplam += k.item() * (len(parca) - 1)
        sayi += len(parca) - 1
    return toplam / sayi


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", action="append", required=True, help="ad=yol")
    p.add_argument("--derleme", default="data/ham_tavlama/derleme")
    p.add_argument("--v3", default="data/islenmis_v3/dogrulama.bin")
    p.add_argument("--butce", type=int, default=24_576, help="kaynak başına token")
    p.add_argument("--pencere", type=int, default=1024)
    p.add_argument("--cikti", default="data/degerlendirme/raporlar/taban_olc.json")
    p.add_argument("--uretim", type=int, default=60, help="istem başına yeni token (0: üretme)")
    a = p.parse_args()
    torch.set_num_threads(3)
    tok = Tokenizer(str(APP / "data/tokenizer_v2/tokenizer.model"))
    setler = gorulmemis_tokenler(APP / a.derleme, tok, a.butce)
    setler["v3_dogrulama"] = np.memmap(APP / a.v3, dtype=np.uint16, mode="r")[:a.butce].astype(np.int64)
    print({k: len(v) for k, v in setler.items()}, flush=True)

    rapor = {"setler": {k: len(v) for k, v in setler.items()}, "pencere": a.pencere, "modeller": {}}
    for tanim in a.model:
        ad, yol = tanim.split("=", 1)
        bas = time.time()
        model, adim = model_ac(APP / yol)
        sonuc = {"yol": yol, "adim": adim, "kayip": {}, "ornekler": {}}
        for k, ids in setler.items():
            sonuc["kayip"][k] = round(kayip(model, ids, a.pencere), 4)
            print(ad, k, sonuc["kayip"][k], f"{time.time() - bas:.0f} sn", flush=True)
        if a.uretim:
            for istem in ISTEMLER:
                torch.manual_seed(0)
                ids = tok.kodla(normalize_et(istem), bos=True)
                sonuc["ornekler"][istem] = tok.coz(ids[1:] + uret(model, ids, a.uretim, 0.7, 50, 0.95))
        sonuc["sure_sn"] = round(time.time() - bas)
        rapor["modeller"][ad] = sonuc
        del model
        Path(APP / a.cikti).write_text(json.dumps(rapor, ensure_ascii=False, indent=1))
    adlar = list(rapor["modeller"])
    for k in setler:
        satir = "  ".join(f"{m} {rapor['modeller'][m]['kayip'][k]:.4f} (ppl {math.exp(rapor['modeller'][m]['kayip'][k]):.1f})" for m in adlar)
        print(f"{k:14s} {satir}", flush=True)


if __name__ == "__main__":
    main()
