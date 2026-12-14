import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hatlar"))
import telegram_bot as T  # noqa: E402

ENV = {"TELEGRAM_TOKEN": "x", "TELEGRAM_CHAT_ID": "42"}


def guncelleme(chat_id, tip="private", metin="/yardim"):
    return {"update_id": 1, "message": {"chat": {"id": chat_id, "type": tip}, "text": metin}}


def test_yabanci_cevap_almaz_sahip_alir(monkeypatch):
    giden = []
    monkeypatch.setattr(T, "api", lambda t, m, zaman=15, **p: giden.append(p) or {})
    monkeypatch.setattr(T, "durum_metni", lambda: "DURUM")
    d = {}
    T.guncelleme_isle(ENV, guncelleme(99, metin="/durum"), d)
    T.guncelleme_isle(ENV, guncelleme(42, tip="group", metin="/durum"), d)
    assert giden == [] and d["yabanci"]["sayi"] == 2
    T.guncelleme_isle(ENV, {"update_id": 5, "edited_message": {"chat": {"id": 42, "type": "private"}, "text": "/durum"}}, d)
    assert giden == [] and d["yabanci"]["sayi"] == 2          # düzenlenen mesaj yabancı sayılmaz
    T.guncelleme_isle(ENV, guncelleme(42, metin="/durum"), d)
    assert giden[0]["text"] == "DURUM" and giden[0]["chat_id"] == "42"


def test_yabanci_uyarisi_gunde_bir(monkeypatch):
    giden = []
    monkeypatch.setattr(T, "api", lambda t, m, zaman=15, **p: giden.append(p["text"]) or {})
    d = {"yabanci": {"sayi": 3}}
    T.yabanci_uyari(ENV, d)
    T.yabanci_uyari(ENV, d)
    assert len(giden) == 1 and "99" not in giden[0]


def test_maskeleme():
    s = T.maskele("a 192.168.1.5 b 2001:db8::1 c ali@ornek.com d 3f9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c e token=abc123 f 12:34:56")
    for gizli in ("192.168.1.5", "2001:db8", "ali@", "3f9a8b7c6d5e", "abc123"):
        assert gizli not in s
    assert "12:34:56" in s


def test_servis_beyaz_liste(tmp_path, monkeypatch):
    (tmp_path / "kaan-api.service").write_text("")
    monkeypatch.setattr(T, "BIRIMLER", tmp_path)
    monkeypatch.setattr(T, "calistir", lambda *a, **k: "")
    for kotu in ("sshd", "kaan-yok", "kaan-api; rm -rf /", "../x"):
        assert T.servis_metni(kotu).startswith("Yalnız")
    assert T.servis_metni("kaan-api").startswith("kaan-api:")


def test_degisim_tek_sefer():
    d = {}
    assert T.degisim(d, "s", "a", False) is None  # ilk görüş: yalnız kayıt
    assert T.degisim(d, "s", "a", True) is True
    assert T.degisim(d, "s", "a", True) is None   # tekrar yok
    assert T.degisim(d, "s", "a", False) is False


def _sahte_vt(tmp_path, monkeypatch, an):
    import sqlite3
    g = lambda n: str((an - dt.timedelta(days=n)).date())  # noqa: E731
    t = lambda n: (an - dt.timedelta(days=n)).timestamp()  # noqa: E731
    vt = sqlite3.connect(tmp_path / "kapi.sqlite3")
    vt.execute("CREATE TABLE kullanicilar (id TEXT PRIMARY KEY, olusturma INTEGER NOT NULL, rol TEXT NOT NULL DEFAULT 'kullanici')")
    vt.execute("CREATE TABLE kullanim (kullanici_id TEXT, gun TEXT, mesaj INTEGER, PRIMARY KEY (kullanici_id, gun))")
    vt.executemany("INSERT INTO kullanicilar VALUES (?,?,?)", [
        ("eski", t(30), "kullanici"), ("yeni", t(2), "kullanici"), ("onceki", t(10), "kullanici"),
        ("sessiz", t(40), "kullanici"), ("yon", t(50), "yonetici")])
    vt.executemany("INSERT INTO kullanim VALUES (?,?,?)", [
        ("eski", g(1), 5), ("eski", g(9), 2),          # geri dönen: bu hafta ve önceki hafta aktif
        ("yeni", g(0), 3),                             # bu hafta aktif ama kaydı 7 günden yeni: geri dönen sayılmaz
        ("onceki", g(8), 4),                           # yalnız önceki hafta
        ("yon", g(1), 99), ("sessiz", g(1), 0)])       # yönetici ve 0 mesaj sayılmaz
    vt.commit()
    ab = sqlite3.connect(tmp_path / "abonelik.sqlite3")
    ab.execute("CREATE TABLE abonelikler (kullanici_id TEXT, saglayici TEXT, durum TEXT, bitis TEXT)")
    ab.executemany("INSERT INTO abonelikler VALUES (?,?,?,?)", [
        ("eski", "play", "aktif", (an + dt.timedelta(days=5)).isoformat()),
        ("yeni", "play", "aktif", (an - dt.timedelta(days=1)).isoformat()),   # süresi dolmuş
        ("onceki", "test", "aktif", (an + dt.timedelta(days=5)).isoformat()),  # test aboneliği
        ("yon", "play", "aktif", (an + dt.timedelta(days=5)).isoformat())])   # yönetici
    ab.commit()
    monkeypatch.setattr(T, "KAPI_VT", tmp_path / "kapi.sqlite3")
    monkeypatch.setattr(T, "ABONELIK_VT", tmp_path / "abonelik.sqlite3")


def test_kullanici_sayilari(tmp_path, monkeypatch):
    an = dt.datetime(2026, 12, 3, 12, tzinfo=T.ISTANBUL)
    _sahte_vt(tmp_path, monkeypatch, an)
    assert T.kullanici_sayilari(an) == {"toplam": 4, "ucretli": 1, "yeni": 1, "yeni_onceki": 1, "aktif": 2, "aktif_onceki": 2,
                                         "donen": 1, "mesaj": 8}
    assert "Kayıtlı: 4 (ücretli 1)" in T.kullanici_metni(an)
    monkeypatch.setattr(T, "KAPI_VT", tmp_path / "yok.sqlite3")
    assert T.kullanici_metni(an) == "Kullanıcı sayıları okunamadı."


def test_haftalik_rapor_pazartesi_bir_kez(monkeypatch):
    giden = []
    monkeypatch.setattr(T, "kullanici_metni", lambda simdi=None: "RAPOR")
    d = {}
    ist = lambda *a: dt.datetime(*a, tzinfo=T.ISTANBUL)  # noqa: E731
    monkeypatch.setattr(T, "gonder", lambda env, m: False)   # Telegram'a ulaşılamadı: hafta işaretlenmez
    T.haftalik_rapor(ENV, d, ist(2026, 11, 30, 9, 0))
    assert "haftalik" not in d
    monkeypatch.setattr(T, "gonder", lambda env, m: giden.append(m) or True)
    T.haftalik_rapor(ENV, d, ist(2026, 11, 30, 8, 59))   # Pazartesi, erken
    T.haftalik_rapor(ENV, d, ist(2026, 12, 2, 10, 0))    # Çarşamba
    assert giden == []
    T.haftalik_rapor(ENV, d, ist(2026, 11, 30, 9, 0))
    T.haftalik_rapor(ENV, d, ist(2026, 11, 30, 15, 0))   # aynı hafta: tekrar yok
    assert giden == ["RAPOR"] and d["haftalik"] == "2026-W49"
    T.haftalik_rapor(ENV, d, ist(2026, 12, 7, 9, 5))     # sonraki Pazartesi
    assert len(giden) == 2
