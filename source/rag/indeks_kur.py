#!/usr/bin/env python3
"""Çok kaynaklı SQLite FTS5 arama dizini (ücretsiz, yalnızca CPU/disk): Vikipedi + Vikisözlük + Vikikaynak.

data/rag/bilgi.db:
  pasaj(id, baslik, govde, giris, onem, kaynak)  — okunabilir pasajlar (giriş pasajı giris=1; onem = madde uzunluğu)
  ara   (FTS5, içeriksiz)                        — baslik_kok, govde_kok, etiket  (bm25 sıralama; etiket = kaynak süzgeci)
  baslik(anahtar, kaynak, ilk_id)                — tam başlık eşleşmesi (kaynak başına)
Önce data/rag/bilgi.yeni.db'ye yazılır, bitince bilgi.db'nin yerine geçer (çalışan API kesintisiz okur).
Kullanım: runtime/venv/bin/python source/rag/indeks_kur.py
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
import time
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, "/srv/apps/kaan/source")
sys.path.insert(0, "/srv/apps/kaan/source/toplayicilar")
from kalite import ISARET_ARTIGI, YABANCI_ALFABE, paragraflari_suz, turkce_puani  # noqa: E402
from rag.metinler import baslik_anahtari, kok_dizgisi  # noqa: E402

KAYNAK_VIKIPEDI = Path("/srv/apps/kaan/data/kaynak/vikipedi")
HAM_SOZLUK = Path("/srv/apps/kaan/data/ham/vikisozluk.jsonl")
HAM_VIKIKAYNAK = Path("/srv/apps/kaan/data/ham/vikikaynak.jsonl")
DB = Path("/srv/apps/kaan/data/rag/bilgi.db")
YENI = DB.with_suffix(".yeni.db")
ATLA = re.compile(r"(listesi|Listesi|anlam ayrımı|^\d+$|^Liste|:)")
KUYRUK = re.compile(r"^\s*(Kaynakça|Kaynaklar|Dış bağlantılar|Ayrıca bakınız|Notlar|Dipnotlar|Konuyla ilgili yayınlar|"
                    r"İleri okumalar|Bibliyografya|Diskografi|Filmografi|Galeri)\s*$", re.MULTILINE)
EN_FAZLA_PASAJ = 6      # Vikipedi maddesi başına
PASAJ_BOYU = 750        # karakter
VIKIKAYNAK_EN_FAZLA = 14


def giris_paragrafi(metin: str) -> str | None:
    """Maddenin ilk paragrafı: tanım cümlesini taşıdığı için sıkı süzgece takılsa bile dahil edilir (hafif kontrollerle)."""
    for p in metin.split("\n"):
        p = re.sub(r"\s+", " ", p).strip()
        if len(p) < 60:
            continue
        # Latin dışı alfabeli (Osmanlıca, Arapça, Kiril...) parantezleri at; yabancı özel adlar (World of Warcraft) serbest.
        p = re.sub(r"\s*\([^()]*\)", lambda m: "" if YABANCI_ALFABE.search(m.group(0)) else m.group(0), p)
        p = re.sub(r"\s*;\s*[–-]", " –", p)
        if ISARET_ARTIGI.search(p) or YABANCI_ALFABE.search(p) or turkce_puani(p) < 0.06:
            return None
        if len(p) > PASAJ_BOYU + 150:                      # cümle sınırında kes
            kes = p.rfind(". ", 0, PASAJ_BOYU + 150)
            p = p[: kes + 1] if kes > 200 else p[: PASAJ_BOYU + 150]
        return p
    return None


def vikipedi_pasajlari(metin: str) -> list[str]:
    metin = KUYRUK.split(metin, maxsplit=1)[0]
    giris = giris_paragrafi(metin)
    paragraflar = [p for p in paragraflari_suz(metin) if not giris or p[:60] != giris[:60]]
    cikti, mevcut = ([giris] if giris else []), ""
    for p in paragraflar:
        if mevcut and len(mevcut) + len(p) > PASAJ_BOYU:
            cikti.append(mevcut)
            mevcut = ""
        mevcut = (mevcut + " " + p).strip()
        if len(cikti) >= EN_FAZLA_PASAJ:
            break
    if mevcut and len(cikti) < EN_FAZLA_PASAJ:
        cikti.append(mevcut)
    return cikti


def vikipedi_kaynagi():
    """(baslik, [pasajlar], onem) üretir."""
    for dosya in sorted(KAYNAK_VIKIPEDI.glob("*.parquet")):
        for grup in pq.ParquetFile(dosya).iter_batches(batch_size=4000, columns=["title", "text"]):
            for baslik, metin in zip(grup.column("title").to_pylist(), grup.column("text").to_pylist()):
                if ATLA.search(baslik):
                    continue
                ps = vikipedi_pasajlari(metin)
                if ps:
                    yield baslik, ps, len(metin)
        print(f"  {dosya.name} bitti", flush=True)


def vikisozluk_kaynagi():
    """Her sözlük girdisi tek pasaj: 'sözcük\\n1. (ad) tanım\\n   Örnek: ...'. Önem sabit (genel bilgi maddelerinin altında)."""
    for satir in open(HAM_SOZLUK, encoding="utf-8"):
        sayfa = json.loads(satir)["metin"]
        for girdi in sayfa.split("\n\n"):
            ilk, _, govde = girdi.partition("\n")
            if not govde or len(ilk) > 60 or ISARET_ARTIGI.search(girdi):
                continue
            yield ilk.strip(), [girdi.strip()[:900]], 1500


def vikikaynak_kaynagi():
    """Eserler (türkü, şiir, kanun, antlaşma, ...): satırlar korunarak ~750 karakterlik parçalara bölünür."""
    for satir in open(HAM_VIKIKAYNAK, encoding="utf-8"):
        metin = json.loads(satir)["metin"]
        baslik, _, govde = metin.partition("\n\n")
        parcalar, mevcut = [], ""
        for s in govde.split("\n"):
            if mevcut and len(mevcut) + len(s) > PASAJ_BOYU:
                parcalar.append(mevcut.strip())
                mevcut = ""
            mevcut += s + "\n"
            if len(parcalar) >= VIKIKAYNAK_EN_FAZLA:
                break
        if mevcut.strip() and len(parcalar) < VIKIKAYNAK_EN_FAZLA:
            parcalar.append(mevcut.strip())
        if parcalar:
            yield baslik.strip(), parcalar, min(len(govde), 20000)


# Kaynak süzgeci FTS'in içinde (JOIN yok): etiket sütunu 'kvikipedi' gibi tek bir belirteç taşır; bm25'te ağırlığı 0'dır.
ETIKET = {"Vikipedi": "kvikipedi", "Vikisözlük": "kvikisozluk", "Vikikaynak": "kvikikaynak"}
KAYNAKLAR = [("Vikipedi", vikipedi_kaynagi), ("Vikisözlük", vikisozluk_kaynagi), ("Vikikaynak", vikikaynak_kaynagi)]


def kur(kaynaklar, db: Path = DB) -> None:
    """kaynaklar: [(ad, üreteç_fonksiyonu)]; üreteç (baslik, [pasajlar], onem) verir. db'ye atomik yazar."""
    yeni = db.with_suffix(".yeni.db")
    db.parent.mkdir(parents=True, exist_ok=True)
    yeni.unlink(missing_ok=True)
    c = sqlite3.connect(yeni)
    c.executescript("""
        PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
        CREATE TABLE pasaj(id INTEGER PRIMARY KEY, baslik TEXT, govde TEXT, giris INTEGER, onem INTEGER, kaynak TEXT);
        CREATE VIRTUAL TABLE ara USING fts5(baslik_kok, govde_kok, etiket, content='', tokenize='unicode61 remove_diacritics 0');
        CREATE TABLE baslik(anahtar TEXT, kaynak TEXT, ilk_id INTEGER, PRIMARY KEY(anahtar, kaynak));
    """)
    t0, id_ = time.time(), 0
    for ad, uretec in kaynaklar:
        madde, satirlar, fts, basliklar = 0, [], [], []

        def bosalt():
            c.executemany("INSERT INTO pasaj VALUES (?,?,?,?,?,?)", satirlar)
            c.executemany("INSERT INTO ara(rowid, baslik_kok, govde_kok, etiket) VALUES (?,?,?,?)", fts)
            c.executemany("INSERT OR IGNORE INTO baslik VALUES (?,?,?)", basliklar)
            c.commit()
            satirlar.clear(); fts.clear(); basliklar.clear()

        for baslik, ps, onem in uretec():
            madde += 1
            bk = kok_dizgisi(baslik)
            for n, p in enumerate(ps):
                id_ += 1
                satirlar.append((id_, baslik, p, 1 if n == 0 else 0, onem, ad))
                fts.append((id_, bk, kok_dizgisi(p), ETIKET[ad]))
                if n == 0:
                    basliklar.append((baslik_anahtari(baslik), ad, id_))
            if len(satirlar) >= 20000:
                bosalt()
                print(f"{ad}: {madde} madde, {id_} pasaj, {time.time() - t0:.0f} sn", flush=True)
        bosalt()
        print(f"== {ad} bitti: {madde} madde, toplam {id_} pasaj, {time.time() - t0:.0f} sn", flush=True)
    c.execute("INSERT INTO ara(ara) VALUES('optimize')")
    c.execute("CREATE INDEX pasaj_kaynak ON pasaj(kaynak)")
    c.commit()
    c.close()
    yeni.replace(db)                                       # atomik yer değiştirme
    print(f"bitti: {id_} pasaj, {db.stat().st_size / 1e6:.0f} MB, {time.time() - t0:.0f} sn", flush=True)


def main():
    kur(KAYNAKLAR, DB)


if __name__ == "__main__":
    main()
