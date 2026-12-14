"""Oyalama süzgeci (SFT-3, 2026-11-19): kullanıcı fıkra/espri/hikâye/şaka/bilmece isterken Kaan anlatmayıp "hemen anlatayım",
"ister misin?" deyip duran sohbetleri atar. SFT-1/2'de model fıkra isteğine "Tabii, hemen anlatayım." diyordu; sohbet5'teki fıkra
isteklerinin ~190/843'ü öğretmenin böyle oyalama cevabıydı. Bilmece kurulumu ("…ne biliyor musun?") sonraki turda cevaplanıyorsa kalır.

  PYTHONPATH=source python -m veri.oyalama data/sohbet5/sohbet5.jsonl --cikti workspaces/kaan-sohbet-v7/sohbet5_temiz.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ISTEK = re.compile(r"fıkra|espri|şaka|bilmece|hikaye|hikâye|masal|güldür")
OYALAMA = re.compile(r"anlatayım|anlatırım|hemen bir tane|neşelendireyim|ister misin|mi istiyorsun|dinliyorum|düşüneyim|bakalım")


def oyalama_mi(mesajlar: list[dict]) -> bool:
    m = [x for x in mesajlar if x["rol"] != "sistem"]
    for i in range(len(m) - 1):
        if m[i]["rol"] != "kullanici" or not ISTEK.search(m[i]["icerik"].lower()):
            continue
        cevap = m[i + 1]["icerik"]
        if len(cevap.split()) < 15 and OYALAMA.search(cevap.lower()):
            return True
    return False


def main():
    p = argparse.ArgumentParser()
    p.add_argument("dosya")
    p.add_argument("--cikti", required=True)
    a = p.parse_args()
    kalan, atilan = [], 0
    for s in open(a.dosya, encoding="utf-8"):
        if not s.strip():
            continue
        if oyalama_mi(json.loads(s)["mesajlar"]):
            atilan += 1
        else:
            kalan.append(s if s.endswith("\n") else s + "\n")
    Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
    Path(a.cikti).write_text("".join(kalan), encoding="utf-8")
    print(f"{a.dosya}: {len(kalan)} kaldı, {atilan} oyalama atıldı → {a.cikti}")


if __name__ == "__main__":
    main()
