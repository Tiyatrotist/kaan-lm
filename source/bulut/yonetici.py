#!/usr/bin/env python3
"""Kaggle eğitim yöneticisi: uzun eğitimi 9 saatlik parçalara bölüp gözetimsiz yürütür.

Döngü: kotası olan hesabı seç -> önceki parçanın son.pt'sini o hesabın özel veri kümesine yükle -> parçayı gönder ->
izle -> çıktıyı indir -> Telegram'a bildir -> sonraki. Hesaplar sırayla döner (4 hesap × haftalık kota); özel kernel
çıktısı başka hesaptan görünmediği için devam noktası kernel_sources ile değil `<hesap>/kaan-orta-ckpt` veri kümesiyle taşınır.
Durum diske yazılır (workspaces/<deney>/yonetici.json); servis yeniden başlarsa kaldığı yerden sürer.
ÜCRETSİZ KURAL: yalnızca Kaggle'ın ücretsiz haftalık GPU kotası kullanılır; kota biterse yenilenmeyi bekler.

Kullanım: runtime/venv/bin/python source/bulut/yonetici.py --deney kaan-kucuk --ayar config/kaan-kucuk.yaml [--kuru]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import yaml

sys.path.insert(0, "/srv/apps/kaan/source")
sys.path.insert(0, "/srv/apps/kaan/source/bulut")
import kaggle_is as K  # noqa: E402
from cekirdek.bildirim import bildir  # noqa: E402

APP = K.APP
YOKLAMA_SN = 300
GUVENLI_PAY_DK = 20   # kotanın bu kadarını her zaman artır (başlatma/çıktı paketleme payı)
CKPT = "kaan-orta-son"   # parça başına yeni küme: <hesap>/kaan-orta-son-<n>. "kaan-orta-ckpt-*" adları denemeden dolu ("title already in use", 2026-10-25)
# Sürüm (datasets version) KULLANILMAZ: 2026-10-24'te 403 verdi ve eski sürüm için de "ready" diyordu.
# shortcut: her parça ~3.3 GB'lık yeni özel küme bırakır (hesap başına ~10); depolama kotası dolarsa eskiler sitede silinir.


def hesap_sirasi(son: int | None, hesaplar: tuple[int, ...]) -> list[int]:
    """Son kullanılan hesaptan sonrakinden başlayan döngü (yük hesaplara yayılsın)."""
    i = hesaplar.index(son) + 1 if son in hesaplar else 0
    return list(hesaplar[i:] + hesaplar[:i])


def ckpt_yukle(son_pt: Path, kimlik: str) -> bool:
    """son.pt'yi seçili hesapta yeni özel veri kümesi yapar; Kaggle'da aynı boyutta ve hazır görünene dek bekler.
    Küme önceki yarım denemeden kaldıysa (0 bayt) boyut tutmaz, yine bekler → zaman aşımında False."""
    boyut = str(son_pt.stat().st_size)
    def hazir() -> bool:
        satirlar = [s.split() for s in K.kaggle("datasets", "files", kimlik, kontrol=False).stdout.splitlines()]
        return (any(p[:2] == ["son.pt", boyut] for p in satirlar)
                and "ready" in K.kaggle("datasets", "status", kimlik, kontrol=False).stdout.lower())
    if hazir():
        return True
    klasor = APP / "tmp" / "ckpt_yukle"
    shutil.rmtree(klasor, ignore_errors=True)
    klasor.mkdir(parents=True)
    os.link(son_pt, klasor / "son.pt")   # sabit bağlantı: ek disk yok
    (klasor / "dataset-metadata.json").write_text(json.dumps({"title": kimlik.split("/")[1], "id": kimlik, "licenses": [{"name": "other"}]}))
    # CLI aynı dosya yolu için eski yükleme jetonunu yeniden kullanıyor → "Token not valid" 403 (2026-10-24); her seferinde sıfırdan yükle
    (Path(tempfile.gettempdir()) / ".kaggle/uploads" / (str(klasor / "son.pt").replace(os.sep, "_") + ".json")).unlink(missing_ok=True)
    r = K.kaggle("datasets", "create", "-p", str(klasor), "--dir-mode", "skip", "-q", kontrol=False)
    cikti = (r.stdout + r.stderr).strip()
    log(f"ckpt {kimlik}: {cikti[-200:]}")
    if "error" in cikti.lower():   # CLI hatada da 0 dönüyor; 90 dk boşuna bekleme
        return False
    for _ in range(90):
        time.sleep(60)
        if hazir():
            return True
    return False


def log(m: str):
    print(f"[{dt.datetime.now():%F %T}] {m}", flush=True)


def gpu_kota() -> tuple[float, dt.datetime | None]:
    for r in K.kota():
        if r["resource"] == "GPU":
            kalan = float(r["remaining"].rstrip("h"))
            yenile = dt.datetime.fromisoformat(r["refreshAt"])
            return kalan, yenile
    return 0.0, None


def son_adim(klasor: Path) -> tuple[int, float | None, float | None]:
    """Çıktı klasöründeki metrikler.jsonl'dan (adım, son eğitim kaybı, son doğrulama kaybı)."""
    adim, egt, dgr = 0, None, None
    for yol in klasor.rglob("metrikler.jsonl"):
        for s in open(yol, encoding="utf-8"):
            try:
                m = json.loads(s)
            except json.JSONDecodeError:
                continue
            adim = max(adim, m.get("adim", 0))
            egt = m.get("egitim_kaybi", egt)
            dgr = m.get("dogrulama_kaybi", dgr)
    return adim, egt, dgr


def durum_oku(slug: str) -> str:
    r = K.kaggle("kernels", "status", f"{K.KULLANICI}/{slug}", kontrol=False)
    cikti = (r.stdout + r.stderr)
    for ad in ("COMPLETE", "ERROR", "CANCEL", "RUNNING", "QUEUED"):
        if ad in cikti:
            return ad
    return "BILINMIYOR"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--deney", required=True)
    p.add_argument("--ayar", required=True)
    p.add_argument("--slug-onek", default="kaan-egitim")
    p.add_argument("--parca-dakika", type=int, default=540)
    p.add_argument("--hesaplar", type=lambda s: tuple(int(x) for x in s.split(",")), default=(1, 2, 3, 4), help="dönüş sırası, ör. 3,4,1,2")
    p.add_argument("--en-cok-parca", type=int, default=10**6, help="deneme koşusu için: bu kadar parça bitince dur")
    p.add_argument("--kuru", action="store_true", help="hiçbir şey göndermeden kararları yazdır")
    a = p.parse_args()

    hedef_adim = yaml.safe_load(open(APP / a.ayar, encoding="utf-8"))["egitim"]["en_fazla_adim"]
    ws = APP / "workspaces" / a.deney
    ws.mkdir(parents=True, exist_ok=True)
    durum_yolu = ws / "yonetici.json"
    d = json.loads(durum_yolu.read_text()) if durum_yolu.exists() else {"parca": 0, "calisan": None, "adim": 0, "hata": 0}

    def kaydet():
        durum_yolu.write_text(json.dumps(d, indent=1))

    log(f"yönetici başladı: hedef {hedef_adim} adım, durum {d}")
    bildir(f"🤖 Kaan Kaggle yöneticisi başladı (hedef {hedef_adim} adım, şu an {d['adim']}).")

    while d["adim"] < hedef_adim and (d["calisan"] or d["parca"] < a.en_cok_parca):
        if d["calisan"] is None:
            secilen, yenilemeler = None, []
            for h in hesap_sirasi(d.get("hesap"), a.hesaplar):
                K.hesap_sec(h)
                kalan, yenile = gpu_kota()
                dk = int(min(a.parca_dakika, kalan * 60 - GUVENLI_PAY_DK))
                if dk >= 60:
                    secilen = (h, dk, kalan); break
                if yenile:
                    yenilemeler.append(yenile)
            if secilen is None:
                yenile = min(yenilemeler, default=None)
                bekle = max(600, int((yenile - dt.datetime.now()).total_seconds()) + 900) if yenile else 3600
                msg = f"⏳ {len(a.hesaplar)} hesabın GPU kotası bitti. Yenilenmeyi bekliyorum: {yenile}."
                log(msg); bildir(msg)
                if a.kuru:
                    return
                time.sleep(min(bekle, 6 * 3600))
                continue
            h, kullan_dk, kalan = secilen
            K.hesap_sec(h)
            n = d["parca"] + 1
            slug = f"{a.slug_onek}-{n}"
            log(f"parça {n}: hesap {h} ({K.KULLANICI}), {kullan_dk} dk, kalan kota {kalan:.2f} sa")
            if a.kuru:
                print(f"[kuru] gönderilecek: hesap={h} slug={slug} dakika={kullan_dk} ckpt={'parca-%d' % d['parca'] if n > 1 else None}")
                return
            veri_ek = None
            if n > 1:
                kimlik = f"{K.KULLANICI}/{CKPT}-{d['parca']}"
                if d.get("ckpt") != [h, d["parca"]]:
                    son_pt = next((ws / f"parca-{d['parca']}").rglob("son.pt"), None)
                    if son_pt is None or not ckpt_yukle(son_pt, kimlik):
                        d["hata"] += 1; kaydet()
                        bildir(f"🛑 Kaan: parça {n} için son.pt {kimlik} kümesine yüklenemedi (deneme {d['hata']}).")
                        if d["hata"] >= 3:
                            bildir("🛑 Kaan yöneticisi 3 kez başarısız oldu, durdu."); return
                        time.sleep(900); continue
                    d["ckpt"] = [h, d["parca"]]; kaydet()
                veri_ek = [kimlik]
            ns = argparse.Namespace(mod="egit", veri_ek=veri_ek, slug=slug, ayar=a.ayar, deney=a.deney, dakika=kullan_dk, adim=0, onceki=None,
                                    hizlandirici="NvidiaTeslaT4", zaman_asimi=11 * 3600, ayarla=None, temel_ad="en_iyi.pt")
            if K.gonder(ns) != 0:
                d["hata"] += 1; kaydet()
                bildir(f"🛑 Kaan: parça {n} gönderilemedi (deneme {d['hata']}).")
                if d["hata"] >= 3:
                    bildir("🛑 Kaan yöneticisi 3 kez başarısız oldu, durdu."); return
                time.sleep(900); continue
            d.update(parca=n, calisan=slug, hesap=h, hata=0); kaydet()
            bildir(f"🚀 Kaan parça {n} Kaggle'a gönderildi (hesap {h}, {kullan_dk} dk, 2×T4). Mevcut adım {d['adim']}/{hedef_adim}.")
        K.hesap_sec(d.get("hesap", 1))   # servis yeniden başlarsa da çalışan parçanın hesabına bak
        time.sleep(YOKLAMA_SN)
        durum = durum_oku(d["calisan"])
        if durum in ("RUNNING", "QUEUED", "BILINMIYOR"):
            continue
        slug = d["calisan"]
        cikti = ws / f"parca-{d['parca']}"
        shutil.rmtree(cikti, ignore_errors=True)
        K.indir(argparse.Namespace(slug=slug, hedef=str(cikti.relative_to(APP))))
        adim, egt, dgr = son_adim(cikti)
        if durum == "COMPLETE" and next(cikti.rglob("son.pt"), None) is None:   # 2026-10-29: yarım indirme parçayı "bitti" saydırdı
            d["hata"] += 1; kaydet()
            bildir(f"🛑 Kaan parça {d['parca']} bitti ama son.pt inmedi (deneme {d['hata']}); yeniden indireceğim.")
            if d["hata"] >= 3:
                bildir("🛑 Kaan yöneticisi 3 kez başarısız oldu, durdu."); return
            time.sleep(600); continue
        if durum != "COMPLETE":
            d["hata"] += 1; d["calisan"] = None; kaydet()
            bildir(f"🛑 Kaan parça {d['parca']} {durum} ile bitti (adım {adim}). Log: workspaces/{a.deney}/parca-{d['parca']}/")
            if d["hata"] >= 2:
                bildir("🛑 Yönetici durdu (art arda hata)."); return
            d["parca"] -= 1; kaydet(); time.sleep(600); continue
        d.update(adim=max(adim, d["adim"]), calisan=None, hata=0); kaydet()
        # güvenlik: yalnızca en son parçanın model dosyalarını sunucuda tut (diske sığsın)
        for eski in ws.glob("parca-*"):
            if eski != cikti:
                for pt in eski.rglob("*.pt"):
                    pt.unlink(missing_ok=True)
        kalan, _ = gpu_kota()
        bildir(f"✅ Kaan parça {d['parca']} bitti: adım {adim}/{hedef_adim} | eğitim kaybı {egt} | doğrulama {dgr} | kalan GPU kotası {kalan:.1f} sa")
        log(f"parça {d['parca']} bitti: adım {adim}")
    bildir(f"🏁 Kaan Kaggle eğitimi tamamlandı: {d['adim']} adım. Çıktı: workspaces/{a.deney}/parca-{d['parca']}/")
    log("tamamlandı")


if __name__ == "__main__":
    main()
