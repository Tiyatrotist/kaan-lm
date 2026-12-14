#!/usr/bin/env bash
# Telegram bildirimi gönder (token yoksa sessizce geçer). Kullanım: bildir.sh "mesaj"
exec /srv/apps/kaan/runtime/venv/bin/python -I /srv/apps/kaan/source/cekirdek/bildirim.py "$@" >/dev/null 2>&1 || true
