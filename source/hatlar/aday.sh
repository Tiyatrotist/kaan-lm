#!/usr/bin/env bash
# Aday modeli yayındakiyle yan yana denemek için:  aday.sh kaan-kucuk-v0.4   |  aday.sh durdur
# Yayın (8751) hiç değişmez; aday arayüzü http://127.0.0.1:8753 adresindedir.
set -euo pipefail
APP=/srv/apps/kaan
case "${1:-}" in
  ""|-h|--help) echo "kullanım: aday.sh <surum-klasörü adı> | durdur   (sürümler: $(ls $APP/releases | grep -v guncel | tr '\n' ' '))"; exit 1;;
  durdur) systemctl --user stop kaan-api-aday; echo "aday durduruldu"; exit 0;;
esac
[ -f "$APP/releases/$1/model.pt" ] || { echo "yok: $APP/releases/$1/model.pt"; exit 1; }
echo "KAAN_MODEL=$APP/releases/$1/model.pt" > "$APP/config/aday.env"
systemctl --user restart kaan-api-aday
until curl -sf -m 2 http://127.0.0.1:8752/v1/model >/dev/null; do sleep 2; done
echo "ADAY HAZIR: $1  ->  http://127.0.0.1:8753  (yayın: http://127.0.0.1:8751)"
