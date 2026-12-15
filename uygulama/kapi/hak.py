"""Kullanım limiti: 5 saatlik pencere + 7 günlük tavan (sözleşme: products/KULLANIM_SOZLESMESI.md, tasarım: KULLANIM_LIMITI.md).

Birim:    ceil((cevap_token + istem_token / 4) × model çarpanı); tokenlar API cevabından (yoksa kapı tokenizer'ı ile yedek sayım).
Akış:     nginx POST /v1/sohbet ─► kapı (burası) ─► Kaan API (gövde ve akış bellekte geçer, SAKLANMAZ, günlüğe yazılmaz)
          1) oturum + kalan kullanım denetlenir (yetmezse 403 kota_doldu); 2) en_fazla_token kalana göre kırpılır; 3) akış aynen iletilir;
          4) bitince birim kullanim_olay'a (yalnız sayı) yazılır, pencere/hafta ilk kullanımda başlar.
Tokenizer: releases/guncel/tokenizer.model (dosya değişince kendiliğinden yeniden yüklenir).
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import threading
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import aiohttp
import sentencepiece as spm
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse

import konu
import premium_kapi
import yas

API_ADRESI = os.environ.get("KAAN_API_ADRESI", "http://127.0.0.1:8750")
ARTI_API_ADRESI = os.environ.get("KAAN_ARTI_API_ADRESI", "http://127.0.0.1:8756")   # Kaan 0.4 (kapalıysa API_ADRESI'ne düşer)
KAANQ_API_ADRESI = os.environ.get("KAAN_KAANQ_API_ADRESI", "http://127.0.0.1:8758")   # KaanQ: ayrı servis, düşüş yok
SAAT_DILIMI = ZoneInfo("Europe/Istanbul")
SAKLAMA_SN = 8 * 86400           # kullanim_olay'da tutulma süresi (hafta penceresi 7 gün)
simdi = time.time                # testlerde zamanı kaydırmak için değiştirilebilir
TOKENIZER_YOLU = Path(os.environ.get("KAAN_KAPI_TOKENIZER", "<kok>/releases/guncel/tokenizer.model"))
VARSAYILAN_TOKEN = 8000          # ücretsiz pencere sınırı; kişi çarpanı = token_gunluk (ya da panel ayarı) / 8000
MESAJDAN_TOKENA = 400            # eski "günlük mesaj" ayarlarını çevirirken (20 mesaj → 8.000 token)
SOHBET_MESAJ_SINIRI = 2000       # /v1/sohbet: mesaj başına karakter
EN_AZ_KALAN = 20                 # bundan az hak kaldıysa yeni cevap başlatılmaz
ORTALAMA_CEVAP = 140             # "≈ N cevap" tahmini için (eski alan)
NABIZ_SN = 20                    # API sessizken (sıra beklerken) SSE yorum satırı: Cloudflare 100 sn sessizlikte bağlantıyı keser


class Tokenizer:
    """sentencepiece sarmalayıcı; dosya (ya da releases/guncel bağlantısı) değişirse yeniden yükler."""

    def __init__(self, yol: Path):
        self.yol, self._imza, self._sp, self._kilit = yol, None, None, threading.Lock()

    def _hazirla(self):
        gercek = self.yol.resolve()
        imza = (str(gercek), gercek.stat().st_mtime)
        if imza != self._imza:
            with self._kilit:
                self._sp = spm.SentencePieceProcessor(model_file=str(gercek))
                self._imza = imza
        return self._sp

    def say(self, metin: str) -> int:
        if not metin:
            return 0
        try:
            return len(self._hazirla().encode(metin))
        except Exception:  # noqa: BLE001 — tokenizer okunamazsa kaba tahmin (hak sistemi çökmesin)
            return max(1, len(metin) // 4)


tok = Tokenizer(TOKENIZER_YOLU)
planlar = premium_kapi.planlar
# model kimliği → denenecek adresler (env sonradan değişebilsin diye işlev); kaan: 0.4, kapalıysa 0.3.3
MODEL_ADRES = {"kaan": lambda: [ARTI_API_ADRESI, API_ADRESI], "kaan-0.3.3": lambda: [API_ADRESI], "kaanq-1": lambda: [KAANQ_API_ADRESI]}


def kur(app: FastAPI, *, vt, vt_kilidi, oturumdaki_kullanici, ayar, bugun, yenilenme, hata) -> dict:
    """Uç noktayı ekler; diğer modüllerin kullanacağı hak_bilgisi işlevini döndürür."""

    # ---- şema: kullanım tablosuna token, kullanıcı/davete günlük token hakkı (eski mesaj kotası çevrilir)
    if "token" not in {r["name"] for r in vt.execute("PRAGMA table_info(kullanim)")}:
        vt.execute("ALTER TABLE kullanim ADD COLUMN token INTEGER NOT NULL DEFAULT 0")
    for tablo in ("kullanicilar", "davetler"):
        if "token_gunluk" not in {r["name"] for r in vt.execute(f"PRAGMA table_info({tablo})")}:
            vt.execute(f"ALTER TABLE {tablo} ADD COLUMN token_gunluk INTEGER")
            vt.execute(f"UPDATE {tablo} SET token_gunluk = kota_gunluk * ? WHERE kota_gunluk IS NOT NULL", (MESAJDAN_TOKENA,))
    vt.execute("CREATE TABLE IF NOT EXISTS kaanq_kullanim (kullanici_id TEXT NOT NULL REFERENCES kullanicilar(id) ON DELETE CASCADE, "
               "gun TEXT NOT NULL, mesaj INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (kullanici_id, gun))")
    vt.execute("INSERT OR IGNORE INTO ayarlar VALUES ('varsayilan_token', ?)", (str(VARSAYILAN_TOKEN),))

    vt.execute("CREATE TABLE IF NOT EXISTS kullanim_olay (kullanici_id TEXT NOT NULL REFERENCES kullanicilar(id) ON DELETE CASCADE, "
               "zaman INTEGER NOT NULL, model TEXT, birim INTEGER NOT NULL)")   # mesaj metni yok, yalnız sayı
    vt.execute("CREATE INDEX IF NOT EXISTS kullanim_olay_kz ON kullanim_olay(kullanici_id, zaman)")
    vt.execute("CREATE TABLE IF NOT EXISTS kullanim_pencere (kullanici_id TEXT NOT NULL REFERENCES kullanicilar(id) ON DELETE CASCADE, "
               "tur TEXT NOT NULL CHECK (tur IN ('pencere','hafta')), baslangic INTEGER NOT NULL, PRIMARY KEY (kullanici_id, tur))")
    SURE = {"pencere": planlar.PENCERE_SN, "hafta": planlar.HAFTA_SN}

    def iso(ts) -> str:
        return datetime.fromtimestamp(ts, SAAT_DILIMI).isoformat(timespec="seconds")

    def sure_metni(sn) -> str:
        dk = max(1, math.ceil(sn / 60))
        if dk > 24 * 60:
            return f"{math.ceil(dk / 1440)} gün"
        if dk < 60:
            return f"{dk} dk"
        return f"{dk // 60} sa" + (f" {dk % 60} dk" if dk % 60 else "")

    def kisi_carpani(k, plan) -> float:
        if k["token_gunluk"] is not None:   # kişiye özel hak ücretli planı asla planın altına düşürmez
            oran = k["token_gunluk"] / VARSAYILAN_TOKEN
            return oran if plan == "ucretsiz" else max(1.0, oran)
        return int(ayar("varsayilan_token", str(VARSAYILAN_TOKEN))) / VARSAYILAN_TOKEN if plan == "ucretsiz" else 1

    def olcu(k, plan) -> dict:
        """tur -> (kullanılan, sınır, yenilenme_ts | None); pencere etkin değilse kullanılan 0, yenilenme None."""
        kc, p, t, cikti = kisi_carpani(k, plan), planlar.plan(plan), int(simdi()), {}
        for tur, sinir in (("pencere", p.pencere_sinir), ("hafta", p.hafta_sinir)):
            r = vt.execute("SELECT baslangic FROM kullanim_pencere WHERE kullanici_id=? AND tur=?", (k["id"], tur)).fetchone()
            if r is None or r["baslangic"] + SURE[tur] <= t:
                cikti[tur] = (0, round(sinir * kc), None)
                continue
            kul = vt.execute("SELECT COALESCE(SUM(birim),0) FROM kullanim_olay WHERE kullanici_id=? AND zaman>=?", (k["id"], r["baslangic"])).fetchone()[0]
            cikti[tur] = (kul, round(sinir * kc), r["baslangic"] + SURE[tur])
        return cikti

    def kullanim_nesnesi(o: dict) -> dict:
        return {tur: {"kullanilan": kul, "sinir": sinir, "yuzde": min(100, kul * 100 // max(1, sinir)), "yenilenme": iso(yen) if yen else None}
                for tur, (kul, sinir, yen) in o.items()}

    def kullanim(k) -> dict:
        return kullanim_nesnesi(olcu(k, premium_kapi.plan_adi(k["id"])))

    def hak_bilgisi(k) -> dict:
        """Eski alanlar pencereye eşlenir (eski istemciler ve yönetim paneli bozulmasın); yeni: kullanim."""
        o = olcu(k, premium_kapi.plan_adi(k["id"]))
        kul, sinir, yen = o["pencere"]
        kalan = max(0, sinir - kul)
        r = vt.execute("SELECT mesaj FROM kullanim WHERE kullanici_id=? AND gun=?", (k["id"], bugun())).fetchone()
        return {"token_toplam": sinir, "token_kalan": kalan, "token_kullanilan": kul, "mesaj_bugun": r["mesaj"] if r else 0,
                "tahmini_cevap": kalan // ORTALAMA_CEVAP, "yenilenme": iso(yen or simdi() + planlar.PENCERE_SN), "kullanim": kullanim_nesnesi(o)}

    def harca(kullanici_id: str, birim: int, token: int, model: str) -> None:
        """birim: kullanım limitine düşen; token: eski günlük `kullanim` tablosu (yönetim istatistiği) için ham sayı."""
        with vt_kilidi:
            t = int(simdi())
            vt.execute("INSERT INTO kullanim (kullanici_id, gun, mesaj, token) VALUES (?, ?, 1, ?) "
                       "ON CONFLICT(kullanici_id, gun) DO UPDATE SET mesaj=mesaj+1, token=token+excluded.token",
                       (kullanici_id, bugun(), token))
            if birim > 0:   # 0 birimlik cevap (konu/yaş süzgeci, kaynak cümlesi) pencere başlatmaz
                vt.execute("DELETE FROM kullanim_olay WHERE zaman<?", (t - SAKLAMA_SN,))
                vt.execute("INSERT INTO kullanim_olay (kullanici_id, zaman, model, birim) VALUES (?, ?, ?, ?)", (kullanici_id, t, model, birim))
                for tur, sn in SURE.items():
                    vt.execute("INSERT INTO kullanim_pencere (kullanici_id, tur, baslangic) VALUES (?, ?, ?) ON CONFLICT(kullanici_id, tur) "
                               "DO UPDATE SET baslangic=excluded.baslangic WHERE baslangic + ? <= excluded.baslangic", (kullanici_id, tur, t, sn))
            vt.execute("UPDATE kullanicilar SET son_gorulme=? WHERE id=?", (t, kullanici_id))

    def kota_kontrol(k, plan, model_carpan, istem_tahmin):
        """(cevap için kalan token tavanı, None) ya da yetmiyorsa (tavan, 403 kota_doldu cevabı). Sohbet ve Studio ortak kullanır."""
        o = olcu(k, plan)
        tavanlar = {tur: math.floor((sinir - kul) / model_carpan - istem_tahmin / 4) for tur, (kul, sinir, _) in o.items()}
        tavan_cevap = min(tavanlar.values())
        if tavan_cevap < EN_AZ_KALAN:
            # sınırı aşan pencerelerin en geç yenilenenini bekletir (ikisi de doluysa hafta, hafta daha geç)
            tur = max((t for t in tavanlar if tavanlar[t] < EN_AZ_KALAN), key=lambda t: o[t][2] or simdi() + SURE[t])
            yen = o[tur][2] or simdi() + SURE[tur]
            return tavan_cevap, hata("kota_doldu", f"Kullanım sınırına ulaştın; {sure_metni(yen - simdi())} sonra yenilenir.", 403,
                        yenilenme=iso(yen), tur=tur, plan=plan)
        return tavan_cevap, None

    oturum_kutusu: dict = {}

    async def istemci() -> aiohttp.ClientSession:
        if oturum_kutusu.get("s") is None or oturum_kutusu["s"].closed:
            oturum_kutusu["s"] = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None, sock_read=330))
        return oturum_kutusu["s"]

    @app.post("/v1/sohbet")
    async def sohbet(istek: Request):
        if ayar("acik", "1") != "1":
            return hata("bakimda", "Kaan şu an bakımda. Biraz sonra tekrar dene.", 403)
        with vt_kilidi:
            k = oturumdaki_kullanici(istek)
        if k is None:
            return hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
        if k["durum"] != "etkin":
            return hata("hesap_askida", "Hesabın askıya alındı. İletişim: iletisim@example.com", 403)
        try:
            govde = json.loads(await istek.body())
            model = govde.pop("model", None)   # API'nin kendi "model" alanı başka anlamda: kapı yalnız yönlendirmede kullanır, iletmez
            mesajlar = govde["mesajlar"]
            son = next((m.get("icerik", "") for m in reversed(mesajlar) if isinstance(m, dict) and m.get("rol") == "kullanici"), "")
        except (ValueError, KeyError, TypeError, AttributeError):
            return hata("gecersiz_istek", "İstek okunamadı.", 422)
        # API mesaj sınırı Studio için genişledi (12000); herkese açık sohbet 2000'de kalır, mevcut API hata biçimiyle
        for n, m in enumerate(mesajlar):
            if isinstance(m, dict) and isinstance(m.get("icerik"), str) and len(m["icerik"]) > SOHBET_MESAJ_SINIRI:
                return hata("gecersiz_istek", f"mesajlar.{n}.icerik: String should have at most {SOHBET_MESAJ_SINIRI} characters", 422)
        # Yaş süzgeci (yas.py): mesaj saklanmaz; 18 altı ifadesi varsa yalnızca "doğrulama gerekli" işareti konur
        if (red := yas.denetle(vt, vt_kilidi, k, son if isinstance(son, str) else "", hata)):
            return red
        # Konu süzgeci (konu.py): siyaset / futbol modele gitmez, sabit tarafsız cevap; hak harcanmaz
        if isinstance(son, str) and (tur := konu.konu(son)):
            return konu.cevap(tur, govde.get("akis") is True)
        plan = premium_kapi.plan_adi(k["id"])
        model = model if isinstance(model, str) and model in MODEL_ADRES else "kaan"   # bilinmeyen/eksik → kaan
        adresler = MODEL_ADRES[model]()
        model_carpan = next(m["carpan"] for m in planlar.MODELLER if m["kimlik"] == model)
        giris = tok.say(son if isinstance(son, str) else "")
        istem_tahmin = sum(tok.say(m["icerik"]) for m in mesajlar if isinstance(m, dict) and isinstance(m.get("icerik"), str))
        tavan_cevap, red = kota_kontrol(k, plan, model_carpan, istem_tahmin)
        if red is not None:
            return red
        efor = govde.get("efor")   # geçersizse yok sayılır ama silinmez: API kendi doğrular
        if isinstance(efor, int) and not isinstance(efor, bool) and 1 <= efor <= 4 and "en_fazla_token" not in govde:
            # efor cevap uzunluğunu belirler (API'de plan tavanıyla); kapı 120'ye kırpmaz, yalnız kullanım yetmiyorsa kısaltır
            tavan = planlar.EFOR[min(efor, planlar.plan(plan).en_fazla_efor)][0]
            kirpildi = tavan_cevap < tavan
            if kirpildi:
                govde["en_fazla_token"] = max(1, tavan_cevap)
        else:
            istenen = govde.get("en_fazla_token", 120)
            istenen = istenen if isinstance(istenen, int) and not isinstance(istenen, bool) else 120
            govde["en_fazla_token"] = max(1, min(istenen, tavan_cevap))   # kullanım azsa cevap kısalır (API 300 üst sınırını kendisi uygular)
            kirpildi = govde["en_fazla_token"] < istenen
        akis = govde.get("akis") is True
        belgeli = isinstance(govde.get("belge_id"), str) and govde["belge_id"].strip() != ""
        tam = lambda cikis, istem: istem + cikis if belgeli and isinstance(istem, int) and isinstance(cikis, int) else None  # noqa: E731  belgeli: pasajlar istem_token'da

        s = await istemci()
        # kullanıcının X-Kaan-Plan'ı iletilmez (yalnız json gider); kapı kendi başlığını koyar
        for adres in adresler:
            try:
                yanit = await s.post(f"{adres}/v1/sohbet", json=govde, headers={"X-Kaan-Plan": plan})
                break
            except aiohttp.ClientConnectorError:   # Kaan 0.4 servisi kapalıysa sessizce ana API'ye düş
                continue
            except aiohttp.ClientError:
                return hata("baglanti_koptu", "Kaan'a ulaşılamıyor. Kaan kapalı olabilir; birazdan tekrar deneyin.", 503)
        else:
            return hata("baglanti_koptu", "Kaan'a ulaşılamıyor. Kaan kapalı olabilir; birazdan tekrar deneyin.", 503)
        carpan = model_carpan if adres == adresler[0] else 1   # çarpan isteğin GERÇEKTEN gittiği servise göre (düşüşte ×1)

        def say(cikis, istem, cevap_metni: str):
            """API'nin sayıları; yoksa yedek: tokenizer ile cevap metni + son kullanıcı mesajı. (birim, eski günlük token)"""
            gecerli = lambda x: isinstance(x, int) and not isinstance(x, bool)  # noqa: E731
            c, i = (cikis if gecerli(cikis) else tok.say(cevap_metni)), (istem if gecerli(istem) else giris)
            return math.ceil((c + i / 4) * carpan), tam(cikis, istem) or giris + c

        ek = {"X-Kapi-Kirpildi": "1"} if kirpildi else {}
        if yanit.status != 200 or not akis:
            icerik = await yanit.read()
            yanit.release()
            if yanit.status == 200:
                try:
                    cvp = json.loads(icerik)
                    harca(k["id"], *say(cvp.get("token_sayisi"), cvp.get("istem_token"), str(cvp.get("cevap") or "")), model)
                except (ValueError, TypeError, AttributeError):
                    harca(k["id"], *say(None, None, ""), model)
            return Response(content=icerik, status_code=yanit.status, headers=ek,
                            media_type=yanit.headers.get("Content-Type", "application/json"))

        async def ilet():
            tampon, metin, cikis, istem = "", [], None, None
            okuyucu, bekleyen = yanit.content.iter_any().__aiter__(), None
            try:
                while True:
                    if bekleyen is None:
                        bekleyen = asyncio.ensure_future(okuyucu.__anext__())
                    hazir, _ = await asyncio.wait({bekleyen}, timeout=NABIZ_SN)
                    if not hazir:
                        yield b": canli\n\n"   # yorum satırı: arayüz yok sayar, yalnızca bağlantıyı canlı tutar
                        continue
                    gorev, bekleyen = bekleyen, None
                    try:
                        parca = gorev.result()
                    except StopAsyncIteration:
                        break
                    yield parca
                    tampon += parca.decode("utf-8", "ignore")
                    while "\n\n" in tampon:
                        blok, tampon = tampon.split("\n\n", 1)
                        for satir in blok.split("\n"):
                            if not satir.startswith("data:"):
                                continue
                            try:
                                olay = json.loads(satir[5:].strip())
                            except ValueError:
                                continue
                            if isinstance(olay.get("parca"), str):
                                metin.append(olay["parca"])
                            if olay.get("bitti"):
                                cikis, istem = olay.get("token_sayisi"), olay.get("istem_token")
            finally:
                if bekleyen is not None:
                    bekleyen.cancel()
                yanit.release()   # istemci koptuysa API bağlantısı da kapanır → üretim durur, kilit açılır
                if cikis is not None or metin:
                    harca(k["id"], *say(cikis, istem, "".join(metin)), model)

        return StreamingResponse(ilet(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", **ek})

    return {"hak_bilgisi": hak_bilgisi, "kullanim": kullanim, "kota_kontrol": kota_kontrol, "harca": harca}
