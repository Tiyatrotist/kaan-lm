"""Yönetici paneli: kullanıcılar, davetler ve çekirdekle uyumlu ölçümler (yalnızca rol = yonetici).

Çekirdekle uyum (source/degerlendirme, salt-okunur kullanılır, değiştirilmez):
  - Kaan-Konuşma-Test raporları (data/degerlendirme/raporlar/*.json) sürüm sürüm gösterilir.
  - Gerçek kullanıcıların paylaştığı cevaplar AYNI ölçülerle (degerlendirme.konusma.rapor: döngü, 3-gram tekrar,
    distinct-2, ortalama sözcük) hesaplanır; test ile gerçek kullanım yan yana karşılaştırılır.
  - Senaryo adayı: yönetici gerçek bir konuşmayı Kaan-Konuşma-Test kategorisiyle işaretler; senaryo şablonu biçiminde
    (sablon/senaryolar_bos.csv sütunları) CSV indirilir. Senaryo adayları YALNIZCA ölçüm içindir, eğitime girmez.
Uç noktalar:
  GET    /v1/yonetim/kullanicilar            kullanıcılar + kullanım + rıza + paylaşım + puan güvenilirliği; davetler
  POST   /v1/yonetim/kullanici/{id}          {token_gunluk (null = varsayılan), durum, rol}
  DELETE /v1/yonetim/kullanici/{id}          hesap + oturum + kullanım + paylaştıkları (kalıcı)
  POST   /v1/yonetim/davet                   {notu, kullanim, token_gunluk, yonetici} → kodlar (yalnızca bu cevapta görünür)
  DELETE /v1/yonetim/davet/{kod_ozet}        kullanılmamış daveti iptal
  POST   /v1/yonetim/ayar                    {varsayilan_token}
  GET    /v1/yonetim/olcumler                test raporları + gerçek kullanım ölçüleri (sürüm bazında)
  GET    /v1/yonetim/senaryo-adaylari.csv    senaryo şablonu biçiminde CSV
"""
from __future__ import annotations

import csv
import io
import json
import re
import secrets
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Request
from fastapi.responses import Response

import geri_bildirim as gbm

RAPORLAR = Path("<kok>/data/degerlendirme/raporlar")
KATEGORILER = ("selamlasma", "duygu", "gunluk", "espri", "vedalasma", "anlamsiz", "tekrar_eden", "kimlik", "cok_tur", "bilmeme")
HARFLER = "ABCDEFGHJKLMNPRSTUVYZ23456789"


def surum_anahtari(model: str) -> str:
    """'kaan-kucuk-v0.3.2' → 'v0.3.2' (paylaşımlardaki model_surum ile eşleşsin)."""
    m = re.search(r"v\d+(?:\.\d+)*", model or "")
    return m.group(0) if m else (model or "?")


def _rapor_satirlari() -> list[dict]:
    """Kaan-Konuşma-Test raporlarını tek biçime indirger. Birleşik raporlar (aciklama'lı) önce; tek koşular ayrı işaretlenir."""
    satirlar = []
    if not RAPORLAR.is_dir():
        return satirlar
    for yol in sorted(RAPORLAR.glob("*.json")):
        try:
            d = json.loads(yol.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        tarih = datetime.fromtimestamp(yol.stat().st_mtime).isoformat(timespec="minutes")
        if isinstance(d, dict) and "aciklama" in d:
            for anahtar, grup in d.items():
                if anahtar == "aciklama" or not isinstance(grup, dict):
                    continue
                kosular = grup.get("koşular") or grup.get("kosular") or []
                model = (kosular[0].get("model") if kosular else None) or anahtar
                ozet = grup.get("ortalama") or (kosular[0] if kosular else {})
                # etiket sürüm içeriyorsa o (ör. "yasakli_v0.3.2": v0.3 ağırlığı + tekrar yasağı = yayındaki v0.3.2)
                surum = surum_anahtari(anahtar) if re.search(r"v\d", anahtar) else surum_anahtari(model)
                satirlar.append({"dosya": yol.name, "etiket": anahtar, "model": model, "surum": surum,
                                 "kosu_sayisi": len(kosular), "ek_ayar": (kosular[0].get("ek_ayar") if kosular else {}) or {},
                                 "ozet": {k: v for k, v in ozet.items() if isinstance(v, (int, float))},
                                 "kategori_dongu": (kosular[0].get("kategori_dongu") if kosular else {}) or {},
                                 "aciklama": d.get("aciklama"), "tarih": tarih, "birlesik": True})
        elif isinstance(d, dict) and isinstance(d.get("ozet"), dict):
            o = d["ozet"]
            model = o.get("model") or (d.get("sonuclar") or [{}])[0].get("model_yolu") or yol.stem
            satirlar.append({"dosya": yol.name, "etiket": yol.stem, "model": model, "surum": surum_anahtari(model),
                             "kosu_sayisi": 1, "ek_ayar": o.get("ek_ayar") or {},
                             "ozet": {k: v for k, v in o.items() if isinstance(v, (int, float))},
                             "kategori_dongu": o.get("kategori_dongu") or {}, "tarih": tarih, "birlesik": False})
    return satirlar


def kur(app: FastAPI, *, vt, vt_kilidi, oturumdaki_kullanici, ayar, bugun, hak_bilgisi, kod_ozeti, hata) -> None:
    gb = gbm.gb

    def yonetici(istek: Request):
        with vt_kilidi:
            k = oturumdaki_kullanici(istek)
        if k is None:
            return None, hata("giris_gerekli", "Devam etmek için giriş yap.", 401)
        if k["durum"] != "etkin" or k["rol"] != "yonetici":
            return None, hata("yetki_yok", "Bu sayfa yalnızca yöneticiler içindir.", 403)
        return k, None

    async def govde(istek: Request) -> dict:
        try:
            g = await istek.json()
            return g if isinstance(g, dict) else {}
        except ValueError:
            return {}

    # ------------------------------------------------------------ kullanıcılar

    @app.get("/v1/yonetim/kullanicilar")
    def kullanicilar(istek: Request):
        ben, red = yonetici(istek)
        if red:
            return red
        gunler = [(datetime.strptime(bugun(), "%Y-%m-%d") - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(6, -1, -1)]
        cikti = []
        for k in vt.execute("SELECT * FROM kullanicilar ORDER BY son_gorulme DESC NULLS LAST, olusturma DESC"):
            kullanim = {r["gun"]: (r["token"], r["mesaj"]) for r in vt.execute(
                "SELECT gun, token, mesaj FROM kullanim WHERE kullanici_id=? AND gun>=?", (k["id"], gunler[0]))}
            toplam = vt.execute("SELECT COALESCE(SUM(mesaj),0) m, COALESCE(SUM(token),0) t FROM kullanim WHERE kullanici_id=?",
                                (k["id"],)).fetchone()
            ko = gbm.kullanici_ozeti(k["id"])
            p = gb.execute("""SELECT COUNT(*) n, SUM(durum='degerlendirildi') deg, SUM(kullanici_puani=1) iyi,
                SUM(kullanici_puani=-1) kotu, SUM(dogruluk=2) dogru, SUM(dogruluk=1) kismen, SUM(dogruluk=0) yanlis,
                SUM(kullanici_puani IS NOT NULL AND dogruluk IN (0,1,2)) puanli,
                SUM((kullanici_puani=1 AND dogruluk=2) OR (kullanici_puani=-1 AND dogruluk IN (0,1))) uyumlu
                FROM degerlendirme WHERE kullanici_ozeti=?""", (ko,)).fetchone()
            payda = (p["dogru"] or 0) + (p["kismen"] or 0) + (p["yanlis"] or 0)
            cikti.append({
                "id": k["id"], "ad": k["ad"], "kullanici_adi": k["kullanici_adi"], "rol": k["rol"], "durum": k["durum"], "ben": k["id"] == ben["id"],
                "olusturma": k["olusturma"], "son_gorulme": k["son_gorulme"],
                # kod = hesap anahtarı: aynı kodla açık cihaz sayısı (sınır kapi.CIHAZ_SINIRI)
                "kodla_giris": k["giris_ozet"] is not None,
                "giris": k["giris_turu"] if "giris_turu" in k.keys() else None,   # eposta | google | None (yalnız davet)
                "cihaz": vt.execute("SELECT COUNT(*) FROM oturumlar WHERE kullanici_id=? AND bitis>?", (k["id"], int(time.time()))).fetchone()[0],
                "hak": hak_bilgisi(k), "ozel_hak": k["token_gunluk"] is not None,
                "son7": [{"gun": g, "token": kullanim.get(g, (0, 0))[0], "mesaj": kullanim.get(g, (0, 0))[1]} for g in gunler],
                "toplam_mesaj": toplam["m"], "toplam_token": toplam["t"],
                "riza": gbm.riza_durumu(k),
                "paylasim": p["n"] or 0, "degerlendirilen": p["deg"] or 0, "begeni": p["iyi"] or 0, "begenmeme": p["kotu"] or 0,
                # Kaan bu kullanıcıya ne kadar doğru cevap verdi (yönetici puanlarına göre)
                "kaan_dogruluk": round(((p["dogru"] or 0) + 0.5 * (p["kismen"] or 0)) / payda, 4) if payda else None,
                # Kullanıcının 👍/👎'ı yöneticinin doğruluk puanıyla ne kadar örtüşüyor (geri bildirim güvenilirliği)
                "puan_uyumu": round((p["uyumlu"] or 0) / p["puanli"], 4) if p["puanli"] else None, "puan_ornek": p["puanli"] or 0,
            })
        davetler = [dict(r) for r in vt.execute(
            "SELECT kod_ozet, notu, kalan, token_gunluk, rol, olusturma, son_kullanim FROM davetler ORDER BY olusturma DESC")]
        return {"kullanicilar": cikti, "davetler": davetler, "gunler": gunler,
                "varsayilan_token": int(ayar("varsayilan_token", "8000")), "beta_acik": ayar("acik", "1") == "1",
                "acik_kayit": ayar("acik_kayit", "0") == "1", "yeni_hesap_gunluk": int(ayar("yeni_hesap_gunluk", "300")),
                "yeni_hesap_bugun": vt.execute("SELECT COUNT(*) FROM kullanicilar WHERE firebase_uid IS NOT NULL AND olusturma>=?",
                                               (int(datetime.strptime(bugun(), "%Y-%m-%d").replace(tzinfo=ZoneInfo("Europe/Istanbul")).timestamp()),)).fetchone()[0]}

    @app.post("/v1/yonetim/kullanici/{kid}")
    async def kullanici_guncelle(kid: str, istek: Request):
        ben, red = yonetici(istek)
        if red:
            return red
        g = await govde(istek)
        alanlar, degerler = [], []
        if "token_gunluk" in g:
            t = g["token_gunluk"]
            if t is not None and (not isinstance(t, int) or isinstance(t, bool) or not 0 <= t <= 1_000_000):
                return hata("gecersiz_istek", "Günlük hak 0–1.000.000 token olmalı (boş = varsayılan).", 422)
            alanlar.append("token_gunluk=?"); degerler.append(t)  # noqa: E702
        if "durum" in g:
            if g["durum"] not in ("etkin", "askida"):
                return hata("gecersiz_istek", "Durum etkin ya da askida olmalı.", 422)
            if kid == ben["id"] and g["durum"] != "etkin":
                return hata("gecersiz_istek", "Kendi hesabını askıya alamazsın.", 422)
            alanlar.append("durum=?"); degerler.append(g["durum"])  # noqa: E702
        if "rol" in g:
            if g["rol"] not in ("kullanici", "yonetici"):
                return hata("gecersiz_istek", "Rol kullanici ya da yonetici olmalı.", 422)
            if kid == ben["id"] and g["rol"] != "yonetici":
                return hata("gecersiz_istek", "Kendi yöneticiliğini kaldıramazsın (kilitlenirsin).", 422)
            alanlar.append("rol=?"); degerler.append(g["rol"])  # noqa: E702
        if not alanlar:
            return hata("gecersiz_istek", "Değiştirilecek alan yok.", 422)
        with vt_kilidi:
            n = vt.execute(f"UPDATE kullanicilar SET {', '.join(alanlar)} WHERE id=?", (*degerler, kid)).rowcount
            if g.get("durum") == "askida":
                vt.execute("DELETE FROM oturumlar WHERE kullanici_id=?", (kid,))
        return {"tamam": bool(n)}

    @app.delete("/v1/yonetim/kullanici/{kid}")
    def kullanici_sil(kid: str, istek: Request):
        ben, red = yonetici(istek)
        if red:
            return red
        if kid == ben["id"]:
            return hata("gecersiz_istek", "Kendi hesabını buradan silemezsin.", 422)
        with vt_kilidi:
            n = vt.execute("DELETE FROM kullanicilar WHERE id=?", (kid,)).rowcount
        return {"silindi": bool(n), "paylasim_silinen": gbm.kullanicinin_kayitlarini_sil(kid) if n else 0}

    # ------------------------------------------------------------ davetler ve genel ayar

    @app.post("/v1/yonetim/davet")
    async def davet_olustur(istek: Request):
        _, red = yonetici(istek)
        if red:
            return red
        g = await govde(istek)
        adet = g.get("adet", 1)
        kullanim = g.get("kullanim", 1)
        token = g.get("token_gunluk")
        notu = str(g.get("notu") or "").strip()[:60] or None
        if not (isinstance(adet, int) and 1 <= adet <= 10 and isinstance(kullanim, int) and 1 <= kullanim <= 20):
            return hata("gecersiz_istek", "Adet 1–10, kullanım 1–20 olmalı.", 422)
        if token is not None and (not isinstance(token, int) or not 0 < token <= 1_000_000):
            return hata("gecersiz_istek", "Günlük hak 1–1.000.000 token olmalı (boş = varsayılan).", 422)
        kodlar = []
        with vt_kilidi:
            for _ in range(adet):
                kod = "KAAN-" + "".join(secrets.choice(HARFLER) for _ in range(4)) + "-" + "".join(secrets.choice(HARFLER) for _ in range(4))
                vt.execute("INSERT INTO davetler (kod_ozet, notu, kalan, token_gunluk, olusturma, rol) VALUES (?, ?, ?, ?, ?, ?)",
                           (kod_ozeti(kod), notu, kullanim, token, int(time.time()), "yonetici" if g.get("yonetici") is True else None))
                kodlar.append(kod)
        return {"kodlar": kodlar}

    @app.delete("/v1/yonetim/davet/{kod_ozet}")
    def davet_iptal(kod_ozet: str, istek: Request):
        _, red = yonetici(istek)
        if red:
            return red
        with vt_kilidi:
            n = vt.execute("DELETE FROM davetler WHERE kod_ozet=?", (kod_ozet,)).rowcount
        return {"silindi": bool(n)}

    @app.post("/v1/yonetim/ayar")
    async def genel_ayar(istek: Request):
        _, red = yonetici(istek)
        if red:
            return red
        g = await govde(istek)
        cikti = {}
        if "acik_kayit" in g:   # herkese açık kayıt (kimlik.py); kapalıyken yalnız davetle / bağlı hesapla girilir
            if not isinstance(g["acik_kayit"], bool):
                return hata("gecersiz_istek", "acik_kayit true/false olmalı.", 422)
            with vt_kilidi:
                vt.execute("INSERT OR REPLACE INTO ayarlar VALUES ('acik_kayit', ?)", ("1" if g["acik_kayit"] else "0",))
            cikti["acik_kayit"] = g["acik_kayit"]
        if "varsayilan_token" in g:
            t = g.get("varsayilan_token")
            if not isinstance(t, int) or isinstance(t, bool) or not 100 <= t <= 1_000_000:
                return hata("gecersiz_istek", "Varsayılan hak 100–1.000.000 token olmalı.", 422)
            with vt_kilidi:
                vt.execute("UPDATE ayarlar SET deger=? WHERE anahtar='varsayilan_token'", (str(t),))
            cikti["varsayilan_token"] = t
        if not cikti:
            return hata("gecersiz_istek", "Değişecek ayar yok.", 422)
        return cikti

    # ------------------------------------------------------------ ölçümler (çekirdekle uyumlu)

    @app.get("/v1/yonetim/olcumler")
    def olcumler(istek: Request):
        _, red = yonetici(istek)
        if red:
            return red
        k = gbm.konusma_modulu()
        gercek = []
        for (surum,) in gb.execute("SELECT DISTINCT COALESCE(model_surum,'?') FROM degerlendirme ORDER BY 1 DESC"):
            satirlar = gb.execute("SELECT cevap, senaryo_kategori FROM degerlendirme WHERE COALESCE(model_surum,'?')=?",
                                  (surum,)).fetchall()
            ozet = None
            if k:
                try:
                    sonuc = [{"kategori": r["senaryo_kategori"] or "gercek", "cevaplar": [r["cevap"]]} for r in satirlar]
                    ozet = k.rapor(sonuc)
                except Exception:  # noqa: BLE001
                    ozet = None
            gercek.append({"surum": surum, "cevap_sayisi": len(satirlar), "ozet": ozet})
        return {"test": _rapor_satirlari(), "gercek": gercek, "olcu_modulu": k is not None, "kategoriler": list(KATEGORILER),
                "aciklama": {"dongu_orani": "Döngüye giren cevap oranı (düşük iyi)", "tekrar_3gram": "Cevap içi 3'lü tekrar (düşük iyi)",
                             "distinct_2": "Çeşitlilik (yüksek iyi)", "ort_token": "Cevap başına ortalama sözcük",
                             "tekrar_eden_ayni_cevap": "Aynı mesaja aynı cevap oranı (düşük iyi)"}}

    @app.get("/v1/yonetim/senaryo-adaylari.csv")
    def senaryo_csv(istek: Request):
        _, red = yonetici(istek)
        if red:
            return red
        cikti = io.StringIO()
        cikti.write("﻿")
        y = csv.writer(cikti)
        y.writerow(["kategori", "yazar", "k1", "a1", "k2", "a2", "k3", "a3", "k4", "beklenen_not"])
        for r in gb.execute("SELECT * FROM degerlendirme WHERE senaryo_kategori IS NOT NULL ORDER BY id"):
            baglam = json.loads(r["baglam"] or "[]")
            if r["senaryo_kategori"] == "cok_tur":     # çok turda önceki turlar (en çok 4 kullanıcı mesajı) korunur
                turlar = baglam[-7:]
                while turlar and turlar[0]["rol"] != "kullanici":
                    turlar = turlar[1:]
            else:
                turlar = [{"rol": "kullanici", "icerik": r["soru"]}]
            hucre = [""] * 7
            ki, ai = 0, 0
            for m in turlar:
                if m["rol"] == "kullanici" and ki < 4:
                    hucre[ki * 2] = m["icerik"][:300]
                    ki += 1
                elif m["rol"] == "asistan" and 0 < ki <= 3:
                    hucre[ki * 2 - 1] = m["icerik"][:300]
            y.writerow([r["senaryo_kategori"], "beta", *hucre, r["senaryo_notu"] or r["ideal_cevap"] or ""])
        return Response(cikti.getvalue(), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": 'attachment; filename="kaan-senaryo-adaylari.csv"'})
