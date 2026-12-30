"""Paddle's adaptive average pools export to ONNX AveragePool with zero strides when the input size is dynamic.
Fix: with the input fixed, measure each pool's input size and write the exact kernel/stride (uniform windows)."""
import sys, onnx, numpy as np, onnxruntime as ort
from onnx import helper
src, dst, shape = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(",")]
m = onnx.load(src)
inp = m.graph.input[0]
for k, v in enumerate(shape): d = inp.type.tensor_type.shape.dim[k]; d.ClearField("dim_param"); d.dim_value = v
bad = [n for n in m.graph.node if n.op_type == "AveragePool" and any(a.name == "strides" and 0 in a.ints for a in n.attribute)]
print("bad pools", [(n.name, [(a.name, list(a.ints)) for a in n.attribute]) for n in bad])
# probe: a copy where the bad pools are Identity and their inputs are outputs; the out size bins come from the attrs? (Paddle bins = output size)
probe = onnx.ModelProto(); probe.CopyFrom(m)
for n in probe.graph.node:
    if n.op_type == "AveragePool" and any(a.name == "strides" and 0 in a.ints for a in n.attribute):
        n.op_type = "Identity"; del n.attribute[:]
for n in bad: probe.graph.output.append(helper.make_tensor_value_info(n.input[0], onnx.TensorProto.FLOAT, None))
s = ort.InferenceSession(probe.SerializeToString(), providers=["CPUExecutionProvider"])
outs = s.run([n.input[0] for n in bad], {inp.name: np.zeros(shape, np.float32)})
for n, o in zip(bad, outs):
    H, W = o.shape[2:]
    ks = [a for a in n.attribute if a.name == "kernel_shape"][0].ints
    # Paddle writes kernel = input//bins with stride 0 when unknown; bins recovered from the next Resize? use attr hint
    print(n.name, "input", H, W, "attrs", [(a.name, list(a.ints)) for a in n.attribute])
bins = [int(b) for b in sys.argv[4].split(",")]   # the output bins of each bad pool, in graph order (PP-HumanSegV2 SPPM: 2, 4)
for n, o, b in zip(bad, outs, bins):
    H, W = o.shape[2:]
    sh, sw = H // b, W // b; kh, kw = H - (b - 1) * sh, W - (b - 1) * sw
    for a in n.attribute:
        if a.name == "kernel_shape": a.ints[:] = [kh, kw]
        if a.name == "strides": a.ints[:] = [sh, sw]
    print(n.name, (H, W), "->", b, "kernel", (kh, kw), "stride", (sh, sw))
onnx.save(m, dst); print("saved", dst)
