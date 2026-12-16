const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const init = JSON.parse(fs.readFileSync(process.env.INIT || 'init.json')); const words = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(init);
const mode = process.env.MODE || 'direct';
(async () => {
  const br = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  const out = {};
  for (const w of words) {
    const pg = await br.newPage(); const t0 = Date.now();
    await pg.goto('file://' + path.resolve('penreader.html'));
    await pg.setInputFiles('#vfile', init[w].file);
    await pg.waitForFunction(() => window.PRS.dur > 0, null, { timeout: 30000 });
    await pg.waitForFunction(() => window.PRS.fpsKnown, null, { timeout: 8000 }).catch(() => {}); await pg.waitForTimeout(400);
    await pg.evaluate(({ A, B, direct, init, w_ }) => { const S = window.PRS; S.A = A; S.B = B; document.getElementById('ratio').value = (init[w_].ratio || 15); if (init[w_].nthr) document.getElementById('nthr').value = init[w_].nthr; if (init[w_].noAudio) document.getElementById('useAudio').checked = false; if (init[w_].hide) window.PRS.hide = init[w_].hide; if (init[w_].width) document.getElementById('wSlider').value = init[w_].width;
      document.getElementById('direct').checked = direct; document.getElementById('bTrack').disabled = false; }, { A: init[w].A, B: init[w].B, direct: mode === 'direct', init, w_: w });
    if (init[w].t0) { await pg.evaluate(async (t) => { await seek(t); }, init[w].t0); }
    await pg.evaluate((e) => { if (e.SCALE) window.PR_SCALE = +e.SCALE; if (e.TWO) window.PR_TWO = +e.TWO; }, { SCALE: process.env.SCALE || '', TWO: process.env.TWO || '' });
    await pg.click('#bTrack');
    await pg.waitForFunction(() => /^Done/.test(document.getElementById('status').textContent), null, { timeout: 900000 });
    const r = await pg.evaluate(async (w) => { const S0 = inkStrokes(); const g = await readGru(S0); const tr = window.PRS.track; g.second = g.second + ' rot' + document.getElementById('rot').value;
      return { nstrokes: S0.length, npts: S0.map(s=>s.length), status: document.getElementById('status').textContent, greedy: g.greedy, best: g.best, second: g.second, inLex: LEXICON.includes(w),
               lever: window.PRS.lever, found: tr.filter(p => p.cc > 0.5).length / tr.length, top5: g.top5, margin: g.margin, energy: tr.map(p => window.PRS.energy ? window.PRS.energy[Math.min(window.PRS.energy.length - 1, Math.round(p.t / window.PRS.eDt))] : 0), fps: window.PRS.fps, down: Array.from(window.PRS.down||[]), track: tr.map(p => [+p.x.toFixed(2), +p.y.toFixed(2), p.cc > 0.5 ? 1 : 0, +p.t.toFixed(4), +(p.s||1).toFixed(3), p.pa ? p.pa.map(v => +v.toFixed(2)) : null, p.pb ? p.pb.map(v => +v.toFixed(2)) : null]) }; }, w);
    r.secs = Math.round((Date.now() - t0) / 1000); out[w] = r;
    console.log(w, '->', r.best, '/', r.second, '| greedy', r.greedy, '| found', r.found.toFixed(2), '| inLex', r.inLex, '|', r.secs + 's');
    fs.writeFileSync('res_' + (process.env.TAG || '') + mode + '_' + words.join('_').slice(0, 40) + '.json', JSON.stringify(out));
    await pg.close();
  }
  await br.close();
})();
