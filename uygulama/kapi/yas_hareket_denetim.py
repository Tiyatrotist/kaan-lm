"""Yaş doğrulamasının hareket ve karar mantığını GERÇEK YÜZ OLMADAN sınar: yas.kare_coz ve yas.yas_tahmini sahte değerlerle değiştirilir,
kapı aynı süreçte geçici bir veritabanıyla açılır. Çalıştırma: runtime/venv/bin/python products/kapi/yas_hareket_denetim.py"""
import json, os, re, sys, tempfile, threading, time, urllib.error, urllib.request
from pathlib import Path

T = tempfile.mkdtemp()
os.environ.update(KAAN_KAPI_VT=f"{T}/kapi.sqlite3", KAAN_GB_VT=f"{T}/gb.sqlite3", KAAN_KAPI_PORT="18755", KAAN_API_ADRESI="http://127.0.0.1:9")
sys.path.insert(0, str(Path(__file__).parent))
import uvicorn  # noqa: E402
import kapi  # noqa: E402
import yas  # noqa: E402

sahne = {"yatay": 0.0, "dikey": 0.5, "genislik": 0.3, "yuz": 1, "yas": 30.0}
yas._modeller = lambda: {}
yas.kare_coz = lambda veri: ({"yuz_sayisi": sahne["yuz"], "yon": (sahne["yatay"], sahne["dikey"]), "genislik": sahne["genislik"], "img": None, "yuz": None}
                             if sahne["yuz"] == 1 else {"yuz_sayisi": sahne["yuz"]})
yas.yas_tahmini = lambda img, kutu: sahne["yas"]
sunucu = uvicorn.Server(uvicorn.Config(kapi.app, host="127.0.0.1", port=18755, log_level="error"))
threading.Thread(target=sunucu.run, daemon=True).start()
while not sunucu.started:
    time.sleep(0.05)
U = "http://127.0.0.1:18755"


def istek(yol, govde=None, cerez=None, ham=None):
    r = urllib.request.Request(U + yol, data=ham if ham is not None else json.dumps(govde).encode(), method="POST")
    r.add_header("Content-Type", "image/jpeg" if ham is not None else "application/json")
    if cerez:
        r.add_header("Cookie", "kaan_oturum=" + cerez)
    try:
        with urllib.request.urlopen(r) as y:
            return y.status, json.loads(y.read()), y.headers
    except urllib.error.HTTPError as h:
        return h.code, json.loads(h.read() or b"{}"), h.headers


def hesap(yonetici=False, tetikle=True):
    from kapi_yonet import yeni_kod
    kod = yeni_kod()
    with kapi.vt_kilidi:
        kapi.vt.execute("INSERT INTO davetler (kod_ozet, notu, kalan, olusturma, rol) VALUES (?, 'test', 1, ?, ?)",
                        (kapi.kod_ozeti(kod), int(time.time()), "yonetici" if yonetici else None))
    _, _, h = istek("/v1/oturum/davet", {"kod": kod})
    c = re.search(r"kaan_oturum=([^;]+)", h["set-cookie"]).group(1)
    if tetikle:
        istek("/v1/sohbet", {"mesajlar": [{"rol": "kullanici", "icerik": "lisedeyim"}]}, c)   # süzgeci tetikle
    return c


hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(("✓ " if kosul else "✗ ") + ad, "" if kosul else ek)
    hata += not kosul


KARE = b"\xff" * 2000
POZ = {"duz": (0.0, 0.5), "sol": (0.3, 0.5), "sag": (-0.3, 0.5), "yukari": (0.0, 0.38)}


def tur(c, ayna=False, yas_degeri=30.0, atla=None):
    sahne["yas"] = yas_degeri
    _, o, _ = istek("/v1/yas/baslat", {"riza": True}, c)
    son = None
    for a in [x["kod"] for x in o["adimlar"]]:
        if a == atla:
            break
        y, d = POZ[a]
        if ayna and a in ("sol", "sag"):
            y = -y
        for _ in range(6):
            sahne.update(yatay=y, dikey=d)
            _, son, _ = istek(f"/v1/yas/kare?o={o['oturum']}", cerez=c, ham=KARE)
            if son.get("bitti") or son["adim"] > [x["kod"] for x in o["adimlar"]].index(a):
                break
    return o, son


A = hesap()
o, son = tur(A)
kontrol("tam tur, 30 yaş → doğrulandı", son.get("sonuc") == "dogrulandi", son)
kontrol("doğrulanınca sohbet engeli kalkar", istek("/v1/sohbet", {"mesajlar": [{"rol": "kullanici", "icerik": "merhaba"}]}, A)[1].get("hata", {}).get("kod") != "yas_dogrulama")
B = hesap()
o, son = tur(B, ayna=True)
kontrol("aynalı kamera (sol/sağ ters) de geçer", son.get("sonuc") == "dogrulandi", son)
C = hesap()
o, son = tur(C, yas_degeri=15.0)
kontrol("15 yaş → başarısız, 2 hak kaldı", son.get("sonuc") == "basarisiz" and son.get("kalan_deneme") == 2, son)
D = hesap()
sahne["yas"] = 30.0
_, o, _ = istek("/v1/yas/baslat", {"riza": True}, D)
adimlar = [x["kod"] for x in o["adimlar"]]
for _ in range(3):
    sahne.update(yatay=0.0, dikey=0.5); istek(f"/v1/yas/kare?o={o['oturum']}", cerez=D, ham=KARE)
ilk_yan = next(a for a in adimlar[1:4] if a in ("sol", "sag"))
ikinci_yan = "sag" if ilk_yan == "sol" else "sol"
# Hep aynı yana dönmek: ikinci yan adımı geçmemeli
for a in adimlar[1:4]:
    y, d = POZ[a] if a != ikinci_yan else POZ[ilk_yan]
    for _ in range(4):
        sahne.update(yatay=y, dikey=d); _, son, _ = istek(f"/v1/yas/kare?o={o['oturum']}", cerez=D, ham=KARE)
kontrol("iki kez aynı yana dönmek geçmez", not son.get("bitti") and adimlar[son["adim"]] == ikinci_yan, (adimlar, son))
sahne.update(yatay=-POZ[ilk_yan][0] / 2, dikey=0.5); _, son, _ = istek(f"/v1/yas/kare?o={o['oturum']}", cerez=D, ham=KARE)
kontrol("yarım dönüş: ilerleme yaklaşık %80", 0.7 <= son["oran"] <= 0.9, son)
sahne.update(yuz=0); _, son, _ = istek(f"/v1/yas/kare?o={o['oturum']}", cerez=D, ham=KARE)
kontrol("yüz yok → ipucu", son["yuz"] is False and son["ipucu"] == "Yüzünü çerçeveye al.", son)
sahne.update(yuz=1, genislik=0.08); _, son, _ = istek(f"/v1/yas/kare?o={o['oturum']}", cerez=D, ham=KARE)
kontrol("çok uzak → yaklaş", son["ipucu"] == "Kameraya biraz yaklaş.", son)
sahne.update(genislik=0.3)
Y = hesap(yonetici=True)
o, son = tur(Y, yas_degeri=30.0)
kontrol("yönetici gerçek doğrulama: sonuç yazılır, tahmin/ölçüm dönmez",
        son.get("sonuc") == "dogrulandi" and "tahmin" not in son and "deneme" not in son and "olcum" not in son, son)
kontrol("doğrulanmış hesap yeniden başlatamaz (409)", istek("/v1/yas/baslat", {"riza": True}, Y)[0] == 409)
E = hesap(tetikle=False)
o, son = tur(E)
kontrol("işaretsiz kullanıcı kendi isteğiyle doğrulayabilir", son.get("sonuc") == "dogrulandi", son)
print("HATA SAYISI:", hata)
sys.exit(1 if hata else 0)
