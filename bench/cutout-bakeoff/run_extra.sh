cd /workspace/work/perf/bakeoff/scripts
while ! grep -q ALLDONE ../../bakeoff-run.log; do sleep 10; done
P=/workspace/work/venv-cutout/bin/python
C="gs-wave gs-talk gs-move hand-gap-wall hand-grey-room real-8135343"
for m in pphumanseg-v2-portrait-256x144 ppmatting-v2-human; do $P run.py $m $C 2>&1 | grep -v "INFO\|W:onnx"; done
echo EXTRADONE
for m in mp-landscape-lag1 mp-land+roi-multiclass-lag1; do $P run.py $m gs-wave gs-move 2>&1 | grep -v "INFO\|W:onnx"; done
echo LAGDONE
