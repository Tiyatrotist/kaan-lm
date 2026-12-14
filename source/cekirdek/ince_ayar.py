"""İnce ayar (SFT — denetimli ince ayar): metin tamamlayan modeli SOHBET eden modele çevirmek.

Ön eğitimden çıkan model yalnızca "metni devam ettirmeyi" bilir. Ona soru sorduğunuzda
cevap vermek yerine başka bir soru yazabilir. İnce ayarda, örnek sohbetlerle şunu öğretiriz:
"<|kullanici|> mesajından sonra <|asistan|> gelir ve sen orada yardımcı bir cevap yazarsın."

Veri biçimi (data/sohbet/*.jsonl, her satır bir sohbet):
  {"mesajlar": [
      {"rol": "sistem",    "icerik": "Sen Kaan'sın. Kısa ve öz Türkçe cevap verirsin."},
      {"rol": "kullanici", "icerik": "Türkiye'nin başkenti neresidir?"},
      {"rol": "asistan",   "icerik": "Ankara."}
  ]}

Önemli hile: Kaybı YALNIZCA asistan cevaplarında hesaplarız. Model kullanıcının ne
yazacağını tahmin etmeyi öğrenmesin; nasıl cevap vereceğini öğrensin.
Ders: dersler/06-ince-ayar.md
"""

from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path
from typing import Callable

import torch

from .ayarlar import Ayarlar
from .egitim import checkpoint_yukle, cihaz_sec, egitim_dongusu
from .metin import normalize_et
from .model import YOKSAY
from .tokenizer import BOS_ID, PAD_ID, Tokenizer

ROL_TOKENI = {"sistem": "<|sistem|>", "kullanici": "<|kullanici|>", "asistan": "<|asistan|>"}
SON_TOKENI = "<|son|>"


def sohbet_kodla(tokenizer: Tokenizer, mesajlar: list[dict]) -> tuple[list[int], list[int]]:
    """Bir sohbeti token kimliklerine çevirir ve her token için öğrenilecek mi bilgisini üretir.

    Dönen `etiketler` listesinde öğrenilmeyecek konumlar YOKSAY (-100) olur.
    Şablon:  <s> <|sistem|> ... <|son|> <|kullanici|> ... <|son|> <|asistan|> ... <|son|> ...
    """
    son_id = tokenizer.token_kimligi(SON_TOKENI)
    ids, etiketler = [BOS_ID], [YOKSAY]
    for m in mesajlar:
        rol, icerik = m["rol"], normalize_et(m["icerik"])
        if rol not in ROL_TOKENI:
            raise ValueError(f"Bilinmeyen rol: {rol!r} (geçerli: {list(ROL_TOKENI)})")
        bas = [tokenizer.token_kimligi(ROL_TOKENI[rol])]
        govde = tokenizer.kodla(icerik) + [son_id]
        ids += bas + govde
        if rol == "asistan":
            etiketler += [YOKSAY] * len(bas) + govde  # asistan cevabı + <|son|> öğrenilir
        else:
            etiketler += [YOKSAY] * (len(bas) + len(govde))
    return ids, etiketler


def sohbet_istemi(tokenizer: Tokenizer, mesajlar: list[dict]) -> list[int]:
    """Üretim için: geçmiş mesajları kodlar ve sonuna <|asistan|> ekler; model buradan devam eder."""
    ids, _ = sohbet_kodla(tokenizer, mesajlar)
    return ids + [tokenizer.token_kimligi(ROL_TOKENI["asistan"])]


class SohbetVerisi:
    """data/sohbet/*.jsonl dosyalarını okuyup dolgulu (padding) toplular üretir."""

    def __init__(self, klasor: str | Path, tokenizer: Tokenizer, baglam_uzunlugu: int,
                 dogrulama_orani: float = 0.05, tohum: int = 1337):
        self.baglam = baglam_uzunlugu
        self.oncelikli: list[tuple[list[int], list[int]]] = []  # kimlik*.jsonl: seyrek ama önemli örnekler
        self.oncelik_orani = 0.06
        self.egitim: list[tuple[list[int], list[int]]] = []
        self.dogrulama: list[tuple[list[int], list[int]]] = []
        dosyalar = sorted(Path(klasor).rglob("*.jsonl"))
        if not dosyalar:
            raise FileNotFoundError(f"{klasor} içinde .jsonl sohbet dosyası yok.")
        for dosya in dosyalar:
            for satir in open(dosya, encoding="utf-8"):
                if not satir.strip():
                    continue
                if "{{" in satir or "}}" in satir or "|dil=" in satir:  # wiki şablon artığı
                    continue
                nesne = json.loads(satir)
                if "mesajlar" not in nesne:   # sohbet biçiminde olmayan satırı (ör. metrik) atla
                    continue
                ids, etk = sohbet_kodla(tokenizer, nesne["mesajlar"])
                ids, etk = ids[: baglam_uzunlugu + 1], etk[: baglam_uzunlugu + 1]
                if dosya.name.startswith("kimlik"):
                    self.oncelikli.append((ids, etk))
                    continue
                h = int(hashlib.md5(satir.encode()).hexdigest()[:8], 16) / 2**32
                (self.dogrulama if h < dogrulama_orani else self.egitim).append((ids, etk))
        if not self.egitim:
            raise ValueError("Hiç eğitim sohbeti yok.")
        if not self.dogrulama:  # çok küçük veri setlerinde doğrulamaya bir örnek ayır
            self.dogrulama.append(self.egitim[-1])
        self.rnd = random.Random(tohum)

    def toplu_al(self, toplu_boyut: int, cihaz: str, dogrulama: bool = False):
        havuz = self.dogrulama if dogrulama else self.egitim
        ornekler = []
        for _ in range(toplu_boyut):
            if not dogrulama and self.oncelikli and self.rnd.random() < self.oncelik_orani:
                ornekler.append(self.rnd.choice(self.oncelikli))
            else:
                ornekler.append(self.rnd.choice(havuz))
        uzunluk = max(len(ids) for ids, _ in ornekler) - 1
        x = torch.full((toplu_boyut, uzunluk), PAD_ID, dtype=torch.long)
        y = torch.full((toplu_boyut, uzunluk), YOKSAY, dtype=torch.long)
        for i, (ids, etk) in enumerate(ornekler):
            n = len(ids) - 1
            x[i, :n] = torch.tensor(ids[:-1])
            y[i, :n] = torch.tensor(etk[1:])  # her konumda bir SONRAKİ tokenı tahmin et
        return x.to(cihaz), y.to(cihaz)


def ince_ayar(ayarlar: Ayarlar, temel_checkpoint: str | Path, gunluk: Callable[[str], None] = print):
    """Ön eğitilmiş modeli (ör. workspaces/kaan-mini/en_iyi.pt) sohbet verisiyle eğitir.

    Model mimarisi checkpoint'ten gelir; ayarlar dosyasından yalnızca `egitim` ve `veri`
    bölümleri kullanılır (genelde daha düşük öğrenme oranı ve daha az adım).
    """
    e = ayarlar.egitim
    cihaz = cihaz_sec(e.cihaz)
    torch.manual_seed(e.tohum)
    if cihaz == "cpu":
        torch.set_num_threads(e.cpu_is_parcacigi)

    model, _ = checkpoint_yukle(temel_checkpoint, cihaz)
    ayarlar.model = model.ayarlar
    tokenizer = Tokenizer(ayarlar.yol(ayarlar.veri.tokenizer_klasor))
    veri = SohbetVerisi(ayarlar.yol(ayarlar.veri.sohbet_klasor), tokenizer,
                        model.ayarlar.baglam_uzunlugu, tohum=e.tohum)
    gunluk(f"temel model: {temel_checkpoint} | sohbet: {len(veri.egitim)} eğitim, {len(veri.dogrulama)} doğrulama, {len(veri.oncelikli)} öncelikli (kimlik)")

    return egitim_dongusu(
        model, ayarlar,
        egitim_toplu=lambda: veri.toplu_al(e.toplu_boyut, cihaz),
        dogrulama_toplu=lambda: veri.toplu_al(e.toplu_boyut, cihaz, dogrulama=True),
        deney_klasoru=ayarlar.deney_klasoru, cihaz=cihaz, tur="ince_ayar", gunluk=gunluk,
    )
