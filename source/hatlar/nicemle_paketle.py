"""Eğitim checkpoint'ini karma int8 çıkarım paketine çevirir: nicemle_paketle.py son.pt model.pt [fp32 blok no ...]
Okuma yolu: cekirdek.egitim.checkpoint_yukle ("nicemleme": "karma_int8" işareti)."""
import sys
sys.path.insert(0, "/srv/apps/kaan/source")
import torch
from torch.ao.quantization import per_channel_dynamic_qconfig, quantize_dynamic
from cekirdek.ayarlar import ModelAyarlari
from cekirdek.model import GPT

kaynak, hedef, fp32 = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3:]]
ck = torch.load(kaynak, map_location="cpu", weights_only=False, mmap=True)
m = GPT(ModelAyarlari(**ck["model_ayarlari"])); m.load_state_dict(ck["model"]); m.eval()
for i in range(len(m.bloklar)):
    if i not in fp32:
        m.bloklar[i] = quantize_dynamic(m.bloklar[i], {torch.nn.Linear: per_channel_dynamic_qconfig}, dtype=torch.qint8)
torch.save({"nicemleme": "karma_int8", "fp32_bloklar": fp32, "model_ayarlari": ck["model_ayarlari"],
            "model_adi": ck.get("model_adi"), "model": m.state_dict()}, hedef)
