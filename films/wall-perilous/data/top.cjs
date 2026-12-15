// The top of collectors.html (replayed offline from the dated snapshot, wallet lines hidden), and the
// same page searched for "perilous". Refuses if anything wallet-like is visible.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const RAW = process.argv[2], OUT = process.argv[3];
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1500 }, deviceScaleFactor: 2 });
  await p.route('**/*', r => {
    const u = new URL(r.request().url());
    if (u.hostname !== 'cents.vision') return r.abort();
    const name = u.pathname.replace(/^\//, '') || 'collectors.html';
    if (name.includes('wallets-names')) return r.fulfill({ status: 200, contentType: 'application/json', body: '{}' });
    const m = name.match(/^pics\/lowres\/(\d+)\.jpg$/);
    if (m) return r.fulfill({ status: 200, contentType: 'image/webp', body: fs.readFileSync('/tmp/sovrn-onchain/cents/' + m[1] + '.webp') });
    const f = path.join(RAW, name);
    if (!name.includes('/') && fs.existsSync(f)) return r.fulfill({ status: 200, body: fs.readFileSync(f), contentType: name.endsWith('.json') ? 'application/json' : 'text/html' });
    return r.fulfill({ status: 404, body: '' });
  });
  await p.goto('https://cents.vision/collectors.html');
  await p.waitForFunction(() => state.collectors.length > 0, null, { timeout: 60000 });
  await p.addStyleTag({ content: '.collector-wallet,.claim-wallet{visibility:hidden!important}' });
  await p.waitForTimeout(3000);
  const leakCheck = async () => {
    const t = await p.evaluate(() => [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
      return r.bottom > 0 && r.top < innerHeight && s.visibility !== 'hidden' && s.display !== 'none' && e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3); })
      .map(e => [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join(' ')).join(' '));
    if (/bc1[a-z0-9]{8,}|\b[13][a-km-zA-HJ-NP-Z1-9]{25,}\b/.test(t)) { console.log('REFUSING: wallet-like text in view'); process.exit(1); }
  };
  await leakCheck();
  await p.screenshot({ path: OUT + '/collectors_top.png' });
  const nav = await p.evaluate(() => [...document.querySelectorAll('a')].filter(a => /collectors/i.test(a.textContent) && a.getBoundingClientRect().top < 400).map(a => { const r = a.getBoundingClientRect(); return [a.textContent.trim(), Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; }));
  console.log('nav links:', JSON.stringify(nav));
  const search = await p.$('input[placeholder="Wallet, CENT # or name"]');
  if (search) {
    await search.fill('perilous'); await search.press('Enter'); await p.waitForTimeout(2500);
    const card = await p.evaluateHandle(() => [...document.querySelectorAll('article,.collector-card,.collector')].find(e => /perilous/.test(e.innerText) && e.getBoundingClientRect().height > 100));
    await card.scrollIntoViewIfNeeded(); await p.waitForTimeout(800);
    await leakCheck();
    await p.screenshot({ path: OUT + '/collectors_search.png' });
    const r = await card.evaluate(e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(Math.round); });
    const sb = await search.evaluate(e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(Math.round); });
    console.log('perilous card box:', r, 'search box:', sb);
  } else console.log('no search box found');
  await b.close();
})();
