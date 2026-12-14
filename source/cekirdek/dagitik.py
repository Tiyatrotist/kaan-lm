"""Çok GPU'lu (DDP) eğitim yardımcıları. Tek GPU/CPU'da hepsi "hiçbir şey yapma" olur.

Çalıştırma (örn. Kaggle'da 2×T4):
    torchrun --nproc_per_node=2 source/kaan_cli.py --ayar config/kaan-kucuk.yaml egit

Mantık (Ders 07): her GPU aynı modelin bir kopyasını tutar, farklı veri parçalarıyla gradyan hesaplar,
gradyanlar ortalanır (all-reduce) ve her kopya aynı güncellemeyi uygular. İki GPU ≈ iki kat veri/sn.
"""

from __future__ import annotations

import datetime
import os

import torch
import torch.distributed as dist


def dagitik_mi() -> bool:
    return dist.is_available() and dist.is_initialized()


def baslat(istenen: str = "otomatik") -> tuple[int, int, int, str]:
    """(rank, world, local_rank, cihaz). torchrun yoksa (0, 1, 0, cihaz)."""
    world = int(os.environ.get("WORLD_SIZE", "1"))
    rank = int(os.environ.get("RANK", "0"))
    local = int(os.environ.get("LOCAL_RANK", "0"))
    cuda_var = torch.cuda.is_available()
    cihaz = "cuda" if (istenen == "otomatik" and cuda_var) or istenen == "cuda" else "cpu"
    if world > 1 and not dagitik_mi():
        if cihaz == "cuda":
            torch.cuda.set_device(local)
        # Rank 0 değerlendirme/örnek üretirken diğerleri bekler: uzun süre tanı.
        dist.init_process_group("nccl" if cihaz == "cuda" else "gloo", timeout=datetime.timedelta(minutes=90))
    return rank, world, local, cihaz


def ana_mi() -> bool:
    return (not dagitik_mi()) or dist.get_rank() == 0


def dunya() -> int:
    return dist.get_world_size() if dagitik_mi() else 1


def ortalama(deger: float, cihaz: str = "cpu") -> float:
    """Tüm süreçlerdeki değerin ortalaması (rollback gibi kararların tutarlı olması için)."""
    if not dagitik_mi():
        return deger
    t = torch.tensor([deger], dtype=torch.float64, device="cuda" if cihaz == "cuda" else "cpu")
    dist.all_reduce(t, op=dist.ReduceOp.SUM)
    return float(t.item() / dist.get_world_size())


def herhangi(bayrak: bool, cihaz: str = "cpu") -> bool:
    """Süreçlerden biri True derse hepsi True (örn. 'süre doldu, hep birlikte dur')."""
    if not dagitik_mi():
        return bayrak
    t = torch.tensor([1 if bayrak else 0], dtype=torch.int32, device="cuda" if cihaz == "cuda" else "cpu")
    dist.all_reduce(t, op=dist.ReduceOp.MAX)
    return bool(t.item())


def temizle():
    if dagitik_mi():
        dist.barrier()
        dist.destroy_process_group()
