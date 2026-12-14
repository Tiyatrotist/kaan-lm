#!/usr/bin/env bash
# Ağır işi (veri hazırlama, tokenizer, derleme…) sınırlı ve dondurulabilir başlatır:  agir.sh <ad> <komut…>
# kaan-agir.slice içinde çalışır: en fazla 3 çekirdek (1 çekirdek sohbete kalır), en fazla 3 GB bellek + 1 GB takas, düşük öncelik; dinlenme.py gece/sıcak/yoğunlukta
# bu dilimi dondurur ve sonra çözer. Çıktı: logs/agir-<ad>.log.  Durum: systemctl --user status kaan-agir-<ad>
set -euo pipefail
[ $# -ge 2 ] || { echo "kullanım: agir.sh <ad> <komut…>"; exit 1; }
AD=$1; shift
APP=/srv/apps/kaan
KOTA=$(grep -oP '^\s*cpu_kotasi:\s*\K\S+' $APP/config/dinlenme.yaml || echo 300%)
NICE=$(grep -oP '^\s*nice:\s*\K\d+' $APP/config/dinlenme.yaml || echo 15)
systemd-run --user --unit="kaan-agir-$AD" --slice=kaan-agir.slice --collect --same-dir \
  -p CPUQuota="$KOTA" -p Nice="$NICE" -p IOWeight=50 -p MemoryMax=3G -p MemorySwapMax=1G \
  -p StandardOutput="append:$APP/logs/agir-$AD.log" -p StandardError="append:$APP/logs/agir-$AD.log" "$@"
echo "başladı: kaan-agir-$AD  (log: logs/agir-$AD.log)"
