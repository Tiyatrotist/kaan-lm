#!/bin/bash
# Laptop ölçüm koşusu: ince ayar + 10 sn'de bir sıcaklık; 90°C'de durdurur.
cd ~/kaan/repo
: > olcum_isi.csv
venv=~/kaan/venv/bin/python
$venv -I source/kaan_cli.py --ayar config/laptop-olcum.yaml ince-ayar --temel workspaces/temel/en_iyi.pt > olcum_log.txt 2>&1 &
P=$!
while kill -0 $P 2>/dev/null; do
  s=$(nvidia-smi --query-gpu=temperature.gpu,power.draw,memory.used,clocks.sm --format=csv,noheader,nounits)
  echo "$(date +%T), $s" >> olcum_isi.csv
  t=${s%%,*}; if [ "$t" -ge 90 ]; then echo "ISI $t C: durduruldu" >> olcum_log.txt; kill $P; fi
  sleep 10
done
wait $P; echo "cikis $?" >> olcum_log.txt
