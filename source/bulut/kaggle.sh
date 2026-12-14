#!/usr/bin/env bash
# Kaggle CLI'yı gizli anahtarları /srv/secrets/kaan/.env'den okuyarak çalıştırır (anahtar komut satırında görünmez).
# KAAN_KAGGLE_HESAP=N (2–4) ise ek hesap (/srv/secrets/kaan/.env.kaggleN) kullanılır.
set -a; . /srv/secrets/kaan/.env
H="${KAAN_KAGGLE_HESAP:-1}"; if [ "$H" != "1" ]; then . "/srv/secrets/kaan/.env.kaggle$H"; fi
set +a
export HOME=${HOME:-/home/tserver}
if [ "${1:-}" = "--py" ]; then shift; exec /srv/apps/kaan/runtime/venv/bin/python -I "$@"; fi   # anahtarlarla Python betiği (ör. cikti_indir.py)
exec /srv/apps/kaan/runtime/venv/bin/kaggle "$@"
