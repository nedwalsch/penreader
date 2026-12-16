import os, sys, time, math, numpy as np, torch, torch.nn as nn
torch.set_num_threads(2); torch.manual_seed(0); np.random.seed(0)
Z = np.load('brush_words.npz', allow_pickle=False)
flat, idx, labels, writers = Z['flat'], Z['idx'], Z['labels'], Z['writers']
N = len(labels); AB = 'abcdefghijklmnopqrstuvwxyz'; C2I = {c: i + 1 for i, c in enumerate(AB)}
T_MAX = 160
def word_pts(i): return flat[idx[i]:idx[i+1]]
def to_seq(pts, aug=False):
    """pts: (n,3) x,y,eos -> (T,4) features: dx, dy, pen_down, new_stroke."""
    strokes = []; cur = []
    for p in pts:
        cur.append(p[:2])
        if p[2] > 0.5: strokes.append(np.array(cur)); cur = []
    if cur: strokes.append(np.array(cur))
    if aug and len(strokes) > 1 and np.random.rand() < 0.3:          # simulate a missed pen lift
        k = np.random.randint(len(strokes) - 1)
        strokes[k:k+2] = [np.vstack(strokes[k:k+2])]
    A = np.vstack(strokes)
    mn, mx = A.min(0), A.max(0); h = max(mx[1] - mn[1], 1e-3)
    out = []
    for si, s in enumerate(strokes):
        s = (s - [(mn[0]+mx[0])/2, (mn[1]+mx[1])/2]) / h
        if aug:
            th = np.radians(np.random.uniform(-8, 8)); sh = np.random.uniform(-0.15, 0.15)
            M = np.array([[np.cos(th), -np.sin(th)], [np.sin(th)+sh, np.cos(th)]])
            s = s @ M.T * np.random.uniform(0.85, 1.18)
        d = np.diff(s, axis=0); L = np.hypot(d[:,0], d[:,1]).sum()
        n = max(3, min(int(L / 0.035) + 1, 60))
        t = np.linspace(0, 1, len(s)); ti = np.linspace(0, 1, n)
        rs = np.stack([np.interp(ti, t, s[:,0]), np.interp(ti, t, s[:,1])], 1)
        if aug: rs += np.random.normal(0, 0.012, rs.shape)
        f = np.zeros((n, 4), np.float32)
        f[1:, 0:2] = np.diff(rs, axis=0) * 8; f[:, 2] = 1; f[0, 3] = 1
        out.append(f)
    S = np.vstack(out)[:T_MAX]
    return S
class Net(nn.Module):
    def __init__(s):
        super().__init__()
        s.inp = nn.Sequential(nn.Linear(4, 64), nn.ReLU(), nn.Linear(64, 64), nn.ReLU())
        s.rnn = nn.GRU(64, 96, 2, bidirectional=True, batch_first=True, dropout=0.15)
        s.out = nn.Linear(192, 27)
    def forward(s, x, lens):
        h = s.inp(x)
        p = nn.utils.rnn.pack_padded_sequence(h, lens, batch_first=True, enforce_sorted=False)
        o, _ = s.rnn(p); o, _ = nn.utils.rnn.pad_packed_sequence(o, batch_first=True)
        return s.out(o)
def batch(ids, aug):
    seqs = [to_seq(word_pts(i), aug) for i in ids]
    lens = [len(s) for s in seqs]; T = max(lens)
    x = np.zeros((len(ids), T, 4), np.float32)
    for k, s in enumerate(seqs): x[k, :len(s)] = s
    ys = [[C2I[c] for c in labels[i]] for i in ids]
    yl = [len(y) for y in ys]; yc = np.concatenate(ys)
    return (torch.from_numpy(x), torch.tensor(lens), torch.tensor(yc, dtype=torch.long), torch.tensor(yl))
val_w = set(np.unique(writers)[-12:])
tr_ids = np.array([i for i in range(N) if writers[i] not in val_w and idx[i+1]-idx[i] < 1200])
va_ids = np.array([i for i in range(N) if writers[i] in val_w and idx[i+1]-idx[i] < 1200])[:1500]
print('train', len(tr_ids), 'val', len(va_ids))
net = Net(); opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-5)
ctc = nn.CTCLoss(zero_infinity=True)
EP = int(sys.argv[1]) if len(sys.argv) > 1 else 12
sched = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=EP * (len(tr_ids)//96 + 1))
def decode(lp, lens):
    out = []
    for k in range(lp.shape[0]):
        ids = lp[k, :lens[k]].argmax(-1).tolist(); prev = 0; s = ''
        for t in ids:
            if t != prev and t != 0: s += AB[t-1]
            prev = t
        out.append(s)
    return out
best = 9e9
for ep in range(EP):
    net.train(); perm = np.random.permutation(tr_ids); tl = 0; nb = 0; t0 = time.time()
    for b in range(0, len(perm), 96):
        x, lens, yc, yl = batch(perm[b:b+96], True)
        lp = net(x, lens).log_softmax(-1)
        loss = ctc(lp.transpose(0, 1), yc, lens, yl)
        opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(net.parameters(), 5); opt.step(); sched.step()
        tl += float(loss); nb += 1
    net.eval(); corr = 0; cer_n = 0; cer_d = 0
    with torch.no_grad():
        for b in range(0, len(va_ids), 256):
            x, lens, yc, yl = batch(va_ids[b:b+256], False)
            lp = net(x, lens).log_softmax(-1); hyp = decode(lp, lens)
            ys = []; o = 0
            for L in yl.tolist(): ys.append(''.join(AB[t-1] for t in yc[o:o+L].tolist())); o += L
            for h, y in zip(hyp, ys):
                corr += (h == y)
                m = np.zeros((len(h)+1, len(y)+1), int); m[:,0] = range(len(h)+1); m[0,:] = range(len(y)+1)
                for a in range(1, len(h)+1):
                    for c in range(1, len(y)+1): m[a,c] = min(m[a-1,c]+1, m[a,c-1]+1, m[a-1,c-1] + (h[a-1]!=y[c-1]))
                cer_n += m[len(h), len(y)]; cer_d += len(y)
    print('ep %d loss %.3f val exact %.1f%% cer %.1f%% (%.0fs)' % (ep, tl/nb, 100*corr/len(va_ids), 100*cer_n/cer_d, time.time()-t0), flush=True)
    if tl/nb < best: best = tl/nb; torch.save(net.state_dict(), 'ctc_net.pt')
torch.save(net.state_dict(), 'ctc_net_last.pt'); print('done')
