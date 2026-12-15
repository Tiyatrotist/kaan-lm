"""Yaş doğrulaması uçtan uca denetimi (yas.py). CANLI veritabanına dokunmaz: kopya üzerinde ayrı bir kapı açar.
Gerçek yüz gerektiren adımlar (baş hareketi, yaş tahmini) burada denenmez: yas_hareket_denetim.py sahte değerlerle sınar; gerçek yüzle Ayarlar → Hesap → "Yaşını doğrula"dan elle denenir.
Çalıştırma:
  T=$(mktemp -d) && cp <kok>/runtime/beta/kapi.sqlite3 $T/ && cp <kok>/runtime/beta/geri_bildirim.sqlite3 $T/gb.sqlite3
  export KAAN_KAPI_VT=$T/kapi.sqlite3 KAAN_GB_VT=$T/gb.sqlite3 KAAN_KAPI_PORT=18754 KAAN_API_ADRESI=http://127.0.0.1:9
  runtime/venv/bin/python -I products/kapi/kapi.py &  # sonra:
  runtime/venv/bin/python products/kapi/yas_denetim.py   # bitince test kapısını durdur, $T'yi sil
"""
import json, os, re, subprocess, sys, urllib.error, urllib.request
import numpy as np, cv2

U = "http://127.0.0.1:18754"
PY = "<kok>/runtime/venv/bin/python"
CLI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kapi_yonet.py")


def istek(yol, govde=None, cerez=None, ham=None, tur="application/json"):
    veri = ham if ham is not None else (json.dumps(govde).encode() if govde is not None else None)
    r = urllib.request.Request(U + yol, data=veri, method="POST" if veri is not None else "GET")
    if veri is not None:
        r.add_header("Content-Type", tur)
    if cerez:
        r.add_header("Cookie", "kaan_oturum=" + cerez)
    try:
        with urllib.request.urlopen(r) as y:
            return y.status, json.loads(y.read())
    except urllib.error.HTTPError as h:
        return h.code, json.loads(h.read() or b"{}")


def giris(yonetici=False):
    c = subprocess.run([PY, "-I", CLI, "davet", "--not", "yas-denetim"] + (["--yonetici"] if yonetici else []), capture_output=True, text=True, env=os.environ).stdout
    kod = re.findall(r"KAAN-[A-Z0-9]{4}-[A-Z0-9]{4}", c)[-1]
    r = urllib.request.Request(U + "/v1/oturum/davet", data=json.dumps({"kod": kod}).encode(), method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r) as y:
        return re.search(r"kaan_oturum=([^;]+)", y.headers["set-cookie"]).group(1)


hata = 0
def kontrol(ad, kosul, ek=""):
    global hata
    print(("✓ " if kosul else "✗ ") + ad, "" if kosul else ek)
    hata += not kosul


A, Y = giris(), giris(True)
ben = lambda c: istek("/v1/ben", cerez=c)[1]
sohbet = lambda c, m: istek("/v1/sohbet", {"mesajlar": [{"rol": "kullanici", "icerik": m}]}, c)
kontrol("yeni hesap: doğrulama gerekmez", ben(A)["yas"] == {"durum": None, "gerekli": False, "dogrulandi": False}, ben(A).get("yas"))
kontrol("sıradan mesaj geçer", sohbet(A, "Fotosentez nedir?")[1].get("hata", {}).get("kod") != "yas_dogrulama")
kontrol("başkası hakkında yaş geçer", sohbet(A, "15 yaşında bir çocuk hakkında hikaye yaz")[1].get("hata", {}).get("kod") != "yas_dogrulama")
s, g = sohbet(A, "ben lise 2'deyim, ödevime yardım eder misin")
kontrol("18 altı ifadesi → 403 yas_dogrulama", s == 403 and g["hata"]["kod"] == "yas_dogrulama", (s, g))
kontrol("işaret kalıcı: sonraki mesaj da durur", sohbet(A, "Merhaba")[1].get("hata", {}).get("kod") == "yas_dogrulama")
kontrol("/v1/ben gerekli", ben(A)["yas"] == {"durum": "gerekli", "gerekli": True, "dogrulandi": False})
kontrol("paylaşım kapalı", istek("/v1/paylas", {"istemci_id": "abcd1234", "soru": "s", "cevap": "c"}, A)[0] == 403)
kontrol("rızasız başlatma 422", istek("/v1/yas/baslat", {}, A)[0] == 422)
s, o = istek("/v1/yas/baslat", {"riza": True}, A)
kontrol("başlatma: düz + 3 rastgele hareket + düz", s == 200 and [a["kod"] for a in o["adimlar"]][0::4] == ["duz", "duz"]
        and sorted(a["kod"] for a in o["adimlar"][1:4]) == ["sag", "sol", "yukari"], o)
ok, bos = cv2.imencode(".jpg", (np.random.rand(360, 480, 3) * 255).astype(np.uint8))
s, k = istek(f"/v1/yas/kare?o={o['oturum']}", ham=bos.tobytes(), cerez=A, tur="image/jpeg")
kontrol("yüzsüz kare: ipucu, adım ilerlemez", s == 200 and k == {"adim": 0, "yuz": False, "bitti": False, "oran": 0.0, "ipucu": "Yüzünü çerçeveye al."}, k)
kontrol("yanlış tür 422", istek(f"/v1/yas/kare?o={o['oturum']}", ham=bos.tobytes(), cerez=A, tur="image/png")[0] == 422)
kontrol("çok küçük kare 422", istek(f"/v1/yas/kare?o={o['oturum']}", ham=b"x" * 50, cerez=A, tur="image/jpeg")[0] == 422)
kontrol("başkasının oturumu 410", istek(f"/v1/yas/kare?o={o['oturum']}", ham=bos.tobytes(), cerez=Y, tur="image/jpeg")[0] == 410)
kontrol("yönetici süzgeçten muaf", sohbet(Y, "15 yaşındayım")[1].get("hata", {}).get("kod") != "yas_dogrulama")
kontrol("yönetici kendi isteğiyle başlatabilir", istek("/v1/yas/baslat", {"riza": True}, Y)[0] == 200)
kontrol("yönetici durumu değişmedi", ben(Y)["yas"]["durum"] is None)
print("HATA SAYISI:", hata)
sys.exit(1 if hata else 0)
