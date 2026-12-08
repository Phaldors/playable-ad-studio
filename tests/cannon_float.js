// after shot + settling: force wake sleeping bodies; block with changed position = was in air/unsupported
const fs = require('fs'), D = process.argv[2];
eval(fs.readFileSync(D + '/matter.min.js', 'utf8').replace(/^/, 'var module = {exports:{}}, exports = module.exports;\n') + '\nglobalThis.Matter = module.exports;');
eval(fs.readFileSync(D + '/cannon_smash.logic.js', 'utf8') + '\nglobalThis.CSLogic = CSLogic;');
let shots = 0, bad = 0, worst = 0;
for (let L = 1; L <= 4; L++) { let un = 0; for (let seed = 1; seed <= 60; seed++) { const w = new CSLogic.World(CSLogic.makeLayout({ towers: 2, cols: 3 + seed % 3, rows: 6, stone: 2, bars: 1, jars: 3, layout: L }, CSLogic.rngOf(seed)));
  w.items.forEach(i => Matter.Sleeping.set(i.body, false)); const y0 = w.items.map(i => i.body.position.y); for (let k = 0; k < 180; k++) w.step();
  if (w.items.some((i, n) => !i.gone && (i.body.position.y - y0[n]) / CSLogic.U > 0.4)) un++; w.destroy(); } console.log(`layout ${L}: unstable at start ${un}/60`); }
for (let seed = 1; seed <= 60; seed++) {
  const rnd = CSLogic.rngOf(seed + 99), P = { towers: 2, cols: 3, rows: 6, stone: 2, bars: 1, jars: 3, layout: 0 };
  const w = new CSLogic.World(CSLogic.makeLayout(P, CSLogic.rngOf(seed)));
  for (let s = 0; s < 3; s++) {
    const live = w.items.filter(i => !i.gone && !i.fell); if (!live.length) break;
    const low = live.slice().sort((a, b) => b.body.position.y - a.body.position.y), it = low[Math.floor(rnd() * Math.min(4, low.length))], c = w.center(it);
    w.hit(it.t, c.x, c.y); w.runToRest(600); shots++;
    const probe = new CSLogic.World(w.L, w.snapshot());
    probe.items.forEach(i => { if (!i.gone) Matter.Sleeping.set(i.body, false); });
    const y0 = probe.items.map(i => i.body.position.y);
    for (let k = 0; k < 90; k++) probe.step();
    let m = 0; probe.items.forEach((i, n) => { if (!i.gone && !w.items[n].fell) m = Math.max(m, (i.body.position.y - y0[n]) / CSLogic.U); });
    if (m > 0.4) bad++; worst = Math.max(worst, m); probe.destroy();
  }
  w.destroy();
}
console.log(`shots ${shots}, shots leaving a floating block ${bad}, worst drop ${worst.toFixed(2)} cells`);
