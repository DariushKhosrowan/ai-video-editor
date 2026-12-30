"""flops.py: GMACs of each ONNX model at the input size the bake-off feeds it (Conv/ConvTranspose/MatMul/Gemm only)."""
import onnx, sys, json
from onnx import shape_inference, numpy_helper
M = "/workspace/work/perf/bakeoff/models"
def macs(path, shapes):
    m = onnx.load(path)
    for i in m.graph.input:
        if i.name in shapes:
            d = i.type.tensor_type.shape.dim
            for k, v in enumerate(shapes[i.name]): d[k].ClearField("dim_param"); d[k].dim_value = v
    m = shape_inference.infer_shapes(m, data_prop=True)
    sh = {}
    for v in list(m.graph.value_info) + list(m.graph.input) + list(m.graph.output):
        sh[v.name] = [d.dim_value for d in v.type.tensor_type.shape.dim]
    for t in m.graph.initializer: sh[t.name] = list(t.dims)
    tot = 0; unk = 0
    for n in m.graph.node:
        if n.op_type in ("Conv", "ConvTranspose"):
            w = sh.get(n.input[1]); o = sh.get(n.output[0]) if n.op_type == "Conv" else sh.get(n.input[0])
            if not w or not o or 0 in o: unk += 1; continue
            g = next((a.i for a in n.attribute if a.name == "group"), 1)
            k = 1
            for x in w[2:]: k *= x
            sp = 1
            for x in o[2:]: sp *= x
            tot += (w[0] * w[1] * k * sp) if n.op_type == "Conv" else (w[0] * w[1] * k * sp)
        elif n.op_type in ("MatMul", "Gemm"):
            a, b = sh.get(n.input[0]), sh.get(n.input[1])
            if not a or not b or 0 in a or 0 in b: unk += 1; continue
            p = 1
            for x in a: p *= x
            tot += p * b[-1]
    return tot / 1e9, unk
if __name__ == "__main__":
    jobs = {"modnet.onnx": {"input": [1, 3, 512, 896]}, "pphumanseg_v1.onnx": {}, "pphumansegv2_lite.onnx": {}, "pphumansegv2_lite_320x192.onnx": {},
            "u2net_human_seg.onnx": {}, "rvm_fp32.onnx": {"src": [1, 3, 720, 1280], "r1i": [1, 16, 144, 256], "r2i": [1, 20, 72, 128], "r3i": [1, 40, 36, 64], "r4i": [1, 64, 18, 32]},
            "bmv2_hd.onnx": {"src": [1, 3, 720, 1280], "bgr": [1, 3, 720, 1280]},
            "portrait_pp_humansegv2_lite_256x144_inference_model_with_softmax.onnx": {"x": [1, 3, 144, 256]}, "ppmattingv2-stdc1-human_512.onnx": {"img": [1, 3, 512, 896]}}
    out = {}
    for f, s in jobs.items():
        try: g, u = macs(f"{M}/{f}", s); out[f] = round(g, 3); print(f, round(g, 3), "GMACs", f"({u} ops unknown shape)" if u else "", flush=True)
        except Exception as e: print(f, "ERR", str(e)[:150])
    json.dump(out, open("/workspace/work/perf/bakeoff/out/gmacs.json", "w"), indent=1)
