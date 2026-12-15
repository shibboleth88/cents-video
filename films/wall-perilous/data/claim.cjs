// Screenshots for the claim passage: the claim dialog (collectors.html replayed offline from the dated snapshot,
// wallet lines hidden) and the cents.gallery footer with its Discord link (live). No wallet address is captured.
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
    const f = path.join(RAW, name);
    if (!name.includes('/') && fs.existsSync(f)) return r.fulfill({ status: 200, body: fs.readFileSync(f), contentType: name.endsWith('.json') ? 'application/json' : 'text/html' });
    return r.fulfill({ status: 404, body: '' });
  });
  await p.goto('https://cents.vision/collectors.html');
  await p.waitForFunction(() => state.collectors.length > 0, null, { timeout: 60000 });
  await p.addStyleTag({ content: '.collector-wallet,.claim-wallet{visibility:hidden!important}' });
  await p.waitForTimeout(1500);
  // The card's own button opens the dialog; pick perilous's card ("Update name" on a claimed Wall).
  const btns = await p.$$('[data-claim-wallet]');
  let opened = false;
  for (const bt of btns) {
    const card = await bt.evaluateHandle(e => e.closest('article,.collector,.collector-card,li,div'));
    const txt = await card.evaluate(e => e.innerText);
    if (/perilous/.test(txt)) { await bt.click(); opened = true; break; }
  }
  if (!opened) { console.log('perilous card not on first page; opening the first card instead'); await btns[0].click(); }
  await p.waitForTimeout(800);
  // Empty every field: the dialog pre-fills the claimed name and the message, which carries the full wallet address.
  await p.evaluate(() => { for (const id of ['claim-name', 'claim-cent', 'claim-message']) { const e = document.getElementById(id); if (e) e.value = ''; } });
  const dlg = await p.$('#claim-dialog');
  const vals = await dlg.evaluate(d => [...d.querySelectorAll('input,textarea')].map(e => e.value).join(' '));
  if (/bc1|[13][a-km-zA-HJ-NP-Z1-9]{25,}/.test(vals) || vals.trim()) { console.log('REFUSING: a field still holds text'); process.exit(1); }
  const leak = await dlg.evaluate(d => /bc1|[13][a-km-zA-HJ-NP-Z1-9]{25,}/.test(d.innerText + ' ' + [...d.querySelectorAll('input,textarea')].map(e => e.value).join(' ')));
  if (leak) { console.log('REFUSING: a wallet-like string is visible in the dialog'); process.exit(1); }
  await dlg.screenshot({ path: OUT + '/claim_dialog.png' });
  console.log('dialog captured');
  // cents.gallery footer, live.
  const q = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 2 });
  await q.goto('https://cents.gallery/', { waitUntil: 'networkidle', timeout: 60000 });
  const foot = await q.$('footer.cg-foot');
  await foot.scrollIntoViewIfNeeded(); await q.waitForTimeout(800);
  await foot.screenshot({ path: OUT + '/gallery_footer.png' });
  await q.screenshot({ path: OUT + '/gallery_footer_view.png' });
  const box = await q.$eval('footer.cg-foot a[href*="discord"]', e => { const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; });
  console.log('discord link box (viewport css px):', box.map(Math.round));
  await b.close();
})();
