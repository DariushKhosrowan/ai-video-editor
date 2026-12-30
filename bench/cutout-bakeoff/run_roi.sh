cd /workspace/work/perf/bakeoff/scripts
P=/workspace/work/venv-cutout/bin/python
$P run.py bmv2-plate hand-gap-wall-stale 2>&1 | grep -v "INFO\|W:onnx"
$P run.py mp-multiclass hand-gap-wall-stale 2>&1 | grep -v "INFO\|W:onnx"
for m in mp-roi-multiclass mp-roi-square; do $P run.py $m gs-wave gs-talk gs-move hand-gap-wall hand-grey-room real-8135343 2>&1 | grep -v "INFO\|W:onnx"; done
$P metrics.py mp-roi-multiclass mp-roi-square bmv2-plate mp-multiclass
$P timing.py mp-roi-multiclass mp-roi-square > ../out/timing-roi.log 2>&1
echo ROIDONE
