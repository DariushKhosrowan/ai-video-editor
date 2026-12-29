#!/bin/bash
# var.sh name b|h key=json...
cd /workspace/work/podcast-voice-v3; P=/workspace/work/voice-venv/bin/python
n=$1; t=$2; shift 2
if [ $t = h ]; then S=src/hard20.wav; C=src/clean20_48k.wav; else S=/workspace/work/podcast-voice-v2/src/raw20.wav; C=/workspace/work/podcast-voice-v2/src/clean20.wav; fi
$P src/abl2.py $S out/$n-$t.wav "$@" > out/$n-$t.log 2>&1
m=$($P src/metrics3.py $C out/$n-$t.wav 2>/dev/null)
f=$(python3 -c "import json;a=json.load(open('out/$n-$t.wav.report.json'))['after'];print(a['noise_floor'],a['snr'],a['lufs'],a['true_peak'])")
echo "$n-$t floor/snr/lufs/tp: $f | $m" | tee -a out/var.jsonl
