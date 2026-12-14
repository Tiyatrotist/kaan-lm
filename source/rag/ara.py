#!/usr/bin/env python3
"""Çok kaynaklı (Vikipedi, Vikisözlük, Vikikaynak) dizinde arama: önce tam başlık eşleşmesi, sonra BM25 (FTS5). Tamamen yerel, ücretsiz, CPU.

    from rag.ara import Arayici
    a = Arayici(); a.ara("Galatasaray ne zaman kuruldu?", k=3)

Her sonuç: {"baslik", "govde", "puan", "neden"}  (neden: "baslik" | "metin").
CLI: runtime/venv/bin/python -I source/rag/ara.py "soru"
"""
from __future__ import annotations

import itertools
import math
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, "/srv/apps/kaan/source")
from rag.metinler import DUR, baslik_anahtari, ek_varyantlari, kelimeler, kok, kok_dizgisi, ozel_ad_kumeleri, SORU_FIILLERI, sorgu_terimleri, TUR_ONEKLERI, TUR_SOZCUKLERI  # noqa: E402

DB = Path("/srv/apps/kaan/data/rag/bilgi.db")
ETIKET = {"Vikipedi": "kvikipedi", "Vikisözlük": "kvikisozluk", "Vikikaynak": "kvikikaynak"}
ONEM_AGIRLIGI = 2.5        # madde önemi (log uzunluk) sıralamaya bu ağırlıkla katılır
SOZLUK_SORUSU = re.compile(r"(ne demek|ne demektir|anlamı|anlamına|sözcüğü|kelimesi|eş anlamlı|zıt anlamlı|örnek cümle|cümle(de)? kullan|ne anlama)", re.I)
EDEBI_HUKUKI = re.compile(r"(türkü|şiir|mani\b|ağıt|destan|deyiş|kanun|anayasa|antlaşma|sözleşme|yasa\b|\bmadde\b|ayet|\bsure\b|sözleri)", re.I)
TANIM_SORUSU = re.compile(r"\b(nedir|kimdir|hakkında|nelerdir|ne demek|ne demektir)\b", re.I)
SAPKA = {"a": "â", "i": "î", "u": "û"}   # dizin şapkayı korur (remove_diacritics 0): "mevla" ↔ "mevlâ"


def katla(metin: str) -> str:
    return metin.translate(str.maketrans("âîû", "aiu"))


def yakin_mi(govde: str, ad: set[str], terimler: set[str], aralik: int = 1) -> bool:
    """Madde adı sözcüğü pasajda, her sorgu kökünün en çok `aralik` sözcük yakınında geçiyor mu ("Türkiye'nin başkenti": Ankara maddesinde evet,
    "Nijerya'nın başkenti … Türkiye" pasajında hayır)."""
    s = [katla(w) for w in kelimeler(govde, ek_at=True)]
    ad_yer = [i for i, w in enumerate(s) if w in ad]
    return all(any(abs(i - j) <= aralik for j in ad_yer) for t in terimler for i in [i for i, w in enumerate(s) if katla(kok(w)) == t] or [10**9])


def baslik_anahtarlari(parca: list[str]) -> list[str]:
    """Kelime dizisinin olası başlık anahtarları, tam biçim önce. "yer çekimi" → "Yerçekimi" ("göz ne" ≠ "Gözne"); ek almış biçim:
    "penisilini" → "penisilin", "ışığın hızı" → "ışık hızı" (ek ilk/son kelimede aranır)."""
    anahtarlar = [" ".join(parca)]
    if any(x in DUR for x in parca):
        return anahtarlar
    if len(parca) == 2:
        anahtarlar.append("".join(parca))
    for a in ek_varyantlari(parca[0], genitif=len(parca) > 1)[:3]:       # tek kelimede ilgi eki atılmaz; çok kelimede yalnız ilk kelimede olabilir
        for b in ek_varyantlari(parca[-1], genitif=False)[:3] if len(parca) > 1 else [None]:
            anahtarlar.append(" ".join([a, *parca[1:-1], *([b] if b else [])]))
    return list(dict.fromkeys(anahtarlar))


class Arayici:
    def __init__(self, db: Path = DB):
        self.c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, check_same_thread=False)

    def _pasajlar(self, idler: list[int]) -> dict[int, tuple]:
        if not idler:
            return {}
        q = ",".join("?" * len(idler))
        return {r[0]: r for r in self.c.execute(f"SELECT id, baslik, govde, giris, onem, kaynak FROM pasaj WHERE id IN ({q})", idler)}

    @staticmethod
    def kaynak_secimi(soru: str) -> list[str]:
        """Soru türüne göre bakılacak kaynaklar (öncelik sırasıyla)."""
        if SOZLUK_SORUSU.search(soru):
            return ["Vikisözlük", "Vikipedi"]
        if EDEBI_HUKUKI.search(soru):
            return ["Vikikaynak", "Vikipedi"]
        return ["Vikipedi"]

    def baslik_eslesmesi(self, soru: str, kaynaklar: list[str]) -> int | None:
        """Sorudaki en uzun, tam başlık olan kelime dizisinin giriş pasajı; yoksa tanım sorusunda başlık sözcüğü yedeği."""
        kel = kelimeler(soru, ek_at=True)
        kumeler = ozel_ad_kumeleri(soru)
        ozel = {kel[i] for a, b in kumeler for i in range(a, b) if i < len(kel)} | ({kel[0]} if soru[:1].isupper() and kel else set())
        for n in range(min(5, len(kel)), 0, -1):
            for i in range(len(kel) - n + 1):
                parca = kel[i:i + n]
                if n == 1 and (parca[0] in DUR or len(parca[0]) < 2):   # 2 harfli adlar da başlık: "Ay", "Su"
                    continue
                if n == 1 and ozel - {parca[0]} and parca[0].startswith(TUR_ONEKLERI):
                    continue                              # "Çalıkuşu kimin eseri": soruda özel ad varken "eser/roman/yazar" başlık adayı olmaz
                if n > 1 and all(p in DUR for p in parca):
                    continue
                if any(a < i + n and b > i and (a < i or b > i + n) and not set(kel[a:b]) - set(parca) <= TUR_SOZCUKLERI for a, b in kumeler):
                    continue                              # "Fatih Sultan Mehmet" ≠ "Fatih": özel adın yalnız bir parçası (artığı "Nehri/Savaşı" gibi tür sözcüğüyse tamam)
                anahtarlar = baslik_anahtarlari(parca)
                for k in kaynaklar:                       # kaynak önceliği: ilk kaynakta bulunan eşleşme kazanır
                    for a in anahtarlar:
                        r = self.c.execute("SELECT ilk_id FROM baslik WHERE anahtar=? AND kaynak=?", (a, k)).fetchone()
                        if r:
                            return r[0]
        if "Vikipedi" not in kaynaklar:
            return None
        if TANIM_SORUSU.search(soru):
            return self.baslik_sozcugu(soru)
        # Tam başlık yok ("Einstein nerede doğdu?" → Albert Einstein): büyük harfle yazılmış ad (cümle başı dahil) başlık sözcüğü olarak aranır
        return self.baslik_sozcugu(soru, ozel) if ozel else None

    def baslik_sozcugu(self, soru: str, yalniz: set[str] | None = None) -> int | None:
        """Tam başlık yoksa: başlığında sorudaki adın geçtiği en önemli (en uzun) Vikipedi maddesi.
        "Atatürk" → "Mustafa Kemal Atatürk" (yönlendirmeler dizinde yok), "Mevlana" → "Mevlânâ Celâleddîn-i Rûmî"."""
        en_iyi = None
        kel = kelimeler(soru, ek_at=True)
        for w in (w for w in kel if w not in DUR and len(w) >= 3 and (yalniz is None or w in yalniz)):
            hedef = katla(w)
            # çok sözcüklü özel ad ("Fatih Sultan Mehmet"): başlık bunun tamamı olmalı; tek sözcükle ya da fazlalıklı başlıkla ("… Vakıf Üniversitesi") eşleşmez
            ad = next((set(map(katla, kel[a:b])) for a, b in ozel_ad_kumeleri(soru) if w in kel[a:b] and b - a >= 2), None)
            kokler = {"".join(v) for v in itertools.product(*[(h, SAPKA[h]) if h in SAPKA else (h,) for h in kok(hedef)])}
            sorgu = "etiket : kvikipedi AND baslik_kok : (" + " OR ".join(f'"{k}"' for k in kokler) + ")"
            try:
                satirlar = self.c.execute("SELECT p.id, p.baslik, p.onem FROM ara JOIN pasaj p ON p.id = ara.rowid "
                                          "WHERE ara MATCH ? AND p.giris = 1 ORDER BY p.onem DESC LIMIT 40", (sorgu,)).fetchall()
            except sqlite3.OperationalError:
                continue
            for pid, baslik, onem in satirlar:     # kök eşleşmesi geniş ("atatü" → Atatürkçülük): tam sözcük şart
                sozcukler = set(katla(baslik_anahtari(baslik)).split())
                if hedef in sozcukler and (ad is None or ad == sozcukler) and (en_iyi is None or onem > en_iyi[1]):
                    en_iyi = (pid, onem)
                    break
        return en_iyi[0] if en_iyi else None

    def madde_pasajlari(self, bid: int, soru: str) -> tuple[list[tuple], float | None]:
        """Başlık eşleşen maddenin pasajları (id'ler ardışık, en çok 12) ve sorunun madde adı dışındaki sözcüklerini en çok anan pasajın puanı (madde adı dışında sözcük yoksa None).
        O pasaj giriş pasajından daha çok anıyorsa öne alınır ("Japonya'nın başkenti" → başkenti anan pasaj); aksi hâlde sıra aynen kalır."""
        satirlar = self.c.execute("SELECT id, baslik, govde, giris, onem, kaynak FROM pasaj WHERE id BETWEEN ? AND ? ORDER BY id", (bid, bid + 11)).fetchall()
        ilk = satirlar[0]
        satirlar = list(itertools.takewhile(lambda r: (r[1], r[5]) == (ilk[1], ilk[5]) and (r[0] == bid or not r[3]), satirlar))
        ad = {katla(t) for t in kok_dizgisi(re.sub(r"\s*\([^)]*\)", "", ilk[1])).split()}
        artan = {t for t in {katla(t) for t in sorgu_terimleri(soru)} - ad if not t.startswith(TUR_ONEKLERI)}      # "kimin eseri": tür sözcüğü ayrıntı değildir
        if not artan or artan <= {katla(kok(w)) for w in SORU_FIILLERI}:      # yalnız fiil ("kim yazdı") ayrıntı değildir: giriş kalır, başka maddeden pasaj öne alınmaz
            return satirlar, None
        sayisal = re.search(r"ne zaman|kaç|hangi yıl|tarih", soru, re.I) is not None     # tarih/sayı sorusunda rakam içeren pasaj yarım puan fazla
        fiil = {katla(kok(w)) for w in SORU_FIILLERI}
        agirlik = {t: 0.25 if t in fiil else 1.0 for t in artan}       # fiil (yazdı/oldu…) tek başına kanıt değil
        puan = {r[0]: sum(agirlik[t] for t in artan & {katla(x) for x in kok_dizgisi(r[2]).split()}) + (0.5 if sayisal and re.search(r"\d{3,4}", r[2]) else 0)
                for r in satirlar}
        en_iyi = max(puan, key=lambda i: (puan[i], i == bid, -i))
        if puan[en_iyi] > puan[bid] and puan[en_iyi] >= 1:
            satirlar = [r for r in satirlar if r[0] == en_iyi] + [r for r in satirlar if r[0] != en_iyi]
        return satirlar, puan[en_iyi]

    def fts(self, terimler: list[str], kaynaklar: list[str], sinir: int = 100) -> list[tuple[int, float]]:
        """BM25 (OR). AND sorgusu OR'un alt kümesi ve aynı puanı verdiği için ayrıca gerekmez; önem puanıyla yeniden sıralanır."""
        if not terimler:
            return []
        sorgu = " OR ".join(f'"{t}"' for t in terimler)
        try:
            etiketler = " OR ".join(ETIKET[k] for k in kaynaklar)       # JOIN YOK: süzgeç FTS'in içinde
            return self.c.execute(
                "SELECT rowid, bm25(ara, 8.0, 1.0, 0.0) FROM ara WHERE ara MATCH ? ORDER BY bm25(ara, 8.0, 1.0, 0.0) LIMIT ?",
                (f"etiket : ({etiketler}) AND ({sorgu})", sinir)).fetchall()
        except sqlite3.OperationalError:
            return []

    def fts_govde_ve(self, terimler: list[str], kaynaklar: list[str], sinir: int = 30) -> list[int]:
        """Tüm terimleri GÖVDEDE geçen pasajlar (başlık sütunu sayılmaz), BM25 + madde önemi sırasıyla: "Fransa'nın başkenti" → "Paris, Fransa'nın
        başkenti…". OR aramasında başlığında terim geçen yan maddeler (başlık ağırlığı 8) bunu 100'ün dışına iter."""
        if len(terimler) < 2:
            return []
        try:
            etiketler = " OR ".join(ETIKET[k] for k in kaynaklar)
            satirlar = self.c.execute(
                "SELECT rowid, bm25(ara, 0.0, 1.0, 0.0) FROM ara WHERE ara MATCH ? ORDER BY bm25(ara, 0.0, 1.0, 0.0) LIMIT 200",
                (f"etiket : ({etiketler}) AND govde_kok : (" + " AND ".join(f'"{t}"' for t in terimler) + ")",)).fetchall()
        except sqlite3.OperationalError:
            return []
        onem = dict(self.c.execute(f"SELECT id, onem FROM pasaj WHERE id IN ({','.join('?' * len(satirlar))})", [r for r, _ in satirlar]).fetchall()) if satirlar else {}
        return [r for _, r in sorted(((-bm + ONEM_AGIRLIGI * math.log10(max(onem.get(r, 1), 1)), r) for r, bm in satirlar), reverse=True)[:sinir]]

    def ara(self, soru: str, k: int = 3, madde_basina: int = 2, haric: set[str] | None = None) -> list[dict]:
        sonuc, sayac = [], {}
        haric = haric or set()

        def ekle(p, puan, neden):
            if p is None or p[1] in haric or any(s["id"] == p[0] for s in sonuc):
                return
            if sayac.get(p[1], 0) >= madde_basina:
                return
            sayac[p[1]] = sayac.get(p[1], 0) + 1
            sonuc.append({"id": p[0], "baslik": p[1], "govde": p[2], "puan": round(puan, 3), "neden": neden, "kaynak": p[5]})

        kaynaklar = self.kaynak_secimi(soru)
        bid = self.baslik_eslesmesi(soru, kaynaklar)
        adaylar = self.fts(sorgu_terimleri(soru), kaynaklar)
        madde, madde_puani = self.madde_pasajlari(bid, soru) if bid else ([], None)
        pas = {r[0]: r for r in madde} | self._pasajlar([r for r, _ in adaylar if r not in {m[0] for m in madde}])
        # BM25 (negatif; küçük = iyi) + madde önemi: büyük/önemli maddeler yan maddelerin önüne geçer
        puanli = sorted(
            ((-bm + ONEM_AGIRLIGI * math.log10(max(pas[rid][4], 1)), rid) for rid, bm in adaylar if rid in pas),
            reverse=True)
        if madde and madde_puani == 0:
            # Madde sorulan ayrıntıyı hiç anmıyor ("Türkiye'nin başkenti": Türkiye maddesinde Ankara yok): sorunun tüm terimlerini anan,
            # madde adı terimlere yakın geçen pasaj öne
            terimler = {katla(t) for t in sorgu_terimleri(soru)}
            ad = {katla(w) for w in kelimeler(re.sub(r"\s*\([^)]*\)", "", madde[0][1]))}          # madde adının kendisi (kök değil) pasajda geçmeli: "dinamit" ≠ "dinamo"
            ve = self.fts_govde_ve(sorgu_terimleri(soru), kaynaklar)
            pas |= self._pasajlar([r for r in ve if r not in pas])
            tam = next((rid for rid in ve[:20] + [r for _, r in puanli[:10]] if rid in pas and terimler <= {katla(t) for t in kok_dizgisi(pas[rid][2]).split()}
                        and ad <= {katla(w) for w in kelimeler(pas[rid][2], ek_at=True)} and yakin_mi(pas[rid][2], ad, terimler - {katla(kok(w)) for w in ad})), None)
            if tam:
                ekle(pas[tam], 95.0, "metin")
        if madde:
            ekle(madde[0], 100.0, "baslik")
            if TANIM_SORUSU.search(soru) is None and len(madde) > 1:      # giriş ya da ikinci pasaj da faydalı
                ekle(madde[1], 90.0, "baslik")
        for puan, rid in puanli:
            if len(sonuc) >= k:
                break
            ekle(pas[rid], puan, "metin")
        return sonuc[:k]


if __name__ == "__main__":
    a = Arayici()
    for s in sys.argv[1:]:
        print(f"\n### {s}")
        for r in a.ara(s):
            print(f"[{r['kaynak'][:6]}|{r['neden']:6}] {r['baslik']}: {r['govde'][:170]}".replace("\n", " / "))
