"""Belge analizi çekirdeği: pasajlara bölme, bellekte süreli depo, BM25 arama, çıkarımsal özet.
Sözleşme: products/BELGE_SOZLESMESI.md. Belge metni yalnız bellekte durur; diske, loga ya da yedeğe YAZILMAZ."""
from __future__ import annotations

import math
import re
import secrets
import sys
import threading
import time
from collections import Counter, OrderedDict

sys.path.insert(0, "/srv/apps/kaan/source")
from cekirdek.metin import turkce_kucuk  # noqa: E402
from rag.komut_sablonu import KAYNAK_KARAKTER, kes  # noqa: E402
from rag.metinler import DUR, kelimeler, kok, sorgu_terimleri  # noqa: E402

PASAJ_HEDEF = 400
TTL_SN = 2 * 3600
EN_FAZLA_BELGE = 200
BELGE_KARAKTER = 300_000
PARCA_KARAKTER = 24_000
BILMIYOR_BELGE = "Bu bilgi belgede geçmiyor."

CUMLE_SONU = re.compile(r"(?<=[.!?…])\s+")
PARAGRAF = re.compile(r"\n\s*\n")
OZET_NIYETI = re.compile(r"özet|ne anlat|kısaca anlat|ana fikir|ana konu|neyle ilgili|ne hakkında(?:dır)?\s*\??$")


class BelgeYok(Exception):
    """Bilinmeyen ya da süresi dolmuş belge kimliği."""


class BelgeBuyuk(Exception):
    """Belge ya da parça sınırı aşıldı."""


def _cumleler(metin: str) -> list[str]:
    """Cümlelere böler; PASAJ_HEDEF'ten uzun cümle sözcük sınırında KAYNAK_KARAKTER'e uyacak kadar bölünür."""
    sonuc = []
    for c in CUMLE_SONU.split(metin.strip()):
        c = " ".join(c.split())
        while len(c) > KAYNAK_KARAKTER:
            kes_yeri = c.rfind(" ", 0, KAYNAK_KARAKTER)
            kes_yeri = kes_yeri if kes_yeri > 0 else KAYNAK_KARAKTER
            sonuc.append(c[:kes_yeri])
            c = c[kes_yeri:].strip()
        if c:
            sonuc.append(c)
    return sonuc


def parcala(metin: str) -> list[str]:
    """Metni ~400 karakterlik (en çok KAYNAK_KARAKTER) pasajlara böler; paragraf ve cümle sınırına saygılıdır."""
    pasajlar, su = [], ""
    for paragraf in PARAGRAF.split(metin):
        ilk = True
        for c in _cumleler(paragraf):
            yeni_paragraf = ilk and su
            ilk = False
            if su and (len(su) + 1 + len(c) > PASAJ_HEDEF or (yeni_paragraf and len(su) >= PASAJ_HEDEF // 2)):
                pasajlar.append(su)
                su = ""
            su = f"{su} {c}" if su else c
    if su:
        pasajlar.append(su)
    return pasajlar


def sayfali_parcala(metin: str) -> list[tuple[str, int | None]]:
    """[(pasaj, sayfa)]: metinde "\\f" (sayfa ayracı) varsa sayfa 1'den sayılır, yoksa None."""
    sayfalar = metin.split("\f")
    return [(p, k if len(sayfalar) > 1 else None) for k, s in enumerate(sayfalar, 1) for p in parcala(s)]


def ozet_niyeti(mesaj: str) -> bool:
    return bool(OZET_NIYETI.search(turkce_kucuk(mesaj)))


def ozet(parcalar: list[str], n: int = 5) -> list[str]:
    """Çıkarımsal özet: sözcük sıklığı puanı (uzunluğa kök normalizasyonlu) + ilk pasajlara hafif konum ağırlığı.
    En iyi n cümle belgedeki sırasıyla döner. Model yok."""
    cumleler = [(c, k) for k, p in enumerate(parcalar) for c in _cumleler(p) if len(c) >= 25]
    terimler = [{kok(w) for w in kelimeler(c) if w not in DUR and len(w) > 2} for c, _ in cumleler]
    tf = Counter(t for ts in terimler for t in ts)
    puan = [(sum(tf[t] for t in ts) / math.sqrt(len(ts)) * (1 + 0.3 / (1 + k)) if ts else 0, i)
            for i, ((_, k), ts) in enumerate(zip(cumleler, terimler))]
    secilen = sorted(i for _, i in sorted(puan, reverse=True)[:n])
    return [kes(cumleler[i][0], 300) for i in secilen]


class _Dizin:
    """Basit BM25 (k1=1.5, b=0.75): pasaj başına kök sayımları."""

    def __init__(self, pasajlar: list[str]):
        self.sayimlar = [Counter(kok(w) for w in kelimeler(p)) for p in pasajlar]
        self.uzunluk = [sum(s.values()) for s in self.sayimlar]
        self.ort = (sum(self.uzunluk) / len(pasajlar)) or 1
        self.df = Counter(t for s in self.sayimlar for t in s)

    def puanla(self, terimler: list[str]) -> list[tuple[float, int]]:
        n, sonuc = len(self.sayimlar), []
        for i, s in enumerate(self.sayimlar):
            p = 0.0
            for t in terimler:
                if t in s:
                    idf = math.log((n - self.df[t] + 0.5) / (self.df[t] + 0.5) + 1)
                    p += idf * s[t] * 2.5 / (s[t] + 1.5 * (0.25 + 0.75 * self.uzunluk[i] / self.ort))
            if p > 0:
                sonuc.append((p, i))
        return sorted(sonuc, key=lambda x: (-x[0], x[1]))


class BelgeDeposu:
    """Bellek içi, süreli (son kullanımdan 2 saat), en fazla 200 belge (LRU)."""

    def __init__(self):
        self._kilit = threading.Lock()
        self._belgeler: OrderedDict[str, dict] = OrderedDict()

    @staticmethod
    def _simdi() -> float:
        return time.time()

    def _temizle(self) -> None:                       # kilit tutulurken çağrılır
        simdi = self._simdi()
        for k in [k for k, b in self._belgeler.items() if b["son"] + TTL_SN <= simdi]:
            del self._belgeler[k]

    def _bul(self, belge_id: str) -> dict:             # kilit tutulurken çağrılır; kullanımı tazeler
        self._temizle()
        b = self._belgeler.get(belge_id)
        if b is None:
            raise BelgeYok(belge_id)
        b["son"] = self._simdi()
        self._belgeler.move_to_end(belge_id)
        return b

    @staticmethod
    def _denetle(metin: str) -> None:
        if not metin.strip():
            raise ValueError("Metin boş.")
        if len(metin) > PARCA_KARAKTER:
            raise BelgeBuyuk("Parça en fazla 24.000 karakter olabilir.")

    def olustur(self, ad: str, metin: str) -> dict:
        self._denetle(metin)
        with self._kilit:
            self._temizle()
            while len(self._belgeler) >= EN_FAZLA_BELGE:
                self._belgeler.popitem(last=False)     # en eski kullanılan
            belge_id = secrets.token_urlsafe(16)
            b = {"ad": ad, "metin": [metin], "karakter": len(metin), "hazir": False, "son": self._simdi()}
            self._belgeler[belge_id] = b
            return {"belge_id": belge_id, "karakter": b["karakter"], "bitis": int(b["son"] + TTL_SN)}

    def ekle(self, belge_id: str, metin: str) -> int:
        self._denetle(metin)
        with self._kilit:
            b = self._bul(belge_id)
            if b["karakter"] + len(metin) > BELGE_KARAKTER:
                raise BelgeBuyuk("Belge en fazla 300.000 karakter olabilir.")
            b["metin"].append(metin)
            b["karakter"] += len(metin)
            b["hazir"] = False
            return b["karakter"]

    def hazirla(self, belge_id: str) -> dict:
        with self._kilit:
            b = self._bul(belge_id)
            sayfali = sayfali_parcala("".join(b["metin"]))
            if not sayfali:
                raise ValueError("Belgede okunabilir metin yok.")
            b["parcalar"] = sayfali
            b["dizin"] = _Dizin([p for p, _ in sayfali])
            b["ozet"] = ozet([p for p, _ in sayfali])
            b["hazir"] = True
            return {"belge_id": belge_id, "parca_sayisi": len(sayfali), "karakter": b["karakter"], "ozet": b["ozet"],
                    "bitis": int(b["son"] + TTL_SN)}

    def ara(self, belge_id: str, soru: str, n: int = 3) -> list[dict]:
        """En ilgili n pasaj [{parca, sayfa, metin}]; soru terimleri hiçbir pasajda geçmiyorsa []."""
        with self._kilit:
            b = self._bul(belge_id)
            if not b["hazir"]:
                raise ValueError("Belge hazır değil.")
            sirali = b["dizin"].puanla(sorgu_terimleri(soru))[:n]
            return [{"parca": i, "sayfa": b["parcalar"][i][1], "metin": b["parcalar"][i][0]} for _, i in sirali]

    def sil(self, belge_id: str) -> None:
        with self._kilit:
            self._belgeler.pop(belge_id, None)

    def al(self, belge_id: str) -> dict:
        with self._kilit:
            return dict(self._bul(belge_id))
