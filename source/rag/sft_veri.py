#!/usr/bin/env python3
"""RAG ince ayar verisi (data/sohbet_rag/rag_sft.jsonl).

Her örnek: sistem(RAG) + kullanıcı("Kaynak 1 (...): ... Soru: ...") -> asistan(cevap).
Kaynaklar gerçek arama (Arayici) ile bulunur; doğru madde bulunamazsa hedef = "Verilen kaynaklarda bu bilgi yok.".
Ek olarak %10 kasıtlı "kaynakta yok" örneği (doğru madde dışlanır). Sağ olduğu anlaşılan kişiler alınmaz.
"""
from __future__ import annotations

import json
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, "/srv/apps/kaan/source")
sys.path.insert(0, "/srv/apps/kaan/source/toplayicilar")
from rag.ara import Arayici  # noqa: E402
from rag.komut_sablonu import BILMIYOR, SISTEM_RAG, kullanici_mesaji  # noqa: E402
from vikipedi_qa import (BOZUK_NOKTALAMA, CUMLE_BOL, KISALTMA_SONU, SORU_KIMDIR, SORU_NEDIR,  # noqa: E402
                         kisi_durumu, temizle)

HEDEF = Path("/srv/apps/kaan/data/sohbet_rag/rag_sft.jsonl")
N_HEDEF = 48_000
EN_AZ_ONEM = 3000
KASITLI_YOK = 0.10


def norm(x: str) -> str:
    """Karşılaştırma için: parantezleri at, boşlukları sadeleştir, küçük harfe çevir."""
    x = re.sub(r"\s*\([^()]*\)", "", x)
    return re.sub(r"\s+", " ", x).strip().lower()


def cumleler(p: str) -> list[str]:
    cikti, tampon = [], ""
    for parca in CUMLE_BOL.split(p):
        tampon = (tampon + " " + parca).strip() if tampon else parca
        if not KISALTMA_SONU.search(tampon.split()[-1] if tampon.split() else ""):
            cikti.append(tampon)
            tampon = ""
    return cikti


def main():
    rnd = random.Random(99)
    a = Arayici()
    adaylar = a.c.execute(
        "SELECT id, baslik, govde, onem FROM pasaj WHERE giris=1 AND onem>=? AND baslik NOT LIKE '%,%'", (EN_AZ_ONEM,)).fetchall()
    rnd.shuffle(adaylar)
    print(f"{len(adaylar)} aday madde", flush=True)
    HEDEF.parent.mkdir(parents=True, exist_ok=True)
    n = {"cevapli": 0, "bulunamadi": 0, "kasitli": 0, "atlanan": 0}
    t0 = time.time()
    with open(HEDEF, "w", encoding="utf-8") as f:
        for pid, baslik, govde, onem in adaylar:
            if sum(n.values()) - n["atlanan"] >= N_HEDEF:
                break
            c = cumleler(govde)
            if not c or kisi_durumu(c[0]) == "kisi_sag":
                n["atlanan"] += 1
                continue
            ilk = temizle(c[0])
            if not (45 <= len(ilk) <= 330) or BOZUK_NOKTALAMA.search(ilk):
                n["atlanan"] += 1
                continue
            cevap = ilk
            if len(c) > 1 and rnd.random() < 0.3:
                ikinci = temizle(c[1])
                if 40 <= len(ikinci) <= 220 and not BOZUK_NOKTALAMA.search(ikinci):
                    cevap += " " + ikinci
            kisi = kisi_durumu(c[0]) == "kisi_olu"
            soru = rnd.choice(SORU_KIMDIR if kisi else SORU_NEDIR).format(t=baslik)
            kasitli = rnd.random() < KASITLI_YOK
            kaynaklar = a.ara(soru, k=3, haric={baslik} if kasitli else None)
            if not kasitli and not any(k["baslik"] == baslik for k in kaynaklar):
                # arama doğru maddeyi bulamadı: kaynakta cevap yok
                hedef, tur = BILMIYOR, "bulunamadi"
            elif kasitli:
                hedef, tur = BILMIYOR, "kasitli"
            else:
                hedef, tur = cevap, "cevapli"
            if not kaynaklar:
                n["atlanan"] += 1
                continue
            if tur == "cevapli":                 # cevap, DOĞRU maddenin görünen kaynak metninde gerçekten olmalı
                from rag.komut_sablonu import kes
                gorunen = norm(" ".join(kes(k["govde"]) for k in kaynaklar if k["baslik"] == baslik))
                if norm(cevap)[:30] not in gorunen:
                    n["atlanan"] += 1            # belirsiz: ne "cevap var" ne "yok" diye etiketle, ATLA
                    continue
            n[tur] += 1
            f.write(json.dumps({"mesajlar": [
                {"rol": "sistem", "icerik": SISTEM_RAG},
                {"rol": "kullanici", "icerik": kullanici_mesaji(soru, kaynaklar)},
                {"rol": "asistan", "icerik": hedef}]}, ensure_ascii=False) + "\n")
            toplam = sum(n.values()) - n["atlanan"]
            if toplam % 5000 == 0:
                print(f"{toplam} örnek | {n} | {time.time() - t0:.0f} sn", flush=True)
    print("bitti:", n, f"-> {HEDEF}", flush=True)


if __name__ == "__main__":
    main()
