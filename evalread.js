// Re-read saved tracks under different reader settings (no video needed). Usage: node evalread.js '<json settings>' [dir]
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const cfg = JSON.parse(process.argv[2] || '{}'); const dir = process.argv[3] || 'tracks';
(async () => {
  const br = await chromium.launch(); const pg = await br.newPage();
  await pg.goto('file://' + path.resolve(process.env.PAGE || 'penreader.html')); if (cfg.lift) await pg.evaluate((m) => { window.PR_LIFT_X = m; }, JSON.parse(fs.readFileSync(cfg.lift)));
  let ex = 0, t2 = 0, t5 = 0, n = 0; const rows = [];
  for (const f of fs.readdirSync(dir).filter(x => x.endsWith('.json')).sort()) {
    const w = f.replace('.json', ''); const d = JSON.parse(fs.readFileSync(path.join(dir, f)));
    const r = await pg.evaluate(async ({ d, cfg }) => {
      const S = window.PRS; S.fps = d.fps; S.track = d.track.map(p => ({ x: p[0], y: p[1], cc: p[2], t: p[3] })); S.down = Uint8Array.from(d.down); S.eInj = d.energy; window.PR_SEG = cfg.seg || {on:0}; document.getElementById('athr').value = cfg.athr ?? 45; if (cfg.motion) { S.eInj = null; S.energy = null; computeDown(); } else if (cfg.useDown) { S.down = Uint8Array.from(d.down); } else if (cfg.allDown) { S.down = new Uint8Array(d.track.length).fill(1); } else computeDown();
      window.PR_SMOOTH = cfg.smooth ?? 1.0; window.PR_TTA = cfg.tta || [-12, -6, 0, 6, 12];
      let rot = cfg.rot ?? 125;
      if (cfg.auto) rot = autoRot();
      document.getElementById('rot').value = rot;
      let S0 = inkStrokes(); let g; if (cfg.ens) { const dn = S.down; S.down = new Uint8Array(d.track.length).fill(1); const S1 = inkStrokes(); S.down = dn; g = await readMulti([S0, S1]); } else g = await readGru(S0); return { down: Array.from(S.down), best: g.best, second: g.second, top5: g.top5, margin: g.margin, rot, ns: S0.length };
    }, { d, cfg });
    n++; if (r.best === w) ex++; if (r.top5.slice(0, 2).includes(w)) t2++; if (r.top5.includes(w)) t5++;
    if (cfg.dump) fs.writeFileSync('down_js_' + w + '.json', JSON.stringify(r.down)); rows.push(w + ':' + r.best + (cfg.auto ? '@' + Math.round(r.rot) : '') + (cfg.m ? '#' + r.margin.toFixed(2) : ''));
  }
  console.log(JSON.stringify(cfg), '| exact', ex, 'top2', t2, 'top5', t5, 'of', n); console.log(rows.join(' '));
  await br.close();
})();
