"""1B Türkçe model için akışlı ön eğitim verisi hattı: FineWeb-2 (tur_Latn) → süz → tokenize → parça parça yükle.

Dosyalar indirilmez: `HfFileSystem` + `ParquetFile` ile satır grubu (row group) satır grubu okunur. Her belge sırayla
(1) `derleme_v3.temizle` (2) kişisel veri (`vikipedi_canli.KISISEL`) (3) değerlendirme sızıntısı (8 kelimelik dizilim)
süzgecinden geçer; kalanlar tokenize edilir (+EOS), md5 kuralıyla ~%1 doğrulamaya ayrılır. Çıktı `parca_NNNNN.bin` /
`dogrulama_NNNNN.bin` (uint16); her parça bitince manifeste satır yazılır, rclone ile yüklenir, md5 tutarsa yerel dosya silinir.
Yarıda kalırsa manifestten sürer (yarım parça atılıp baştan yapılır).

  agir.sh hat-1b env PYTHONPATH=source runtime/venv/bin/python -m veri.hat_1b --cikti data/hat_1b
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from cekirdek.tokenizer import EOS_ID, Tokenizer
from cekirdek.veri import _dogrulamaya_mi
from rag.vikipedi_canli import KISISEL
from veri.derleme_v3 import temizle

APP = Path("/srv/apps/kaan")
HF_DIZIN = "datasets/HuggingFaceFW/fineweb-2/data/tur_Latn/train"
RCLONE = "/srv/shared/tools/rclone"
DOGRULAMA_ORANI = 0.01
SERIT = 8                       # sızıntı dizilimi: ardışık kelime sayısı
BOS_DISK_GB = 3                 # / diskinde bundan azı kalırsa yazmadan bekle
YUKLEME_DENEME, YUKLEME_BEKLE = 6, 120
SEBEPLER = ("temizle", "kisisel", "sizinti")

_AYIKLA = re.compile(r"[\W_]+")


# --------------------------------------------------------------------------- sızıntı süzgeci
def kelimele(s: str) -> list[str]:
    """Türkçe küçük harf (İ→i, I→ı), noktalama atılır, kelimelere bölünür."""
    return _AYIKLA.sub(" ", s.replace("İ", "i").replace("I", "ı").lower()).split()


def _dizgeler(metin: str) -> list[str]:
    k = kelimele(metin)
    return [" ".join(k[i:i + SERIT]) for i in range(len(k) - SERIT + 1)]


def _stringler(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k != "sizinti":
                yield from _stringler(v)
    elif isinstance(x, list):
        for v in x:
            yield from _stringler(v)


def sizinti_kumesi(klasor: Path = APP / "data/degerlendirme") -> set[str]:
    """Değerlendirme setlerindeki (soru, beklenen cevap, istem...) ≥8 kelimelik metinlerin 8'li dizilimleri."""
    kume: set[str] = set()
    for yol in sorted(klasor.glob("*.jsonl")):
        if any(a in yol.name for a in ("belleten", "tdk")):
            continue
        for satir in open(yol, encoding="utf-8", errors="replace"):
            try:
                x = json.loads(satir)
            except ValueError:
                continue
            for s in _stringler(x):
                kume.update(_dizgeler(s))
    return kume


def sizintili_mi(metin: str, kume: set[str], ilk: set[str] | None = None) -> bool:
    k = kelimele(metin)
    ilk = ilk if ilk is not None else {d.split(" ", 1)[0] for d in kume}
    for i in range(len(k) - SERIT + 1):
        if k[i] in ilk and " ".join(k[i:i + SERIT]) in kume:   # ilk kelime ön süzgeci: birleştirme maliyetini azaltır
            return True
    return False


def belge_suz(metin: str, url: str, kume: set[str], ilk: set[str] | None = None) -> tuple[str | None, str | None]:
    """(temiz metin, None) ya da (None, red sebebi)."""
    t = temizle(metin, url)
    if t is None:
        return None, "temizle"
    if KISISEL.search(t):
        return None, "kisisel"
    if kume and sizintili_mi(t, kume, ilk):
        return None, "sizinti"
    return t, None


# --------------------------------------------------------------------------- işçi
_TOK = None
_KUME: set[str] = set()
_ILK: set[str] = set()


def _isci_baslat(kume: set[str]) -> None:
    global _TOK, _KUME, _ILK
    _TOK, _KUME = Tokenizer(APP / "data/tokenizer_v2"), kume
    _ILK = {d.split(" ", 1)[0] for d in kume}


def isle(girdi: tuple[list[str], list[str]], tok=None, kume=None, ilk=None) -> tuple[bytes, bytes, dict]:
    """Bir satır grubunun belgelerini süzer, tokenize eder: (eğitim uint16 baytları, doğrulama baytları, sayaçlar)."""
    tok, kume = tok or _TOK, _KUME if kume is None else kume
    ilk = _ILK if ilk is None else ilk
    sayac = {"belge": 0, "temizle": 0, "kisisel": 0, "sizinti": 0, "kalan": 0, "egitim_token": 0, "dogrulama_token": 0}
    egt, dgr = [], []
    for metin, url in zip(*girdi):
        sayac["belge"] += 1
        t, sebep = belge_suz(metin, url or "", kume, ilk)
        if sebep:
            sayac[sebep] += 1
            continue
        ids = np.asarray(tok.kodla(t) + [EOS_ID], dtype=np.uint16)
        h = "dogrulama" if _dogrulamaya_mi(t, DOGRULAMA_ORANI) else "egitim"
        (dgr if h == "dogrulama" else egt).append(ids)
        sayac[h + "_token"] += len(ids)
        sayac["kalan"] += 1
    kapat = lambda l: np.concatenate(l).tobytes() if l else b""
    return kapat(egt), kapat(dgr), sayac


# --------------------------------------------------------------------------- manifest / devam
def manifest_oku(yol: Path) -> list[dict]:
    if not yol.exists():
        return []
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]


def manifest_yaz(yol: Path, satirlar: list[dict]) -> None:
    gecici = yol.with_suffix(".tmp")
    gecici.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in satirlar), encoding="utf-8")
    os.replace(gecici, yol)


def devam_konumu(satirlar: list[dict]) -> tuple[int, int, int, int]:
    """Manifestten (sonraki parça no, dosya sırası, satır grubu, toplam eğitim tokeni)."""
    if not satirlar:
        return 0, 0, 0, 0
    s = satirlar[-1]
    return s["parca"] + 1, s["son"][0], s["son"][1], sum(x["egitim_token"] for x in satirlar)


# --------------------------------------------------------------------------- yükleme
def _rclone(*arg: str) -> tuple[int, str]:
    p = subprocess.run([RCLONE, *arg], capture_output=True, text=True)
    cikti = "\n".join(l for l in (p.stdout + p.stderr).splitlines() if "client_id" not in l)
    return p.returncode, cikti


def _md5(yol: Path) -> str:
    h = hashlib.md5()
    with open(yol, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def yukle(yol: Path, uzak: str, md5: str) -> bool:
    """rclone ile yükler, uzak md5'i yerelle karşılaştırır; tutarsa True. En çok 6 deneme, aralarda 120 sn."""
    ad = f"{uzak}/{yol.name}"
    for d in range(1, YUKLEME_DENEME + 1):
        kod, cikti = _rclone("copyto", str(yol), ad, "--retries", "5", "--low-level-retries", "20", "--tpslimit", "2")
        if kod == 0:
            kod, cikti = _rclone("md5sum", ad)
            if kod == 0 and cikti.split()[:1] == [md5]:
                return True
        log(f"yükleme başarısız ({yol.name}, deneme {d}/{YUKLEME_DENEME}): {cikti.strip()[-300:]}")
        if d < YUKLEME_DENEME:
            time.sleep(YUKLEME_BEKLE)
    return False


def parcayi_yukle(cikti: Path, kayit: dict, uzak: str) -> None:
    for alan in ("egitim", "dogrulama"):
        yol = cikti / kayit[alan + "_dosya"]
        if not yol.exists():
            if kayit["uzakta"]:
                continue
            sys.exit(f"HATA: {yol} yok ve uzakta değil; manifest tutarsız")
        if not yukle(yol, uzak, kayit[alan + "_md5"]):
            sys.exit(f"HATA: {yol.name} {YUKLEME_DENEME} denemede yüklenemedi; yerel dosya korundu, hat durduruldu")
        yol.unlink()
    kayit["uzakta"] = True


# --------------------------------------------------------------------------- yardımcılar
def log(*a) -> None:
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def disk_bekle(yol: Path) -> None:
    while shutil.disk_usage(yol).free < BOS_DISK_GB * 2**30:
        log(f"disk dolu (<{BOS_DISK_GB} GB boş), 300 sn bekleniyor")
        time.sleep(300)


def satir_gruplari(fs, dosyalar: list[str], f0: int, rg0: int):
    """(dosya sırası, satır grubu, metinler, urller, okuma sn) üretir; ağ hatasında dosyayı yeniden açıp dener."""
    import pyarrow.parquet as pq
    for fi in range(f0, len(dosyalar)):
        pf, n = None, None
        rg = rg0 if fi == f0 else 0
        while True:
            for deneme in range(5):
                try:
                    if pf is None:
                        pf = pq.ParquetFile(fs.open(dosyalar[fi], block_size=8 * 2**20))
                        n = pf.num_row_groups
                    if rg >= n:
                        break
                    t0 = time.time()
                    tablo = pf.read_row_group(rg, columns=["text", "url"])
                    break
                except Exception as e:
                    log(f"okuma hatası ({dosyalar[fi]} rg {rg}): {e!r}; 30 sn sonra yeniden")
                    pf = None
                    time.sleep(30)
            else:
                sys.exit("HATA: satır grubu 5 denemede okunamadı")
            if rg >= n:
                break
            yield fi, rg, n, tablo.column("text").to_pylist(), tablo.column("url").to_pylist(), time.time() - t0
            rg += 1


def istatistik_yaz(cikti: Path, satirlar: list[dict]) -> None:
    top = lambda a: sum(s[a] for s in satirlar)
    kayip = {k: sum(s["elenen"][k] for s in satirlar) for k in SEBEPLER}
    md = [f"# hat_1b istatistik\n", f"- Parça sayısı: {len(satirlar)}", f"- Eğitim tokeni: {top('egitim_token'):,}",
          f"- Doğrulama tokeni: {top('dogrulama_token'):,}", f"- Tutulan belge: {top('kalan'):,}",
          f"- Elenen belge: " + ", ".join(f"{k} {v:,}" for k, v in kayip.items()),
          f"- Uzakta olan parça: {sum(bool(s['uzakta']) for s in satirlar)} / {len(satirlar)}",
          f"- Kaynak: FineWeb-2 tur_Latn (ODC-By); tokenizer data/tokenizer_v2, uint16, belge sonu EOS"]
    (cikti / "ISTATISTIK.md").write_text("\n".join(md) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- ana akış
def calistir(a) -> None:
    from huggingface_hub import HfFileSystem
    cikti = Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    for y in cikti.glob("*.part"):          # yarım kalan parçayı at
        y.unlink()
    mani = cikti / "manifest.jsonl"
    satirlar = manifest_oku(mani)
    parca, f0, rg0, toplam = devam_konumu(satirlar)
    if not a.deneme:
        for s in satirlar:
            if not s["uzakta"]:
                parcayi_yukle(cikti, s, a.uzak)
                manifest_yaz(mani, satirlar)
    fs = HfFileSystem()
    dosyalar = sorted(fs.glob(f"{HF_DIZIN}/*.parquet"))
    if not dosyalar:
        sys.exit("HATA: FineWeb-2 dosya listesi boş")
    log(f"{len(dosyalar)} dosya; devam: parça {parca}, dosya {f0}, satır grubu {rg0}, toplam {toplam:,} token")
    kume = sizinti_kumesi()
    log(f"sızıntı dizilimi: {len(kume):,}")

    baslangic = time.time()
    islenen = 0                                   # bu oturumda tokenlenen (hız için)
    acik = None                                   # açık parça durumu
    with Pool(a.isci, _isci_baslat, (kume,)) as havuz:
        def kapat_parca() -> None:
            nonlocal acik, parca, toplam
            for f in (acik["fe"], acik["fd"]):
                f.close()
            e, d = acik["yol_e"], acik["yol_d"]
            kayit = {"parca": parca, "bas": acik["bas"], "son": acik["son"], "belge": acik["sayac"]["belge"],
                     "kalan": acik["sayac"]["kalan"], "elenen": {k: acik["sayac"][k] for k in SEBEPLER},
                     "egitim_token": acik["sayac"]["egitim_token"], "dogrulama_token": acik["sayac"]["dogrulama_token"],
                     "egitim_dosya": f"parca_{parca:05d}.bin", "dogrulama_dosya": f"dogrulama_{parca:05d}.bin",
                     "egitim_md5": None, "dogrulama_md5": None, "uzakta": False}
            os.replace(e.with_name(e.name + ".part"), e)
            os.replace(d.with_name(d.name + ".part"), d)
            kayit["egitim_md5"], kayit["dogrulama_md5"] = _md5(e), _md5(d)
            satirlar.append(kayit)
            manifest_yaz(mani, satirlar)
            toplam += kayit["egitim_token"]
            if not a.deneme:
                parcayi_yukle(cikti, kayit, a.uzak)
                manifest_yaz(mani, satirlar)
            log(f"parça {parca} bitti: {kayit['egitim_token']:,} eğitim / {kayit['dogrulama_token']:,} doğrulama token, uzakta={kayit['uzakta']}")
            parca += 1
            acik = None

        def yaz(sonuc, fi, rg) -> None:
            nonlocal acik, islenen
            egt, dgr, sayac = sonuc
            disk_bekle(cikti)
            if acik is None:
                e, d = cikti / f"parca_{parca:05d}.bin", cikti / f"dogrulama_{parca:05d}.bin"
                acik = {"yol_e": e, "yol_d": d, "fe": open(e.with_name(e.name + ".part"), "wb"),
                        "fd": open(d.with_name(d.name + ".part"), "wb"), "bas": [fi, rg],
                        "sayac": {k: 0 for k in sayac}}
            acik["fe"].write(egt)
            acik["fd"].write(dgr)
            acik["son"] = [fi, rg + 1]
            for k, v in sayac.items():
                acik["sayac"][k] += v
            islenen += sayac["egitim_token"] + sayac["dogrulama_token"]
            if acik["sayac"]["egitim_token"] >= a.parca_token:
                kapat_parca()

        bekleyen: list = []                       # (async sonuç, fi, rg, belge sayısı, okuma sn)
        okunan = 0
        for fi, rg, n, metin, url, sn in satir_gruplari(fs, dosyalar, f0, rg0):
            if a.deneme and okunan >= a.deneme:
                break
            if toplam >= a.hedef_token:
                break
            bekleyen.append((havuz.apply_async(isle, ((metin, url),)), fi, rg, len(metin), sn))
            okunan += 1
            while len(bekleyen) > a.isci:         # en çok isci+1 satır grubu bellekte
                _bitir(bekleyen, yaz, baslangic, lambda: islenen)
        while bekleyen:
            _bitir(bekleyen, yaz, baslangic, lambda: islenen)
    if acik is not None:
        kapat_parca()                             # kalan kısım son (kısa) parça olur
    istatistik_yaz(cikti, satirlar)
    log(f"bitti: {len(satirlar)} parça, {toplam:,} eğitim tokeni")


def _bitir(bekleyen, yaz, baslangic, islenen) -> None:
    ar, fi, rg, nb, sn = bekleyen.pop(0)
    sonuc = ar.get()
    yaz(sonuc, fi, rg)
    gecen = time.time() - baslangic
    log(f"dosya {fi} rg {rg} | okuma {sn:.1f}s | belge {nb} → {sonuc[2]['kalan']} | "
        f"token {sonuc[2]['egitim_token'] + sonuc[2]['dogrulama_token']:,} | {islenen() / max(gecen, 1e-9):,.0f} token/sn")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--hedef-token", type=float, default=25e9)
    p.add_argument("--parca-token", type=float, default=250e6)
    p.add_argument("--isci", type=int, default=2)
    p.add_argument("--cikti", default="data/hat_1b")
    p.add_argument("--uzak", default="gdrive:kaan-yedek/veri/hat_1b")
    p.add_argument("--deneme", type=int, default=0, help="yalnız ilk dosyanın ilk N satır grubu; yükleme yok")
    calistir(p.parse_args())


if __name__ == "__main__":
    main()
