"""Modelin ne kadar iyi olduğunu ölçmek.

Kayıp (loss): modelin doğru tokena verdiği olasılığın eksi logaritması. Düşük = iyi.
Perplexity = e^kayıp: "model her adımda kaç seçenek arasında kararsız kalıyor?"
  - Rastgele model: perplexity ≈ sözlük boyutu (ör. 16000)
  - İyi bir küçük Türkçe model: onlu/yirmili değerler

Doğrulama verisi modelin HİÇ görmediği metindir. Eğitim kaybı düşerken doğrulama kaybı
yükselmeye başlarsa model ezberliyor (aşırı öğrenme / overfitting) demektir.
Ders: dersler/04-egitim.md
"""

from __future__ import annotations

from contextlib import nullcontext

import torch


@torch.no_grad()
def kayip_tahmin(model, toplu_al, adim_sayisi: int, baglam=None) -> float:
    """Rastgele `adim_sayisi` toplu üzerinde ortalama kaybı ölçer."""
    baglam = baglam or nullcontext()
    egitimde_miydi = model.training
    model.eval()
    kayiplar = []
    for _ in range(adim_sayisi):
        x, y = toplu_al()
        with baglam:
            _, kayip = model(x, y)
        kayiplar.append(kayip.item())
    if egitimde_miydi:
        model.train()
    return sum(kayiplar) / len(kayiplar)
