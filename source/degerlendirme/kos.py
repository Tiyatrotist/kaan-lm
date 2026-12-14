"""Konuşma testini çalışan bir Kaan API'sine karşı koşturur ve rapor yazar.

Yayındaki model:  python -m degerlendirme.kos --api http://127.0.0.1:8750 --cikti raporlar/kaan-konusma-v0.3.json
Aday model:       hatlar/aday.sh kaan-kucuk-v0.4  →  python -m degerlendirme.kos --api http://127.0.0.1:8752 ...
(Ürünün kendisini ölçer: istem şablonu, yönlendirme ve çözümleme ayarları dahil. Model ikinci kez yüklenmez.)
"""
import argparse
import json
import time
import urllib.request
from pathlib import Path

from degerlendirme.konusma import rapor, senaryo_kos

APP = Path(__file__).resolve().parents[2]


def api_uretici(api: str, ek: dict):
    """uret(mesajlar) -> cevap: /v1/sohbet'e (akışsız) sorar."""
    def uret(mesajlar: list[dict]) -> str:
        govde = {"mesajlar": mesajlar, **ek}
        istek = urllib.request.Request(f"{api}/v1/sohbet", json.dumps(govde).encode(), {"content-type": "application/json"})
        with urllib.request.urlopen(istek, timeout=300) as r:
            return json.load(r)["cevap"]
    return uret


def yerel_uretici(yol: str, ek: dict):
    """API'siz: checkpoint'i doğrudan açar (v0.4 adayı tokenizer v2 + SISTEM_SOHBET_V2). Yönlendirme/RAG yok; çözümleme API varsayılanları."""
    import torch
    from cekirdek.ince_ayar import sohbet_istemi
    from cekirdek.kisilik import SISTEM_SOHBET_V2
    from cekirdek.tokenizer import Tokenizer
    from cekirdek.uretim import uret as _uret
    from degerlendirme.taban_olc import model_ac
    torch.set_num_threads(3)
    tok = Tokenizer(str(APP / "data/tokenizer_v2/tokenizer.model"))
    model, _ = model_ac(APP / yol)
    son = tok.token_kimligi("<|son|>")

    def uret(mesajlar: list[dict]) -> str:
        ids = sohbet_istemi(tok, [{"rol": "sistem", "icerik": SISTEM_SOHBET_V2}] + mesajlar)
        yeni = _uret(model, ids, ek.get("en_fazla_token", 120), ek.get("sicaklik", 0.7), 50, 0.95,
                     dur_tokenlari={son}, tekrar_cezasi=ek.get("tekrar_cezasi", 1.15))
        return tok.coz(yeni).strip()
    return uret


def main():
    p = argparse.ArgumentParser(description="Kaan-Konuşma-Test koşucusu")
    p.add_argument("--api", default="http://127.0.0.1:8750")
    p.add_argument("--senaryolar", default=str(APP / "data/degerlendirme/konusma_v1.jsonl"))
    p.add_argument("--cikti", required=True, help="rapor JSON dosyası (cevaplar dahil)")
    p.add_argument("--yerel", help="API yerine bu checkpoint'i doğrudan aç (APP'e göre yol)")
    p.add_argument("--ek", default="{}", help='istek gövdesine eklenecek JSON, örn. \'{"tekrar_yasagi": 3}\'')
    a = p.parse_args()
    senaryolar = [json.loads(s) for s in Path(a.senaryolar).read_text(encoding="utf-8").splitlines() if s.strip()]
    if a.yerel:
        bilgi, model, uretici = {"surum": "yerel"}, a.yerel, yerel_uretici(a.yerel, json.loads(a.ek))
    else:
        bilgi = json.load(urllib.request.urlopen(f"{a.api}/v1/model", timeout=10))
        model, uretici = bilgi.get("model_klasoru", bilgi["surum"]), api_uretici(a.api, json.loads(a.ek))
    t0 = time.time()
    sonuclar = senaryo_kos(model, senaryolar, uretici)
    r = rapor(sonuclar)
    r.update({"surum": bilgi["surum"], "model": model, "senaryo_sayisi": len(senaryolar), "sure_sn": round(time.time() - t0), "ek_ayar": json.loads(a.ek)})
    Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
    Path(a.cikti).write_text(json.dumps({"ozet": r, "sonuclar": sonuclar}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
