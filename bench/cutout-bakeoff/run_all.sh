cd /workspace/work/perf/bakeoff/scripts
P=/workspace/work/venv-cutout/bin/python
C="gs-wave gs-talk gs-move hand-gap-wall hand-grey-room real-8135343"
for m in mp-square mp-land+roi-square mp-multiclass mp-land+roi-multiclass pphumanseg-v1 pphumanseg-v2-192 pphumanseg-v2-320x192 rvm-mnv3 modnet bmv2-plate u2net-human; do
  $P run.py $m $C 2>&1 | grep -v "INFO\|W:onnx"
done
echo ALLDONE
