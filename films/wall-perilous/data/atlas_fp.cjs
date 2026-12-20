// The Traits Atlas Fingerprint page, live, at 540x960 css (dpr 2, as the Contaminated capture was).
// Prints where the "hesitates" sentence sits so the shot can point at it.
const { chromium } = require('playwright');
const OUT = process.argv[2];
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
  await ctx.route('**/*wallets-names*', r => r.abort());
  const p = await ctx.newPage();
  let ok = false;
  for (const name of ['fingerprints', 'fingerprint']) {
    const r = await p.goto(`https://cents.vision/traits-atlas/${name}.html`, { waitUntil: 'networkidle', timeout: 90000 });
    if (r && r.ok()) { console.log('page', name); ok = true; break; }
  }
  if (!ok) { console.log('no Fingerprint page found'); process.exit(1); }
  await sleep(2000);
  const h = await p.evaluate(() => document.documentElement.scrollHeight);
  for (let y = 0; y < h; y += 600) { await p.evaluate(y => window.scrollTo(0, y), y); await sleep(200); }
  await p.evaluate(() => window.scrollTo(0, 0)); await sleep(1200);
  const hits = await p.evaluate(() => { const out = []; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) { const t = w.currentNode.textContent; if (/hesitat/i.test(t)) { const rg = document.createRange(); rg.selectNodeContents(w.currentNode.parentElement);
      const r = rg.getBoundingClientRect(); out.push([t.trim().slice(0, 160), Math.round(r.x), Math.round(r.y + scrollY), Math.round(r.width), Math.round(r.height)]); } } return out; });
  console.log('height', h, JSON.stringify(hits));
  await p.screenshot({ path: `${OUT}/atlas_fp_top.png`, fullPage: true, clip: { x: 0, y: 0, width: 540, height: 960 } });
  if (hits.length) { const y = Math.max(0, hits[0][2] - 380); console.log('clip y', y);
    await p.screenshot({ path: `${OUT}/atlas_fp_hesitate.png`, fullPage: true, clip: { x: 0, y, width: 540, height: 960 } }); }
  await b.close();
})();
