"""OGM Materyal etkileşimli kitap paketlerini (etki_*.zip) ayıklar: künye, derse göre ayırma, hazır metin, ek PDF'ler.

Paket yapısı (2026-10-18'de incelendi): `files/offline-manifest.json` (kitap adı, sayfa aralığı, etkileşimli öğeler),
`files/pages/<n>.webp` (sayfalar RESİM; metin katmanı yok → OCR gerekir), `files/apps/<id>/index.html` (etkileşimli öğeler:
"Soru Çözümü", "Bilgi Kartı"… → hazır Türkçe metin), ekli PDF'ler ve videolar.
Kaynak ve izin: data/kaynak/meb/BENIOKU.md (kullanıcı beyanı), lisans tablosu docs/veri/veri_lisanslari.md §C.

  PYTHONPATH=source python -m veri.ogm_paket <paketlerin klasörü> --cikti data/kaynak/meb/ayiklanmis
"""
from __future__ import annotations

import argparse
import csv
import html
import io
import json
import re
import zipfile
from pathlib import Path

DERSLER = (("matematik", "matematik"), ("fizik", "fizik"), ("kimya", "kimya"), ("biyoloji", "biyoloji"),
           ("tarih", "tarih"), ("coğrafya", "cografya"), ("fen bilimleri", "fen"), ("edebiyat", "edebiyat"))
EN_AZ_METIN = 20          # bundan kısa öğe metni (boş kart, yalnız düğme) atlanır
EN_COK_METIN = 100_000    # bundan uzun "metin" gerçek öğe metni değildir (gömülü veri kalıntısı)
PDF_BELLEK = 1_000_000_000   # ek PDF alt sürecinin bellek sınırı (bayt): pypdf bazı PDF'lerde GB'larca bellek yedi (2026-10-18 OOM)
PDF_SURE = 180               # ek PDF başına en fazla saniye


def html_metin(kaynak: str) -> str:
    """HTML → düz metin (betik ve stil atılır, boşluklar tekleşir)."""
    t = re.sub(r"data:[^\s\"')]{200,}", " ", kaynak)          # gömülü resim/video (base64) metin değildir
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S | re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    # Satırlara bölünmüş gömülü veri (base64 vb.) "data:" ile başlamayabilir: Türkçe sözcük 40 harfi geçmez, uzun parçalar atılır
    t = re.sub(r"\S{41,}", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def ders_bul(baslik: str) -> tuple[str, bool]:
    """Kitap adından (ders, fen_lisesi_mi). Türkçe küçük harf: İ → i."""
    k = baslik.replace("İ", "i").replace("I", "ı").lower()
    ders = next((ad for anahtar, ad in DERSLER if anahtar in k), "diger")
    return ders, "fen lisesi" in k


def _manifest(z: zipfile.ZipFile) -> dict:
    return json.loads(z.read("files/offline-manifest.json"))


def paket_bilgisi(yol: Path) -> dict:
    with zipfile.ZipFile(yol) as z:
        m, adlar = _manifest(z), z.namelist()
    kitap, aralik = m.get("book") or {}, m.get("pageRange") or {}
    ders, fen = ders_bul(kitap.get("title") or "")
    siniflar = sorted({str((o.get("uygulama") or {}).get("sinifid")) for o in m.get("ogeler") or []
                       if isinstance(o.get("uygulama"), dict) and (o["uygulama"].get("sinifid"))})
    return {"paket": Path(yol).name, "kitap_id": kitap.get("id"), "baslik": kitap.get("title"), "ders": ders,
            "fen_lisesi": fen, "sayfa_sayisi": int(aralik.get("end", 0)) - int(aralik.get("start", 1)) + 1,
            "sayfa_resmi": sum(1 for a in adlar if re.fullmatch(r"files/pages/\d+\.webp", a)),
            "ek_pdf": sum(1 for a in adlar if a.lower().endswith(".pdf")),
            "video": sum(1 for a in adlar if a.lower().endswith(".mp4")),
            "oge": len(m.get("ogeler") or []), "sinif_kimlikleri": siniflar}


def uygulama_metinleri(yol: Path) -> list[dict]:
    """Etkileşimli öğelerin metinleri: [{"sayfa", "tur", "metin"}], sayfa sırasıyla; boş ve yinelenen atlanır."""
    sonuc, gorulen = [], set()
    with zipfile.ZipFile(yol) as z:
        adlar = set(z.namelist())
        for o in _manifest(z).get("ogeler") or []:
            url = o.get("offlineUrl")
            if not url or f"files/{url}" not in adlar:
                continue
            ham = z.read(f"files/{url}")
            if b"\x00" in ham[:65536]:          # "index.html" adlı ama ikili (video) dosya: metin değil (2026-10-18, 114 MB'lık örnek)
                continue
            ham = re.sub(rb"[A-Za-z0-9+/=\r\n]{400,}", b" ", ham)   # gömülü veri metne çevrilmeden atılır (bellek)
            metin = html_metin(ham.decode("utf-8", "replace"))
            if (len(metin) < EN_AZ_METIN or len(metin) > EN_COK_METIN or metin.count("\ufffd") > len(metin) // 1000
                    or metin in gorulen):
                continue
            gorulen.add(metin)
            sayfa = str(o.get("sayfano") or "")
            sonuc.append({"sayfa": int(sayfa) if sayfa.isdigit() else None, "tur": o.get("baslik"), "metin": metin})
    return sorted(sonuc, key=lambda x: (x["sayfa"] is None, x["sayfa"] or 0))


def _pdf_isci(veri: bytes, kuyruk) -> None:
    """Alt süreç: bellek sınırı koyup PDF metnini çıkarır (sınır aşılırsa yalnız bu süreç ölür)."""
    import resource
    import warnings
    resource.setrlimit(resource.RLIMIT_AS, (PDF_BELLEK, PDF_BELLEK))
    warnings.filterwarnings("ignore")
    try:
        from pypdf import PdfReader
        r = PdfReader(io.BytesIO(veri))
        kuyruk.put((len(r.pages), "\n".join((s.extract_text() or "") for s in r.pages).strip(), None))
    except BaseException as e:  # noqa: BLE001 — MemoryError dahil
        kuyruk.put((0, "", f"{type(e).__name__}: {str(e)[:150]}"))


def pdf_metni(veri: bytes) -> tuple[int, str, str | None]:
    """(sayfa, metin, hata). Ayrı süreçte, PDF_BELLEK ve PDF_SURE sınırıyla."""
    import multiprocessing as mp
    import queue as kuyruk_mod
    ctx = mp.get_context("spawn")       # temiz, küçük süreç: büyük ana süreci kopyalamaz (fork + bellek sınırı hemen taşıyordu)
    k = ctx.Queue()
    s = ctx.Process(target=_pdf_isci, args=(veri, k))
    s.start()
    try:
        sonuc = k.get(timeout=PDF_SURE)
    except kuyruk_mod.Empty:
        sonuc = (0, "", "süre veya bellek sınırı aşıldı")
    s.join(5)
    if s.is_alive():
        s.kill()
    return sonuc


def ek_pdf_metinleri(yol: Path) -> list[dict]:
    """Paketteki ek PDF'lerin metin katmanı (taranmışsa metin boş döner → OCR listesine)."""
    sonuc = []
    with zipfile.ZipFile(yol) as z:
        for ad in z.namelist():
            if ad.lower().endswith(".pdf"):
                sayfa, metin, hata = pdf_metni(z.read(ad))
                sonuc.append({"dosya": ad, "sayfa": sayfa, "metin": metin} | ({"hata": hata} if hata else {}))
    return sonuc


def _yaz_jsonl(yol: Path, satirlar: list[dict]):
    with open(yol, "w", encoding="utf-8") as f:
        for s in satirlar:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")


def ayikla(klasor: Path, cikti: Path) -> list[dict]:
    """Her paketi `<cikti>/<ders>/<kitap_id[:8]>/` altına: kitap.json, ogeler.jsonl, ek_pdf.jsonl; üstte katalog.csv."""
    katalog = []
    for p in sorted(Path(klasor).glob("etki_*.zip")):
        b = paket_bilgisi(p)
        hedef = cikti / b["ders"] / (b["kitap_id"] or p.stem)[:8]
        hedef.mkdir(parents=True, exist_ok=True)
        ogeler, ekler = uygulama_metinleri(p), ek_pdf_metinleri(p)
        b.update(oge_metni_karakter=sum(len(o["metin"]) for o in ogeler),
                 ek_pdf_metni_karakter=sum(len(e["metin"]) for e in ekler), kaynak_yolu=str(p))
        (hedef / "kitap.json").write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8")
        _yaz_jsonl(hedef / "ogeler.jsonl", ogeler)
        _yaz_jsonl(hedef / "ek_pdf.jsonl", ekler)
        katalog.append(b)
        print(f"{b['ders']:10} {b['baslik'][:40]:40} sayfa {b['sayfa_sayisi']:4} öğe metni {b['oge_metni_karakter']:7} ek PDF {b['ek_pdf_metni_karakter']:7}")
    alanlar = ["ders", "baslik", "fen_lisesi", "sayfa_sayisi", "sayfa_resmi", "oge", "oge_metni_karakter", "ek_pdf",
               "ek_pdf_metni_karakter", "video", "kitap_id", "paket"]
    with open(cikti / "katalog.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=alanlar, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(katalog, key=lambda b: (b["ders"], b["baslik"])))
    return katalog


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("klasor", type=Path)
    a.add_argument("--cikti", type=Path, required=True)
    g = a.parse_args()
    ayikla(g.klasor, g.cikti)
