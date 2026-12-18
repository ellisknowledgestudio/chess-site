'use strict';
// Smoke test for translated chess pages. Loads each translated page and its English page
// in jsdom with chess.js, clicks every button, and fails if the translation throws an error
// the English page doesn't, or if its boards end up with different pieces or moves data.
//   cd tools && npm ci && cd .. && node tools/i18n-smoke.js es/openings/ruy-lopez/index.html [...]
const fs = require('fs'), path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');
const ROOT = path.resolve(__dirname, '..');
const CHESS = fs.readFileSync(require.resolve('chess.js-legacy'), 'utf8').replace(/<\/script/g, '<\\/script');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function run(rel) {
  const base = path.posix.dirname(rel);
  const html = fs.readFileSync(path.join(ROOT, rel), 'utf8')
    .replace(/<script[^>]*googletagmanager[^>]*><\/script>/g, '')
    .replace(/<script\b[^>]*\bsrc="https?:[^"]*chess[^"]*"[^>]*><\/script>/g, () => '<script>window.EKS_REPLY_DELAY=0;' + CHESS + '</script>')
    .replace(/<script\b[^>]*\bsrc="https?:[^"]*"[^>]*><\/script>/g, '')
    .replace(/<script\b[^>]*\bsrc="([^":]+)"[^>]*><\/script>/g, (m, src) => {
      const f = src[0] === '/' ? path.join(ROOT, src) : path.join(ROOT, base, src);
      if (!fs.existsSync(f)) throw new Error(rel + ': missing script ' + src);
      return '<script>' + fs.readFileSync(f, 'utf8').replace(/<\/script/g, '<\\/script') + '</script>';
    });
  const errors = [], vc = new VirtualConsole();
  const note = (e) => {
    const m = String((e && e.message) || e).split('\n')[0];
    if (!/Not implemented|Could not (load|parse)|getContext|matchMedia/.test(m)) errors.push(m);
  };
  vc.on('jsdomError', note);
  const dom = new JSDOM(html, {
    runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole: vc,
    url: 'https://chess.ellisknowledgestudio.com/' + rel,
    beforeParse(w) {
      w.alert = w.prompt = () => ''; w.confirm = () => true;
      w.HTMLElement.prototype.scrollIntoView = () => {}; w.scrollTo = () => {};
      w.matchMedia = () => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
      w.Math.random = () => 0.42;
      w.addEventListener('error', (ev) => note(ev.message || ev.error));
    }
  });
  const w = dom.window, d = w.document;
  await sleep(150);
  const shape = [];
  const boards = () => [...d.querySelectorAll('.sq')].map((x) => (x.textContent.match(/[♔-♟]/g) || ['.']).join('')).join('');
  shape.push(boards());
  const els = [...d.querySelectorAll('button, [role=tab], .tab, .chip')].filter((e) => !e.closest('#lang-menu') && !e.hasAttribute('data-sq')).slice(0, 80);
  for (const e of els) { try { e.click(); } catch (err) { note(err); } shape.push(boards()); }
  await sleep(150);
  shape.push(boards());
  w.close();
  return { errors, shape: shape.join('|'), n: els.length };
}

(async () => {
  let bad = 0;
  for (const rel of process.argv.slice(2)) {
    const en = rel.split('/').slice(1).join('/');
    const a = await run(en), b = await run(rel);
    // a page's own error texts are translated too, so only count more errors than the English page
    const extra = b.errors.length > a.errors.length ? b.errors.filter((e) => a.errors.indexOf(e) === -1) : [];
    const same = a.shape === b.shape && a.n === b.n;
    if (extra.length || !same) { bad++; console.log('FAIL ' + rel + (same ? '' : '\n  the boards do not behave like the English page') + (extra.length ? '\n  ' + extra.slice(0, 6).join('\n  ') : '')); }
    else console.log('ok   ' + rel + (a.errors.length ? ' (English page has ' + a.errors.length + ' jsdom error(s) too)' : ''));
  }
  process.exit(bad ? 1 : 0);
})();
