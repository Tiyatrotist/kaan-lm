"""Harman gömmesi: ağırlıklı ortalama + norm ölçekleme (torch/TTS yoksa atlanır)."""
import os
import sys

import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("TTS")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ses", "egitim"))
from onnx_hazirla import harman  # noqa: E402


def test_agirlikli_ortalama_ve_norm():
    emb = torch.tensor([[2.0, 0.0], [0.0, 4.0]])
    v = harman(emb, [3, 1])
    yon = torch.tensor([6.0, 4.0])
    assert torch.allclose(v / v.norm(), yon / yon.norm())
    assert v.norm().item() == pytest.approx(3.0)  # normların ortalaması (2+4)/2


def test_tek_kaynak_ayni_kalir():
    emb = torch.tensor([[1.0, 2.0, 2.0]])
    assert torch.allclose(harman(emb, [1]), emb[0])
