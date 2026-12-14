#!/usr/bin/env python3
"""Kaan sunucu durum ekranı (SSH'de canlı):  kaan-durum      (tek seferlik görüntü: kaan-durum --bir)

Donanım (çekirdekler, sıcaklık, bellek, disk), servisler, Kaan API, dinlenme durumu, ağır işler, yedek ve Kaggle hesapları.
Yalnızca OKUR; hiçbir şeyi değiştirmez. Kaggle bilgisi 10 dakikada bir arka planda yenilenir (her istek ~2 sn sürer).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from collections import deque
from datetime import datetime
from pathlib import Path

from rich import box
from rich.console import Console, Group
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

APP = Path("/srv/apps/kaan")
sys.path.insert(0, str(APP / "source"))
from hatlar.dinlenme import DURUM_YOLU, islemci_sicakligi  # noqa: E402

API = "http://127.0.0.1:8750"
SERVISLER = [("kaan-api", "Kaan API (8750)"), ("kaan-kapi", "Kapı / davet (8754)"), ("kaan-arayuz", "Arayüz nginx (8751)"),
             ("kaan-cloudflared", "Dış bağlantı (tünel)"), ("kaan-api-aday", "Aday API (8752)")]
ZAMANLAYICILAR = [("kaan-dinlenme.timer", "dinlenme denetçisi"), ("kaan-yedek.timer", "yedek"), ("kaan-bekci.timer", "bekçi")]
DURUM_RENK = {"normal": ("green", "NORMAL"), "gece": ("blue", "GECE DİNLENMESİ"), "sicak": ("red", "SICAK — DİNLENİYOR"),
              "yogun": ("yellow", "YOĞUN — AĞIR İŞLER DURDU")}
KAGGLE_ARALIK = 600


def sh(*arg, zaman=5) -> str:
    try:
        return subprocess.run(arg, capture_output=True, text=True, timeout=zaman).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def cubuk(oran: float, genislik: int = 20, esikler=(0.7, 0.9)) -> Text:
    oran = max(0.0, min(1.0, oran))
    dolu = round(oran * genislik)
    renk = "red" if oran >= esikler[1] else "yellow" if oran >= esikler[0] else "green"
    return Text("█" * dolu, style=renk) + Text("░" * (genislik - dolu), style="grey37")


def sure_yaz(sn: float) -> str:
    sn = int(max(0, sn))
    g, s, d = sn // 86400, sn % 86400 // 3600, sn % 3600 // 60
    return f"{g}g {s}s" if g else f"{s}s {d}dk" if s else f"{d}dk"


class Olcer:
    """Art arda okumalar arasındaki farktan oran hesaplayan ölçümler (CPU, kesme, istek sayısı)."""

    def __init__(self):
        self.cpu_once = self._cpu()
        self.kesme_once = (time.time(), self._aer())
        self.istekler: deque[tuple[float, int]] = deque(maxlen=400)

    @staticmethod
    def _cpu() -> dict[str, tuple[int, int]]:
        sonuc = {}
        for s in Path("/proc/stat").read_text().splitlines():
            if s.startswith("cpu"):
                ad, *v = s.split()
                v = list(map(int, v))
                sonuc[ad] = (v[3] + v[4], sum(v))     # (boşta, toplam)
        return sonuc

    def cpu(self) -> dict[str, float]:
        simdi, once = self._cpu(), self.cpu_once
        self.cpu_once = simdi
        return {ad: 1 - (b - once[ad][0]) / max(1, t - once[ad][1]) for ad, (b, t) in simdi.items() if ad in once}

    @staticmethod
    def _aer() -> int:
        for s in Path("/proc/interrupts").read_text().splitlines():
            if "aerdrv" in s:
                return sum(int(x) for x in s.split()[1:] if x.isdigit())
        return 0

    def aer_hizi(self) -> float:
        t, n = time.time(), self._aer()
        t0, n0 = self.kesme_once
        self.kesme_once = (t, n)
        return (n - n0) / max(1e-6, t - t0)

    def sohbet_sayisi(self) -> tuple[int, int]:
        """(günlükteki toplam sohbet isteği, son 10 dakikadaki) — günlükte zaman yok; ekran açıkken izlenir."""
        try:
            with open(APP / "logs/kaan-api.log", "rb") as f:
                toplam = f.read().count(b"POST /v1/sohbet")
        except OSError:
            return 0, 0
        simdi = time.time()
        self.istekler.append((simdi, toplam))
        eski = next(((t, n) for t, n in self.istekler if simdi - t <= 600), (simdi, toplam))
        return toplam, toplam - eski[1]


def bellek() -> dict[str, float]:
    m = {s.split(":")[0]: int(s.split()[1]) for s in Path("/proc/meminfo").read_text().splitlines()}
    return {"ram_top": m["MemTotal"] / 1e6, "ram_kul": (m["MemTotal"] - m["MemAvailable"]) / 1e6,
            "swap_top": m["SwapTotal"] / 1e6, "swap_kul": (m["SwapTotal"] - m["SwapFree"]) / 1e6}


def api_bilgisi() -> dict:
    sonuc = {}
    for yol in ("saglik", "modeller"):
        try:
            with urllib.request.urlopen(f"{API}/v1/{yol}", timeout=2) as y:
                sonuc[yol] = json.loads(y.read())
        except (OSError, ValueError):
            sonuc[yol] = None
    return sonuc


def servis_durumlari() -> dict[str, dict]:
    adlar = [a for a, _ in SERVISLER]
    cikti = sh("systemctl", "--user", "show", *adlar, "-p", "Id,ActiveState,SubState,ActiveEnterTimestampMonotonic,MemoryCurrent")
    sonuc, simdi_mono = {}, time.monotonic()
    for blok in cikti.strip().split("\n\n"):
        d = dict(s.split("=", 1) for s in blok.splitlines() if "=" in s)
        if d.get("Id"):
            bas = int(d.get("ActiveEnterTimestampMonotonic") or 0) / 1e6
            bellek_ = d.get("MemoryCurrent", "")
            sonuc[d["Id"].removesuffix(".service")] = {
                "durum": d.get("ActiveState", "?"), "alt": d.get("SubState", ""),
                "sure": simdi_mono - bas if bas else None,
                "bellek": int(bellek_) / 1e9 if bellek_.isdigit() else None}
    return sonuc


def zamanlayicilar() -> dict[str, float]:
    try:
        liste = json.loads(sh("systemctl", "--user", "list-timers", "--all", "--output=json") or "[]")
    except ValueError:
        return {}
    simdi = time.time()
    return {z["unit"]: (z["next"] / 1e6 - simdi) if z.get("next") else None for z in liste}


def agir_isler() -> list[dict]:
    try:
        return [u for u in json.loads(sh("systemctl", "--user", "list-units", "kaan-agir-*", "--all", "--output=json") or "[]")]
    except ValueError:
        return []


def son_yedek() -> tuple[str, float] | None:
    kok = Path("/srv/backups/daily")
    try:
        son = max((d for d in kok.iterdir() if d.is_dir()), key=lambda d: d.stat().st_mtime)
    except (OSError, ValueError):
        return None
    return son.name, time.time() - son.stat().st_mtime


class Kaggle:
    """4 hesabın kota ve son işleri; arka planda 10 dakikada bir."""

    def __init__(self):
        self.veri: dict[int, dict] = {}
        self.zaman = 0.0
        self.calisiyor = False

    def hesaplar(self) -> list[int]:
        return [1] + [n for n in (2, 3, 4) if Path(f"/srv/secrets/kaan/.env.kaggle{n}").exists()]

    def yenile(self):
        self.calisiyor = True
        for n in self.hesaplar():
            env = {**os.environ, "KAAN_KAGGLE_HESAP": str(n)}
            k = {"kalan": None, "isler": []}
            try:
                kota = subprocess.run([str(APP / "runtime/venv/bin/python"), "-I", str(APP / "source/bulut/kaggle_is.py"),
                                       "--hesap", str(n), "kota"], capture_output=True, text=True, timeout=40)
                bilgi = json.loads(kota.stdout[kota.stdout.find("["):]) if "[" in kota.stdout else []
                gpu = next((b for b in bilgi if b.get("resource") == "GPU"), {})
                k["kalan"] = gpu.get("remaining")
                liste = subprocess.run([str(APP / "source/bulut/kaggle.sh"), "kernels", "list", "--mine", "--sort-by", "dateRun",
                                        "--page-size", "2", "--csv"], capture_output=True, text=True, timeout=40, env=env).stdout
                for satir in liste.strip().splitlines()[1:3]:
                    ref = satir.split(",")[0]
                    durum = subprocess.run([str(APP / "source/bulut/kaggle.sh"), "kernels", "status", ref], capture_output=True,
                                           text=True, timeout=40, env=env).stdout
                    k["isler"].append((ref.split("/")[-1], durum.rsplit("KernelWorkerStatus.", 1)[-1].strip(' ."\n').lower() or "?"))
            except (OSError, subprocess.TimeoutExpired, ValueError):
                pass
            self.veri[n] = k
        self.zaman = time.time()
        self.calisiyor = False

    def gerekirse_yenile(self):
        if not self.calisiyor and time.time() - self.zaman > KAGGLE_ARALIK:
            threading.Thread(target=self.yenile, daemon=True).start()


# ---------------------------------------------------------------- paneller
def baslik(dinlenme: dict) -> Panel:
    renk, ad = DURUM_RENK.get(dinlenme.get("durum", ""), ("grey50", "DENETÇİ YOK"))
    if dinlenme and time.time() - dinlenme.get("zaman", 0) > 300:
        renk, ad = "grey50", "DENETÇİ DURMUŞ"
    acilis = float(Path("/proc/uptime").read_text().split()[0])
    t = Text.assemble(("KAAN SUNUCUSU ", "bold"), (f" {os.uname().nodename} ", "grey70"),
                      (f" {datetime.now():%d.%m.%Y %H:%M:%S} ", "cyan"), (f" açık: {sure_yaz(acilis)} ", "grey70"),
                      ("  ●  ", renk), (ad, f"bold {renk}"))
    if dinlenme.get("neden"):
        t.append(f"  ({dinlenme['neden']})", style="grey70")
    return Panel(t, box=box.HEAVY, style="bold")


def donanim(olcer: Olcer) -> Panel:
    cpu, m, aer = olcer.cpu(), bellek(), olcer.aer_hizi()
    sicak = islemci_sicakligi()
    tb = Table.grid(padding=(0, 1))
    tb.add_column(width=10, no_wrap=True)
    tb.add_column()
    tb.add_column(justify="right")
    for ad in sorted(k for k in cpu if k != "cpu"):
        tb.add_row(f"çekirdek {ad[3:]}", cubuk(cpu[ad]), f"{cpu[ad]:4.0%}")
    if sicak is not None:
        tb.add_row("sıcaklık", cubuk((sicak - 30) / 70, esikler=(0.57, 0.79)), f"{sicak:.0f}°C")
    tb.add_row("RAM", cubuk(m["ram_kul"] / m["ram_top"]), f"{m['ram_kul']:.1f}/{m['ram_top']:.1f} GB")
    if m["swap_top"]:
        tb.add_row("takas", cubuk(m["swap_kul"] / m["swap_top"]), f"{m['swap_kul']:.1f}/{m['swap_top']:.1f} GB")
    d = shutil.disk_usage("/")
    tb.add_row("disk /", cubuk(d.used / d.total, esikler=(0.8, 0.9)), f"{d.free / 1e9:.0f} GB boş")
    yuk = os.getloadavg()
    alt = [Text(f"yük ortalaması: {yuk[0]:.2f}  {yuk[1]:.2f}  {yuk[2]:.2f}  (4 çekirdek)", style="grey70")]
    if aer > 1:
        alt.append(Text(f"⚠ PCIe hata seli: saniyede {aer:,.0f} kesme (Wi-Fi kartı)", style="yellow"))
    return Panel(Group(tb, *alt), title="Donanım", border_style="cyan")


def servisler(sd: dict, zm: dict) -> Panel:
    tb = Table(box=box.SIMPLE, show_header=False, pad_edge=False, expand=True)
    tb.add_column(width=2)
    tb.add_column()
    tb.add_column(justify="right")
    for ad, aciklama in SERVISLER:
        s = sd.get(ad, {})
        etkin = s.get("durum") == "active"
        if ad == "kaan-api-aday" and not etkin:
            tb.add_row(Text("○", style="grey50"), Text(aciklama, style="grey50"), Text("kapalı (normal)", style="grey50"))
            continue
        ek = f"{sure_yaz(s['sure'])}" if etkin and s.get("sure") else s.get("durum", "?")
        if etkin and s.get("bellek"):
            ek += f" · {s['bellek']:.1f} GB"
        tb.add_row(Text("●", style="green" if etkin else "red"), aciklama, ek)
    for ad, aciklama in ZAMANLAYICILAR:
        kalan = zm.get(ad)
        tb.add_row(Text("⏱", style="cyan"), aciklama, f"{sure_yaz(kalan)} sonra" if kalan is not None else "—")
    docker = sh("systemctl", "is-active", "docker").strip()
    tb.add_row(Text("●", style="green" if docker == "active" else "red"), "Docker (n8n, postgres)", docker or "?")
    return Panel(tb, title="Servisler", border_style="cyan")


def kaan_api(api: dict, olcer: Olcer) -> Panel:
    s, m = api.get("saglik"), api.get("modeller")
    if not s:
        return Panel(Text("API'ye ulaşılamıyor", style="bold red"), title="Kaan API", border_style="red")
    toplam, son10 = olcer.sohbet_sayisi()
    satirlar = [Text.assemble(("durum: ", "grey70"), (s["durum"], "green" if s["durum"] == "hazir" else "yellow"),
                              ("   şu an: ", "grey70"), ("cevap üretiyor" if s.get("mesgul") else "boşta",
                                                       "yellow" if s.get("mesgul") else "green"))]
    if s.get("dinleniyor"):
        satirlar.append(Text("sohbet dinlenmede (yeni cevap başlatılmıyor)", style="bold red"))
    if m:
        for x in m["modeller"]:
            satirlar.append(Text.assemble(("★ " if x["varsayilan"] else "  ", "yellow"), (x["surum"], "bold"),
                                          (f"  {x['parametre_sayisi'] / 1e6:.0f}M · sıcaklık {x['onerilen'].get('sicaklik')}", "grey70")))
    satirlar.append(Text(f"sohbet isteği: son 10 dk {son10} · günlükte toplam {toplam}", style="grey70"))
    return Panel(Group(*satirlar), title="Kaan API", border_style="cyan")


def dinlenme_paneli(dn: dict) -> Panel:
    satirlar = []
    if not dn:
        satirlar.append(Text("denetçi bilgisi yok (kaan-dinlenme.timer?)", style="yellow"))
    else:
        renk, ad = DURUM_RENK.get(dn.get("durum"), ("grey50", "?"))
        satirlar.append(Text.assemble(("durum: ", "grey70"), (ad, f"bold {renk}"),
                                      (f"  ({sure_yaz(time.time() - dn.get('degisti', time.time()))}dır)", "grey70")))
        satirlar.append(Text(f"gece dinlenmesi: {dn.get('gece_saatleri', '?') or 'kapalı'} · ağır işler "
                             + ("DONDURULDU" if dn.get("agir_dursun") else "serbest"), style="grey70"))
    isler = agir_isler()
    if isler:
        for u in isler:
            ad = u["unit"].removeprefix("kaan-agir-").removesuffix(".service")
            satirlar.append(Text.assemble(("▶ " if u.get("sub") == "running" else "■ ", "cyan"), ad, (f"  {u.get('sub', '')}", "grey70")))
    else:
        satirlar.append(Text("ağır iş yok", style="grey50"))
    y = son_yedek()
    if y:
        satirlar.append(Text(f"son yedek: {sure_yaz(y[1])} önce", style="red" if y[1] > 8 * 3600 else "grey70"))
    return Panel(Group(*satirlar), title="Dinlenme · ağır işler · yedek", border_style="cyan")


def kaggle_paneli(kg: Kaggle) -> Panel:
    tb = Table(box=box.SIMPLE, expand=True, pad_edge=False)
    tb.add_column("hesap")
    tb.add_column("GPU kalan", justify="right")
    tb.add_column("son işler")
    if not kg.veri:
        return Panel(Text("Kaggle bilgisi alınıyor… (ilk okuma ~1 dk)", style="grey50"), title="Kaggle", border_style="cyan")
    for n in sorted(kg.veri):
        k = kg.veri[n]
        isler = Text()
        for ad, d in k["isler"]:
            renk = {"running": "yellow", "complete": "green", "error": "red", "queued": "cyan"}.get(d, "grey70")
            isler.append(f"{ad} ", style="white").append(f"[{d}]  ", style=renk)
        tb.add_row(f"hesap {n}", k["kalan"] or "?", isler)
    alt = f"{sure_yaz(time.time() - kg.zaman)} önce okundu" + (" · yenileniyor…" if kg.calisiyor else "")
    return Panel(tb, title="Kaggle", subtitle=alt, border_style="cyan")


def ekran(olcer: Olcer, kg: Kaggle) -> Layout:
    try:
        dn = json.loads(DURUM_YOLU.read_text())
    except (OSError, ValueError):
        dn = {}
    kg.gerekirse_yenile()
    duzen = Layout()
    duzen.split_column(Layout(baslik(dn), size=3), Layout(name="ust", size=15), Layout(name="orta", size=9),
                       Layout(kaggle_paneli(kg), name="alt"),
                       Layout(Text("Çıkmak için Ctrl+C · ekran 2 sn'de bir yenilenir · yalnızca okur", style="grey50"), size=1))
    duzen["ust"].split_row(Layout(donanim(olcer)), Layout(servisler(servis_durumlari(), zamanlayicilar())))
    duzen["orta"].split_row(Layout(kaan_api(api_bilgisi(), olcer)), Layout(dinlenme_paneli(dn)))
    return duzen


def main():
    olcer, kg = Olcer(), Kaggle()
    konsol = Console()
    if "--bir" in sys.argv:
        time.sleep(1)
        konsol.print(ekran(olcer, kg), height=42)
        return
    try:
        with Live(ekran(olcer, kg), console=konsol, screen=True, refresh_per_second=2) as canli:
            while True:
                time.sleep(2)
                canli.update(ekran(olcer, kg))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
