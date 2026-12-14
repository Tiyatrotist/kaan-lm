"""Türkçe tokenizer: metni modelin anlayacağı sayılara (token kimliklerine) çevirir.

Neden kendi tokenizer'ımız? İngilizce ağırlıklı tokenizer'lar Türkçe kelimeleri anlamsız
küçük parçalara böler: "gelemeyeceklermiş" 8-10 parçaya ayrılabilir. Kendi Türkçe
verimizle eğittiğimiz tokenizer ise "gel", "emeyecek", "ler", "miş" gibi eklere yakın
parçalar öğrenir. Daha az token = daha uzun bağlam = daha ucuz eğitim.
"Az kelimeyle çok şey anlatmak" mottomuzun teknik karşılığı budur.

Yöntem: SentencePiece Unigram. Ders: dersler/01-tokenizer.md
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Iterable, Iterator

import sentencepiece as spm

# Sabit kimlikler: model ve ince ayar kodu bunlara güvenir, değiştirmeyin.
PAD_ID, UNK_ID, BOS_ID, EOS_ID = 0, 1, 2, 3

# Sohbet (ince ayar) için özel tokenlar. Tokenizer bunları asla bölmez.
SOHBET_TOKENLARI = ["<|sistem|>", "<|kullanici|>", "<|asistan|>", "<|son|>"]
# Hesap aracı (v2'den): model <|hesap|>12*37<|/hesap|> yazar, araya veri/matematik.hesapla sonucu konur. Kimlik 8, 9.
HESAP_TOKENLARI = ["<|hesap|>", "<|/hesap|>"]


def tokenizer_egit(
    belgeler: Iterable[str],
    cikis_klasoru: str | Path,
    sozluk_boyutu: int = 16000,
    en_fazla_cumle: int = 2_000_000,
    tohum: int = 1337,
) -> Path:
    """Verilen belgelerden SentencePiece Unigram tokenizer eğitir.

    en_fazla_cumle: RAM'i korumak için (7.7 GB!) en fazla bu kadar satır örneklenir.
    """
    cikis_klasoru = Path(cikis_klasoru)
    cikis_klasoru.mkdir(parents=True, exist_ok=True)

    # Rezervuar örnekleme: veri ne kadar büyük olursa olsun RAM'e sığacak kadar satır seç.
    rnd = random.Random(tohum)
    secilen: list[str] = []
    goruldu = 0
    for belge in belgeler:
        for satir in belge.split("\n"):
            satir = satir.strip()
            if not satir:
                continue
            goruldu += 1
            if len(secilen) < en_fazla_cumle:
                secilen.append(satir)
            else:
                j = rnd.randrange(goruldu)
                if j < en_fazla_cumle:
                    secilen[j] = satir
    if not secilen:
        raise ValueError("Tokenizer eğitmek için hiç metin bulunamadı. data/ham klasörünü doldurun.")

    gecici = cikis_klasoru / "_egitim_metni.txt"
    gecici.write_text("\n".join(secilen), encoding="utf-8")
    del secilen                              # SentencePiece eğitimi kendi kopyasını tutar; 3 GB sınırında yer aç
    onek = cikis_klasoru / "tokenizer"
    spm.set_random_generator_seed(tohum)
    try:
        spm.SentencePieceTrainer.train(
            input=str(gecici),
            model_prefix=str(onek),
            model_type="unigram",
            vocab_size=sozluk_boyutu,
            character_coverage=1.0,          # Türk alfabesi küçük; hiçbir harfi dışarıda bırakma
            byte_fallback=True,              # bilinmeyen karakter -> baytlar (UNK yerine)
            split_digits=True,               # sayıları rakam rakam böl: 1923 -> 1 9 2 3
            normalization_rule_name="identity",  # normalizasyonu metin.py'de biz yapıyoruz
            remove_extra_whitespaces=False,
            pad_id=PAD_ID, unk_id=UNK_ID, bos_id=BOS_ID, eos_id=EOS_ID,
            pad_piece="<pad>", unk_piece="<unk>", bos_piece="<s>", eos_piece="</s>",
            user_defined_symbols=SOHBET_TOKENLARI + HESAP_TOKENLARI,
            hard_vocab_limit=False,          # küçük veride sözlük hedefin altında kalabilir
            num_threads=4,
        )
    finally:
        gecici.unlink(missing_ok=True)
    return onek.with_suffix(".model")


class Tokenizer:
    """Eğitilmiş tokenizer'ı yükler ve metin <-> kimlik dönüşümü yapar."""

    def __init__(self, model_yolu: str | Path):
        model_yolu = Path(model_yolu)
        if model_yolu.is_dir():
            model_yolu = model_yolu / "tokenizer.model"
        if not model_yolu.exists():
            raise FileNotFoundError(
                f"Tokenizer bulunamadı: {model_yolu}. Önce 'kaan_cli.py tokenizer-egit' çalıştırın."
            )
        self.sp = spm.SentencePieceProcessor(model_file=str(model_yolu))

    @property
    def sozluk_boyutu(self) -> int:
        return self.sp.get_piece_size()

    def kodla(self, metin: str, bos: bool = False, eos: bool = False) -> list[int]:
        ids = self.sp.encode(metin)
        if bos:
            ids = [BOS_ID] + ids
        if eos:
            ids = ids + [EOS_ID]
        return ids

    def coz(self, ids: Iterable[int]) -> str:
        # Model sözlüğü tokenizer'dan büyükse (hard_vocab_limit=False), boştaki kimlikleri atla.
        n = self.sozluk_boyutu
        return self.sp.decode([int(i) for i in ids if 0 <= int(i) < n])

    def parcalar(self, metin: str) -> list[str]:
        """Metnin hangi parçalara bölündüğünü gösterir (öğrenmek için çok faydalı)."""
        return self.sp.encode(metin, out_type=str)

    def token_kimligi(self, parca: str) -> int:
        return self.sp.piece_to_id(parca)

    def __iter__(self) -> Iterator[str]:
        for i in range(self.sozluk_boyutu):
            yield self.sp.id_to_piece(i)
