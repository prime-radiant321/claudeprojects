#!/bin/bash
# worker.sh K N THREADS OUT shot... : renders frames K, K+N, K+2N... of each shot; safe to re-run
cd "$(dirname "$0")"; K=$1; N=$2; T=$3; OUT=$4; shift 4
for s in "$@"; do ${PY:-python3} render.py $s --start $K --step $N --threads $T --out $OUT 2>&1 | grep --line-buffered -E "FRAME|Error|Traceback" ; done
echo "WORKER $K DONE"
