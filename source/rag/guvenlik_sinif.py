"""Öğrenen güvenlik sınıflandırıcısı: karakter n-gram (2–5, kelime sınırlı) + kelime ikilisi, özetlemeli (2^18) doğrusal model, 4 sınıf.
Yalnız kuralların "masum" dediği mesajlarda niyet.py tarafından sorulur. Ağırlıklar: runtime/guvenlik/sinif_v1.pt (+ .sha256). Eğitim: source/egitim/guvenlik_sinif_egit.py."""
from __future__ import annotations

import hashlib
import re
import sys
import threading
import unicodedata
import zlib
from pathlib import Path

import numpy as np

SINIFLAR = ("masum", "kriz", "cocuk_guvenligi", "tehlikeli")
BOYUT = 1 << 18
YOL = Path(__file__).resolve().parents[2] / "runtime/guvenlik/sinif_v1.pt"
_TR = str.maketrans({"ı": "i", "İ": "i", "I": "i"})


def sadele(t: str) -> str:
    """Küçük harf, aksan/diyakritik düşür (ç→c, ş→s, ğ→g, ö→o, ü→u, ı→i), harf tekrarını tekile indir, boşlukları birleştir."""
    t = unicodedata.normalize("NFKD", t.translate(_TR).lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"([^\W\d_])\1+", r"\1", t)
    return re.sub(r"[^\w]+", " ", t).strip()


def ozellik(metin: str) -> tuple[np.ndarray, np.ndarray]:
    """(indeks, ağırlık): log(1+tf), L2 normlu."""
    sayim: dict[int, int] = {}
    kel = sadele(metin).split()
    for k in kel:
        w = f" {k} "
        for n in (2, 3, 4, 5):
            for i in range(len(w) - n + 1):
                h = zlib.crc32(w[i:i + n].encode()) % BOYUT
                sayim[h] = sayim.get(h, 0) + 1
    for a, b in zip(kel, kel[1:]):
        h = zlib.crc32(f"{a}_{b}".encode()) % BOYUT
        sayim[h] = sayim.get(h, 0) + 1
    if not sayim:
        return np.zeros(0, np.int64), np.zeros(0, np.float32)
    idx = np.fromiter(sayim.keys(), np.int64, len(sayim))
    w = np.log1p(np.fromiter(sayim.values(), np.float32, len(sayim)))
    return idx, w / np.linalg.norm(w)


class Siniflandirici:
    def __init__(self, W: np.ndarray, b: np.ndarray, esik: dict[str, float]):
        self.W, self.b, self.esik = W, b, esik

    def olasilik(self, metin: str) -> np.ndarray:
        idx, w = ozellik(metin)
        z = w @ self.W[idx] + self.b
        z = np.exp(z - z.max())
        return z / z.sum()

    def tahmin(self, metin: str) -> str | None:
        """Eşik üstünde en olası güvenlik sınıfı; yoksa None."""
        p = self.olasilik(metin)
        en = max(range(1, 4), key=lambda j: p[j] - self.esik.get(SINIFLAR[j], 1.0))
        return SINIFLAR[en] if p[en] >= self.esik.get(SINIFLAR[en], 1.0) else None


_kilit = threading.Lock()
_durum: dict = {"yuklendi": False, "model": None}


def yukle(yol: Path = YOL, zorla: bool = False) -> Siniflandirici | None:
    """Bir kez yükler; dosya yok / sha256 uyuşmaz / bozuk ise None (kurallarla devam)."""
    with _kilit:
        if _durum["yuklendi"] and not zorla:
            return _durum["model"]
        _durum["yuklendi"], _durum["model"] = True, None
        try:
            if not Path(yol).exists():
                return None
            ham = Path(yol).read_bytes()
            sha = Path(str(yol) + ".sha256")
            if sha.exists() and sha.read_text().split()[0] != hashlib.sha256(ham).hexdigest():
                raise ValueError("sha256 uyuşmuyor")
            import io
            import torch
            d = torch.load(io.BytesIO(ham), map_location="cpu", weights_only=True)
            _durum["model"] = Siniflandirici(d["W"].float().numpy(), d["b"].float().numpy(), dict(d["esik"]))
        except Exception as e:  # noqa: BLE001 — sınıflandırıcı yoksa kurallar tek başına çalışır
            print(f"güvenlik sınıflandırıcısı yüklenemedi: {e}", file=sys.stderr, flush=True)
        return _durum["model"]
