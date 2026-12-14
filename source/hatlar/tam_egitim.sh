#!/usr/bin/env bash
# Kaan-mini tam eğitim hattı (gözetimsiz, kendini toparlayan).
#   veri hazırla (gerekirse) -> ön eğitim (son.pt'den devam) -> ince ayar -> rapor
# Her aşama bitince bir "TAMAM" damgası yazar; servis yeniden başlarsa biten aşamalar atlanır.
# Servis: ~/.config/systemd/user/kaan-egitim.service (Restart=on-failure, açılışta başlar)
# Ortam değişkenleri (sınama için): KAAN_AYAR_ONEGITIM, KAAN_AYAR_SOHBET, KAAN_DAMGA_KLASOR
set -euo pipefail
APP=/srv/apps/kaan                      # kod burada
KOK="${KAAN_KOK:-$APP}"                 # veri/çalışma klasörü (sınamada başka bir kök verilir)
K="$APP/source/kaan.sh"
BILDIR="$APP/source/hatlar/bildir.sh"
ON_AYAR="${KAAN_AYAR_ONEGITIM:-$KOK/config/kaan-mini.yaml}"
SOHBET_AYAR="${KAAN_AYAR_SOHBET:-$KOK/config/kaan-mini-sohbet.yaml}"
export KAAN_AYAR="$ON_AYAR"            # veri-hazirla gibi --ayar verilmeyen komutlar için
DAMGA="${KAAN_DAMGA_KLASOR:-$KOK/workspaces/_hat}"
cd "$KOK"; mkdir -p "$DAMGA"
zaman() { date '+%F %T'; }
hata_bildir() { "$BILDIR" "🛑 Kaan hattı hata verdi (satır $1). Servis kendini yeniden deneyecek; sürekliyse dönünce logs/kaan-egitim-hatti.log'a bakın."; }
trap 'hata_bildir $LINENO' ERR

echo "[$(zaman)] hat başladı"

# 1) Tokenizer: ASLA yeniden eğitilmez (mevcut checkpoint'ler ona bağlı). Yoksa hata ver.
test -f data/tokenizer/tokenizer.model || { echo "tokenizer yok! (data/tokenizer/tokenizer.model)"; exit 2; }

# 2) Veri: ham dosyalardan biri .bin'den yeniyse yeniden hazırla (token sayısı artar, kimlikler aynı kalır)
if [ ! -f "$DAMGA/veri.TAMAM" ]; then
  if [ ! -f data/islenmis/bilgi.json ] || [ -n "$(find data/ham -name '*.jsonl' -newer data/islenmis/bilgi.json | head -1)" ]; then
    echo "[$(zaman)] veri hazırlanıyor"
    "$K" veri-hazirla
    "$BILDIR" "📦 Kaan: veri hazırlandı: $(tr -d '\n ' < data/islenmis/bilgi.json)"
  fi
  touch "$DAMGA/veri.TAMAM"
fi

# 3) Ön eğitim: son.pt varsa kaldığı yerden devam eder; en_fazla_adim'a ulaşınca biter
if [ ! -f "$DAMGA/onegitim.TAMAM" ]; then
  echo "[$(zaman)] ön eğitim"
  "$K" --ayar "$ON_AYAR" egit
  touch "$DAMGA/onegitim.TAMAM"
  [ -n "${KAAN_SINAMA:-}" ] || "$APP/source/hatlar/yedekle.sh" || true
fi

# 4) İnce ayar (baştan; en fazla ~1.5 saat)
if [ ! -f "$DAMGA/inceayar.TAMAM" ]; then
  echo "[$(zaman)] ince ayar"
  "$K" --ayar "$SOHBET_AYAR" ince-ayar --temel "$(python3 - "$ON_AYAR" "$KOK" <<'PY'
import sys,re
s=open(sys.argv[1],encoding='utf-8').read()
ad=re.search(r'deney_adi:\s*(\S+)',s).group(1)
print(f"{sys.argv[2]}/workspaces/{ad}/en_iyi.pt")
PY
)"
  touch "$DAMGA/inceayar.TAMAM"
  [ -n "${KAAN_SINAMA:-}" ] || "$APP/source/hatlar/yedekle.sh" || true
fi

# 5) Rapor: kimlik/tanım/başkent soruları (sonuçları logs/ ve Telegram'a yaz)
if [ ! -f "$DAMGA/rapor.TAMAM" ]; then
  echo "[$(zaman)] rapor"
  [ -n "${KAAN_SINAMA:-}" ] || "$APP/source/hatlar/rapor.sh" || true
  touch "$DAMGA/rapor.TAMAM"
fi
echo "[$(zaman)] hat bitti"
"$BILDIR" "🏁 Kaan hattı tamamlandı. Rapor: logs/kaan-rapor.txt"
