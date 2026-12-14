"""checkpoint_yukle: "nicemleme" işareti yoksa eski yol; karma_int8 işaretliyse nicemlenmiş state_dict yüklenir."""
import sys
import warnings
from dataclasses import asdict
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cekirdek.ayarlar import ModelAyarlari  # noqa: E402
from cekirdek.egitim import checkpoint_yukle  # noqa: E402
from cekirdek.model import GPT  # noqa: E402
from torch.ao.quantization import per_channel_dynamic_qconfig, quantize_dynamic  # noqa: E402

A = ModelAyarlari(sozluk_boyutu=64, baglam_uzunlugu=16, katman_sayisi=3, bas_sayisi=2, gizli_boyut=32)


def test_isaretsiz_eski_yol(tmp_path):
    m = GPT(A)
    torch.save({"model_ayarlari": asdict(A), "model": m.state_dict()}, tmp_path / "a.pt")
    y, _ = checkpoint_yukle(tmp_path / "a.pt")
    assert all(torch.equal(a, b) for a, b in zip(m.state_dict().values(), y.state_dict().values()))


def test_karma_int8(tmp_path):
    warnings.simplefilter("ignore")
    m = GPT(A).eval()
    n = m.parametre_sayisi()
    m.bloklar[1] = quantize_dynamic(m.bloklar[1], {torch.nn.Linear: per_channel_dynamic_qconfig}, dtype=torch.qint8)
    torch.save({"nicemleme": "karma_int8", "fp32_bloklar": [0, 2], "model_ayarlari": asdict(A), "model": m.state_dict()}, tmp_path / "q.pt")
    y, _ = checkpoint_yukle(tmp_path / "q.pt")
    x = torch.randint(0, 64, (1, 8))
    with torch.no_grad():
        assert torch.allclose(m(x, tam_logits=True)[0], y.eval()(x, tam_logits=True)[0], atol=1e-5)
    assert m.parametre_sayisi() == y.parametre_sayisi() == n   # nicemleme sayıyı düşürmez (sitede "milyon parametre")
