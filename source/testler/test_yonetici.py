"""Kaggle yöneticisi: hesap dönüşü ve son.pt'nin hesaplar arası taşınması (ağ yok, kaggle sahte)."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bulut"))
import yonetici as Y  # noqa: E402


def test_hesap_sirasi_son_kullanilandan_sonra_baslar():
    assert Y.hesap_sirasi(None, (3, 4, 1, 2)) == [3, 4, 1, 2]
    assert Y.hesap_sirasi(4, (3, 4, 1, 2)) == [1, 2, 3, 4]
    assert Y.hesap_sirasi(2, (3, 4, 1, 2)) == [3, 4, 1, 2]


def test_ckpt_yukle_yarim_kumeye_kanmaz_boyut_tutunca_doner(tmp_path, monkeypatch):
    monkeypatch.setattr(Y, "APP", tmp_path)
    monkeypatch.setattr(Y.time, "sleep", lambda s: None)
    son = tmp_path / "parca-3" / "son.pt"
    son.parent.mkdir()
    son.write_bytes(b"x" * 10)
    sorgu = {"files": 0}
    cagrilar = []

    def sahte(*arg, kontrol=True):
        cagrilar.append(arg[:2])
        if arg[1] == "files":
            sorgu["files"] += 1
            b = 0 if sorgu["files"] < 3 else 10   # önce yarım (0 bayt) küme görünür
            return subprocess.CompletedProcess(arg, 0, f"name size creationDate\nson.pt {b} 2026-10-24 11:32:06.005000\n", "")
        return subprocess.CompletedProcess(arg, 0, "ready", "")

    monkeypatch.setattr(Y.tempfile, "gettempdir", lambda: str(tmp_path))
    onbellek = tmp_path / ".kaggle/uploads" / (str(tmp_path / "tmp/ckpt_yukle/son.pt").replace("/", "_") + ".json")
    onbellek.parent.mkdir(parents=True)
    onbellek.write_text("{}")   # eski jeton
    monkeypatch.setattr(Y.K, "kaggle", sahte)
    assert Y.ckpt_yukle(son, "hesap3/kaan-orta-ckpt-3")
    assert not onbellek.exists()
    assert ("datasets", "create") in cagrilar and ("datasets", "version") not in cagrilar and sorgu["files"] == 3
    assert (tmp_path / "tmp/ckpt_yukle/son.pt").stat().st_ino == son.stat().st_ino


def test_ckpt_yukle_ad_doluysa_hemen_vazgecer(tmp_path, monkeypatch):
    monkeypatch.setattr(Y, "APP", tmp_path)
    beklemeler = []
    monkeypatch.setattr(Y.time, "sleep", beklemeler.append)
    son = tmp_path / "son.pt"
    son.write_bytes(b"x")
    monkeypatch.setattr(Y.tempfile, "gettempdir", lambda: str(tmp_path))
    def sahte(*arg, kontrol=True):
        hata = 'Dataset creation error: The requested title "kaan-orta-ckpt-1" is already in use by a dataset.'
        return subprocess.CompletedProcess(arg, 0, "" if arg[1] != "create" else hata, "")
    monkeypatch.setattr(Y.K, "kaggle", sahte)
    assert not Y.ckpt_yukle(son, "hesap4/kaan-orta-ckpt-1")
    assert beklemeler == []
