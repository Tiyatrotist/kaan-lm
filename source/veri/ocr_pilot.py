"""OGM sayfa OCR pilotu: Kaggle girdisini hazırlar, dönen metni ölçer.

  PYTHONPATH=source python -m veri.ocr_pilot hazirla --cikti tmp/ocr_pilot/girdi.json --resimler tmp/ocr_pilot/veri
  (resimler klasörü Kaggle'a özel veri kümesi olarak yüklenir: kaan-ocr-pilot)
  PYTHONPATH=source python -m veri.ocr_pilot olc workspaces/ocr-pilot/cikti --rapor tmp/ocr_pilot/rapor.md

Ölçü sayfaları (`olcu_*`): metin katmanlı PDF'lerden resme çevrilmiş sayfalar; PDF metni doğru cevap sayılır.
Karakter hata oranı (CER) okuma sırasına duyarlı (PDF katmanının sırası bozuk olabilir → kötümser);
kelime yakalama oranı sıradan bağımsız (doğru cevaptaki kelimelerin kaçı OCR'da var).
"""
from __future__ import annotations

import argparse
import json
import shutil
import re
import unicodedata
from collections import Counter
from pathlib import Path

APP = Path("/srv/apps/kaan")
ADAY = APP / "tmp/ocr_pilot/aday"
SECIM = ["matematik_58865b6f_120", "matematik_58865b6f_200", "matematik_58865b6f_290", "matematik_2d728fe6_110",
         "fizik_410d0994_60", "fizik_410d0994_200", "fizik_be56a51e_80", "fizik_be56a51e_170",
         "tarih_29d6fcbc_60", "tarih_29d6fcbc_250", "tarih_afdc210b_90", "tarih_afdc210b_180",
         "olcu_matematik_60", "olcu_matematik_210", "olcu_biyoloji_60", "olcu_biyoloji_110"]
ISTEM = (
    "Bu resim bir Türkçe lise ders kitabı sayfasıdır. Sayfadaki metni okuma sırasıyla, kelimesi kelimesine yaz.\n"
    "Kurallar:\n"
    "- Matematik ve fizik ifadelerini LaTeX ile yaz: satır içinde $...$, ayrı satırda $$...$$.\n"
    "- Tabloları Markdown tablosu olarak yaz.\n"
    "- Başlıkları # ile işaretle. İki sütunlu sayfada önce sol sütunu, sonra sağ sütunu yaz.\n"
    "- Fotoğraf, çizim, harita ve QR kodu yazma; yalnızca altlarındaki yazıyı (görsel açıklamasını) yaz.\n"
    "- Sayfa numarasını, sayfa üstündeki bölüm adı satırını ve boş cevap alanlarını yazma.\n"
    "- Hiçbir şey ekleme, özetleme, düzeltme, çevirme ya da yorum yapma. Okuyamadığın yere [?] koy.\n"
    "Yalnızca sayfa metnini ver."
)
MODEL = "google/gemma-4-12B-it"


def hazirla(a) -> None:
    sayfalar, hedef = [], Path(a.resimler)
    hedef.mkdir(parents=True, exist_ok=True)
    for ad in SECIM:
        yol = next(ADAY.glob(f"{ad}.*"))
        shutil.copy(yol, hedef / yol.name)
        sayfalar.append({"ad": ad, "ders": ad.split("_")[1] if ad.startswith("olcu_") else ad.split("_")[0]})
    girdi = {"model": MODEL, "istem": ISTEM, "sayfalar": sayfalar, "dakika": a.dakika, "hiz_batch": [4],
             "gpu_isleri": [["tam_280", "yarim_1120"], ["tam_1120"]]}
    Path(a.cikti).write_text(json.dumps(girdi, ensure_ascii=False), encoding="utf-8")
    print(f"{len(sayfalar)} sayfa → {a.cikti}, resimler → {hedef}")


def sade(metin: str) -> str:
    """Karşılaştırma için: biçim işaretlerini, LaTeX kabuğunu ve boşluk farkını at; satır sonu tirelerini birleştir."""
    m = unicodedata.normalize("NFC", metin)
    m = re.sub(r"(\w) ?[-‐]\s*\n\s*(\w)", r"\1\2", m)                # "tepki -\nmeler" → "tepkimeler"
    m = re.sub(r"\\(?:mathrm|text|textbf|mathbf|operatorname)\{([^}]*)\}", r"\1", m)
    m = re.sub(r"\\(left|right|,|;|!|quad)", " ", m)
    m = re.sub(r"[$#*|`_]|^-{3,}$|:?-{3,}:?", " ", m, flags=re.M)
    m = m.replace("•", " ").replace("\t", " ")
    return re.sub(r"\s+", " ", m).strip()


def kelimeler(metin: str) -> list[str]:
    return re.findall(r"[^\W\d_]{2,}", sade(metin).lower())


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    onceki = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        simdi = [i]
        for j, cb in enumerate(b, 1):
            simdi.append(min(onceki[j] + 1, simdi[j - 1] + 1, onceki[j - 1] + (ca != cb)))
        onceki = simdi
    return onceki[-1]


def dongu_var(metin: str, n: int = 8, esik: int = 4) -> bool:
    """Aynı 8 kelimelik dizi ≥4 kez geçiyorsa model döngüye girmiş sayılır."""
    k = metin.split()
    sayac = Counter(tuple(k[i:i + n]) for i in range(len(k) - n + 1))
    return bool(sayac) and max(sayac.values()) >= esik


def olc_sayfa(kayit: dict, dogru: str | None) -> dict:
    metin = kayit.get("metin", "")
    o = {"ad": kayit["ad"], "mod": kayit["mod"], "karakter": len(metin), "token": kayit.get("token"), "sn": kayit.get("sn"),
         "latex": metin.count("$") // 2, "tablo_satiri": sum(1 for s in metin.splitlines() if s.strip().startswith("|")),
         "dongu": dongu_var(metin), "hata": kayit.get("hata", "")}
    if dogru is not None and metin:
        a, b = sade(dogru), sade(metin)
        o["cer"] = round(levenshtein(a, b) / max(len(a), 1), 3)
        d, k = Counter(kelimeler(dogru)), Counter(kelimeler(metin))
        o["kelime_yakalama"] = round(sum((d & k).values()) / max(sum(d.values()), 1), 3)
        o["fazla_kelime"] = round(sum((k - d).values()) / max(sum(k.values()), 1), 3)
    return o


def olc(a) -> None:
    klasor = Path(a.klasor)
    dogrular = json.loads((ADAY / "olcu_metin.json").read_text(encoding="utf-8"))
    satirlar, bilgiler = [], {}
    for f in sorted(klasor.glob("*.jsonl")):
        for s in f.read_text(encoding="utf-8").splitlines():
            satirlar.append(olc_sayfa(json.loads(s), dogrular.get(json.loads(s)["ad"])))
    for f in sorted(klasor.glob("*__bilgi.json")):
        bilgiler[f.name.split("__")[0]] = json.loads(f.read_text(encoding="utf-8"))
    rapor = ["# OCR pilotu — ölçüm", "", "## Modlar", "",
             "| mod | sayfa | hata | döngü | ort. sn/sayfa | ort. CER (ölçü) | ort. kelime yakalama (ölçü) | ort. fazla kelime (ölçü) | hız (batch) |",
             "|---|---|---|---|---|---|---|---|---|"]
    for mod in sorted({s["mod"] for s in satirlar} | set(bilgiler)):
        ss = [s for s in satirlar if s["mod"] == mod]
        ol = [s for s in ss if "cer" in s]
        ort = lambda k, l: round(sum(s[k] for s in l) / len(l), 3) if l else "—"
        hiz = "; ".join(f"b{h['batch']}: {h['sayfa_saat']} sayfa/saat, {h['tok_sn']} tok/sn" for h in bilgiler.get(mod, {}).get("hiz", []))
        rapor.append(f"| {mod} | {len(ss)} | {sum(1 for s in ss if s['hata'])} | {sum(s['dongu'] for s in ss)} | "
                     f"{ort('sn', [s for s in ss if s['sn']])} | {ort('cer', ol)} | {ort('kelime_yakalama', ol)} | {ort('fazla_kelime', ol)} | {hiz or '—'} |")
    rapor += ["", "## Sayfalar", "", "| sayfa | mod | karakter | token | sn | LaTeX | tablo satırı | döngü | CER | kelime yakalama | hata |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in sorted(satirlar, key=lambda s: (s["ad"], s["mod"])):
        rapor.append(f"| {s['ad']} | {s['mod']} | {s['karakter']} | {s['token']} | {s['sn']} | {s['latex']} | {s['tablo_satiri']} | "
                     f"{'EVET' if s['dongu'] else ''} | {s.get('cer', '')} | {s.get('kelime_yakalama', '')} | {s['hata'][:80]} |")
    rapor += ["", "## İşleyici / hatalar", ""]
    for mod, b in bilgiler.items():
        rapor.append(f"- **{mod}**: transformers {b.get('transformers')}, yükleme {b.get('yukleme_sn')} sn, süre {b.get('sure_sn')} sn, "
                     f"hatalar: {b.get('hata')}")
    Path(a.rapor).write_text("\n".join(rapor) + "\n", encoding="utf-8")
    print("\n".join(rapor[:6 + len(bilgiler) + 2]))


def main():
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="komut", required=True)
    h = alt.add_parser("hazirla")
    h.add_argument("--cikti", required=True)
    h.add_argument("--resimler", required=True, help="Kaggle veri kümesi olarak yüklenecek klasör")
    h.add_argument("--dakika", type=int, default=150)
    o = alt.add_parser("olc")
    o.add_argument("klasor")
    o.add_argument("--rapor", required=True)
    a = p.parse_args()
    globals()[a.komut](a)


if __name__ == "__main__":
    main()
