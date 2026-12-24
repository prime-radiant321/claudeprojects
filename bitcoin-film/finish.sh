#!/bin/bash
# finish.sh FRAMES BUILD MINER : once s1-s7 are rendered, seal them, render the finale from the seals, seal that too, verify
set -e; cd "$(dirname "$0")"; F=$1; B=$2; M=$3; PY=${PY:-python3}
$PY seal.py $F $B --until 93 --miner $M --procs 3
echo STAGE finale; export ATLAS=$B/atlas.png PY
./worker.sh 0 2 2 $F s8 & ./worker.sh 1 2 2 $F s8 & wait
echo STAGE last-seals; $PY seal.py $F $B --miner $M --procs 3
$PY verify.py $B/the-heaviest-memory.mp4 | tail -1; ls -l $B/the-heaviest-memory.mp4; echo STAGE done
