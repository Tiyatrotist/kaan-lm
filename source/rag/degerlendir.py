#!/usr/bin/env python3
"""RAG uçtan uca el değerlendirmesi: soru -> arama -> model -> cevap. Kullanım: degerlendir.py MODEL.pt "soru1" "soru2" ..."""
import sys, time
sys.path.insert(0, "/srv/apps/kaan/source")
import torch
from cekirdek.egitim import checkpoint_yukle
from cekirdek.ince_ayar import SON_TOKENI, sohbet_istemi
from cekirdek.tokenizer import EOS_ID, Tokenizer
from cekirdek.uretim import uret
from rag.ara import Arayici
from rag.komut_sablonu import SISTEM_RAG, kullanici_mesaji

torch.set_num_threads(4)
model, _ = checkpoint_yukle(sys.argv[1], "cpu")
tok = Tokenizer("/srv/apps/kaan/data/tokenizer")
dur = {EOS_ID, tok.token_kimligi(SON_TOKENI)}
ar = Arayici()
for soru in sys.argv[2:]:
    t0 = time.time()
    k = ar.ara(soru, k=3)
    ist = sohbet_istemi(tok, [{"rol": "sistem", "icerik": SISTEM_RAG}, {"rol": "kullanici", "icerik": kullanici_mesaji(soru, k)}])
    cevap = tok.coz(uret(model, ist, 70, 0.2, 40, 0.9, dur, 1.1)).strip()
    print(f"S: {soru}\n  kaynaklar: {[x['baslik'] for x in k]}\n  KAAN : {cevap}\n  ({len(ist)} token istem, {time.time()-t0:.1f} sn)\n", flush=True)
