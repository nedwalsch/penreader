import pickle, os, sys, json, numpy as np
ROOT = os.environ.get('BRUSH_DIR', 'BRUSH')   # folder of the unpacked BRUSH dataset
ALLOWED = {('numpy.core.multiarray','_reconstruct'), ('numpy','ndarray'), ('numpy','dtype'),
           ('numpy.core.multiarray','scalar'), ('numpy._core.multiarray','_reconstruct'), ('numpy._core.multiarray','scalar')}
class SafeUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) in ALLOWED:
            import numpy.core.multiarray as m
            return {'_reconstruct': m._reconstruct, 'ndarray': np.ndarray, 'dtype': np.dtype, 'scalar': m.scalar}[name]
        raise pickle.UnpicklingError('forbidden %s.%s' % (module, name))
def safe_load(p):
    with open(p,'rb') as f: return SafeUnpickler(f).load()
words, labels, writers, skipped = [], [], [], 0
wdirs = sorted(os.listdir(ROOT), key=lambda x: int(x) if x.isdigit() else 10**9)
for wi, wd in enumerate(wdirs):
    dp = os.path.join(ROOT, wd)
    if not os.path.isdir(dp): continue
    for fn in sorted(os.listdir(dp)):
        if 'resample' in fn: continue
        try: sentence, drawing, label = safe_load(os.path.join(dp, fn))
        except Exception: skipped += 1; continue
        d = np.asarray(drawing, np.float32); l = np.asarray(label)
        if d.ndim != 2 or d.shape[1] != 3 or l.shape[0] != d.shape[0] or l.shape[1] != len(sentence): skipped += 1; continue
        ci = l.argmax(1); has = l.max(1) > 0
        s = sentence
        # word spans over the sentence string
        i = 0
        while i < len(s):
            if s[i].isalpha():
                j = i
                while j < len(s) and s[j].isalpha(): j += 1
                w = s[i:j].lower()
                if 2 <= len(w) <= 7 and w.isascii():
                    sel = has & (ci >= i) & (ci < j)
                    if sel.sum() >= 5 * len(w):
                        pts = d[sel]
                        words.append(pts); labels.append(w); writers.append(wd)
                i = j
            else: i += 1
    if wi % 40 == 0: print(wd, len(words), flush=True)
print('words', len(words), 'skipped', skipped)
lens = np.array([len(p) for p in words])
print('points per word: median', int(np.median(lens)), 'p95', int(np.percentile(lens,95)))
flat = np.concatenate(words); idx = np.cumsum([0]+[len(p) for p in words])
np.savez_compressed('brush_words.npz', flat=flat, idx=idx, labels=np.array(labels), writers=np.array(writers))
print('saved', os.path.getsize('brush_words.npz')//2**20, 'MB')
