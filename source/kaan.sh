#!/usr/bin/env bash
# Kaan aracını doğru Python ortamıyla çalıştırır. Kullanım: ./source/kaan.sh <komut> [--help]
KOK="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec "$KOK/runtime/venv/bin/python" "$KOK/source/kaan_cli.py" "$@"
