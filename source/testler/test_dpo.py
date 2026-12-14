"""DPO kaybı: ilke = referans iken log(2); bir gradyan adımı seçilen-reddedilen farkını artırır (küçük rastgele model, CPU)."""
import math
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cekirdek.ayarlar import ModelAyarlari  # noqa: E402
from cekirdek.dpo import dizi_logp, dpo_kaybi  # noqa: E402
from cekirdek.model import GPT  # noqa: E402

SECILEN = [[1, 5, 6, 7, 8, 9, 2], [1, 5, 6, 7, 2]]       # istem uzunluğu 3: son tokenlar cevap
REDDEDILEN = [[1, 5, 6, 11, 12, 13, 2], [1, 5, 6, 14, 2]]
ISTEM = [3, 3]


def _model():
    torch.manual_seed(0)
    return GPT(ModelAyarlari(sozluk_boyutu=32, baglam_uzunlugu=16, katman_sayisi=2, bas_sayisi=2, gizli_boyut=16))


def test_esit_ilke_log2():
    m = _model()
    with torch.no_grad():
        s, r = dizi_logp(m, SECILEN, ISTEM), dizi_logp(m, REDDEDILEN, ISTEM)
    kayip, dogruluk, fark = dpo_kaybi(s, r, s, r, 0.1)
    assert abs(kayip.item() - math.log(2)) < 1e-6 and fark.item() == 0.0 and dogruluk.item() == 0.0


def test_adim_farki_artirir():
    m = _model()
    with torch.no_grad():
        rs, rr = dizi_logp(m, SECILEN, ISTEM), dizi_logp(m, REDDEDILEN, ISTEM)
    opt = torch.optim.SGD(m.parameters(), lr=0.05)
    farklar = []
    for _ in range(2):
        s, r = dizi_logp(m, SECILEN, ISTEM), dizi_logp(m, REDDEDILEN, ISTEM)
        kayip, _, fark = dpo_kaybi(s, r, rs, rr, 0.1)
        farklar.append(fark.item())
        opt.zero_grad()
        kayip.backward()
        opt.step()
    assert farklar[1] > farklar[0]


def test_yalniz_cevap_sayilir():
    m = _model()
    with torch.no_grad():
        a = dizi_logp(m, [[1, 5, 6, 7, 8, 2]], [3])
        b = dizi_logp(m, [[1, 5, 6, 7, 8, 2], [1, 5, 6, 7, 8, 9, 9, 9, 2]], [3, 3])[:1]   # dolgu etkilemez
    assert torch.allclose(a, b, atol=1e-5)


def test_nll_alfa_sifir_eski_kayip():
    m = _model()
    with torch.no_grad():
        s, r = dizi_logp(m, SECILEN, ISTEM), dizi_logp(m, REDDEDILEN, ISTEM)
    ref_s, ref_r, n = s - 1.0, r + 0.5, torch.tensor([4.0, 2.0])   # cevap token sayıları: 6-3+1... (yalnız oran önemli)
    eski = dpo_kaybi(s, r, ref_s, ref_r, 0.1)[0]
    assert dpo_kaybi(s, r, ref_s, ref_r, 0.1, 0.0, n)[0] == eski
    assert abs(dpo_kaybi(s, r, ref_s, ref_r, 0.1, 1.0, n)[0].item() - (eski + (-s / n).mean()).item()) < 1e-6
