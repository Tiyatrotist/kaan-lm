"""Eğitim döngüsü: modele milyonlarca kez "sonraki token ne?" diye sorup hatasından öğretmek.

Bir adımda olan biten:
  1. Veriden rastgele bloklar al (x, y).
  2. İleri geçiş: model tahmin eder, kayıp hesaplanır.
  3. Geri geçiş: kaybın her parametreye göre türevi (gradyan) hesaplanır.
  4. Optimizer (AdamW) parametreleri gradyanın tersi yönünde biraz kaydırır.
Bunu en_fazla_adim kez tekrarla; arada doğrulama kaybına bak ve checkpoint kaydet.

Ders: dersler/04-egitim.md
"""

from __future__ import annotations

import json
import math
import os
import time
from collections import deque
from contextlib import nullcontext
from dataclasses import asdict
from pathlib import Path
from typing import Callable

import torch
from torch.nn.parallel import DistributedDataParallel as DDP

from .ayarlar import Ayarlar, EgitimAyarlari, ModelAyarlari
from . import dagitik
from .bildirim import bildir
from .degerlendirme import kayip_tahmin
from .model import GPT
from .veri import TokenVerisi

TopluAlici = Callable[[], tuple[torch.Tensor, torch.Tensor]]


def cihaz_sec(istenen: str = "otomatik") -> str:
    if istenen == "otomatik":
        return "cuda" if torch.cuda.is_available() else "cpu"
    return istenen


def ogrenme_orani_hesapla(adim: int, e: EgitimAyarlari) -> float:
    """Isınma (warmup) + kosinüs azalma.

    Başta büyük adımlar modeli dağıtabilir -> yavaşça ısın.
    Sonda küçük adımlar ince ayar gibi davranır -> kosinüsle yavaşça düşür.
    """
    if adim < e.isinma_adimi:
        return e.ogrenme_orani * (adim + 1) / e.isinma_adimi
    if adim >= e.en_fazla_adim:
        return e.en_dusuk_ogrenme_orani
    oran = (adim - e.isinma_adimi) / max(1, e.en_fazla_adim - e.isinma_adimi)
    katsayi = 0.5 * (1.0 + math.cos(math.pi * oran))
    return e.en_dusuk_ogrenme_orani + katsayi * (e.ogrenme_orani - e.en_dusuk_ogrenme_orani)


# --------------------------------------------------------------------------- checkpoint

def checkpoint_kaydet(yol: Path, model: GPT, optimizer, adim: int, en_iyi: float, ayarlar: Ayarlar, tur: str):
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_suffix(".tmp")
    torch.save(
        {
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict() if optimizer is not None else None,
            "adim": adim,
            "en_iyi_dogrulama": en_iyi,
            "model_adi": ayarlar.model_adi,
            "model_ayarlari": asdict(ayarlar.model),
            "egitim_ayarlari": asdict(ayarlar.egitim),
            "tur": tur,  # "on_egitim" | "ince_ayar"
        },
        gecici,
    )
    gecici.replace(yol)  # yarım yazılmış dosya bırakmamak için önce geçiciye yaz, sonra taşı


def checkpoint_yukle(yol: str | Path, cihaz: str = "cpu"):
    # önce CPU'ya: GPU'ya açılırsa 537M'de ağırlık+optimizer (3.2 GB) modelin yanında ikinci kopya olur → devamda CUDA OOM (2026-10-24)
    ckpt = torch.load(yol, map_location="cpu", weights_only=False, mmap=True)
    nicemli = ckpt.get("nicemleme") == "karma_int8"
    if nicemli:  # rastgele ilklendirme gereksiz (hemen ezilir): sayfalara dokunmaz → tepe bellek ve süre düşer
        from unittest import mock
        with mock.patch.object(torch.nn.init, "normal_", lambda t, *a, **k: t), mock.patch.object(torch.nn.init, "kaiming_uniform_", lambda t, *a, **k: t), \
                mock.patch.object(torch.nn.init, "uniform_", lambda t, *a, **k: t):
            model = GPT(ModelAyarlari(**ckpt["model_ayarlari"]))
    else:
        model = GPT(ModelAyarlari(**ckpt["model_ayarlari"]))
    if nicemli:  # çıkarım-only sürüm: aynı yapıyı kur (fp32_bloklar hariç int8), sonra yükle
        from torch.ao.quantization import per_channel_dynamic_qconfig, quantize_dynamic
        for i in range(len(model.bloklar)):
            if i not in ckpt["fp32_bloklar"]:
                model.bloklar[i] = quantize_dynamic(model.bloklar[i], {torch.nn.Linear: per_channel_dynamic_qconfig}, dtype=torch.qint8, inplace=True)
    model.load_state_dict(ckpt["model"])
    return model.to(cihaz), ckpt


def anlik_kaydet(klasor: Path, model: GPT, adim: int, ayarlar: Ayarlar, en_iyi: float, tur: str, tutulacak: int):
    """Yalnızca model ağırlıkları (58 MB): bozuk/NaN durumdan geri dönmek için dönüşümlü saklanır."""
    checkpoint_kaydet(klasor / f"adim-{adim:06d}.pt", model, None, adim, en_iyi, ayarlar, tur)
    for eski in sorted(klasor.glob("adim-*.pt"))[:-tutulacak]:
        eski.unlink(missing_ok=True)


def ornek_uret(model: GPT, ayarlar: Ayarlar, gunluk) -> str:
    """Eğitim sırasında modelin gelişimini görmek için kısa örnekler üretir (tokenizer varsa)."""
    try:
        from .metin import normalize_et
        from .tokenizer import Tokenizer
        from .uretim import uret

        tok = Tokenizer(ayarlar.yol(ayarlar.veri.tokenizer_klasor))
        cihaz = next(model.parameters()).device
        parcalar = []
        for istem in ayarlar.egitim.ornek_istemleri:
            ids = tok.kodla(normalize_et(istem), bos=True)
            yeni = uret(model, ids, 40, 0.7, 50, 0.95)
            parcalar.append("» " + tok.coz(ids[1:] + yeni))
        model.train()
        return "\n".join(parcalar)
    except Exception as hata:  # örnek üretimi eğitimi asla durdurmamalı
        return f"(örnek üretilemedi: {hata})"


def son_saglam_anlik(klasor: Path) -> Path | None:
    adaylar = sorted(klasor.glob("adim-*.pt"))
    return adaylar[-1] if adaylar else None


# --------------------------------------------------------------------------- ortak döngü

def egitim_dongusu(
    model: GPT,
    ayarlar: Ayarlar,
    egitim_toplu: TopluAlici,
    dogrulama_toplu: TopluAlici,
    deney_klasoru: Path,
    cihaz: str,
    tur: str,
    optimizer=None,
    baslangic_adim: int = 0,
    en_iyi: float = float("inf"),
    gunluk: Callable[[str], None] = print,
    ileri_model=None,
):
    """Ön eğitim ve ince ayarın paylaştığı döngü. Veri kaynağını dışarıdan alır."""
    e = ayarlar.egitim
    ana = dagitik.ana_mi()                       # çok GPU'da yalnızca rank 0 yazar/değerlendirir/bildirir
    ileri = ileri_model if ileri_model is not None else model   # DDP sarmalayıcısı (yoksa ham model)
    bildir_ = bildir if ana else (lambda *_: False)
    deney_klasoru.mkdir(parents=True, exist_ok=True)
    metrik_dosyasi = open(deney_klasoru / "metrikler.jsonl", "a", encoding="utf-8") if ana else open(os.devnull, "w")
    if optimizer is None:
        optimizer = model.optimizer_olustur(e.ogrenme_orani, e.agirlik_azaltma, cihaz, e.optimizer_turu)

    # GPU'da karışık hassasiyet: hesapları 16 bitte yapıp hızlan, ağırlıkları 32 bitte tut.
    if cihaz == "cuda":
        # Gerçek bf16 donanımı (Ampere+, yetenek >= 8) şart: T4/P100'de PyTorch bf16'yı emüle edip çok yavaşlatır.
        bf16 = torch.cuda.get_device_capability()[0] >= 8
        baglam = torch.autocast("cuda", dtype=torch.bfloat16 if bf16 else torch.float16)
        olcekleyici = torch.amp.GradScaler("cuda", enabled=not bf16)
    else:
        baglam = nullcontext()
        olcekleyici = torch.amp.GradScaler("cpu", enabled=False)

    model.train()
    t0 = time.time()
    adim = baslangic_adim
    son_kayiplar: deque[float] = deque(maxlen=100)  # patlama tespiti için sağlıklı kayıp geçmişi
    lr_carpani, geri_sarma = 1.0, 0
    t_basla = time.time()
    bildir_(f"▶️ Kaan {tur} başladı/devam ediyor: adım {adim}/{e.en_fazla_adim}")
    sure_doldu = False
    while adim < e.en_fazla_adim:
        if dagitik.herhangi(e.en_fazla_dakika > 0 and (time.time() - t_basla) / 60 > e.en_fazla_dakika, cihaz):
            sure_doldu = True                    # tüm süreçler aynı anda durur
            break
        lr = ogrenme_orani_hesapla(adim, e) * lr_carpani
        if baslangic_adim > 0 and adim - baslangic_adim < e.devam_isinma_adimi:
            # Devam (veya hedef uzatma) sonrası ani sıçramayı önle: öğrenme oranını kademeli yükselt.
            lr *= (adim - baslangic_adim + 1) / e.devam_isinma_adimi
        for grup in optimizer.param_groups:
            grup["lr"] = lr

        # Gradyan birikimi: küçük RAM'de büyük batch etkisi için birkaç ileri/geri geçişi topla.
        toplam_kayip = 0.0
        for k in range(e.birikim_adimi):
            x, y = egitim_toplu()
            # DDP: gradyan senkronu yalnızca son mikro adımda (aradakilerde no_sync ile atla)
            esleme = ileri.no_sync() if (hasattr(ileri, "no_sync") and k < e.birikim_adimi - 1) else nullcontext()
            with esleme, baglam:
                _, kayip = ileri(x, y)
                kayip = kayip / e.birikim_adimi
            olcekleyici.scale(kayip).backward()
            toplam_kayip += kayip.item()
        toplam_kayip = dagitik.ortalama(toplam_kayip, cihaz)   # tüm GPU'larda aynı karar için

        # --- güvenlik ağı: NaN / kayıp patlaması varsa adımı uygulama, gerekirse son sağlam anlığa dön ---
        olcekleyici.unscale_(optimizer)
        grad_normu = torch.nn.utils.clip_grad_norm_(model.parameters(), e.gradyan_kirpma if e.gradyan_kirpma > 0 else 1e9)
        ortalama = sum(son_kayiplar) / len(son_kayiplar) if len(son_kayiplar) >= 30 else None
        bozuk = (not math.isfinite(toplam_kayip) or not math.isfinite(float(grad_normu))
                 or (ortalama is not None and toplam_kayip > e.kayip_patlama_orani * ortalama))
        kayip_saglam = math.isfinite(toplam_kayip) and not (ortalama is not None and toplam_kayip > e.kayip_patlama_orani * ortalama)
        if bozuk and kayip_saglam and olcekleyici.is_enabled():
            # fp16 GradScaler normal taşması: kayıp sağlam ama ölçeklenmiş gradyan inf. Adımı atla, ölçeği düşür, aynı adımı
            # yeniden dene. Geri sarma SAYILMAZ (aksi hâlde başlangıçta gereksiz yere geri sarıp çöker).
            olcekleyici.update()
            optimizer.zero_grad(set_to_none=True)
            continue
        if bozuk:
            olcekleyici.update()   # unscale_ sonrası GradScaler durumunu sıfırla (aksi hâlde sonraki unscale_ hata verir)
            optimizer.zero_grad(set_to_none=True)
            geri_sarma += 1
            gunluk(f"!! adım {adim + 1}: kayıp anormal ({toplam_kayip:.3f}, ortalama {ortalama}); geri sarma {geri_sarma}/{e.en_fazla_geri_sarma}")
            if geri_sarma > e.en_fazla_geri_sarma:
                bildir_(f"🛑 Kaan {tur} DURDU: kayıp {geri_sarma} kez patladı (adım {adim}). Dönünce bakın.")
                raise RuntimeError("Eğitim kararsız: çok sayıda geri sarma")
            anlik = son_saglam_anlik(deney_klasoru)
            if anlik is not None:
                ckpt = torch.load(anlik, map_location=cihaz, weights_only=False)
                model.load_state_dict(ckpt["model"])
                adim = ckpt["adim"]
                optimizer.state.clear()          # Adam anlık momentleri bozulmuş olabilir; sıfırla
                lr_carpani *= 0.5                # daha temkinli devam
                son_kayiplar.clear()
                bildir_(f"⚠️ Kaan {tur}: kayıp patladı, {anlik.name} anlığına dönüldü; öğrenme oranı x{lr_carpani:.2f}")
                gunluk(f"   {anlik.name} yüklendi, öğrenme oranı çarpanı {lr_carpani:.2f}")
            continue
        olcekleyici.step(optimizer)
        olcekleyici.update()
        optimizer.zero_grad(set_to_none=True)
        son_kayiplar.append(toplam_kayip)
        adim += 1

        if ana and adim % e.gunluk_araligi == 0:
            sure = time.time() - t0
            # Hız ve bellek: bütçe hesabı (v0.4 prova) bunlarla yapılır. Token = toplu × birikim × GPU × bağlam (adım başı).
            tok_sn = e.toplu_boyut * e.birikim_adimi * dagitik.dunya() * model.ayarlar.baglam_uzunlugu * e.gunluk_araligi / max(sure, 1e-9)
            gpu_gb = torch.cuda.max_memory_allocated() / 1e9 if cihaz == "cuda" else 0.0
            gunluk(f"adım {adim:>6}/{e.en_fazla_adim} | kayıp {toplam_kayip:.4f} | lr {lr:.2e} | {sure:.1f} sn | {tok_sn:,.0f} token/sn"
                   + (f" | GPU {gpu_gb:.1f} GB" if gpu_gb else ""))
            metrik_dosyasi.write(json.dumps({"adim": adim, "egitim_kaybi": toplam_kayip, "lr": lr, "tok_sn": round(tok_sn),
                                             "gpu_gb": round(gpu_gb, 2)}) + "\n")
            metrik_dosyasi.flush()
            t0 = time.time()

        son_adim = adim == e.en_fazla_adim
        if ana and (adim % e.degerlendirme_araligi == 0 or son_adim):
            dgr = kayip_tahmin(model, dogrulama_toplu, e.degerlendirme_adimi, baglam)
            gunluk(f"  >> doğrulama kaybı {dgr:.4f} | perplexity {math.exp(min(dgr, 20)):.1f}")
            metrik_dosyasi.write(json.dumps({"adim": adim, "dogrulama_kaybi": dgr}) + "\n")
            if dgr < en_iyi:
                en_iyi = dgr
                checkpoint_kaydet(deney_klasoru / "en_iyi.pt", model, None, adim, en_iyi, ayarlar, tur)
                gunluk("  >> yeni en iyi model kaydedildi: en_iyi.pt")

        if ana and (adim % e.kayit_araligi == 0 or son_adim):
            checkpoint_kaydet(deney_klasoru / "son.pt", model, optimizer, adim, en_iyi, ayarlar, tur)
        if ana and adim % e.anlik_kayit_araligi == 0:
            anlik_kaydet(deney_klasoru, model, adim, ayarlar, en_iyi, tur, e.anlik_kayit_sayisi)
        if ana and (adim % e.ornek_araligi == 0 or son_adim):
            ornek = ornek_uret(model, ayarlar, gunluk)
            gunluk("  >> örnekler:\n" + ornek)
            bildir_(f"📈 Kaan {tur} adım {adim}/{e.en_fazla_adim}\nkayıp {toplam_kayip:.3f} | en iyi doğrulama {en_iyi:.3f}\n{ornek}")

    if sure_doldu and ana:                       # süre dolunca kaldığı yerden devam için son durumu yaz
        checkpoint_kaydet(deney_klasoru / "son.pt", model, optimizer, adim, en_iyi, ayarlar, tur)
        (deney_klasoru / "SURE_DOLDU").write_text(f"{adim}\n")
        bildir_(f"⏸ Kaan {tur}: süre doldu, {adim}/{e.en_fazla_adim}. son.pt kaydedildi, devam edilebilir.")
    elif adim >= e.en_fazla_adim:
        bildir_(f"✅ Kaan {tur} tamamlandı: {adim} adım, en iyi doğrulama kaybı {en_iyi:.3f}")
    metrik_dosyasi.close()
    return model, en_iyi


# --------------------------------------------------------------------------- ön eğitim

def on_egitim(ayarlar: Ayarlar, devam: bool = True, gunluk: Callable[[str], None] = print):
    """data/islenmis/*.bin üzerinde modeli sıfırdan (veya son.pt'den devam ederek) eğitir."""
    e = ayarlar.egitim
    rank, world, local_rank, cihaz = dagitik.baslat(e.cihaz)
    ana = rank == 0
    if not ana:
        gunluk = lambda m: None                   # noqa: E731 — yalnızca rank 0 konuşur
    torch.manual_seed(e.tohum + rank)             # her GPU farklı veri parçalarını çeksin
    if cihaz == "cpu":
        torch.set_num_threads(max(1, e.cpu_is_parcacigi // world))
    if world > 1:
        # Adım başına toplam token sabit kalsın (öğrenme oranı takvimi bozulmasın): birikimi GPU sayısına böl.
        yeni_birikim = max(1, e.birikim_adimi // world)
        gunluk(f"{world} GPU/süreç: birikim {e.birikim_adimi} → {yeni_birikim} (adım başı token sabit)")
        e.birikim_adimi = yeni_birikim

    islenmis = ayarlar.yol(ayarlar.veri.islenmis_klasor)
    baglam_uz = ayarlar.model.baglam_uzunlugu
    egitim_verisi = TokenVerisi(islenmis / "egitim.bin", baglam_uz)
    dogrulama_verisi = TokenVerisi(islenmis / "dogrulama.bin", baglam_uz)
    gunluk(f"cihaz: {cihaz} | eğitim tokenı: {len(egitim_verisi):,} | doğrulama tokenı: {len(dogrulama_verisi):,}")

    deney = ayarlar.deney_klasoru
    son = deney / "son.pt"
    if devam and son.exists():
        model, ckpt = checkpoint_yukle(son, cihaz)
        optimizer = model.optimizer_olustur(e.ogrenme_orani, e.agirlik_azaltma, cihaz, e.optimizer_turu)
        if ckpt.get("optimizer"):
            optimizer.load_state_dict(ckpt["optimizer"])
        baslangic, en_iyi = ckpt["adim"], ckpt["en_iyi_dogrulama"]
        del ckpt   # 537M: CPU'da 3.2 GB; eğitim boyunca tutulmasın
        gunluk(f"{son} bulundu, {baslangic}. adımdan devam ediliyor.")
    else:
        model = GPT(ayarlar.model).to(cihaz)
        optimizer, baslangic, en_iyi = None, 0, float("inf")
    gunluk(f"model parametre sayısı: {model.parametre_sayisi() / 1e6:.2f} M")
    # Devamda tohumu adımla değiştir: yoksa her parça AYNI rastgele blokları çeker (2026-11-01: 537M'in 10 parçası
    # aynı ~150M tokenı tekrar gördü, doğrulama 3.82 → 4.06'ya çıktı).
    torch.manual_seed(e.tohum + rank + 1009 * baslangic)

    deney.mkdir(parents=True, exist_ok=True)
    if ana:
        with open(deney / "ayarlar.json", "w", encoding="utf-8") as f:
            json.dump({"model_adi": ayarlar.model_adi, "model": asdict(ayarlar.model), "egitim": asdict(e)},
                      f, ensure_ascii=False, indent=2)

    # gradient_as_bucket_view: gradyanlar DDP'nin iletişim tamponunda durur (aksi hâlde ikinci kopya; 537M'de +2 GB)
    ileri = DDP(model, device_ids=[local_rank] if cihaz == "cuda" else None, gradient_as_bucket_view=True) if world > 1 else None
    try:
        return egitim_dongusu(
            model, ayarlar,
            egitim_toplu=lambda: egitim_verisi.toplu_al(e.toplu_boyut, cihaz),
            dogrulama_toplu=lambda: dogrulama_verisi.toplu_al(e.toplu_boyut, cihaz),
            deney_klasoru=deney, cihaz=cihaz, tur="on_egitim",
            optimizer=optimizer, baslangic_adim=baslangic, en_iyi=en_iyi, gunluk=gunluk, ileri_model=ileri,
        )
    finally:
        dagitik.temizle()
