#!/usr/bin/env python3
"""Kaan'ı kendi bilgisayarında çalıştır: sohbet sunucusu (8750) + yerel sayfa (8751).

Kullanım:  python baslat.py            (model: releases/guncel/model.pt)
           python baslat.py --model-klasoru releases/kaan-kucuk-v0.3.3
Durdurmak için Ctrl+C.
"""
import argparse, os, subprocess, sys, threading, webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

KOK = Path(__file__).resolve().parent

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model-klasoru", default="releases/guncel", help="model.pt ve tokenizer.model olan klasör")
    p.add_argument("--api-port", type=int, default=8750)
    p.add_argument("--sayfa-port", type=int, default=8751)
    a = p.parse_args()
    klasor = (KOK / a.model_klasoru).resolve()
    if not (klasor / "model.pt").exists():
        sys.exit(f"Model bulunamadı: {klasor / 'model.pt'}\nModeli indirip bu klasöre koyun (bkz. modeller/INDIR.md).")
    env = dict(os.environ, KAAN_ANA=str(KOK), KAAN_MODEL=str(klasor / "model.pt"),
               KAAN_API_PORT=str(a.api_port), KAAN_CORS=f"http://127.0.0.1:{a.sayfa_port},http://localhost:{a.sayfa_port}")
    api = subprocess.Popen([sys.executable, "-I", str(KOK / "products/api/kaan_api.py")], env=env)
    sunucu = ThreadingHTTPServer(("127.0.0.1", a.sayfa_port), partial(SimpleHTTPRequestHandler, directory=str(KOK / "yerel")))
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    adres = f"http://127.0.0.1:{a.sayfa_port}/?api={a.api_port}"
    print(f"Kaan açılıyor (model yüklenirken birkaç saniye sürer): {adres}")
    webbrowser.open(adres)
    try:
        api.wait()
    except KeyboardInterrupt:
        pass
    finally:
        api.terminate()
        sunucu.shutdown()

if __name__ == "__main__":
    main()
