"""Karma int8 öncesi blok duyarlılığı: her bloğu tek başına int8 yapınca doğrulama kaybı ne kadar artıyor, ve verilen fp32 bloklarla karma kayıp.
  python -m hatlar.nicem_duyarlilik son.pt <sohbet_klasor> [--karma] [fp32 blok ...]   (CPU; 24 sohbet, 512 token; --karma: blok taramasını atla)"""
import copy, glob, json, random, sys
import torch, torch.nn as nn, torch.nn.functional as F
from torch.ao.quantization import per_channel_dynamic_qconfig as pc, quantize_dynamic as qd
from cekirdek.ayarlar import ModelAyarlari
from cekirdek.ince_ayar import sohbet_kodla
from cekirdek.model import GPT
from cekirdek.tokenizer import Tokenizer

yol, klasor = sys.argv[1], sys.argv[2]
yalniz_karma = "--karma" in sys.argv
fp32 = [int(x) for x in sys.argv[3:] if x != "--karma"]
ck = torch.load(yol, map_location="cpu", weights_only=False, mmap=True)
m = GPT(ModelAyarlari(**ck["model_ayarlari"])); m.load_state_dict(ck["model"]); del ck; m.eval()
tok = Tokenizer("data/tokenizer_v2/tokenizer.model")
random.seed(1)
satir = [l for f in sorted(glob.glob(f"{klasor}/*.jsonl")) for l in random.sample(open(f).read().splitlines(), 4)]
VER = []
for l in satir:
    ids, et = sohbet_kodla(tok, json.loads(l)["mesajlar"]); VER.append((torch.tensor([ids[:512]]), torch.tensor(et[:512][1:])))

def kayip():
    top = say = 0
    with torch.no_grad():
        for x, h in VER:
            lg = m(x, tam_logits=True)[0][0, :-1]; mk = h != -100
            top += F.cross_entropy(lg[mk].float(), h[mk], reduction="sum").item(); say += int(mk.sum())
    return top / say

def q(b): return qd(copy.deepcopy(b), {nn.Linear: pc}, dtype=torch.qint8)

taban = kayip(); print(f"fp32 {taban:.4f}", flush=True)
for i in ([] if yalniz_karma else range(len(m.bloklar))):
    o = m.bloklar[i]; m.bloklar[i] = q(o); print(f"blok {i:2d} +{kayip() - taban:.4f}", flush=True); m.bloklar[i] = o
for i in range(len(m.bloklar)):
    if i not in fp32: m.bloklar[i] = q(m.bloklar[i])
k = kayip(); print(f"karma fp32={fp32} {k:.4f} (+%{100 * (k - taban) / taban:.1f})", flush=True)
