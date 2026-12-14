"""FineWeb-2 Türkçe (tur_Latn) -> data/ham/web.jsonl

Kaynak: HuggingFaceFW/fineweb-2 (ODC-By 1.0). Zaten dil tespiti ve kalite süzgecinden
geçmiş web metni; biz üstüne daha sıkı Türkçe/kalite süzgeci uygularız:
  * yalnızca kaliteli Türkçe paragraflar; en az 3 paragraf ve 500 karakter
  * bahis/reklam/yetişkin/e-ticaret kalıpları içeren sayfa tamamen atılır
  * yinelenen belgeler (ilk 300 karakterin özeti) atılır
Akış (streaming) ile okunur; 5 GB'lık dosyalar indirilmez.

Kullanım: runtime/venv/bin/python source/toplayicilar/fineweb.py [--en-fazla-mb 80]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from datasets import load_dataset

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kalite import paragraflari_suz  # noqa: E402

HEDEF = Path("/srv/apps/kaan/data/ham/web.jsonl")
KARA_LISTE = re.compile(
    r"bahis|casino|kumar|iddaa|slot|bonus|escort|porno|sex|seks|erotik|viagra|kredi kartı|"
    r"sepete ekle|kargo|indirim kodu|kupon|tıklayın|tıkla|üye ol|abone ol|çerez|cookie|"
    r"şikayetvar|whatsapp|telegram|takipçi|beğeni satın|hack|crack|apk|"
    # kanıtsız sağlık / batıl inanç içerikleri: model bunları gerçek bilgi sanmasın
    r"neye iyi gelir|iyi gelir mi|faydaları nelerdir|mucize|şifa|kür |zayıflama|kilo ver|"
    r"rüyada|rüya tabiri|burç|fal |astroloji|büyü bozma|muska",
    re.IGNORECASE,
)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--en-fazla-mb", type=float, default=80)
    a = p.parse_args()

    ds = load_dataset("HuggingFaceFW/fineweb-2", "tur_Latn", split="train", streaming=True)
    gorulen, toplam, n, alinan = set(), 0, 0, 0
    HEDEF.parent.mkdir(parents=True, exist_ok=True)
    with open(HEDEF, "w", encoding="utf-8") as f:
        for ornek in ds:
            n += 1
            metin = ornek["text"]
            if KARA_LISTE.search(metin):
                continue
            paragraflar = paragraflari_suz(metin)
            govde = "\n".join(paragraflar)
            if len(paragraflar) < 3 or len(govde) < 500:
                continue
            ozet = hashlib.md5(govde[:300].encode()).digest()
            if ozet in gorulen:
                continue
            gorulen.add(ozet)
            f.write(json.dumps({"metin": govde, "kaynak": "fineweb2"}, ensure_ascii=False) + "\n")
            alinan += 1
            toplam += len(govde)
            if alinan % 5000 == 0:
                print(f"{n} belge tarandı, {alinan} alındı (%{100 * alinan / n:.0f}), {toplam / 1e6:.1f} MB", flush=True)
            if toplam > a.en_fazla_mb * 1e6:
                break
    print(f"bitti: {n} tarandı, {alinan} alındı, {toplam / 1e6:.1f} MB -> {HEDEF}")


if __name__ == "__main__":
    main()
    # HF akış (streaming) iş parçacıkları normal çıkışı kilitleyebilir; veri yazıldı, zorla çık.
    import os
    os._exit(0)
