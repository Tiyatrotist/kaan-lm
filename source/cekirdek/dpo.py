"""DPO (doğrudan tercih eniyileme): modele "şu cevap, bu cevaptan iyi" çiftleriyle öğretmek.

Kayıp:  -log σ( β · [(π_seçilen − ref_seçilen) − (π_reddedilen − ref_reddedilen)] )
π = eğitilen modelin cevap tokenları üzerindeki log-olasılık TOPLAMI, ref = başlangıç (SFT) modelinki.
8 GB GPU'ya iki model sığmaz: önce referans log-olasılıkları tek geçişte hesaplanıp önbelleğe yazılır (geçiş 1),
sonra aynı model (başlangıçta referansa eşit) eğitilir (geçiş 2).
Çift biçimi (data/dpo/*.jsonl): {"mesajlar": [... son asistan turu OLMADAN], "secilen", "reddedilen", "tur"}.
"""

from __future__ import annotations

import json
import random
import time
from contextlib import nullcontext
from pathlib import Path
from typing import Callable

import torch
import torch.nn.functional as F

from .ayarlar import Ayarlar
from .egitim import checkpoint_kaydet, checkpoint_yukle, cihaz_sec, ogrenme_orani_hesapla
from .ince_ayar import sohbet_istemi, sohbet_kodla
from .tokenizer import PAD_ID, Tokenizer

EN_FAZLA_TOKEN = 640   # bundan uzun çift atlanır (bellek)


def dpo_kaybi(pi_s, pi_r, ref_s, ref_r, beta: float, alfa: float = 0.0, n_s=None):
    """Dört (N,) log-olasılık vektöründen (kayıp, ödül doğruluğu, ödül farkı) üretir.
    alfa > 0 (RPO): kayba alfa × seçilen cevabın token başına ortalama NLL'si eklenir (n_s = seçilen cevap token sayıları, (N,))."""
    fark = beta * ((pi_s - ref_s) - (pi_r - ref_r))      # örtük ödül farkı: seçilen − reddedilen
    kayip = -F.logsigmoid(fark).mean()
    if alfa > 0:
        kayip = kayip + alfa * (-pi_s / n_s).mean()
    return kayip, (fark > 0).float().mean(), fark.mean()


def dizi_logp(model, diziler: list[list[int]], istem_uz: list[int], baglam=nullcontext()):
    """Her dizinin yalnızca CEVAP tokenları (istemden sonrası, <|son|> dahil) üzerindeki log-olasılık toplamı: (N,)."""
    n = max(len(d) for d in diziler) - 1
    x = torch.full((len(diziler), n), PAD_ID, dtype=torch.long)
    maske = torch.zeros(len(diziler), n)
    for i, (d, u) in enumerate(zip(diziler, istem_uz)):
        x[i, : len(d) - 1] = torch.tensor(d[:-1])
        maske[i, u - 1: len(d) - 1] = 1.0                 # konum j, j+1. tokenı tahmin eder; cevap u. tokenda başlar
    cihaz = next(model.parameters()).device
    hedef = torch.full_like(x, PAD_ID)
    for i, d in enumerate(diziler):
        hedef[i, : len(d) - 1] = torch.tensor(d[1:])
    x, hedef, maske = x.to(cihaz), hedef.to(cihaz), maske.to(cihaz)
    with baglam:
        logits, _ = model(x, tam_logits=True)
    lp = torch.log_softmax(logits.float(), dim=-1).gather(-1, hedef[..., None])[..., 0]
    return (lp * maske).sum(-1)


def cift_oku(yol: Path, tok: Tokenizer, baglam_uz: int) -> list[tuple[list[int], list[int], int]]:
    """-> [(seçilen_kimlikler, reddedilen_kimlikler, istem_uzunluğu)]; çok uzun çiftleri atlar."""
    sonuc = []
    for satir in open(yol, encoding="utf-8"):
        c = json.loads(satir)
        m = c["mesajlar"]
        istem = len(sohbet_istemi(tok, m))
        s, _ = sohbet_kodla(tok, m + [{"rol": "asistan", "icerik": c["secilen"]}])
        r, _ = sohbet_kodla(tok, m + [{"rol": "asistan", "icerik": c["reddedilen"]}])
        if max(len(s), len(r)) <= min(EN_FAZLA_TOKEN, baglam_uz):
            sonuc.append((s, r, istem))
    return sonuc


def _logp_cift(model, cifter, baglam):
    """Bir mikro-grup çift için (seçilen logp, reddedilen logp)."""
    lp = dizi_logp(model, [c[0] for c in cifter] + [c[1] for c in cifter], [c[2] for c in cifter] * 2, baglam)
    return lp[: len(cifter)], lp[len(cifter):]


def referans_hesapla(model, cifter, mikro: int, baglam, gunluk) -> torch.Tensor:
    """Geçiş 1: tüm çiftler için (N, 2) referans log-olasılıkları."""
    model.eval()
    cikti = []
    with torch.no_grad():
        for i in range(0, len(cifter), mikro):
            s, r = _logp_cift(model, cifter[i:i + mikro], baglam)
            cikti.append(torch.stack([s, r], dim=1).cpu())
            if (i // mikro) % 50 == 0:
                gunluk(f"  referans {i}/{len(cifter)}")
    return torch.cat(cikti)


def degerlendir(model, cifter, ref, beta: float, mikro: int, baglam) -> tuple[float, float, float]:
    """(kayıp, ödül doğruluğu, ödül farkı) — çift başına ortalama."""
    model.eval()
    k = d = f = 0.0
    with torch.no_grad():
        for i in range(0, len(cifter), mikro):
            s, r = _logp_cift(model, cifter[i:i + mikro], baglam)
            rf = ref[i:i + mikro].to(s.device)
            kay, dog, fark = dpo_kaybi(s, r, rf[:, 0], rf[:, 1], beta)
            n = len(s)
            k, d, f = k + kay.item() * n, d + dog.item() * n, f + fark.item() * n
    return k / len(cifter), d / len(cifter), f / len(cifter)


def dpo(ayarlar: Ayarlar, temel_checkpoint: str | Path, gunluk: Callable[[str], None] = print):
    e = ayarlar.egitim
    cihaz = cihaz_sec(e.cihaz)
    torch.manual_seed(e.tohum)
    model, _ = checkpoint_yukle(temel_checkpoint, cihaz)
    ayarlar.model = model.ayarlar
    tok = Tokenizer(ayarlar.yol(ayarlar.veri.tokenizer_klasor))
    klasor = ayarlar.yol(ayarlar.veri.dpo_klasor)
    egitim = cift_oku(klasor / "egitim.jsonl", tok, model.ayarlar.baglam_uzunlugu)
    dogrulama = cift_oku(klasor / "dogrulama.jsonl", tok, model.ayarlar.baglam_uzunlugu)
    gunluk(f"temel model: {temel_checkpoint} | çift: {len(egitim)} eğitim, {len(dogrulama)} doğrulama | β={e.dpo_beta}")
    baglam = torch.autocast("cuda", dtype=torch.bfloat16) if cihaz == "cuda" else nullcontext()
    deney = ayarlar.deney_klasoru
    deney.mkdir(parents=True, exist_ok=True)
    mikro, birikim = e.toplu_boyut, e.birikim_adimi          # mikro-grup çift sayısı; etkin batch = mikro × birikim

    # --- geçiş 1: referans log-olasılıkları (önbellek) ---
    onbellek = deney / "referans_logp.pt"
    if onbellek.exists() and len(torch.load(onbellek)) == len(egitim) + len(dogrulama):
        ref = torch.load(onbellek)
        gunluk(f"referans önbellekten: {onbellek}")
    else:
        t = time.time()
        ref = referans_hesapla(model, egitim + dogrulama, mikro * 2, baglam, gunluk)
        torch.save(ref, onbellek)
        gunluk(f"geçiş 1 (referans) bitti: {time.time() - t:.0f} sn")
    ref_e, ref_d = ref[: len(egitim)], ref[len(egitim):]

    # --- geçiş 2: DPO ---
    e.en_fazla_adim = e.dpo_epoch * (len(egitim) // (mikro * birikim))
    if cihaz == "cuda":
        model.ayarlar.aktivasyon_kaydi = True                  # belleği kıs: 8 GB'ta ağırlık+gradyan+optimizer zaten 6 GB
    optimizer = model.optimizer_olustur(e.ogrenme_orani, e.agirlik_azaltma, cihaz, e.optimizer_turu)
    sira, rnd = [], random.Random(e.tohum)
    for _ in range(e.dpo_epoch):                               # her tur ayrı karıştırılır
        tur = list(range(len(egitim)))
        rnd.shuffle(tur)
        sira += tur[: len(tur) // (mikro * birikim) * mikro * birikim]
    dk, dd, df = degerlendir(model, dogrulama, ref_d, e.dpo_beta, mikro * 2, baglam)
    gunluk(f"başlangıç doğrulama: kayıp {dk:.4f} (log2={0.6931:.4f}) | doğruluk {dd:.3f} | fark {df:.4f}")
    t0 = t_basla = time.time()
    son = []
    for adim in range(e.en_fazla_adim):
        lr = ogrenme_orani_hesapla(adim, e)
        for g in optimizer.param_groups:
            g["lr"] = lr
        model.train()
        toplam = dog_t = fark_t = 0.0
        for k in range(birikim):
            idx = sira[(adim * birikim + k) * mikro:(adim * birikim + k + 1) * mikro]
            s, r = _logp_cift(model, [egitim[i] for i in idx], baglam)
            rf = ref_e[idx].to(s.device)
            n_s = torch.tensor([len(egitim[i][0]) - egitim[i][2] for i in idx], dtype=s.dtype, device=s.device)   # cevap token sayısı
            kay, dog, fark = dpo_kaybi(s, r, rf[:, 0], rf[:, 1], e.dpo_beta, e.dpo_nll, n_s)
            (kay / birikim).backward()
            toplam, dog_t, fark_t = toplam + kay.item() / birikim, dog_t + dog.item() / birikim, fark_t + fark.item() / birikim
        if toplam != toplam:
            raise RuntimeError(f"adım {adim + 1}: kayıp NaN, duruluyor")
        torch.nn.utils.clip_grad_norm_(model.parameters(), e.gradyan_kirpma)
        optimizer.step()
        optimizer.zero_grad(set_to_none=True)
        son.append((toplam, dog_t, fark_t))
        if (adim + 1) % e.gunluk_araligi == 0:
            gpu = torch.cuda.max_memory_allocated() / 1e9 if cihaz == "cuda" else 0.0
            ort = [sum(x[i] for x in son[-e.gunluk_araligi:]) / e.gunluk_araligi for i in range(3)]
            gunluk(f"adım {adim + 1:>4}/{e.en_fazla_adim} | kayıp {ort[0]:.4f} | doğruluk {ort[1]:.3f} | fark {ort[2]:.4f} | lr {lr:.2e}"
                   f" | {time.time() - t0:.0f} sn" + (f" | GPU {gpu:.1f} GB" if gpu else ""))
            t0 = time.time()
    dk, dd, df = degerlendir(model, dogrulama, ref_d, e.dpo_beta, mikro * 2, baglam)
    gunluk(f"SON doğrulama: kayıp {dk:.4f} | doğruluk {dd:.3f} | fark {df:.4f}")
    son10 = son[-10:]
    gunluk(f"SON eğitim (son {len(son10)} adım): kayıp {sum(x[0] for x in son10) / len(son10):.4f} | "
           f"doğruluk {sum(x[1] for x in son10) / len(son10):.3f} | fark {sum(x[2] for x in son10) / len(son10):.4f}")
    gunluk(f"geçiş 2 (DPO) bitti: {time.time() - t_basla:.0f} sn")
    model.ayarlar.aktivasyon_kaydi = False                     # checkpoint'e eğitim ayarı sızmasın
    checkpoint_kaydet(deney / "en_iyi.pt", model, None, e.en_fazla_adim, dk, ayarlar, "dpo")
    gunluk(f"kaydedildi: {deney / 'en_iyi.pt'}")
    return model
