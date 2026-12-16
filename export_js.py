import sys, json, base64, numpy as np, torch
sd = torch.load(sys.argv[1], map_location='cpu'); out = {}
for k, v in sd.items():
    a = v.numpy().astype(np.float32); sc = float(np.abs(a).max() / 127) or 1e-8
    q = np.clip(np.round(a / sc), -127, 127).astype(np.int8)
    out[k] = {'shape': list(a.shape), 'scale': sc, 'b64': base64.b64encode(q.tobytes()).decode()}
open(sys.argv[2], 'w').write('window.PENREADER_WEIGHTS=' + json.dumps(out) + ';')
print('wrote', sys.argv[2], len(out), 'tensors')
