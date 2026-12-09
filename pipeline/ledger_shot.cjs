#!/usr/bin/env node
/*
 * Post-ready captures of the cents.vision Sales Ledger (https://cents.vision/sales.html).
 *
 *   node pipeline/ledger_shot.cjs --latest 5                      the five most recent sales (Recent Sales tab)
 *   node pipeline/ledger_shot.cjs --cent 1234                     every sale of one Cent
 *   node pipeline/ledger_shot.cjs --cent 1234,5678                several Cents
 *   node pipeline/ledger_shot.cjs --from 2026-11-01 --to 2026-11-30   sales in a date range (UTC, inclusive)
 *   node pipeline/ledger_shot.cjs --view top --max 10             the ten highest sales (All-Time Highs tab)
 *   node pipeline/ledger_shot.cjs --self-test --cent 1234         controls: every check must go red once
 *
 * Options
 *   --size 1350|1920|both     output frames, 1080 px wide (default both)
 *   --layout card|page|both   card  = one sale card per image, centred on the ledger's white
 *                             page = the ledger page itself, filtered, scrolled so the whole
 *                             first card fits (1080x1920 only unless --size 1350 is given)
 *                             (default card)
 *   --layout story            Instagram story frames, ranked by price (user 2026-12-09: "mostly small
 *                             ones, but higher ones larger at all the same larger size"). The page's
 *                             own heading on top; the day's highest sales as large cards, 2 to a row;
 *                             the rest small, 3 to a row, highest first. One size per tier for the
 *                             whole run. A frame holds the large row plus two small rows (8 sales), or
 *                             three small rows (9); sales are spread so frames hold similar counts.
 *                             Cards are captured at a 250 px phone width, the narrowest at which the
 *                             ledger's card still sets cleanly (at 220 px the Cent number runs into
 *                             the price, measured 2026-12-09), so text is as large as the card allows.
 *   --large N                 how many of the highest sales are large (default 2; 0 = all small).
 *                             A sale tied with the Nth highest price is large too: equal prices are
 *                             never shown at different sizes.
 *   --per-frame N             the earlier even story layout instead: N cards per frame, 1-4, all one
 *                             size, 2 columns, captured at 300 px; 17 sales make 4, 4, 3, 3, 3
 *   --sort date-desc|date-asc|price-desc|price-asc|usd-desc|cent-asc   (default: the tab's own sort)
 *   --max N                   most sales to capture (default 20, Instagram's carousel limit)
 *   --heading tall|always|never   the page's own "CENTS Sales Ledger" heading above the card
 *                             (default tall: 1080x1920 only)
 *   --wallets                 keep buyer/seller wallets (default: hidden, and the output is scanned)
 *   --links                   keep the Inscription/Transaction links (default: hidden, dead in an image)
 *   --lowres                  keep the site's 350 px card image (default: swap in the same picture
 *                             at 1050 px from /pics/frontswebp/, see note below)
 *   --out DIR                 output folder (default /mnt/project-files/ledger-shots/<slug>/ when
 *                             that mount exists, else ./ledger-shots/<slug>/)
 *
 * What is and is not changed on the page. The ledger is loaded live and filtered with its own
 * code: a single Cent is typed into its "CENT #" box; a date range or several Cents wrap the
 * page's own filterRows() so the tab, sort and dedupe logic stay the site's. What is altered
 * for an image: the page scrolls as a document rather than inside <body> (nothing visible);
 * the fixed footer menu is hidden; wallets and links are hidden unless asked for; the card picture is swapped for the hi-res copy of the same image
 * (/pics/frontswebp/<n>.webp, 1050 px, measured 2026-12-07 on #1234: mean abs difference 1.7/255
 * against the 350 px lowres after downscaling, against 12.3 for a 10 px shifted control, so the
 * same framing). Dates render in UTC (timezoneId), so the short date and the "... UTC" line agree.
 *
 * Checks run on every image written (all must pass or the run exits non-zero):
 *   wallet scan   no visible [data-wallet] element and no address-shaped text in the card
 *                 (skipped with --wallets)
 *   card intact   the raw card capture shows its border on all four sides (nothing cut off);
 *                 for the page shot, the first card's border on all four sides inside the frame
 *   size          exactly 1080 x 1350 or 1080 x 1920
 *   not blank     at least 2% of pixels differ from white
 *   not clipped   (card layout) no non-white pixel within 8 px of the frame edge
 *   ranked story  every captured sale in exactly one frame; every large sale priced above every
 *                 small one; every card's box inside the frame (a card pushed wholly off the
 *                 bottom leaves no ink at the edge, so the edge check alone cannot see it)
 * --self-test builds the variant that should break each check and asserts it goes red.
 *
 * The ledger's data changes as sales arrive; manifest.json records the capture time and every
 * captured sale (Cent, date, BTC, USD, source, txid) so a post caption can be checked against it.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const LEDGER = 'https://cents.vision/sales.html';
const HIRES = n => `https://cents.vision/pics/frontswebp/${n}.webp`;
const CARD_VIEWPORT = 430;      // CSS px: the ledger's one-column phone layout
const STORY_VIEWPORT = 300;     // CSS px for story cards: narrower card, same text size, so text is larger relative to the card
const RANKED_VIEWPORT = 250;    // CSS px for ranked story cards: the narrowest clean card (220 px overlaps name and price)
const CARD_DPR = 3;             // card captured at 3x, then scaled down into the frame
const MARGIN = 60;              // px of white around the card in the frame
const EDGE = 8;                 // "not clipped": no ink this close to the frame edge
const MIN_INK = 0.02;           // "not blank": share of non-white pixels
const ADDRESS_RE = /\b(?:bc1[02-9ac-hj-np-z]{8,}|[13][1-9A-HJ-NP-Za-km-z]{25,34}|(?:bc1|[13])[0-9A-Za-z]{2,6}(?:\.\.\.|…)[0-9A-Za-z]{4,8})\b/;

function parseArgs(argv) {
  const a = { size: 'both', layout: 'card', max: 20, heading: 'tall', wallets: false, links: false,
              lowres: false, selfTest: false, view: 'recent', sort: null, cents: [], from: null, to: null, out: null, latest: null, perFrame: 4, perFrameGiven: false, large: 2 };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    const v = () => { const x = argv[++i]; if (x === undefined) die(`${k} needs a value`); return x; };
    if (k === '--cent' || k === '--cents') a.cents.push(...v().split(',').map(s => s.trim().replace(/^#/, '')).filter(Boolean));
    else if (k === '--latest') { a.latest = Number(v()); a.max = a.latest; }
    else if (k === '--from') a.from = v();
    else if (k === '--to') a.to = v();
    else if (k === '--view') a.view = v();
    else if (k === '--sort') a.sort = v();
    else if (k === '--size') a.size = v();
    else if (k === '--layout') a.layout = v();
    else if (k === '--max') a.max = Number(v());
    else if (k === '--heading') a.heading = v();
    else if (k === '--per-frame') { a.perFrame = Number(v()); a.perFrameGiven = true; }
    else if (k === '--large') a.large = Number(v());
    else if (k === '--out') a.out = v();
    else if (k === '--wallets') a.wallets = true;
    else if (k === '--links') a.links = true;
    else if (k === '--lowres') a.lowres = true;
    else if (k === '--self-test') a.selfTest = true;
    else if (k === '-h' || k === '--help') { console.log(fs.readFileSync(__filename, 'utf8').split('*/')[0]); process.exit(0); }
    else die(`unknown option ${k}`);
  }
  for (const c of a.cents) if (!/^\d+$/.test(c) || +c < 1 || +c > 10000) die(`not a Cent number: ${c}`);
  for (const d of [a.from, a.to]) if (d && !/^\d{4}-\d{2}-\d{2}$/.test(d)) die(`dates are YYYY-MM-DD: ${d}`);
  if (!['recent', 'top'].includes(a.view)) die('--view is recent or top');
  if (a.sort && !['date-desc', 'date-asc', 'price-desc', 'price-asc', 'usd-desc', 'cent-asc'].includes(a.sort)) die(`unknown --sort ${a.sort}`);
  if (!['1350', '1920', 'both'].includes(a.size)) die('--size is 1350, 1920 or both');
  if (!['card', 'page', 'both', 'story'].includes(a.layout)) die('--layout is card, page, both or story');
  if (!(Number.isInteger(a.perFrame) && a.perFrame >= 1 && a.perFrame <= 4)) die('--per-frame is 1 to 4');
  if (!(Number.isInteger(a.large) && a.large >= 0)) die('--large needs a whole number, 0 or more');
  if (a.perFrameGiven && process.argv.includes('--large')) die('--large is for the ranked story layout; --per-frame is the even one');
  if (!['tall', 'always', 'never'].includes(a.heading)) die('--heading is tall, always or never');
  if (!(a.max >= 1)) die('--max must be at least 1');
  if (a.latest !== null) {
    if (!(Number.isInteger(a.latest) && a.latest >= 1)) die('--latest needs a whole number');
    if (a.view !== 'recent' || (a.sort && a.sort !== 'date-desc')) die('--latest is the Recent Sales tab, newest first');
  }
  if (!a.cents.length && !a.from && !a.to && a.view !== 'top' && a.latest === null) die('give --latest N, --cent, --from/--to, or --view top');
  return a;
}
function die(msg) { console.error(`ledger_shot: ${msg}`); process.exit(2); }

function slugFor(a) {
  const parts = [];
  if (a.latest !== null) parts.push(`latest-${a.latest}`);
  if (a.view === 'top') parts.push('top');
  if (a.cents.length) parts.push('cent-' + a.cents.join('-'));
  if (a.from || a.to) parts.push(`${a.from || 'start'}_${a.to || 'now'}`);
  if (a.sort) parts.push(a.sort);
  if (a.layout === 'story') parts.push(a.perFrameGiven ? 'story' : 'story-ranked');
  return parts.join('_');
}

const heights = a => (a.size === 'both' ? [1350, 1920] : [Number(a.size)]);

// ---------- the ledger page ----------

async function openLedger(browser, a, viewport, dpr) {
  const ctx = await browser.newContext({ viewport, deviceScaleFactor: dpr, timezoneId: 'UTC', locale: 'en-US' });
  await ctx.route('**/*wallets-names*', r => r.abort());   // as in every earlier cents.vision capture
  const page = await ctx.newPage();
  // The ledger fetches ~5 MB of JSON; once (2026-12-07) its rows never arrived on a second load in
  // the same run. One reload, then give up loudly: an empty ledger must not read as "no sales".
  const loaded = () => page.waitForFunction(() => typeof state !== 'undefined' && Array.isArray(state.rows) && state.rows.length > 0,
    null, { timeout: 90000 });
  await page.goto(LEDGER, { waitUntil: 'networkidle', timeout: 120000 });
  try { await loaded(); } catch (e) {
    console.error('ledger_shot: sales data did not load, reloading once');
    await page.reload({ waitUntil: 'networkidle', timeout: 120000 }); await loaded();
  }
  const total = await page.evaluate(({ view, sort, cents, from, to }) => {
    if (view === 'top') document.querySelector('.tabs button[data-view="top"]').click();
    if (sort && sort !== 'date-asc') {
      const s = document.getElementById('sort-select'); s.value = sort; s.dispatchEvent(new Event('change'));
    }
    const fromMs = from ? Date.parse(from + 'T00:00:00Z') : -Infinity;
    const toMs = to ? Date.parse(to + 'T00:00:00Z') + 86400000 : Infinity;   // inclusive end day
    const many = cents.length > 1;
    const site = window.filterRows;
    window.filterRows = rows => {
      let out = site(rows);
      if (many) out = out.filter(r => cents.includes(String(r.cent)));
      if (from || to) out = out.filter(r => r.dateMs && r.dateMs >= fromMs && r.dateMs < toMs);
      return out;
    };
    const siteSort = window.sortRows;
    if (sort === 'date-asc') window.sortRows = rows => siteSort(rows).slice().sort((x, y) => x.dateMs - y.dateMs);
    state.visible = 100000;
    if (cents.length === 1) {
      const box = document.getElementById('cent-filter');
      box.value = cents[0]; box.dispatchEvent(new Event('input'));   // the site's own handler
      state.visible = 100000;
    }
    render();
    return state.rendered.length;
  }, a);
  await page.addStyleTag({ content: [
    // The ledger scrolls inside <body> (html/body height 100%, overflow auto). Element
    // screenshots of a card below the fold then lose its bottom edge (seen 2026-12-07:
    // #3554's bottom border missing). Let the document scroll instead; nothing visible changes.
    'html, body { height: auto !important; overflow: visible !important; }',
    'footer, #footer-placeholder { display: none !important; }',
    a.wallets ? '' : '.sale-facts span:has(.wallet-link), .wallet-link, [data-wallet] { display: none !important; }',
    a.links ? '' : '.sale-links { display: none !important; }',
  ].join('\n') });
  return { ctx, page, total };
}

async function rowsOf(page, max, wallets) {
  return page.evaluate(({ max, wallets }) => state.rendered.slice(0, max).map(r => ({
    cent: r.cent, date: r.date, sats: r.sats, btc: r.btc, usd: r.usd || null,
    sources: r.sources, saleType: r.saleType || null, rank: r.rank, txid: r.txid || null,
    inscriptionId: r.inscriptionId, uniqueId: r.uniqueId || null,
    ...(wallets ? { buyer: r.buyerAddress || null, seller: r.sellerAddress || null } : {}),
  })), { max, wallets });
}

// Visible wallet elements and address-shaped text inside one element.
async function walletScan(handle) {
  return handle.evaluate((el, reSrc) => {
    const re = new RegExp(reSrc, 'g');
    const vis = n => n.checkVisibility ? n.checkVisibility() : !!(n.offsetWidth || n.offsetHeight);
    const elements = [...el.querySelectorAll('[data-wallet], .wallet-link')].filter(vis).length;
    const text = (el.innerText || '').match(re) || [];
    return { elements, text, hits: elements + text.length };
  }, ADDRESS_RE.source);
}

async function useHires(card, cent) {
  await card.evaluate(async (el, src) => {
    const img = el.querySelector('img'); if (!img) return;
    img.loading = 'eager'; img.src = src;
    await img.decode().catch(() => {});
  }, HIRES(cent));
}

async function waitImage(card) {
  await card.evaluate(el => new Promise(res => {
    const img = el.querySelector('img');
    if (!img) return res();
    img.loading = 'eager';
    if (img.complete && img.naturalWidth) return res();
    img.addEventListener('load', res, { once: true }); img.addEventListener('error', res, { once: true });
    setTimeout(res, 15000);
  }));
  const ok = await card.evaluate(el => { const i = el.querySelector('img'); return !i || (i.complete && i.naturalWidth > 0); });
  if (!ok) throw new Error('card image did not load');
}

// Capture one card from the document, not via elementHandle.screenshot(): on this page the
// element shot came back with the card's bottom 1-2 CSS px missing (2026-12-07, #3554, also after
// un-nesting the body scroller), while a full-page clip of the same box keeps it. The clip is
// widened to whole CSS px plus 1 px of the page's own white on each side.
async function shootCard(page, card) {
  await card.scrollIntoViewIfNeeded();
  const r = await card.evaluate(el => { const b = el.getBoundingClientRect(); return { x: b.left + scrollX, y: b.top + scrollY, w: b.width, h: b.height }; });
  const x = Math.floor(r.x) - 1, y = Math.floor(r.y) - 1;
  return page.screenshot({ fullPage: true, clip: { x, y, width: Math.ceil(r.x + r.w) + 1 - x, height: Math.ceil(r.y + r.h) + 1 - y } });
}

// The page shot: the filtered ledger at phone width, scrolled so the WHOLE first card is in the
// frame. The scroll anchor is the highest page element that still lets the card fit: the tabs,
// the sort/filter row, the CENT # box, the summary line, or the card itself. The first version
// always anchored on the tabs, which cut the card's trait boxes off at the bottom of the 1920
// frame (user, 2026-12-07). Returns the frame and the card's box in device px for cardIntact.
const PAGE_DPR = 2;
async function framePage(page, anchor = 'fit') {
  return page.evaluate(anchor => {
    const card = document.querySelector('#sales-grid .sale-card');
    if (!card) return { error: 'no card on the page' };
    const vh = window.innerHeight, pad = 12, bottomPad = 16;
    const docTop = el => el.getBoundingClientRect().top + window.scrollY;
    const cardBottom = docTop(card) + card.getBoundingClientRect().height;
    const anchors = ['.sales-controls', '.control-row', '#cent-filter', '#sales-summary', '#sales-grid .sale-card']
      .map(sel => document.querySelector(sel)).filter(Boolean).map(el => docTop(el) - pad);
    let y;
    // 'cut' is the red variant for --self-test: the card's bottom 40 px below the frame, on any card.
    // (The old tabs-anchored framing cut only cards with traits: #3554 sat at 277-986 in a 960
    // frame, bottom border 20%, red; the trait-less latest sale at 277-954 fit, so it can't serve.)
    if (anchor === 'cut') y = cardBottom - vh - 40;        // card bottom lands at vh + 40
    else y = anchors.find(t => cardBottom - t + bottomPad <= vh);
    if (y === undefined) return { error: `first card is ${Math.round(card.getBoundingClientRect().height)} CSS px, taller than the ${vh} px frame` };
    window.scrollTo(0, y);
    const r = card.getBoundingClientRect();
    return { region: { x: r.left, y: r.top, w: r.width, h: r.height }, vh, inside: r.top >= 0 && r.bottom <= vh };
  }, anchor);
}
const toDevice = (r, dpr) => ({ x: (r.x - 1) * dpr, y: (r.y - 1) * dpr, w: (r.w + 2) * dpr, h: (r.h + 2) * dpr });

// ---------- composing and checking frames ----------

let composer = null;
async function composerPage(browser, H) {
  if (!composer) composer = await (await browser.newContext({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 })).newPage();
  await composer.setViewportSize({ width: 1080, height: H });
  return composer;
}

const dataUrl = buf => 'data:image/png;base64,' + buf.toString('base64');

async function compose(browser, H, cardPng, headingPng) {
  const p = await composerPage(browser, H);
  const maxW = 1080 - 2 * MARGIN, maxH = H - 2 * MARGIN;
  await p.setContent(`<!doctype html><html><body style="margin:0;background:#fff;width:1080px;height:${H}px;
    display:flex;flex-direction:column;align-items:center;justify-content:center;gap:28px;overflow:hidden">
    ${headingPng ? `<img id="h" src="${dataUrl(headingPng)}" style="display:block">` : ''}
    <img id="c" src="${dataUrl(cardPng)}" style="display:block"></body></html>`);
  await p.evaluate(async ({ maxW, maxH }) => {
    const imgs = [...document.images]; await Promise.all(imgs.map(i => i.decode()));
    const h = document.getElementById('h'), c = document.getElementById('c');
    const gap = h ? 28 : 0;
    // card and heading share one scale (they were captured at the same DPR), chosen so the
    // pair fits inside the margins; never enlarged past the captured pixels
    const w = Math.max(c.naturalWidth, h ? h.naturalWidth : 0);
    const tall = c.naturalHeight + (h ? h.naturalHeight : 0);
    const k = Math.min(maxW / w, (maxH - gap) / tall, 1);
    for (const i of imgs) { i.style.width = (i.naturalWidth * k) + 'px'; i.style.height = (i.naturalHeight * k) + 'px'; }
  }, { maxW, maxH });
  return p.screenshot({ type: 'png' });
}

// Decode a PNG in the browser and measure it: size, ink share, ink nearest the edge.
async function measure(browser, png) {
  const p = await composerPage(browser, 1920);
  return p.evaluate(async src => {
    const img = new Image(); img.src = src; await img.decode();
    const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
    const g = c.getContext('2d'); g.drawImage(img, 0, 0);
    const d = g.getImageData(0, 0, c.width, c.height).data;
    let ink = 0, minX = c.width, minY = c.height, maxX = -1, maxY = -1;
    for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) {
      const o = (y * c.width + x) * 4;
      if (d[o] < 245 || d[o + 1] < 245 || d[o + 2] < 245) {
        ink++; if (x < minX) minX = x; if (x > maxX) maxX = x; if (y < minY) minY = y; if (y > maxY) maxY = y;
      }
    }
    const edge = maxX < 0 ? Infinity : Math.min(minX, minY, c.width - 1 - maxX, c.height - 1 - maxY);
    return { w: c.width, h: c.height, ink: ink / (c.width * c.height), edge };
  }, dataUrl(png));
}

// "Card intact": the raw card capture must show its 1 px border on all four sides, i.e. some
// row (col) within the outer 3 CSS px (the capture adds 1 px of white plus rounding) is >= 97%
// non-white. Not 90%: measured on #3554 (2026-12-07), the card's border spans 99.5% of its box
// and the line above Date/Source 93.1%, so at 90% a frame cutting the card exactly at that line
// would read as intact. (I first blamed that line for a self-test control that stayed green; the
// real cause was that the card fitted the frame. The 97% stands on the measurement alone.) A card cut by a scroll container or
// the viewport loses one of them. cropBottom builds the red variant for --self-test.
// region (device px) checks a card inside a larger frame; it is clamped to the image, so a card
// running off the frame is judged on what the frame actually holds.
async function cardIntact(browser, png, cropBottom = 0, region = null) {
  const p = await composerPage(browser, 1920);
  return p.evaluate(async ({ src, cropBottom, band, region }) => {
    const img = new Image(); img.src = src; await img.decode();
    const R = region || { x: 0, y: 0, w: img.naturalWidth, h: img.naturalHeight };
    const x0 = Math.max(0, Math.round(R.x)), y0 = Math.max(0, Math.round(R.y));
    const x1 = Math.min(img.naturalWidth, Math.round(R.x + R.w)), y1 = Math.min(img.naturalHeight, Math.round(R.y + R.h));
    const w = x1 - x0, h = y1 - y0 - cropBottom;
    if (w < 2 * band || h < 2 * band) return ['card not in the frame'];
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d'); g.drawImage(img, x0, y0, w, h, 0, 0, w, h);
    const d = g.getImageData(0, 0, w, h).data;
    const ink = (x, y) => { const o = (y * w + x) * 4; return d[o] < 245 || d[o + 1] < 245 || d[o + 2] < 245; };
    const row = y => { let n = 0; for (let x = 0; x < w; x++) n += ink(x, y); return n / w; };
    const col = x => { let n = 0; for (let y = 0; y < h; y++) n += ink(x, y); return n / h; };
    const best = (f, idx) => Math.max(...idx.map(f));
    const r = i => [...Array(band).keys()].map(k => i(k));
    const sides = { top: best(row, r(k => k)), bottom: best(row, r(k => h - 1 - k)),
                    left: best(col, r(k => k)), right: best(col, r(k => w - 1 - k)) };
    return Object.entries(sides).filter(([, v]) => v < 0.97).map(([s, v]) => `${s} border ${(v * 100).toFixed(0)}%`);
  }, { src: dataUrl(png), cropBottom, band: 3 * CARD_DPR, region });
}

function verdict(m, H, layout) {
  const fails = [];
  if (m.w !== 1080 || m.h !== H) fails.push(`size ${m.w}x${m.h}, expected 1080x${H}`);
  if (!(m.ink >= MIN_INK)) fails.push(`blank: ink ${(m.ink * 100).toFixed(2)}% < ${MIN_INK * 100}%`);
  if (layout === 'card' && !(m.edge >= EDGE)) fails.push(`clipped: ink ${m.edge} px from the edge (< ${EDGE})`);
  return fails;
}

// ---------- story frames ----------

const STORY = { H: 1920, M: 48, G: 24, GH: 28 };   // frame height, outer margin, card gap, heading gap

// Spread n sales over as few frames as hold perFrame each, as evenly as possible.
function storyChunks(n, perFrame) {
  const frames = Math.ceil(n / perFrame), base = Math.floor(n / frames), extra = n % frames;
  const out = []; let i = 0;
  for (let f = 0; f < frames; f++) { const k = base + (f < extra ? 1 : 0); out.push([i, i + k]); i += k; }
  return out;
}

// One scale for every card, heading and frame of the run, so text is the same size throughout:
// two columns must fit the width, and the tallest card twice over (plus heading) the height.
function storyScale(cardW, maxCardH, heading, perFrame) {
  const rows = Math.ceil(perFrame / 2), cols = perFrame === 1 ? 1 : 2;
  const sW = (1080 - 2 * STORY.M - (cols - 1) * STORY.G) / (cols * cardW);
  const hH = heading ? heading.h : 0, gH = heading ? STORY.GH : 0;
  const sH = (STORY.H - 2 * STORY.M - gH - (rows - 1) * STORY.G) / (hH + rows * maxCardH);
  return Math.min(sW, sH, 1);
}

async function pngSize(browser, png) {
  const p = await composerPage(browser, 1920);
  return p.evaluate(async src => { const i = new Image(); i.src = src; await i.decode(); return { w: i.naturalWidth, h: i.naturalHeight }; }, dataUrl(png));
}

// top: where the heading starts, the same on every frame of a run so the heading doesn't jump
// between story frames (centring each frame on its own content moved it by up to 25 px, 2026-12-07).
function storyTop(maxCardH, headSize, k, perFrame) {
  const rows = Math.ceil(perFrame / 2);
  const tall = (headSize ? headSize.h * k + STORY.GH : 0) + rows * maxCardH * k + (rows - 1) * STORY.G;
  return Math.max(STORY.M, Math.floor((STORY.H - tall) / 2));
}

async function composeStory(browser, cardPngs, sizes, headingPng, headSize, k, cols, top = null) {
  const p = await composerPage(browser, STORY.H);
  const cw = sizes[0].w * k, gridW = cols * cw + (cols - 1) * STORY.G;
  const cells = cardPngs.map((png, i) => {
    const lone = cols === 2 && i === cardPngs.length - 1 && cardPngs.length % 2 === 1;
    return `<img src="${dataUrl(png)}" style="display:block;width:${sizes[i].w * k}px;height:${sizes[i].h * k}px;${lone ? 'grid-column:1 / span 2;justify-self:center;' : ''}">`;
  }).join('');
  await p.setContent(`<!doctype html><html><body style="margin:0;background:#fff;width:1080px;height:${STORY.H}px;
    display:flex;flex-direction:column;align-items:center;justify-content:${top === null ? 'center' : 'flex-start'};
    ${top === null ? '' : `padding-top:${top}px;box-sizing:border-box;`}gap:${headingPng ? STORY.GH : 0}px;overflow:hidden">
    ${headingPng ? `<div style="width:${gridW}px"><img src="${dataUrl(headingPng)}" style="display:block;width:${headSize.w * k}px;height:${headSize.h * k}px"></div>` : ''}
    <div style="display:grid;grid-template-columns:repeat(${cols}, ${cw}px);gap:${STORY.G}px;align-items:start">${cells}</div>
  </body></html>`);
  await p.evaluate(() => Promise.all([...document.images].map(i => i.decode())));
  return p.screenshot({ type: 'png' });
}

// ---------- ranked story frames ----------

// Highest price first (sats), ties by the earlier sale. The nLarge highest prices are the large
// tier; a sale tied with the last of them joins it, so equal prices never get different sizes.
const satsOf = r => (Number.isFinite(r.sats) ? r.sats : Math.round(parseFloat(r.btc) * 1e8));
function rankStory(cards, nLarge) {
  const sorted = cards.slice().sort((x, y) => (satsOf(y.row) - satsOf(x.row)) || (Date.parse(x.row.date) - Date.parse(y.row.date)));
  let cut = Math.min(nLarge, sorted.length);
  while (cut > 0 && cut < sorted.length && satsOf(sorted[cut].row) === satsOf(sorted[cut - 1].row)) cut++;
  return { large: sorted.slice(0, cut), small: sorted.slice(cut) };
}

// Checks on a finished plan, before anything is drawn: every captured sale is in exactly one
// frame, and every large sale is priced strictly above every small one.
function rankedInvariants(cards, frames) {
  const fails = [];
  const want = cards.map(c => c.row.uniqueId || `${c.row.cent}@${c.row.date}`).sort();
  const got = frames.flatMap(f => [...f.large, ...f.small]).map(c => c.row.uniqueId || `${c.row.cent}@${c.row.date}`).sort();
  if (want.join('|') !== got.join('|')) fails.push(`frames hold ${got.length} sale(s), captured ${want.length}, or not the same ones`);
  const L = frames.flatMap(f => f.large).map(c => satsOf(c.row)), S = frames.flatMap(f => f.small).map(c => satsOf(c.row));
  if (L.length && S.length && !(Math.min(...L) > Math.max(...S))) fails.push(`a small sale (${Math.max(...S)} sats) is not below every large one (lowest ${Math.min(...L)} sats)`);
  return fails;
}

// What one frame holds, by rows: one large row and two small rows, or three small rows, or two
// large rows (a large row counts 1.5, a small row 1, a frame 3.5).
const RANKED_FITS = (lRows, sRows) => 1.5 * lRows + sRows <= 3.5;

// How many large and small sales each frame holds. Large rows go on the first frame(s), as many
// as fit; small cards then fill the room left, each going to the frame with the fewest sales so
// far (the earlier frame on a tie), so 9 sales make 5 + 4 rather than 8 + 1.
function rankedPlan(nL, nS, fits = RANKED_FITS) {
  const frames = [];
  let maxL = 1; while (fits(maxL + 1, 0)) maxL++;
  for (let placed = 0; placed < nL;) {
    const rows = Math.min(maxL, Math.ceil((nL - placed) / 2)), k = Math.min(nL - placed, rows * 2);
    frames.push({ large: k, lRows: rows, cap: 0, small: 0 }); placed += k;
  }
  const smallRows = l => { let s = 0; while (fits(l, s + 1)) s++; return s; };
  for (const f of frames) f.cap = 3 * smallRows(f.lRows);
  const onlySmall = 3 * smallRows(0);
  while (frames.reduce((t, f) => t + f.cap, 0) < nS) frames.push({ large: 0, lRows: 0, cap: onlySmall, small: 0 });
  for (let i = 0; i < nS; i++) {
    let best = null;
    for (const f of frames) if (f.small < f.cap && (!best || f.large + f.small < best.large + best.small)) best = f;
    best.small++;
  }
  return frames.map(f => ({ large: f.large, small: f.small }));
}

// Card widths for the run, one per tier. A row of two large cards is exactly as wide as a row of
// three small ones (wL = (3 wS + G) / 2), so the rows line up. wS is the widest small card for
// which three fit across and every planned frame fits the height, measured from the cards
// actually in each row (a row is as tall as its tallest card; cards differ: a trait row, or
// "On-chain sale" wrapping, adds height). headAspect = heading height / card width at capture
// scale, so the heading's text is drawn at the small cards' scale.
const rowAspects = (cards, per) => { const r = []; for (let i = 0; i < cards.length; i += per) r.push(Math.max(...cards.slice(i, i + per).map(c => c.size.h / c.size.w))); return r; };
const sum = xs => xs.reduce((t, x) => t + x, 0);
function frameLinear(f, headAspect) {   // content height = alpha * wS + beta
  const L = rowAspects(f.large, 2), S = rowAspects(f.small, 3), n = L.length + S.length;
  return { alpha: headAspect + 1.5 * sum(L) + sum(S),
           beta: (headAspect ? STORY.GH : 0) + (STORY.G / 2) * sum(L) + Math.max(0, n - 1) * STORY.G };
}
function rankedWidth(planned, headAspect) {
  let w = (1080 - 2 * STORY.M - 2 * STORY.G) / 3;
  for (const f of planned) { const { alpha, beta } = frameLinear(f, headAspect); w = Math.min(w, (STORY.H - 2 * STORY.M - beta) / alpha); }
  const wS = 2 * Math.floor(w / 2);   // even, so wL is whole
  return { wS, wL: (3 * wS + STORY.G) / 2 };
}
const frameHeight = (f, headAspect, g) => { const { alpha, beta } = frameLinear(f, headAspect); return alpha * g.wS + beta; };

// Draw one frame. Returns the PNG and every card's box in the frame, so a card pushed off the
// bottom (which the edge check cannot see if it lands wholly outside) is caught.
async function composeRanked(browser, large, small, g, headingPng, headSize, cardW, top) {
  const p = await composerPage(browser, STORY.H);
  const gridW = 3 * g.wS + 2 * STORY.G;
  const img = (c, w) => `<img data-cent="${c.row.cent}" src="${dataUrl(c.png)}" style="display:block;width:${w}px;height:${c.size.h * w / c.size.w}px">`;
  const rows = [];
  for (let i = 0; i < large.length; i += 2) rows.push(large.slice(i, i + 2).map(c => img(c, g.wL)));
  for (let i = 0; i < small.length; i += 3) rows.push(small.slice(i, i + 3).map(c => img(c, g.wS)));
  const hs = g.wS / cardW;
  await p.setContent(`<!doctype html><html><body style="margin:0;background:#fff;width:1080px;height:${STORY.H}px;
    display:flex;flex-direction:column;align-items:center;padding-top:${top}px;box-sizing:border-box;overflow:hidden">
    ${headingPng ? `<div style="width:${gridW}px;margin-bottom:${STORY.GH}px"><img src="${dataUrl(headingPng)}" style="display:block;width:${headSize.w * hs}px;height:${headSize.h * hs}px"></div>` : ''}
    <div style="display:flex;flex-direction:column;gap:${STORY.G}px;width:${gridW}px">
      ${rows.map(r => `<div style="display:flex;gap:${STORY.G}px;justify-content:center;align-items:flex-start">${r.join('')}</div>`).join('')}
    </div></body></html>`);
  await p.evaluate(() => Promise.all([...document.images].map(i => i.decode())));
  const boxes = await p.evaluate(() => [...document.querySelectorAll('img[data-cent]')].map(i => {
    const r = i.getBoundingClientRect(); return { cent: i.dataset.cent, top: r.top, bottom: r.bottom, left: r.left, right: r.right };
  }));
  const outside = boxes.filter(b => b.top < 0 || b.left < 0 || b.right > 1080 || b.bottom > STORY.H)
    .map(b => `#${b.cent} at ${Math.round(b.top)}-${Math.round(b.bottom)}`);
  if (boxes.length !== large.length + small.length) outside.push(`${boxes.length} cards drawn, ${large.length + small.length} planned`);
  return { png: await p.screenshot({ type: 'png' }), outside };
}

// ---------- main ----------

async function main() {
  const a = parseArgs(process.argv.slice(2));
  const slug = slugFor(a);
  const out = a.out || (fs.existsSync('/mnt/project-files/') ? `/mnt/project-files/ledger-shots/${slug}` : path.join('ledger-shots', slug));
  const browser = await chromium.launch();
  const failures = [];
  const written = [];
  try {
    const isStory = a.layout === 'story', ranked = isStory && !a.perFrameGiven;
    const width = ranked ? RANKED_VIEWPORT : isStory ? STORY_VIEWPORT : CARD_VIEWPORT;
    const { ctx, page, total } = await openLedger(browser, a, { width, height: 1400 }, CARD_DPR);
    if (!total) { console.error(`ledger_shot: no sales match (${slug}). Nothing written.`); process.exitCode = 1; return; }
    const n = Math.min(total, a.max);
    const rows = await rowsOf(page, n, a.wallets);
    console.log(`${total} matching sale(s); capturing ${n}${total > n ? ` (raise --max for the other ${total - n})` : ''}.`);

    if (a.selfTest) return await selfTest(browser, a, page, failures);

    fs.mkdirSync(out, { recursive: true });
    const heading = await page.$('h1');
    // At the story card width the heading would wrap; let its box take the text's own width.
    if (heading && isStory) await heading.evaluate(h => { h.style.width = 'max-content'; h.style.whiteSpace = 'nowrap'; });
    const headingPng = heading && a.heading !== 'never' ? await heading.screenshot() : null;
    const storyCards = [];
    const cards = await page.$$('#sales-grid .sale-card');
    if (cards.length < n) throw new Error(`page shows ${cards.length} cards, expected ${n}`);

    if (a.layout !== 'page') {
      for (let i = 0; i < n; i++) {
        const row = rows[i], card = cards[i];
        await card.scrollIntoViewIfNeeded();
        if (!a.lowres) await useHires(card, row.cent);
        await waitImage(card);
        if (!a.wallets) {
          const scan = await walletScan(card);
          if (scan.hits) { failures.push(`#${row.cent}: wallet scan found ${scan.elements} element(s), text ${JSON.stringify(scan.text)}`); continue; }
        }
        const cardPng = await shootCard(page, card);
        const broken = await cardIntact(browser, cardPng);
        if (broken.length) { failures.push(`#${row.cent}: card not intact (${broken.join(', ')})`); continue; }
        const day = (row.date || 'undated').slice(0, 10).replace(/-/g, '');
        if (isStory) { storyCards.push({ row, png: cardPng }); continue; }
        for (const H of heights(a)) {
          const useHeading = a.heading === 'always' || (a.heading === 'tall' && H === 1920);
          const png = await compose(browser, H, cardPng, useHeading ? headingPng : null);
          const fails = verdict(await measure(browser, png), H, 'card');
          const name = `ledger_${String(i + 1).padStart(2, '0')}_cent-${row.cent}_${day}_1080x${H}.png`;
          if (fails.length) { failures.push(`${name}: ${fails.join('; ')}`); continue; }
          fs.writeFileSync(path.join(out, name), png); written.push(name);
        }
      }
    }
    await ctx.close();

    const frames = [];
    if (ranked && storyCards.length) {
      for (const c of storyCards) c.size = await pngSize(browser, c.png);
      const headSize = headingPng ? await pngSize(browser, headingPng) : null;
      const cardW = Math.max(...storyCards.map(c => c.size.w));
      const headAspect = headSize ? headSize.h / cardW : 0;
      const { large, small } = rankStory(storyCards, a.large);
      const plan = rankedPlan(large.length, small.length);
      let iL = 0, iS = 0;
      const planned = plan.map(f => ({ large: large.slice(iL, iL += f.large), small: small.slice(iS, iS += f.small) }));
      const bad = rankedInvariants(storyCards, planned);
      if (bad.length) failures.push(...bad.map(b => `story plan: ${b}`));
      else {
        const g = rankedWidth(planned, headAspect);
        const tallest = Math.max(...planned.map(f => frameHeight(f, headAspect, g)));
        const top = Math.max(STORY.M, Math.floor((STORY.H - tallest) / 2));
        for (const [f, part] of planned.entries()) {
          const { png, outside } = await composeRanked(browser, part.large, part.small, g, headingPng, headSize, cardW, top);
          const name = `ledger_story_${String(f + 1).padStart(2, '0')}_of_${String(planned.length).padStart(2, '0')}_1080x1920.png`;
          const fails = verdict(await measure(browser, png), STORY.H, 'card');
          if (outside.length) fails.push(`card outside the frame: ${outside.join(', ')}`);
          if (fails.length) { failures.push(`${name}: ${fails.join('; ')}`); continue; }
          fs.writeFileSync(path.join(out, name), png); written.push(name);
          frames.push({ file: name, large: part.large.map(c => c.row.cent), small: part.small.map(c => c.row.cent) });
        }
        const css = w => (w / (cardW / CARD_DPR)).toFixed(2);
        console.log(`story (ranked): ${large.length} large + ${small.length} small in ${planned.length} frame(s) (${plan.map(f => `${f.large}L+${f.small}S`).join(', ')}); `
          + `small cards ${g.wS} px wide (text ${css(g.wS)}x CSS size), large ${g.wL} px (${css(g.wL)}x)`);
      }
    } else if (isStory && storyCards.length) {
      const sizes = [];
      for (const c of storyCards) sizes.push(await pngSize(browser, c.png));
      const headSize = headingPng ? await pngSize(browser, headingPng) : null;
      const maxH = Math.max(...sizes.map(z => z.h));
      const k = storyScale(sizes[0].w, maxH, headSize, a.perFrame);
      const top = storyTop(maxH, headSize, k, a.perFrame);
      const chunks = storyChunks(storyCards.length, a.perFrame);
      for (const [f, [i0, i1]] of chunks.entries()) {
        const part = storyCards.slice(i0, i1);
        const png = await composeStory(browser, part.map(c => c.png), sizes.slice(i0, i1), headingPng, headSize, k, a.perFrame === 1 ? 1 : 2, top);
        const name = `ledger_story_${String(f + 1).padStart(2, '0')}_of_${String(chunks.length).padStart(2, '0')}_1080x1920.png`;
        const fails = verdict(await measure(browser, png), STORY.H, 'card');
        if (fails.length) { failures.push(`${name}: ${fails.join('; ')}`); continue; }
        fs.writeFileSync(path.join(out, name), png); written.push(name);
        frames.push({ file: name, cents: part.map(c => c.row.cent) });
      }
      console.log(`story: ${storyCards.length} card(s) in ${chunks.length} frame(s) (${chunks.map(([x, y]) => y - x).join(', ')}), card text at ${(k * CARD_DPR).toFixed(2)}x CSS size`);
    }

    if (a.layout !== 'card' && !isStory) {
      // A 1350 page frame cuts the first card mid-coin (seen 2026-12-07), so with --size both the
      // page layout makes the 1920 frame only; --size 1350 still forces it.
      for (const H of (a.size === 'both' ? [1920] : heights(a))) {
        const { ctx: c2, page: p2 } = await openLedger(browser, a, { width: 540, height: H / PAGE_DPR }, PAGE_DPR);
        const first = await p2.$$('#sales-grid .sale-card');
        for (const card of first.slice(0, 2)) { if (!a.lowres) { const cent = await card.evaluate(e => e.querySelector('img').alt.replace(/\D/g, '')); await useHires(card, cent); } await waitImage(card); }
        const framed = await framePage(p2);
        if (framed.error) { failures.push(`ledger_page_1080x${H}.png: ${framed.error}`); await c2.close(); continue; }
        await p2.waitForTimeout(400);
        if (!a.wallets) {
          const scan = await walletScan(await p2.$('body'));
          if (scan.hits) { failures.push(`page ${H}: wallet scan found ${scan.elements} element(s), text ${JSON.stringify(scan.text)}`); await c2.close(); continue; }
        }
        const png = await p2.screenshot({ type: 'png' });
        const name = `ledger_page_1080x${H}.png`;
        const fails = verdict(await measure(browser, png), H, 'page');
        const whole = await cardIntact(browser, png, 0, toDevice(framed.region, PAGE_DPR));
        if (!framed.inside) whole.push(`card box ${Math.round(framed.region.y)}-${Math.round(framed.region.y + framed.region.h)} vs frame 0-${framed.vh}`);
        if (whole.length) fails.push(`first card not whole in the frame (${whole.join(', ')})`);
        if (fails.length) failures.push(`${name}: ${fails.join('; ')}`);
        else { fs.writeFileSync(path.join(out, name), png); written.push(name); }
        await c2.close();
      }
    }

    const manifest = {
      source: LEDGER, captured: new Date().toISOString(), request: process.argv.slice(2).join(' '),
      matching: total, captured_count: n, options: { size: isStory ? '1920' : a.size, layout: a.layout, heading: a.heading,
        ...(ranked ? { story: 'ranked', large: a.large, tier_rule: 'the N highest prices are large (ties with the Nth join them); highest first' } : {}),
        ...(isStory && !ranked ? { story: 'even', per_frame: a.perFrame } : {}),
        wallets: a.wallets, links: a.links, hires: !a.lowres, timezone: 'UTC' },
      checks: [...(a.wallets ? [] : ['wallet scan']), 'card intact', 'size', 'not blank', 'not clipped (card)', 'first card whole (page)',
        ...(ranked ? ['every sale in exactly one frame', 'large tier priced above small', 'every card inside its frame'] : [])],
      files: written, failures, sales: rows, ...(isStory ? { story_frames: frames } : {}),
    };
    fs.writeFileSync(path.join(out, 'manifest.json'), JSON.stringify(manifest, null, 2));
    console.log(`wrote ${written.length} image(s) to ${out}`);
    const stale = fs.readdirSync(out).filter(f => /^ledger_.*\.png$/.test(f) && !written.includes(f));
    if (stale.length) console.log(`note: ${stale.length} older image(s) in this folder are not from this run: ${stale.join(', ')}`);
    for (const r of rows) console.log(`  #${r.cent}  ${r.date ? r.date.slice(0, 10) : 'undated'}  ${r.btc} BTC  ${r.usd ? '$' + Math.round(r.usd) : ''}  ${r.sources.join('/')}`);
  } finally {
    if (failures.length) { console.error('FAILED checks:\n  ' + failures.join('\n  ')); process.exitCode = 1; }
    await browser.close();
  }
}

// Every check must go red on the variant built to break it, and green on the real thing.
async function selfTest(browser, a, page, failures) {
  const card = await page.$('#sales-grid .sale-card');
  const results = [];
  const expect = (name, cond) => { results.push(`${cond ? 'ok  ' : 'FAIL'} ${name}`); if (!cond) failures.push(name); };

  // wallet scan: hidden -> 0; un-hide the wallet facts -> must find them (if this sale has any)
  const hidden = await walletScan(card);
  expect('wallet scan green on the default card', hidden.hits === 0);
  const hasWallet = await card.evaluate(el => !!el.querySelector('[data-wallet]'));
  await page.addStyleTag({ content: '.sale-facts span:has(.wallet-link), .wallet-link, [data-wallet] { display: revert !important; }' });
  const shown = await walletScan(card);
  if (hasWallet) expect(`wallet scan red with wallets shown (found ${shown.elements} element(s), text ${JSON.stringify(shown.text)})`, shown.hits > 0);
  else results.push('skip wallet scan red: this sale lists no wallet; pick another Cent');
  // address regex on its own, both forms
  expect('address regex red on a full address', ADDRESS_RE.test('bc1pxy7dla5tfswqmnjc0rr8cppdxvz4vsn7q6axs82w89vxvkrs7slqexsf2t'));
  expect('address regex red on the ledger short form', ADDRESS_RE.test('bc1pxy...exsf2t'));
  expect('address regex green on a price line', !ADDRESS_RE.test('0.16816046 BTC $12,051 Dec 7, 2026, 19:16:20 UTC 1969d 137'));

  // frame checks on synthetic frames
  const synth = async (H, html) => { const p = await composerPage(browser, H); await p.setContent(`<body style="margin:0;background:#fff">${html}</body>`); return p.screenshot({ type: 'png' }); };
  const blank = await synth(1350, '');
  expect('blank check red on a white frame', verdict(await measure(browser, blank), 1350, 'card').some(f => f.startsWith('blank')));
  const edge = await synth(1350, '<div style="width:1080px;height:1350px;background:#333"></div>');
  expect('clip check red on ink touching the edge', verdict(await measure(browser, edge), 1350, 'card').some(f => f.startsWith('clipped')));
  expect('size check red on a 1350 frame judged as 1920', verdict(await measure(browser, edge), 1920, 'card').some(f => f.startsWith('size')));

  // and green on a real composed card
  await page.addStyleTag({ content: '.sale-facts span:has(.wallet-link), .wallet-link, [data-wallet] { display: none !important; }' });
  const cent = await card.evaluate(el => el.querySelector('img').alt.replace(/\D/g, ''));
  await useHires(card, cent); await waitImage(card);
  const raw = await shootCard(page, card);
  const intact = await cardIntact(browser, raw);
  expect(`card-intact check green on the real card (${intact.join(', ') || 'four borders'})`, intact.length === 0);
  const cut = await cardIntact(browser, raw, 4 * CARD_DPR);
  expect(`card-intact check red with the bottom ${4 * CARD_DPR} px cut (${cut.join(', ')})`, cut.some(s => s.startsWith('bottom')));
  const real = await compose(browser, 1350, raw, null);
  const v = verdict(await measure(browser, real), 1350, 'card');
  expect(`all frame checks green on a real card (${v.join('; ') || 'no failures'})`, v.length === 0);

  // story frame: four copies of this card at the computed scale must pass; at 1.6x they overflow
  // the frame and the clip check must go red
  {
    const sz = await pngSize(browser, raw);
    const k = storyScale(sz.w, sz.h, null, 4);
    const ok4 = verdict(await measure(browser, await composeStory(browser, [raw, raw, raw, raw], [sz, sz, sz, sz], null, null, k, 2)), STORY.H, 'card');
    expect(`story frame green at the computed scale (${ok4.join('; ') || 'no failures'})`, ok4.length === 0);
    const big = verdict(await measure(browser, await composeStory(browser, [raw, raw, raw, raw], [sz, sz, sz, sz], null, null, k * 1.6, 2)), STORY.H, 'card');
    expect(`story frame red when the cards overflow (${big.join('; ')})`, big.some(f => f.startsWith('clipped')));
    const ch = storyChunks(17, 4).map(([x, y]) => y - x).join(',');
    expect(`story chunks spread 17 as 4,4,3,3,3 (got ${ch})`, ch === '4,4,3,3,3');
  }

  // ranked story layout: tiers, coverage, plan and drawing, each with its red variant
  {
    const sz = await pngSize(browser, raw);
    const fake = (cent, sats, date) => ({ row: { cent, sats, btc: String(sats / 1e8), date, uniqueId: String(cent) }, png: raw, size: sz });
    const c4 = [fake(1, 5e5, '2026-12-01'), fake(2, 4e5, '2026-12-02'), fake(3, 4e5, '2026-12-03'), fake(4, 3e5, '2026-12-04')];
    const t = rankStory(c4, 2);
    expect(`ranked tiers: a tie at the cut-off joins the large tier (large: #${t.large.map(c => c.row.cent).join(', #')})`, t.large.length === 3);
    expect('tier check green on the tie-aware split', rankedInvariants(c4, [{ large: t.large, small: t.small }]).length === 0);
    expect('tier check red on a split that shows equal prices at two sizes', rankedInvariants(c4, [{ large: c4.slice(0, 2), small: c4.slice(2) }]).some(f => f.includes('not below')));
    expect('coverage check red with a sale missing from the frames', rankedInvariants(c4, [{ large: t.large, small: [] }]).some(f => f.startsWith('frames hold')));
    const counts = (nL, nS) => rankedPlan(nL, nS).map(f => f.large + f.small).join(',');
    expect(`plan: 2 large + 15 small as 8,9 (got ${counts(2, 15)})`, counts(2, 15) === '8,9');
    expect(`plan: 2 large + 7 small as 5,4, not 8,1 (got ${counts(2, 7)})`, counts(2, 7) === '5,4');
    expect(`plan: 2 large + 5 small as one frame of 7 (got ${counts(2, 5)})`, counts(2, 5) === '7');
    const eight = [...Array(8)].map((_, i) => fake(10 + i, 9e5 - i, '2026-12-01'));
    const g = rankedWidth([{ large: eight.slice(0, 2), small: eight.slice(2) }], 0);
    const ok = await composeRanked(browser, eight.slice(0, 2), eight.slice(2), g, null, null, sz.w, STORY.M);
    const okv = [...verdict(await measure(browser, ok.png), STORY.H, 'card'), ...ok.outside];
    expect(`ranked frame (2 large + 6 small) green at the computed size (${okv.join('; ') || 'no failures'})`, okv.length === 0);
    const bad = await composeRanked(browser, eight.slice(0, 2), eight.slice(2), { wS: g.wS * 1.25, wL: g.wL * 1.25 }, null, null, sz.w, STORY.M);
    expect(`ranked frame red when the cards are 25% too large (${bad.outside.join('; ')})`, bad.outside.length > 0);
    // the height formula itself: with a tall heading the frame is height-bound, so the computed
    // size must fit and 5% more must not (the margins leave 48 px; 5% of the content is ~90)
    const tall = [{ large: eight.slice(0, 2), small: eight.slice(2) }], hA = sz.h / sz.w;
    const gt = rankedWidth(tall, hA);
    const fitT = await composeRanked(browser, tall[0].large, tall[0].small, gt, raw, sz, sz.w, STORY.M);
    const fitV = [...verdict(await measure(browser, fitT.png), STORY.H, 'card'), ...fitT.outside];
    expect(`height-bound ranked frame green at the computed size, ${gt.wS} px (${fitV.join('; ') || 'no failures'})`, gt.wS < 312 && fitV.length === 0);
    const overT = await composeRanked(browser, tall[0].large, tall[0].small, { wS: gt.wS * 1.05, wL: gt.wL * 1.05 }, raw, sz, sz.w, STORY.M);
    expect(`height-bound ranked frame red at 5% larger (${overT.outside.join('; ')})`, overT.outside.length > 0);
  }

  // page shot: a framing that cuts the card's bottom off must go red, the fitted framing green
  const { ctx: pc, page: pp } = await openLedger(browser, a, { width: 540, height: 1920 / PAGE_DPR }, PAGE_DPR);
  const pcard = await pp.$('#sales-grid .sale-card');
  await useHires(pcard, await pcard.evaluate(el => el.querySelector('img').alt.replace(/\D/g, ''))); await waitImage(pcard);
  for (const [mode, wantRed] of [['cut', true], ['fit', false]]) {
    const f = await framePage(pp, mode);
    if (f.error) { expect(`page framing '${mode}': ${f.error}`, wantRed); continue; }
    await pp.waitForTimeout(300);
    const res = await cardIntact(browser, await pp.screenshot({ type: 'png' }), 0, toDevice(f.region, PAGE_DPR));
    const box = `card ${Math.round(f.region.y)}-${Math.round(f.region.y + f.region.h)} in 0-${f.vh}`;
    expect(`page pixel check ${wantRed ? 'red with the card cut off at the bottom' : 'green on the fitted framing'} (${res.join(', ') || 'four borders'}; ${box})`, wantRed ? res.length > 0 : res.length === 0);
    expect(`page geometry check ${wantRed ? 'red with the card cut off at the bottom' : 'green on the fitted framing'} (${box})`, wantRed ? !f.inside : f.inside);
  }
  await pc.close();
  console.log(results.join('\n'));
}

main().catch(e => { console.error(e.stack || e); process.exit(1); });
