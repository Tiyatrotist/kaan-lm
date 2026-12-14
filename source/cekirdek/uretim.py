"""Metin üretimi: modele bir başlangıç verip devamını token token yazdırmak.

Her adımda model sözlükteki her token için bir puan (logit) verir. Bunları olasılığa
çevirip içinden bir token seçeriz. Seçim şekli üretimin karakterini belirler:
  * sicaklik (temperature): <1 daha temkinli/tekrarcı, >1 daha yaratıcı/dağınık
  * top_k : yalnızca en olası k token arasından seç
  * top_p : olasılıkları toplamı p'yi geçene kadar en iyileri al (nucleus sampling)
  * tekrar_cezasi: >1 ise son `tekrar_penceresi` tokendaki tokenların puanı azaltılır; küçük
    modellerin "bir şeyin, bir şeyin, ..." gibi döngülere düşmesini azaltır (1.0 = kapalı)
  * ngram_yasagi: n > 0 ise modelin KENDİ ürettiği tokenlarda aynı n-gram ikinci kez oluşamaz (kesin döngü kırıcı;
    istemdeki n-gramlar sayılmaz, böylece RAG kaynağından alıntı yapılabilir). 0 = kapalı.
Ders: dersler/05-uretim.md
"""

from __future__ import annotations

import torch
import torch.nn.functional as F

from .tokenizer import EOS_ID


def _yasakli_tokenlar(uretilen: list[int], n: int) -> set[int]:
    """Üretilen dizide son n-1 tokenla başlayan bir n-gram daha önce görülmüşse, onu tamamlayan token yasaktır."""
    if n < 2 or len(uretilen) < n:
        return set()
    onek = tuple(uretilen[-(n - 1):])
    return {uretilen[i + n - 1] for i in range(len(uretilen) - n + 1) if tuple(uretilen[i:i + n - 1]) == onek}


def _sec(logits, idx, sicaklik, top_k, top_p, tekrar_cezasi, tekrar_penceresi, ngram_yasagi=0, uretim_basi=0):
    """logits (1,V) ve şimdiye dek bağlam idx (1,N) -> seçilen sonraki token (1,1).
    uretim_basi: idx içinde modelin ürettiği kısmın başladığı konum (ngram_yasagi yalnızca bunu sayar)."""
    if ngram_yasagi > 1:
        yasak = _yasakli_tokenlar(idx[0, uretim_basi:].tolist(), ngram_yasagi)
        if yasak and len(yasak) < logits.size(-1):
            logits[0, list(yasak)] = float("-inf")
    if tekrar_cezasi > 1.0:
        son = idx[0, -tekrar_penceresi:]
        puan = logits[0, son]
        # Pozitif puanı böl, negatifi çarp: her iki durumda da token daha az olası olur.
        logits[0, son] = torch.where(puan > 0, puan / tekrar_cezasi, puan * tekrar_cezasi)
    if sicaklik <= 0:  # açgözlü seçim: hep en olası token
        return logits.argmax(dim=-1, keepdim=True)
    logits = logits / sicaklik
    if top_k:
        esik = torch.topk(logits, min(top_k, logits.size(-1))).values[:, [-1]]
        logits[logits < esik] = float("-inf")
    if top_p and top_p < 1.0:
        sirali, sira = torch.sort(logits, descending=True)
        birikimli = torch.cumsum(F.softmax(sirali, dim=-1), dim=-1)
        at = birikimli - F.softmax(sirali, dim=-1) > top_p  # eşiği aşan ilk token kalsın
        sirali[at] = float("-inf")
        logits = torch.full_like(logits, float("-inf")).scatter(1, sira, sirali)
    return torch.multinomial(F.softmax(logits, dim=-1), num_samples=1)


@torch.no_grad()
def uret_akis(
    model,
    baslangic_ids: list[int],
    yeni_token: int = 100,
    sicaklik: float = 0.8,
    top_k: int | None = 50,
    top_p: float | None = 0.95,
    dur_tokenlari: set[int] | None = None,
    tekrar_cezasi: float = 1.0,
    tekrar_penceresi: int = 64,
    onbellek_kullan: bool = True,
    ngram_yasagi: int = 0,
):
    """Yeni üretilen token kimliklerini TEK TEK verir (akışlı arayüzler için). Durdurma tokenı verilmez.

    onbellek_kullan: KV önbelleği ile her adımda yalnızca YENİ tokenı işler (uzun bağlamda ~onlarca kat hızlı).
    İstem + yeni_token bağlama sığmıyorsa otomatik olarak kayan pencereli eski yola düşer."""
    model.eval()
    cihaz = next(model.parameters()).device
    dur_tokenlari = dur_tokenlari if dur_tokenlari is not None else {EOS_ID}
    baglam = model.ayarlar.baglam_uzunlugu
    idx = torch.tensor([baslangic_ids], dtype=torch.long, device=cihaz)
    ayar = (sicaklik, top_k, top_p, tekrar_cezasi, tekrar_penceresi, ngram_yasagi, len(baslangic_ids))

    if onbellek_kullan and len(baslangic_ids) + yeni_token <= baglam:
        logits, kv = model.cikarim(idx, None)                 # istemi tek seferde işle
        for _ in range(yeni_token):
            sonraki = _sec(logits[:, -1, :], idx, *ayar)
            token = sonraki.item()
            if token in dur_tokenlari:
                return
            yield token
            idx = torch.cat([idx, sonraki], dim=1)
            logits, kv = model.cikarim(sonraki, kv)
        return

    for _ in range(yeni_token):                               # eski yol: her adımda bağlamı baştan hesapla
        logits, _ = model(idx[:, -baglam:])
        sonraki = _sec(logits[:, -1, :], idx, *ayar)
        token = sonraki.item()
        if token in dur_tokenlari:
            return
        yield token
        idx = torch.cat([idx, sonraki], dim=1)


def uret(model, baslangic_ids: list[int], yeni_token: int = 100, *args, **kwargs) -> list[int]:
    """Yalnızca YENİ üretilen token kimliklerini liste olarak döndürür."""
    return list(uret_akis(model, baslangic_ids, yeni_token, *args, **kwargs))
