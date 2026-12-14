"""Kod görevlerine llama-server ile cevap üretir ({id: {cevap, token}}); testleri sunucuda `kod_olc.py --cevaplar` koşar (model kodu burada çalıştırılmaz).
  python -m degerlendirme.kod_cevap_llama http://127.0.0.1:8099 cikti.json"""
import json, sys
from pathlib import Path

from degerlendirme.kod_olc import GOREV_YOLU, KOD_SISTEM_EK, SISTEM, sor

url, cikti = sys.argv[1:3]
sonuc = {}
for s in GOREV_YOLU.read_text(encoding="utf-8").splitlines():
    g = json.loads(s)
    c, t = sor(url, g["istem"], sistem=SISTEM + KOD_SISTEM_EK)
    sonuc[g["id"]] = {"cevap": c, "token": t}
    print(g["id"], t, flush=True)
Path(cikti).write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
