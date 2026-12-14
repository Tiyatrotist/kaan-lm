"""KaanQ kod yazma ölçümü: llama-server'a 30 Türkçe Python görevi sorar, cevaptaki kodu kum havuzunda testlerle sınar.

Kullanım: python3 kod_olc.py --url http://127.0.0.1:8080 --cikti rapor.json [--gorevler yol.jsonl]
Yalnız standart kütüphane. Model kodu ASLA bu süreçte çalıştırılmaz.
"""
import argparse
import json
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

SISTEM = ("Sen Kaan'sın: Türkçe konuşan bir yapay zekâsın. Sıcak, kısa ve doğal cevap verirsin. "
          "Bilmediğini söylersin, uydurmazsın, kendini tekrar etmezsin.")
KOD_SISTEM_EK = " Kod istenirse kodu tek bir ``` bloğu içinde, dil adıyla ver; kısa bir Türkçe açıklama ekle."   # products/api/kaan_api.py ile aynı
GOREV_YOLU = Path(__file__).resolve().parents[2] / "data/degerlendirme/kod_gorevleri.jsonl"
BELLEK = 512 * 1024 * 1024


def kod_cikar(cevap):
    """İlk ```python bloğu, yoksa ilk ``` bloğu, yoksa tüm metin. Kapanmamış blok (kesilmiş cevap) da alınır.
    Dönüş: (kod, blok_var_mi)"""
    m = re.search(r"```[ \t]*(?:python|py)[ \t]*\r?\n(.*?)(?:```|\Z)", cevap, re.S | re.I)
    if m:
        return m.group(1), True
    m = re.search(r"```[^\n`]*\r?\n(.*?)(?:```|\Z)", cevap, re.S)
    if m:
        return m.group(1), True
    return cevap, False


def _sinir():
    resource.setrlimit(resource.RLIMIT_AS, (BELLEK, BELLEK))


def ag_yalitimi_var():
    if not shutil.which("unshare"):
        return False
    return subprocess.run(["unshare", "-rn", "true"], capture_output=True).returncode == 0


def kumda_calistir(kod, testler, yalitim=None, zaman=10):
    """(gecti, hata_ozeti). Ayrı alt süreç, geçici dizin, 10 sn, 512MB, mümkünse ağsız."""
    if yalitim is None:
        yalitim = ag_yalitimi_var()
    with tempfile.TemporaryDirectory(prefix="kodolc_") as d:
        (Path(d) / "calistir.py").write_text(kod + "\n\n" + "\n".join(testler) + "\n", encoding="utf-8")
        komut = ["python3", "-I", "calistir.py"]
        if yalitim:
            komut = ["unshare", "-rn"] + komut
        try:
            p = subprocess.run(komut, cwd=d, capture_output=True, text=True, timeout=zaman,
                               stdin=subprocess.DEVNULL, preexec_fn=_sinir)
        except subprocess.TimeoutExpired:
            return False, f"zaman aşımı ({zaman} sn)"
    if p.returncode == 0:
        return True, ""
    son = [s for s in p.stderr.strip().splitlines() if s.strip()]
    return False, (son[-1] if son else f"çıkış kodu {p.returncode}")[:300]


def sor(url, istem, model="kaan", sistem=SISTEM):
    govde = {"model": model, "messages": [{"role": "system", "content": sistem}, {"role": "user", "content": istem}],
             "chat_template_kwargs": {"enable_thinking": False}, "temperature": 0.2, "top_p": 0.95,
             "max_tokens": 600, "seed": 7}
    r = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", json.dumps(govde).encode(),
                               {"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=900) as f:
        y = json.load(f)
    return y["choices"][0]["message"]["content"] or "", y.get("usage", {}).get("completion_tokens", 0)


def ozet(sonuclar, gorevler, yalitim):
    zor = {}
    for s, g in zip(sonuclar, gorevler):
        a = zor.setdefault(g["zorluk"], [0, 0])
        a[1] += 1
        a[0] += s["gecti"]
    n = len(sonuclar)
    return {"gecen": sum(s["gecti"] for s in sonuclar), "toplam": n,
            "zorluk": {k: f"{a}/{b}" for k, (a, b) in zor.items()},
            "kod_blogu_cikarilamayan": sum(not s["blok_var"] for s in sonuclar),
            "ortalama_token": round(sum(s["token"] for s in sonuclar) / max(n, 1), 1),
            "ortalama_sure_sn": round(sum(s["sure_sn"] for s in sonuclar) / max(n, 1), 1),
            "ag_yalitimi": yalitim}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--url", help="llama-server adresi (yoksa --cevaplar şart)")
    a.add_argument("--cevaplar", help="HF/PEFT ile üretilmiş {id: {cevap, token}} JSON (kod_cevap_hf.py); sunucu gerekmez")
    a.add_argument("--kod-sistemi", action="store_true", help="sistem istemine canlıdaki kod ekini ekle (kaan_api.KOD_SISTEM_EK)")
    a.add_argument("--cikti", required=True)
    a.add_argument("--gorevler", default=str(GOREV_YOLU))
    a = a.parse_args()
    if not (a.url or a.cevaplar):
        sys.exit("--url ya da --cevaplar gerekli")
    gorevler = [json.loads(s) for s in Path(a.gorevler).read_text(encoding="utf-8").splitlines() if s.strip()]
    yal = ag_yalitimi_var()
    print("ağ yalıtımı (unshare -rn):", "VAR" if yal else "YOK", file=sys.stderr)
    sonuclar = []
    for g in gorevler:
        t0 = time.time()
        if a.cevaplar:
            c = json.loads(Path(a.cevaplar).read_text(encoding="utf-8"))[g["id"]]
            cevap, tok = c["cevap"], c["token"]
        else:
            cevap, tok = sor(a.url, g["istem"], sistem=SISTEM + (KOD_SISTEM_EK if a.kod_sistemi else ""))
        sure = round(time.time() - t0, 1)
        kod, blok = kod_cikar(cevap)
        gecti, hata = kumda_calistir(kod, g["testler"], yal)
        sonuclar.append({"id": g["id"], "zorluk": g["zorluk"], "gecti": gecti, "hata_ozeti": hata, "blok_var": blok,
                         "cevap": cevap, "token": tok, "sure_sn": sure})
        print(f"{g['id']:24s} {'GEÇTİ' if gecti else 'KALDI'} {tok:4d}tok {sure:5.1f}sn {hata[:70]}", file=sys.stderr, flush=True)
    rapor = {"ozet": ozet(sonuclar, gorevler, yal), "sonuclar": sonuclar}
    Path(a.cikti).write_text(json.dumps(rapor, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(rapor["ozet"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
