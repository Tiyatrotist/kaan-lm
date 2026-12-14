"""Kaan'ın beyni: küçük bir GPT (yalnızca-çözücü Transformer).

Büyük resim — bir token modelin içinden şöyle geçer:

    token kimliği ──► gömme (embedding) vektörü
                  ──► N × [ RMSNorm → Dikkat (RoPE ile) → artık bağlantı
                           RMSNorm → SwiGLU MLP          → artık bağlantı ]
                  ──► son RMSNorm ──► çıkış katmanı ──► sözlükteki her token için bir puan (logit)

Kullandığımız modern parçalar (Llama ailesiyle aynı tarifler):
  * RMSNorm  : LayerNorm'un daha basit ve hızlı hali.
  * RoPE     : Konum bilgisini vektörleri döndürerek verir; uzun bağlamda iyi genelleşir.
  * SwiGLU   : Kapılı bir ileri besleme ağı; aynı boyutta klasik MLP'den daha iyi öğrenir.
  * Ağırlık paylaşımı: giriş gömmesi ile çıkış katmanı aynı matrisi kullanır (parametre tasarrufu).

Ders: dersler/03-transformer.md
"""

from __future__ import annotations

import math

import torch
import torch.utils.checkpoint
import torch.nn as nn
import torch.nn.functional as F

from .ayarlar import ModelAyarlari

YOKSAY = -100  # kayıp hesabında atlanacak hedef (ör. ince ayarda kullanıcı mesajı)


class RMSNorm(nn.Module):
    """Her vektörü kendi büyüklüğüne (karekök ortalama kare) bölerek ölçekler."""

    def __init__(self, boyut: int, eps: float = 1e-6):
        super().__init__()
        self.eps = eps
        self.agirlik = nn.Parameter(torch.ones(boyut))

    def forward(self, x):
        return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps) * self.agirlik


def rope_tablosu(bas_boyutu: int, uzunluk: int, taban: float = 10000.0):
    """Her konum ve her boyut çifti için dönme açısının cos/sin değerlerini önceden hesaplar."""
    frekans = 1.0 / (taban ** (torch.arange(0, bas_boyutu, 2).float() / bas_boyutu))
    konum = torch.arange(uzunluk).float()
    aci = torch.outer(konum, frekans)                # (uzunluk, bas_boyutu/2)
    return torch.cos(aci), torch.sin(aci)


def rope_uygula(x, cos, sin):
    """x: (B, baş, T, bas_boyutu). Boyut çiftlerini (x1, x2) 2B düzlemde açıyla döndürür.

    Sonuç: iki tokenın dikkat puanı yalnızca ARALARINDAKİ MESAFEYE bağlı olur.
    """
    x1, x2 = x[..., 0::2], x[..., 1::2]
    cos, sin = cos[None, None], sin[None, None]
    donmus = torch.stack((x1 * cos - x2 * sin, x1 * sin + x2 * cos), dim=-1)
    return donmus.flatten(-2)


class Dikkat(nn.Module):
    """Nedensel öz-dikkat: her token yalnızca kendisinden ÖNCEKİ tokenlara bakabilir."""

    def __init__(self, a: ModelAyarlari):
        super().__init__()
        assert a.gizli_boyut % a.bas_sayisi == 0, "gizli_boyut, bas_sayisi'na tam bölünmeli"
        self.bas_sayisi = a.bas_sayisi
        self.bas_boyutu = a.gizli_boyut // a.bas_sayisi
        self.qkv = nn.Linear(a.gizli_boyut, 3 * a.gizli_boyut, bias=False)  # sorgu, anahtar, değer
        self.cikis = nn.Linear(a.gizli_boyut, a.gizli_boyut, bias=False)
        self.dropout = a.dropout

    def forward(self, x, cos, sin):
        B, T, C = x.shape
        q, k, v = self.qkv(x).split(C, dim=2)
        # (B, T, C) -> (B, baş, T, bas_boyutu): her baş vektörün farklı bir dilimine bakar
        q, k, v = (t.view(B, T, self.bas_sayisi, self.bas_boyutu).transpose(1, 2) for t in (q, k, v))
        q, k = rope_uygula(q, cos, sin), rope_uygula(k, cos, sin)
        # softmax(q·kᵀ / √d) · v — PyTorch'un hızlı ve bellek dostu uygulaması
        y = F.scaled_dot_product_attention(
            q, k, v, is_causal=True, dropout_p=self.dropout if self.training else 0.0
        )
        y = y.transpose(1, 2).contiguous().view(B, T, C)
        return self.cikis(y)


    def cikarim(self, x, cos, sin, kv=None):
        """Önbellekli dikkat (yalnızca çıkarım). x: yeni tokenlar (B,T,C); kv: önceki (k, v) veya None.
        İlk çağrıda (kv yok) T>=1 token birden işlenir (nedensel); sonraki çağrılarda T=1 olmalı."""
        B, T, C = x.shape
        q, k, v = self.qkv(x).split(C, dim=2)
        q, k, v = (t.view(B, T, self.bas_sayisi, self.bas_boyutu).transpose(1, 2) for t in (q, k, v))
        q, k = rope_uygula(q, cos, sin), rope_uygula(k, cos, sin)   # cos/sin geçmiş uzunluğundan başlar
        if kv is not None:
            assert T == 1, "önbellekli adımda tek token verilmeli"
            k, v = torch.cat([kv[0], k], dim=2), torch.cat([kv[1], v], dim=2)
            y = F.scaled_dot_product_attention(q, k, v, is_causal=False)   # tek sorgu tüm geçmişe bakar
        else:
            y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        return self.cikis(y.transpose(1, 2).contiguous().view(B, T, C)), (k, v)


class SwiGLU(nn.Module):
    """İleri besleme ağı: cikis( silu(kapi(x)) * yukari(x) )."""

    def __init__(self, a: ModelAyarlari):
        super().__init__()
        ara = a.ara_boyut or _ara_boyut_hesapla(a.gizli_boyut)
        self.kapi = nn.Linear(a.gizli_boyut, ara, bias=False)
        self.yukari = nn.Linear(a.gizli_boyut, ara, bias=False)
        self.asagi = nn.Linear(ara, a.gizli_boyut, bias=False)
        self.drop = nn.Dropout(a.dropout)

    def forward(self, x):
        return self.drop(self.asagi(F.silu(self.kapi(x)) * self.yukari(x)))


def _ara_boyut_hesapla(gizli: int) -> int:
    # Llama tarifi: 4*gizli'nin 2/3'ü (3 matris olduğu için), 64'ün katına yuvarla.
    ara = int(2 * (4 * gizli) / 3)
    return 64 * ((ara + 63) // 64)


class Blok(nn.Module):
    """Bir transformer katmanı. Artık bağlantılar (x + ...) derin ağın eğitilebilmesini sağlar."""

    def __init__(self, a: ModelAyarlari):
        super().__init__()
        self.norm1 = RMSNorm(a.gizli_boyut)
        self.dikkat = Dikkat(a)
        self.norm2 = RMSNorm(a.gizli_boyut)
        self.mlp = SwiGLU(a)

    def forward(self, x, cos, sin):
        x = x + self.dikkat(self.norm1(x), cos, sin)
        x = x + self.mlp(self.norm2(x))
        return x


    def cikarim(self, x, cos, sin, kv=None):
        a, kv = self.dikkat.cikarim(self.norm1(x), cos, sin, kv)
        x = x + a
        return x + self.mlp(self.norm2(x)), kv


class GPT(nn.Module):
    def __init__(self, a: ModelAyarlari):
        super().__init__()
        self.ayarlar = a
        self.gomme = nn.Embedding(a.sozluk_boyutu, a.gizli_boyut)
        self.drop = nn.Dropout(a.dropout)
        self.bloklar = nn.ModuleList(Blok(a) for _ in range(a.katman_sayisi))
        self.son_norm = RMSNorm(a.gizli_boyut)
        self.cikis = nn.Linear(a.gizli_boyut, a.sozluk_boyutu, bias=False)
        self.cikis.weight = self.gomme.weight  # ağırlık paylaşımı

        cos, sin = rope_tablosu(a.gizli_boyut // a.bas_sayisi, a.baglam_uzunlugu, a.rope_tabani)
        self.register_buffer("rope_cos", cos, persistent=False)
        self.register_buffer("rope_sin", sin, persistent=False)

        self.apply(self._baslangic_agirliklari)
        # Artık yola eklenen katmanları küçük başlat: derin ağ başta kararlı kalsın (GPT-2 tarifi).
        for ad, p in self.named_parameters():
            if ad.endswith("dikkat.cikis.weight") or ad.endswith("mlp.asagi.weight"):
                nn.init.normal_(p, mean=0.0, std=0.02 / math.sqrt(2 * a.katman_sayisi))

    @staticmethod
    def _baslangic_agirliklari(m):
        if isinstance(m, nn.Linear):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)
        elif isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, mean=0.0, std=0.02)

    @torch.no_grad()
    def cikarim(self, idx, onbellek=None):
        """KV önbellekli çıkarım. İlk çağrı: tüm istem (onbellek=None). Sonrakiler: tek token + dönen önbellek.
        Dönen: (son konumun logits'i (B,1,V), yeni önbellek). Toplam uzunluk bağlam_uzunlugu'nu aşmamalı."""
        gecmis = 0 if onbellek is None else onbellek[0][0].size(2)
        T = idx.size(1)
        if gecmis + T > self.ayarlar.baglam_uzunlugu:
            raise ValueError("bağlam sınırı aşıldı (önbellekli çıkarım)")
        x = self.gomme(idx)
        cos, sin = self.rope_cos[gecmis:gecmis + T], self.rope_sin[gecmis:gecmis + T]
        yeni = []
        for i, blok in enumerate(self.bloklar):
            x, kv = blok.cikarim(x, cos, sin, None if onbellek is None else onbellek[i])
            yeni.append(kv)
        return self.cikis(self.son_norm(x[:, -1:, :])), yeni

    def parametre_sayisi(self) -> int:
        n = sum(p.numel() for p in self.parameters())
        for m in self.modules():   # nicemli Linear: ağırlık paketli, parameters()'ta görünmez
            if callable(getattr(m, "weight", None)):
                n += m.weight().numel() + (m.bias().numel() if m.bias() is not None else 0)
        return n

    def forward(self, idx, hedefler=None, tam_logits=False):
        """idx: (B, T) token kimlikleri. hedefler verilirse çapraz entropi kaybı da döner.
        tam_logits: hedef yokken de TÜM konumların logits'ini döndürür (DPO log-olasılıkları için)."""
        B, T = idx.shape
        if T > self.ayarlar.baglam_uzunlugu:
            raise ValueError(f"Dizi uzunluğu {T}, bağlam sınırını ({self.ayarlar.baglam_uzunlugu}) aşıyor.")
        x = self.drop(self.gomme(idx))
        cos, sin = self.rope_cos[:T], self.rope_sin[:T]
        kaydet = self.ayarlar.aktivasyon_kaydi and self.training and torch.is_grad_enabled()
        for blok in self.bloklar:
            # Aktivasyon kaydı: büyük modelde (v0.4, 537M) ara çıktılar GPU belleğine sığmaz; geri yayılımda yeniden hesaplanır.
            x = torch.utils.checkpoint.checkpoint(blok, x, cos, sin, use_reentrant=False) if kaydet else blok(x, cos, sin)
        x = self.son_norm(x)

        if hedefler is None:
            return self.cikis(x if tam_logits else x[:, [-1], :]), None  # üretimde yalnızca son konum gerekli
        logits = self.cikis(x)
        # Kayıp: modelin doğru sonraki tokena verdiği olasılığın eksi logaritmasının ortalaması.
        kayip = F.cross_entropy(
            logits.view(-1, logits.size(-1)), hedefler.view(-1), ignore_index=YOKSAY
        )
        return logits, kayip

    def optimizer_olustur(self, ogrenme_orani: float, agirlik_azaltma: float, cihaz: str, tur: str = "adamw"):
        """AdamW. Ağırlık azaltma yalnızca matrislere uygulanır; norm ağırlıklarına uygulanmaz.
        tur="adamw8bit": Adam'ın iki durum tensörü 8 bitte tutulur (4 bayt/parametre yerine 1 → 537M'de 4.1 GB yerine 1.1 GB).
        Yalnız CUDA'da; CPU'da (testler, sunucu) olağan AdamW'ye düşer."""
        azalan = [p for p in self.parameters() if p.requires_grad and p.dim() >= 2]
        azalmayan = [p for p in self.parameters() if p.requires_grad and p.dim() < 2]
        gruplar = [
            {"params": azalan, "weight_decay": agirlik_azaltma},
            {"params": azalmayan, "weight_decay": 0.0},
        ]
        if tur == "adamw8bit" and cihaz == "cuda":
            import bitsandbytes as bnb   # yalnız GPU koşusunda gerekir (Kaggle şablonu kurar)
            return bnb.optim.AdamW8bit(gruplar, lr=ogrenme_orani, betas=(0.9, 0.95))
        return torch.optim.AdamW(
            gruplar, lr=ogrenme_orani, betas=(0.9, 0.95), fused=(cihaz == "cuda")
        )
