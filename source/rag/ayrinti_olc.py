"""Ayrıntı soruları ölçümü (v0.4 kapısının bir parçası): data/degerlendirme/ayrinti_sorulari.jsonl → çalışan API.

Her soru için cevapta "olmali" sözcüklerinden biri geçiyor mu. Kullanım (API ayaktayken):
  python -I source/rag/ayrinti_olc.py [--model v0.4] [--adres http://localhost:8750]
"""
import argparse
import json
import urllib.request
from pathlib import Path

SORULAR = Path("/srv/apps/kaan/data/degerlendirme/ayrinti_sorulari.jsonl")


def sor(adres: str, soru: str, model: str | None) -> dict:
    govde = {"mesajlar": [{"rol": "kullanici", "icerik": soru}], "akis": False} | ({"model": model} if model else {})
    istek = urllib.request.Request(f"{adres}/v1/sohbet", json.dumps(govde).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(istek, timeout=180) as y:
        return json.load(y)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--adres", default="http://localhost:8750")
    a.add_argument("--model")
    o = a.parse_args()
    satirlar = [json.loads(s) for s in SORULAR.read_text().splitlines() if s.strip()]
    gecen = 0
    for s in satirlar:
        d = sor(o.adres, s["soru"], o.model)
        tamam = any(b.lower() in d["cevap"].lower() for b in s["olmali"])
        gecen += tamam
        print(f"{'✓' if tamam else '✗'} {s['soru']} [{d.get('tur')}] {d['cevap'][:110]}")
    print(f"\n{gecen}/{len(satirlar)} doğru")


if __name__ == "__main__":
    main()
