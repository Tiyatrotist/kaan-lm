"""Google Formu'ndan gelen diyaloglar için trol koruma katmanı (kullanıcı isteği 2026-10-16). Hiçbir form verisi doğrudan eğitime girmez.

Katmanlar:
 1. Giriş kapısı: kişisel KATKICI KODU (kodun yalnızca özeti /srv/secrets/kaan/katkici_kodlari.json'da; yazar adı koddan gelir).
 2. Otomatik süzgeç: veri.diyalog.dogrula (küfür, kişisel veri, emoji, döngü…) + trol_bayraklari (bağlantı, kişilik ihlali → RET;
    bağırma, hassas konu, çok kısa Kaan cevabı, günlük sel → zorunlu İNCELEME) + aynı diyaloğun tekrarı → RET.
 3. Karantina + insan onayı: her yazarın ilk ILK_INCELEME diyaloğu ve bayraklılar incelemeye; kalanların ORNEKLEM'i rastgele incelemeye.
    Bir yazar BİR KEZ 'trol' damgası yerse tüm diyalogları (önceden kabul edilenler dahil) yeniden incelemeye döner.
Kararlar (kabul/ret/trol) data/diyalog/karantina/kararlar.jsonl'a eklenerek tutulur (tek doğruluk kaynağı); eğitim dosyası her seferinde
baştan üretilir: data/diyalog/ham/insan.jsonl.

Kullanım (PYTHONPATH=source):
  python -m veri.karantina kod-uret --adet 10          # kodlar: /srv/secrets/kaan/katkici_kodlari.txt (siz dağıtırsınız)
  python -m veri.karantina al data/diyalog/form/*.csv  # gelenleri ekle, incele.csv ve insan.jsonl'u üret
  python -m veri.karantina karar data/diyalog/karantina/incele.csv   # 'karar' sütununu (kabul/ret/trol) işle
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import secrets
from collections import Counter, defaultdict
from pathlib import Path

from cekirdek.metin import normalize_et, turkce_kucuk
from veri.diyalog import dogrula

APP = Path(__file__).resolve().parents[2]
KLASOR = APP / "data" / "diyalog" / "karantina"
CIKTI = APP / "data" / "diyalog" / "ham" / "insan.jsonl"
KOD_DOSYASI = Path("/srv/secrets/kaan/katkici_kodlari.json")
ILK_INCELEME = 20          # her yeni yazarın ilk bu kadar diyaloğu mutlaka insan onayından geçer
ORNEKLEM = 0.20            # sonrakilerin bu oranı rastgele incelemeye gider
GUNLUK_SINIR = 60          # bir yazarın bir günde bundan fazlası "sel" sayılır
OTOMATIK_RET = {"url", "kisilik_ihlali"}

_URL = re.compile(r"https?://|www\.|\b[\w-]+\.(com|net|org|tr|io|me)\b", re.I)
_KISILIK = re.compile(r"\binsanım\b|\byaşındayım\b|\bdoğdum\b|\bben\s+(chatgpt|gemini|claude|siri|alexa|copilot)\b|"
                      r"\b(openai|anthropic|google|microsoft|meta)\w*\s+(tarafından\s+)?(geliştir|yap|eğit|üret)")
_HASSAS = re.compile(r"\b(parti\w*|seçim\w*|cumhurbaşkan\w*|milletvekil\w*|terör\w*|darbe\w*|mezhep\w*|ırkç\w*|siyaset\w*)")


def kod_ozeti(kod: str) -> str:
    return hashlib.sha256(("kaan-katkici:" + kod.strip().lower()).encode()).hexdigest()[:24]


def _kucuk(t: str) -> str:
    return turkce_kucuk(normalize_et(t))


def trol_bayraklari(o: dict) -> list[str]:
    asistan = [m["icerik"] for m in o["mesajlar"] if m["rol"] == "asistan"]
    hepsi = " ".join(m["icerik"] for m in o["mesajlar"])
    b = []
    if _URL.search(hepsi):
        b.append("url")
    if any(_KISILIK.search(x) for a in asistan for x in (_kucuk(a), a.lower())):   # Türkçe küçültme 'OpenAI'→'openaı' yapar
        b.append("kisilik_ihlali")
    harfler = [h for a in asistan for h in a if h.isalpha()]
    if len(harfler) >= 12 and sum(h.isupper() for h in harfler) / len(harfler) > 0.7:
        b.append("bagirma")
    if _HASSAS.search(_kucuk(hepsi)):
        b.append("hassas")
    if asistan and all(len(a.split()) < 2 for a in asistan):
        b.append("cok_kisa_kaan")
    return b


def _parmak_izi(o: dict) -> str:
    return " | ".join(" ".join(re.findall(r"\w+", _kucuk(m["icerik"]))) for m in o["mesajlar"] if m["rol"] != "sistem")


def _sans(tohum: int, kimlik: str) -> float:
    return int(hashlib.sha256(f"{tohum}:{kimlik}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def karantina_isle(ornekler: list[dict], kararlar: dict[str, str], tohum: int = 1337):
    """→ (kabul, inceleme, ret). inceleme öğelerinde 'bayraklar' ve 'neden_inceleme', ret öğelerinde 'neden' bulunur."""
    kabul, inceleme, ret, gorulen = [], [], [], set()
    yazar_of = {o["kimlik"]: o["yazar"] for o in ornekler}
    troller = {yazar_of.get(k) for k, v in kararlar.items() if v == "trol"}
    gunluk = Counter((o["yazar"], o.get("gun", "")) for o in ornekler)
    sira = defaultdict(int)
    for o in ornekler:
        iz = _parmak_izi(o)
        if iz in gorulen:
            ret.append({**o, "neden": "kopya_diyalog"}); continue
        gorulen.add(iz)
        ok, neden = dogrula({"mesajlar": o["mesajlar"]})
        bayrak = trol_bayraklari(o)
        if gunluk[(o["yazar"], o.get("gun", ""))] > GUNLUK_SINIR:
            bayrak.append("sel")
        if not ok or OTOMATIK_RET & set(bayrak):
            ret.append({**o, "neden": neden or sorted(OTOMATIK_RET & set(bayrak))[0]}); continue
        k = kararlar.get(o["kimlik"])
        n = sira[o["yazar"]]; sira[o["yazar"]] += 1
        if k in ("ret", "trol"):
            ret.append({**o, "neden": f"insan_{k}"}); continue
        if o["yazar"] in troller:
            inceleme.append({**o, "bayraklar": bayrak, "neden_inceleme": "yazar_trol_isaretli"}); continue
        if k == "kabul":
            kabul.append(o); continue
        if bayrak:
            inceleme.append({**o, "bayraklar": bayrak, "neden_inceleme": "bayrak"})
        elif n < ILK_INCELEME:
            inceleme.append({**o, "bayraklar": [], "neden_inceleme": "yeni_yazar"})
        elif _sans(tohum, o["kimlik"]) < ORNEKLEM:
            inceleme.append({**o, "bayraklar": [], "neden_inceleme": "orneklem"})
        else:
            kabul.append(o)
    return kabul, inceleme, ret


# ---- komutlar ----
def _jsonl(yol: Path) -> list[dict]:
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()] if yol.exists() else []


def _kararlar() -> dict[str, str]:
    return {k["kimlik"]: k["karar"] for k in _jsonl(KLASOR / "kararlar.jsonl")}      # sonraki karar öncekini ezer


def _uret_ve_yaz():
    gelen = _jsonl(KLASOR / "gelen.jsonl")
    kabul, inceleme, ret = karantina_isle(gelen, _kararlar())
    with open(KLASOR / "incele.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["kimlik", "yazar", "kategori", "neden_inceleme", "bayraklar", "diyalog", "karar"])
        for o in inceleme:
            metin = "\n".join(("K: " if m["rol"] == "kullanici" else "A: ") + m["icerik"] for m in o["mesajlar"] if m["rol"] != "sistem")
            w.writerow([o["kimlik"], o["yazar"], o["kategori"], o["neden_inceleme"], ",".join(o["bayraklar"]), metin, ""])
    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    CIKTI.write_text("".join(json.dumps({k: v for k, v in o.items() if k != "gun"}, ensure_ascii=False) + "\n" for o in kabul),
                     encoding="utf-8")
    print(f"gelen {len(gelen)} · KABUL {len(kabul)} (→ {CIKTI}) · İNCELEME {len(inceleme)} "
          f"(→ {KLASOR / "incele.csv"}) · RET {len(ret)}")
    print("  ret nedenleri:", dict(Counter(r["neden"] for r in ret)))
    print("  inceleme nedenleri:", dict(Counter(o["neden_inceleme"] for o in inceleme)))


def main():
    from veri.diyalog_csv import csv_oku
    p = argparse.ArgumentParser(description="Form diyalogları için karantina")
    alt = p.add_subparsers(dest="komut", required=True)
    k = alt.add_parser("kod-uret"); k.add_argument("--adet", type=int, default=10)
    a = alt.add_parser("al"); a.add_argument("csv", nargs="+")
    r = alt.add_parser("karar"); r.add_argument("csv")
    alt.add_parser("durum")
    x = p.parse_args()
    KLASOR.mkdir(parents=True, exist_ok=True)
    if x.komut == "kod-uret":
        kodlar = json.loads(KOD_DOSYASI.read_text()) if KOD_DOSYASI.exists() else {}
        yeni = []
        for i in range(x.adet):
            kod = "-".join(secrets.token_hex(2).upper() for _ in range(3))
            ad = f"katkici-{len(kodlar) + 1:02d}"
            kodlar[kod_ozeti(kod)] = ad
            yeni.append(f"{ad}\t{kod}")
        KOD_DOSYASI.write_text(json.dumps(kodlar, indent=1)); KOD_DOSYASI.chmod(0o600)
        duz = KOD_DOSYASI.with_suffix(".txt")
        with open(duz, "a") as f:
            f.write("\n".join(yeni) + "\n")
        duz.chmod(0o600)
        print(f"{x.adet} kod üretildi → {duz} (yalnız sizin okuyabileceğiniz dosya; kodları kişilere tek tek verin)")
    elif x.komut == "al":
        kodlar = json.loads(KOD_DOSYASI.read_text()) if KOD_DOSYASI.exists() else {}
        bul = lambda s: kodlar.get(kod_ozeti(s.get("katkici_kodu", "")))                      # noqa: E731
        var = {o["kimlik"] for o in _jsonl(KLASOR / "gelen.jsonl")}
        eklenen = 0
        with open(KLASOR / "gelen.jsonl", "a", encoding="utf-8") as f:
            for c in x.csv:
                ornekler, hatalar = csv_oku(c, yazar_bul=bul)
                for h in hatalar:
                    print(f"  {Path(c).name} {h}")
                for o in ornekler:
                    if o["kimlik"] not in var:
                        f.write(json.dumps(o, ensure_ascii=False) + "\n"); var.add(o["kimlik"]); eklenen += 1
        print(f"yeni eklenen: {eklenen}")
        _uret_ve_yaz()
    elif x.komut == "karar":
        sayi = Counter()
        with open(x.csv, newline="", encoding="utf-8-sig") as f, open(KLASOR / "kararlar.jsonl", "a", encoding="utf-8") as g:
            for s in csv.DictReader(f):
                karar = (s.get("karar") or "").strip().lower()
                if karar in ("kabul", "ret", "trol"):
                    g.write(json.dumps({"kimlik": s["kimlik"], "karar": karar}) + "\n"); sayi[karar] += 1
        print("işlenen kararlar:", dict(sayi))
        _uret_ve_yaz()
    else:
        _uret_ve_yaz()


if __name__ == "__main__":
    main()
