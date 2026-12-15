"""Kaan kapısı yönetimi (komut satırı): davet kodu üret, kullanıcıları ve kullanımı gör, kota ayarla, betayı aç/kapat.
Örnek:  runtime/venv/bin/python -I products/kapi/kapi_yonet.py davet --adet 3 --not "alfa arkadaşlar"
Kodlar yalnızca üretildiği an gösterilir (veritabanında yalnızca özeti tutulur)."""
from __future__ import annotations

import argparse
import secrets
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kapi import ayar, bugun, hak_bilgisi, kod_ozeti, vt  # noqa: E402
from geri_bildirim import kullanicinin_kayitlarini_sil, paylasim_sayisi  # noqa: E402

HARFLER = "ABCDEFGHJKLMNPRSTUVYZ23456789"  # karışabilen 0/O, 1/I, Q, W, X yok


def yeni_kod() -> str:
    parca = lambda: "".join(secrets.choice(HARFLER) for _ in range(4))  # noqa: E731
    return f"KAAN-{parca()}-{parca()}"


def main():
    ap = argparse.ArgumentParser(description="Kaan kapısı yönetimi")
    alt = ap.add_subparsers(dest="komut", required=True)
    d = alt.add_parser("davet", help="davet kodu üret")
    d.add_argument("--adet", type=int, default=1)
    d.add_argument("--kullanim", type=int, default=1, help="bir kod kaç kişi tarafından kullanılabilir")
    d.add_argument("--token", type=int, default=None, help="bu davetle gelenlerin günlük token hakkı (boş = varsayılan)")
    d.add_argument("--not", dest="notu", default=None, help="kime verildiği (ör. ad)")
    d.add_argument("--yonetici", action="store_true", help="bu davetle gelen hesap yönetici olur (değerlendirme paneli)")
    ro = alt.add_parser("rol", help="kullanıcının rolünü ayarla")
    ro.add_argument("kullanici")
    ro.add_argument("rol", choices=["kullanici", "yonetici"])
    alt.add_parser("liste", help="kullanıcılar ve bugünkü kullanım")
    k = alt.add_parser("kota", help="kullanıcının ya da varsayılan günlük TOKEN hakkı")
    k.add_argument("hedef", help="kullanıcı kimliği ya da 'varsayilan'")
    k.add_argument("deger", type=int)
    s = alt.add_parser("askiya-al", help="kullanıcıyı askıya al / etkinleştir")
    s.add_argument("kullanici")
    s.add_argument("--geri", action="store_true")
    sl = alt.add_parser("sil", help="kullanıcıyı ve tüm verisini (oturum, kullanım, paylaştığı cevaplar) kalıcı sil")
    sl.add_argument("kullanici")
    alt.add_parser("kapat", help="betayı kapat (yeni cevap üretilmez)")
    alt.add_parser("ac", help="betayı aç")
    a = ap.parse_args()

    if a.komut == "davet":
        for _ in range(a.adet):
            kod = yeni_kod()
            vt.execute("INSERT INTO davetler (kod_ozet, notu, kalan, token_gunluk, olusturma, rol) VALUES (?, ?, ?, ?, ?, ?)",
                       (kod_ozeti(kod), a.notu, a.kullanim, a.token, int(time.time()), "yonetici" if a.yonetici else None))
            print(kod)
    elif a.komut == "liste":
        print(f"beta {'AÇIK' if ayar('acik') == '1' else 'KAPALI'} · varsayılan günlük hak {ayar('varsayilan_token')} token · gün {bugun()}")
        for r in vt.execute("SELECT * FROM kullanicilar ORDER BY olusturma"):
            b = hak_bilgisi(r)
            son = datetime.fromtimestamp(r["son_gorulme"]).strftime("%d.%m %H:%M") if r["son_gorulme"] else "-"
            riza = ("D" if r["riza_degerlendirme"] else "-") + ("E" if r["riza_egitim"] else "-")
            print(f"{r['id']}  {r['ad'] or '-':20s}  {r['durum']:7s}  {r['rol']:9s}  rıza {riza}  paylaşım {paylasim_sayisi(r['id']):3d}  "
                  f"bugün {b['token_kullanilan']}/{b['token_toplam']} token ({b['mesaj_bugun']} mesaj)  son {son}")
        kalan = vt.execute("SELECT COUNT(*) c, COALESCE(SUM(kalan),0) s FROM davetler WHERE kalan>0").fetchone()
        print(f"kullanılmamış davet: {kalan['c']} kod, {kalan['s']} kullanım")
    elif a.komut == "kota":
        if a.hedef == "varsayilan":
            vt.execute("UPDATE ayarlar SET deger=? WHERE anahtar='varsayilan_token'", (str(a.deger),))
        else:
            vt.execute("UPDATE kullanicilar SET token_gunluk=? WHERE id=?", (a.deger, a.hedef))
        print("tamam")
    elif a.komut == "askiya-al":
        vt.execute("UPDATE kullanicilar SET durum=? WHERE id=?", ("etkin" if a.geri else "askida", a.kullanici))
        if not a.geri:
            vt.execute("DELETE FROM oturumlar WHERE kullanici_id=?", (a.kullanici,))
        print("tamam")
    elif a.komut == "rol":
        n = vt.execute("UPDATE kullanicilar SET rol=? WHERE id=?", (a.rol, a.kullanici)).rowcount
        print("tamam" if n else "bulunamadı")
    elif a.komut == "sil":
        n = vt.execute("DELETE FROM kullanicilar WHERE id=?", (a.kullanici,)).rowcount
        g = kullanicinin_kayitlarini_sil(a.kullanici)
        print(f"silindi ({g} paylaşım da silindi)" if n else "bulunamadı")
    elif a.komut in ("kapat", "ac"):
        vt.execute("UPDATE ayarlar SET deger=? WHERE anahtar='acik'", ("1" if a.komut == "ac" else "0",))
        print("beta", "açık" if a.komut == "ac" else "kapalı")


if __name__ == "__main__":
    main()
