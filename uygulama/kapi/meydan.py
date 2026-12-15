"""Alfabe Studio / Meydan arka ucu: satranç, programla üretilen bulmacalar, kör karşılaştırma.
Sözleşme: tmp/meydan/SOZLESME.md. Kör karşılaştırmada istem ve cevaplar saklanmaz, günlüğe yazılmaz. Oyun verisi eğitimde kullanılmaz."""
from __future__ import annotations

import json
import random
import re
import secrets
import time

import chess
from fastapi import FastAPI, Request

import hak

P = "/v1/studio/meydan"
MODELLER = ("kaan", "kaanq-1")
YARIM_HAMLE_SINIRI = 300

SEMA = """
CREATE TABLE IF NOT EXISTS meydan_satranc (id TEXT PRIMARY KEY, kullanici_id TEXT NOT NULL, model TEXT NOT NULL, hamleler TEXT NOT NULL DEFAULT '[]',
  durum TEXT NOT NULL DEFAULT 'devam', sonuc TEXT, kaan_hamle_sayisi INTEGER NOT NULL DEFAULT 0, gecersiz_sayisi INTEGER NOT NULL DEFAULT 0, zaman INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS meydan_bulmaca (id TEXT PRIMARY KEY, kullanici_id TEXT NOT NULL, tur TEXT NOT NULL, soru TEXT NOT NULL, cevap TEXT NOT NULL,
  cevaplandi INTEGER NOT NULL DEFAULT 0, sen_dogru INTEGER, model TEXT, model_dogru INTEGER, zaman INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS meydan_kor (id TEXT PRIMARY KEY, kullanici_id TEXT NOT NULL, a_model TEXT NOT NULL, b_model TEXT NOT NULL, secim TEXT, zaman INTEGER NOT NULL);
"""

# ---- satranç: model çıktısından hamle ayıklama ------------------------------------------------------------------------------------
_TR_TAS = str.maketrans({"Ş": "K", "V": "Q", "F": "B", "A": "N"})   # Şah, Vezir, Fil, At (Türkçe Kale = K, İngilizce Şah ile çakışır: Şah olarak okunur)


def hamle_ayikla(metin: str, tahta: chess.Board):
    """Metindeki ilk yasal SAN/UCI hamlesi (chess.Move) ya da None. Saftır; tahtayı değiştirmez."""
    metin = re.sub(r"(?<!\w)\d+\s*\.{1,3}", " ", metin or "")   # "1." ve "1..." sıra numaraları
    for belirtec in re.split(r"[\s,;:()\[\]\"'`*]+", metin):
        b = belirtec.strip("+#!?.")
        if not b:
            continue
        for aday in dict.fromkeys((b, b.translate(_TR_TAS), b.replace("0-0-0", "O-O-O").replace("0-0", "O-O"))):
            for cozucu in (tahta.parse_san, tahta.parse_uci):
                try:
                    return cozucu(aday)
                except ValueError:
                    pass
    return None


def hamle_gecmisi(hamleler) -> str:
    """SAN geçmişi: '1. e4 e5 2. Nf3'."""
    parcalar = []
    for i, h in enumerate(hamleler):
        parcalar.append(f"{i // 2 + 1}. {h['san']}" if i % 2 == 0 else h["san"])
    return " ".join(parcalar) or "(henüz hamle yok)"


def bitis(tahta: chess.Board, yarim: int):
    """(durum, sonuc) ya da oyun sürüyorsa None."""
    if tahta.is_checkmate():
        return ("sen_kazandin", "Şah mat. Sen kazandın.") if tahta.turn == chess.BLACK else ("kaan_kazandi", "Şah mat. Kaan kazandı.")
    if tahta.is_stalemate():
        return "berabere", "Pat, berabere."
    if tahta.is_insufficient_material():
        return "berabere", "Yetersiz taş, berabere."
    if tahta.is_seventyfive_moves() or tahta.is_fivefold_repetition() or yarim >= YARIM_HAMLE_SINIRI:
        return "berabere", "Berabere."
    return None


# ---- bulmaca üreticileri (saf; random.Random(tohum)) ------------------------------------------------------------------------------
KELIMELER = ["araba", "kitap", "masa", "okul", "deniz", "bulut", "kalem", "çiçek", "ekmek", "güneş", "yıldız", "kapı", "balık", "dağ", "elma", "sokak", "bahçe", "kuşak", "orman", "pencere"]
ISIMLER = ["Ali", "Ayşe", "Burak", "Cem", "Deniz", "Elif", "Mert", "Zeynep", "Kaan", "Selin", "Ece", "Emre", "Defne", "Hakan", "Yusuf", "Ahmet", "Can", "Eda", "Orhan", "Nehir"]
ISIMLER_K = {n.replace("İ", "i").replace("I", "ı").lower() for n in ISIMLER}


def _den(ad: str) -> str:
    """'Ali' -> "Ali'den" (ünlü uyumu ve sert ünsüz)."""
    unlu = next(c for c in reversed(ad.lower()) if c in "aıoueiöü")
    return f"{ad}'{'t' if ad[-1] in 'fstkçşhp' else 'd'}{'a' if unlu in 'aıou' else 'e'}n"


def sayi_dizisi(r: random.Random):
    tur = r.choice(("aritmetik", "geometrik", "artan_fark"))
    if tur == "aritmetik":
        a, d = r.randint(1, 30), r.randint(2, 9)
        terimler = [a + d * i for i in range(5)]
    elif tur == "geometrik":
        a, k = r.randint(1, 4), r.choice((2, 3))
        terimler = [a * k ** i for i in range(5)]
    else:   # farkları 1'er artan dizi; başka kurala uymasın diye 5 terim gösterilir
        terimler = [r.randint(1, 10)]
        d = r.randint(1, 4)
        for i in range(5):
            terimler.append(terimler[-1] + d + i)
    goster = terimler[:-1]
    return f"{', '.join(map(str, goster))}, ? — Sıradaki sayı ne?", str(terimler[-1])


def hesap(r: random.Random):
    while True:
        n = r.choice((3, 3, 4))   # 3 sayı = iki işlem, 4 sayı = üç işlem
        ifade = str(r.randint(2, 20))
        for _ in range(n - 1):
            op = r.choice("+-*")
            ifade += f" {op} {r.randint(2, 12) if op == '*' else r.randint(2, 30)}"
        sonuc = eval(ifade, {"__builtins__": {}})   # ifade yalnız kendi ürettiğimiz rakam ve + - *
        if 0 <= sonuc <= 999:
            return f"{ifade.replace('*', '×')} = ? — Kaç eder?", str(sonuc)


def siralama(r: random.Random):
    n = r.choice((3, 4))
    sira = r.sample(ISIMLER, n)   # sira[0] en uzun, sira[-1] en kısa
    satirlar = []
    for uzun, kisa in zip(sira, sira[1:]):
        satirlar.append(f"{uzun}, {_den(kisa)} uzun." if r.random() < 0.5 else f"{kisa}, {_den(uzun)} kısa.")
    r.shuffle(satirlar)
    en_uzun = r.random() < 0.5
    return f"{' '.join(satirlar)} Kim en {'uzun' if en_uzun else 'kısa'}?", sira[0] if en_uzun else sira[-1]


def harf(r: random.Random):
    kelime = r.choice(KELIMELER)
    if r.random() < 0.5:
        return f"“{kelime}” kelimesini tersten yaz.", kelime[::-1]
    i = r.randint(1, len(kelime))
    return f"“{kelime}” kelimesinin {i}. harfi hangisi?", kelime[i - 1]


TURLER = {"sayi_dizisi": ("Sayı dizisi", sayi_dizisi), "hesap": ("Hesap", hesap), "siralama": ("Kim en uzun?", siralama), "harf": ("Harf oyunu", harf)}


def tr_kucuk(s: str) -> str:
    return s.replace("İ", "i").replace("I", "ı").lower()


def cevap_dogru(cevap, dogru: str) -> bool:
    """Sayıysa cevaptaki ilk sayı; tek harfse cevaptaki ilk tek harf; değilse tam kelime olarak geçmesi ve başka isim sayılmaması."""
    cevap, dogru = tr_kucuk(str(cevap or "")).strip(), tr_kucuk(dogru)
    if re.fullmatch(r"-?\d+", dogru):
        m = re.search(r"-?\d{1,3}(?:\.\d{3})+|-?\d+", cevap)
        return m is not None and m.group().replace(".", "") == dogru
    kelimeler = re.findall(r"[a-zçğıöşü]+", cevap)
    if len(dogru) == 1:   # "kaçıncı harf": hepsini saymak doğru sayılmasın
        tekler = [w for w in kelimeler if len(w) == 1]
        return (tekler[:1] or kelimeler[:1]) == [dogru]
    return dogru in kelimeler and not any(w in ISIMLER_K and w != dogru for w in kelimeler)


# ---- uçlar ------------------------------------------------------------------------------------------------------------------------
def kur(app: FastAPI, *, db, kilit, kisi, giris_gerekli, hata, model_metin) -> None:
    """db/kilit/kisi/giris_gerekli/hata/model_metin: studio.kur içindeki aynı adlı yardımcılar (kota ve harca model_metin yolunda)."""
    with kilit:
        db.executescript(SEMA)
    mesgul: set = set()   # model çağrısı süren kullanıcılar (tek eşzamanlı çağrı)
    etiket = {m["kimlik"]: m["ad"] for m in hak.planlar.MODELLER}

    def simdi() -> int:
        return int(time.time())

    async def govde(istek: Request) -> dict:
        try:
            g = await istek.json()
        except ValueError:
            g = None
        return g if isinstance(g, dict) else {}

    def sor(sql, *a):
        with kilit:
            return db.execute(sql, a).fetchall()

    def calis(sql, *a) -> int:
        with kilit:
            return db.execute(sql, a).rowcount

    def model_adi(g, varsayilan="kaan"):
        m = g.get("model", varsayilan)
        return m if m in MODELLER else None

    def gecersiz_istek(mesaj="İstek geçersiz."):
        return hata("gecersiz_istek", mesaj, 422)

    def bulunamadi():
        return hata("bulunamadi", "Bulunamadı.", 404)

    def mesgul_hata():
        return hata("mesgul", "Önceki hamle sürüyor.", 429)

    # ---- özet ----
    @app.get(P + "/ozet")
    async def ozet(istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        satranc = {}
        for r in sor("SELECT model, SUM(durum!='devam') n, SUM(durum='sen_kazandin') s, SUM(durum IN ('kaan_kazandi','teslim')) kz, SUM(durum='berabere') b, "
                     "SUM(kaan_hamle_sayisi) h, SUM(gecersiz_sayisi) g FROM meydan_satranc GROUP BY model"):
            satranc[r["model"]] = {"oyun": r["n"], "kaan_kazandi": r["kz"], "insan_kazandi": r["s"], "berabere": r["b"],
                                   "gecerli_hamle_orani": round(1 - r["g"] / r["h"], 3) if r["h"] else None}
        ins = sor("SELECT COUNT(*) t, COALESCE(SUM(sen_dogru),0) d FROM meydan_bulmaca WHERE cevaplandi=1")[0]
        modeller = {r["model"]: {"dogru": r["d"], "toplam": r["t"]} for r in
                    sor("SELECT model, COUNT(*) t, SUM(model_dogru) d FROM meydan_bulmaca WHERE cevaplandi=1 AND model IS NOT NULL GROUP BY model")}
        turler = {t: {"insan": [0, 0], "kaan": [0, 0]} for t in TURLER}
        for r in sor("SELECT tur, COUNT(*) t, COALESCE(SUM(sen_dogru),0) d, SUM(model IS NOT NULL) mt, COALESCE(SUM(model_dogru),0) md FROM meydan_bulmaca WHERE cevaplandi=1 GROUP BY tur"):
            if r["tur"] in turler:
                turler[r["tur"]] = {"insan": [r["d"], r["t"]], "kaan": [r["md"], r["mt"]]}
        kor = {m: {"galibiyet": 0, "esit": 0, "toplam": 0} for m in MODELLER}
        for r in sor("SELECT a_model, b_model, secim FROM meydan_kor WHERE secim IS NOT NULL"):
            for m, taraf in ((r["a_model"], "a"), (r["b_model"], "b")):
                if m in kor:
                    kor[m]["toplam"] += 1
                    kor[m]["galibiyet"] += r["secim"] == taraf
                    kor[m]["esit"] += r["secim"] == "esit"
        ben_b = sor("SELECT COUNT(*) t, COALESCE(SUM(sen_dogru),0) d FROM meydan_bulmaca WHERE cevaplandi=1 AND kullanici_id=?", k["id"])[0]
        return {"modeller": [{"ad": m, "etiket": etiket.get(m, m)} for m in MODELLER], "satranc": satranc,
                "bulmaca": {"insan": {"dogru": ins["d"], "toplam": ins["t"]}, "modeller": modeller, "turler": turler}, "kor": kor,
                "ben": {"satranc_oyun": sor("SELECT COUNT(*) n FROM meydan_satranc WHERE kullanici_id=?", k["id"])[0]["n"], "bulmaca_dogru": ben_b["d"],
                        "bulmaca_toplam": ben_b["t"], "kor_oy": sor("SELECT COUNT(*) n FROM meydan_kor WHERE kullanici_id=? AND secim IS NOT NULL", k["id"])[0]["n"]}}

    # ---- satranç ----
    def oyun_bul(k, oid):
        r = sor("SELECT * FROM meydan_satranc WHERE id=? AND kullanici_id=?", oid, k["id"]) if isinstance(oid, str) else []
        return r[0] if r else None

    def tahta_kur(o):
        hamleler = json.loads(o["hamleler"])
        t = chess.Board()
        for h in hamleler:
            t.push_uci(h["uci"])
        return t, hamleler

    def oyun_json(o, tahta, hamleler, kaan_hamle=None):
        devam = o["durum"] == "devam"
        return {"id": o["id"], "model": o["model"], "fen": tahta.fen(), "sira": "beyaz" if tahta.turn == chess.WHITE else "siyah",
                "yasal": [m.uci() for m in tahta.legal_moves] if devam and tahta.turn == chess.WHITE else [], "hamleler": hamleler,
                "kaan_hamle": kaan_hamle, "durum": o["durum"], "sonuc": o["sonuc"], "gecersiz_sayisi": o["gecersiz_sayisi"]}

    def kaydet(o, hamleler, durum, sonuc, kaan_n, gecersiz):
        calis("UPDATE meydan_satranc SET hamleler=?, durum=?, sonuc=?, kaan_hamle_sayisi=?, gecersiz_sayisi=? WHERE id=?",
              json.dumps(hamleler, ensure_ascii=False), durum, sonuc, kaan_n, gecersiz, o["id"])
        return oyun_bul({"id": o["kullanici_id"]}, o["id"])

    @app.post(P + "/satranc")
    async def satranc_baslat(istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        model = model_adi(await govde(istek))
        if model is None:
            return gecersiz_istek("Model geçersiz.")
        oid = secrets.token_urlsafe(12)
        calis("INSERT INTO meydan_satranc (id, kullanici_id, model, zaman) VALUES (?, ?, ?, ?)", oid, k["id"], model, simdi())
        o = oyun_bul(k, oid)
        return oyun_json(o, *tahta_kur(o))

    @app.get(P + "/satranc/{oid}")
    async def satranc_getir(oid: str, istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        o = oyun_bul(k, oid)
        return bulunamadi() if o is None else oyun_json(o, *tahta_kur(o))

    async def kaan_oyna(k, o, tahta, hamleler):
        """Kaan'ın hamlesi: (hamle dict'i, gecersiz mi) ya da hata cevabı. Sözleşme: ilk yasal SAN/UCI; yoksa bir kez daha; yine yoksa rastgele yasal."""
        yasal_san = [tahta.san(m) for m in tahta.legal_moves]
        sistem = "Siyah taşlarla satranç oynuyorsun. Yalnız tek hamle yaz (SAN, örnek: Nf6). Başka hiçbir şey yazma."
        mesaj = (f"Tahta (FEN): {tahta.fen()}\nHamle geçmişi: {hamle_gecmisi(hamleler)}\nYasal hamleler: {', '.join(yasal_san)}\nSıra siyahta. Hamlen:")
        ham, hamle = "", None
        for deneme in range(2):
            s = await model_metin(k, o["model"], sistem, mesaj if deneme == 0 else mesaj + "\nÖnceki cevabın yasal bir hamle değildi. Listeden yalnız bir hamle yaz.", 24)
            if "hata" in s:
                if deneme == 0:
                    return s["hata"]
                break
            metin = s.get("metin", "")
            ham = ham or metin
            hamle = hamle_ayikla(metin, tahta)
            if hamle is not None:
                ham = metin
                break
        gecersiz = hamle is None
        if gecersiz:
            hamle = random.choice(list(tahta.legal_moves))
        return {"uci": hamle.uci(), "san": tahta.san(hamle), "gecersiz": gecersiz, "ham": ham.strip()[:80]}

    @app.post(P + "/satranc/{oid}/hamle")
    async def satranc_hamle(oid: str, istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        o = oyun_bul(k, oid)
        if o is None:
            return bulunamadi()
        g = await govde(istek)
        tahta, hamleler = tahta_kur(o)
        if o["durum"] != "devam" or tahta.turn != chess.WHITE:
            return hata("oyun_bitti", "Oyun bitti.", 409)
        try:
            hamle = chess.Move.from_uci(g.get("uci")) if isinstance(g.get("uci"), str) else None
        except ValueError:
            hamle = None
        if hamle is None or hamle not in tahta.legal_moves:
            return hata("gecersiz_hamle", "Bu hamle yasal değil.", 422)
        if k["id"] in mesgul:
            return mesgul_hata()
        mesgul.add(k["id"])
        try:
            hamleler.append({"uci": hamle.uci(), "san": tahta.san(hamle), "kim": "sen"})
            tahta.push(hamle)
            son, kaan_h = bitis(tahta, len(hamleler)), None
            kaan_n, gecersiz = o["kaan_hamle_sayisi"], o["gecersiz_sayisi"]
            if son is None:
                kaan_h = await kaan_oyna(k, o, tahta, hamleler)
                if not isinstance(kaan_h, dict):
                    return kaan_h   # kota / model hatası: kullanıcının hamlesi kaydedilmez
                hamleler.append({**{x: kaan_h[x] for x in ("uci", "san")}, "kim": "kaan", "gecersiz": kaan_h["gecersiz"]})
                tahta.push_uci(kaan_h["uci"])
                kaan_n, gecersiz = kaan_n + 1, gecersiz + (1 if kaan_h["gecersiz"] else 0)
                son = bitis(tahta, len(hamleler))
            o2 = kaydet(o, hamleler, *(son or ("devam", None)), kaan_n, gecersiz)
            return oyun_json(o2, tahta, hamleler, kaan_h)
        finally:
            mesgul.discard(k["id"])

    @app.post(P + "/satranc/{oid}/teslim")
    async def satranc_teslim(oid: str, istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        o = oyun_bul(k, oid)
        if o is None:
            return bulunamadi()
        if o["durum"] == "devam":
            o = kaydet(o, json.loads(o["hamleler"]), "teslim", "Teslim oldun.", o["kaan_hamle_sayisi"], o["gecersiz_sayisi"])
        return oyun_json(o, *tahta_kur(o))

    # ---- bulmaca ----
    @app.post(P + "/bulmaca")
    async def bulmaca_yeni(istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        tur = (await govde(istek)).get("tur") or secrets.choice(list(TURLER))
        if tur not in TURLER:
            return gecersiz_istek("Bulmaca türü geçersiz.")
        soru, cevap = TURLER[tur][1](random.Random(secrets.randbits(32)))
        bid = secrets.token_urlsafe(12)
        calis("INSERT INTO meydan_bulmaca (id, kullanici_id, tur, soru, cevap, zaman) VALUES (?, ?, ?, ?, ?, ?)", bid, k["id"], tur, soru, cevap, simdi())
        return {"id": bid, "tur": tur, "tur_adi": TURLER[tur][0], "soru": soru}

    @app.post(P + "/bulmaca/{bid}/cevap")
    async def bulmaca_cevap(bid: str, istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        r = sor("SELECT * FROM meydan_bulmaca WHERE id=? AND kullanici_id=?", bid, k["id"]) if isinstance(bid, str) else []
        if not r:
            return bulunamadi()
        b = r[0]
        g = await govde(istek)
        model = model_adi(g)
        if not isinstance(g.get("cevap"), str) or len(g["cevap"]) > 200 or model is None:
            return gecersiz_istek()
        if b["cevaplandi"]:
            return hata("cevaplandi", "Bu bulmaca zaten cevaplandı.", 409)
        if k["id"] in mesgul:
            return mesgul_hata()
        mesgul.add(k["id"])
        try:
            s = await model_metin(k, model, "Kısa bir bulmacayı çözüyorsun. Yalnız cevabı yaz, açıklama ekleme.", b["soru"], 40)
            if "hata" in s:
                return s["hata"]
            m_cevap = s.get("metin", "").strip()
            sen, m_dogru = cevap_dogru(g["cevap"], b["cevap"]), cevap_dogru(m_cevap, b["cevap"])
            if not calis("UPDATE meydan_bulmaca SET cevaplandi=1, sen_dogru=?, model=?, model_dogru=? WHERE id=? AND cevaplandi=0", int(sen), model, int(m_dogru), bid):
                return hata("cevaplandi", "Bu bulmaca zaten cevaplandı.", 409)
            return {"dogru_cevap": b["cevap"], "sen": {"cevap": g["cevap"], "dogru": sen}, "kaan": {"model": model, "cevap": m_cevap[:120], "dogru": m_dogru}}
        finally:
            mesgul.discard(k["id"])

    # ---- kör karşılaştırma (istem ve cevaplar saklanmaz) ----
    @app.post(P + "/kor")
    async def kor_yeni(istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        istem = (await govde(istek)).get("istem")
        if not isinstance(istem, str) or not 1 <= len(istem.strip()) <= 500:
            return gecersiz_istek("İstem 1-500 karakter olmalı.")
        if k["id"] in mesgul:
            return mesgul_hata()
        mesgul.add(k["id"])
        try:
            sira = list(MODELLER)
            random.shuffle(sira)
            cevaplar = []
            for m in sira:
                s = await model_metin(k, m, "Kullanıcının isteğine Türkçe, kısa ve doğrudan cevap ver.", istem.strip(), 300)
                if "hata" in s:
                    return s["hata"]
                cevaplar.append(s.get("metin", "").strip())
            kid = secrets.token_urlsafe(12)
            calis("INSERT INTO meydan_kor (id, kullanici_id, a_model, b_model, zaman) VALUES (?, ?, ?, ?, ?)", kid, k["id"], sira[0], sira[1], simdi())
            return {"id": kid, "a": {"cevap": cevaplar[0]}, "b": {"cevap": cevaplar[1]}}
        finally:
            mesgul.discard(k["id"])

    @app.post(P + "/kor/{kid}/oy")
    async def kor_oy(kid: str, istek: Request):
        k = kisi(istek)
        if k is None:
            return giris_gerekli()
        r = sor("SELECT * FROM meydan_kor WHERE id=? AND kullanici_id=?", kid, k["id"]) if isinstance(kid, str) else []
        if not r:
            return bulunamadi()
        secim = (await govde(istek)).get("secim")
        if secim not in ("a", "b", "esit"):
            return gecersiz_istek("Seçim a, b ya da esit olmalı.")
        if not calis("UPDATE meydan_kor SET secim=? WHERE id=? AND secim IS NULL", secim, kid):
            return hata("oylandi", "Bu karşılaştırmaya oy verildi.", 409)
        a, b = r[0]["a_model"], r[0]["b_model"]
        return {"a_model": a, "b_model": b, "a_etiket": etiket.get(a, a), "b_etiket": etiket.get(b, b)}
