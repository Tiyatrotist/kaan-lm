"""Ayrıntı soruları — MODELİN kaynaklı modu (BLUEPRINT 6c-c kapısı: v0.4 adayı ≥ 18/20 mi?). ayrinti_olc.py API'yi ölçer ve orada
çıkarımsal yol (dogrudan_cevap / ayrinti_cevabi) modeli hiç çağırmayabilir; bu betik aynı aramayı (Arayici.ara k=3 + gerekirse canlı
Vikipedi) yapıp kaynakları SISTEM_RAG istemiyle DOĞRUDAN aday modele verir. --db ile dizin v2 (bilgi_v2.db) de ölçülür.

  agir.sh ayrinti-model env PYTHONPATH=source runtime/venv/bin/python -m rag.ayrinti_model_olc \
      --model workspaces/kaan-orta-sohbet-2/cikti/cikti/son.pt [--db data/rag/bilgi_v2.db]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch

from cekirdek.ince_ayar import sohbet_istemi
from cekirdek.tokenizer import Tokenizer
from cekirdek.uretim import uret
from degerlendirme.taban_olc import model_ac
from rag import vikipedi_canli
from rag.ara import DB, TANIM_SORUSU, Arayici
from rag.komut_sablonu import SISTEM_RAG, kullanici_mesaji

APP = Path(__file__).resolve().parents[2]
SORULAR = APP / "data/degerlendirme/ayrinti_sorulari.jsonl"


def kaynaklar(ar: Arayici, soru: str) -> list[dict]:
    sonuc = ar.ara(soru, k=3)
    if Arayici.kaynak_secimi(soru)[0] == "Vikipedi" and vikipedi_canli.gerekli(soru, sonuc, bool(TANIM_SORUSU.search(soru))):
        sonuc = vikipedi_canli.birlestir(soru, sonuc, vikipedi_canli.ara(soru))
    return [{"baslik": r["baslik"], "govde": r["govde"]} for r in sonuc]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--db", default=str(DB))
    p.add_argument("--cikti")
    a = p.parse_args()
    torch.set_num_threads(3)
    tok = Tokenizer(str(APP / "data/tokenizer_v2/tokenizer.model"))
    model, adim = model_ac(APP / a.model)
    son = tok.token_kimligi("<|son|>")
    ar = Arayici(Path(APP / a.db))
    sorular = [json.loads(s) for s in SORULAR.read_text(encoding="utf-8").splitlines() if s.strip()]
    sonuclar, gecen = [], 0
    for s in sorular:
        k = kaynaklar(ar, s["soru"])
        ids = sohbet_istemi(tok, [{"rol": "sistem", "icerik": SISTEM_RAG}, {"rol": "kullanici", "icerik": kullanici_mesaji(s["soru"], k)}])
        torch.manual_seed(0)
        cevap = tok.coz(uret(model, ids, 80, 0.3, 50, 0.95, dur_tokenlari={son}, tekrar_cezasi=1.1)).strip()
        tamam = any(b.lower() in cevap.lower() for b in s["olmali"])
        kaynakta = any(b.lower() in " ".join(x["govde"] for x in k).lower() for b in s["olmali"])
        gecen += tamam
        sonuclar.append({"soru": s["soru"], "cevap": cevap, "dogru": tamam, "kaynakta_var": kaynakta, "kaynaklar": [x["baslik"] for x in k]})
        print(f"{'✓' if tamam else '✗'} {'[kaynakta]' if kaynakta else '[kaynakta YOK]'} {s['soru']} → {cevap[:120]}", flush=True)
    print(f"\n{a.model} (adım {adim}), dizin {a.db}: {gecen}/{len(sorular)} doğru; "
          f"kaynakta cevap olan {sum(x['kaynakta_var'] for x in sonuclar)}", flush=True)
    if a.cikti:
        Path(APP / a.cikti).write_text(json.dumps({"dogru": gecen, "sonuclar": sonuclar}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
