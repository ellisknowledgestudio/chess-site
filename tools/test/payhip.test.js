const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const root = path.join(__dirname, '../..');
const py = code => JSON.parse(execFileSync('python3', ['-B', '-c',
  'import sys,json;sys.path.insert(0,"tools");import i18n,payhip_packs as p\n' + code], { cwd: root, encoding: 'utf8' }));
const row = o => {
  const r = Object.assign({ page: 'openings/ruy-lopez', lang: 'es', payhip: 'AbC12', tpt: null, live: true }, o);
  return `json.loads(${JSON.stringify(JSON.stringify(r))})`;
};

test('only live packs that are not on TPT get a link', () => {
  const n = o => py(`print(json.dumps(len(p.links([${row(o)}]))))`);
  assert.equal(n({}), 1);
  assert.equal(n({ tpt: '123' }), 0);
  assert.equal(n({ live: false }), 0);
});

test('the link sits above the footer, is not repeated, and goes when the pack leaves the list', () => {
  const r = py(`
h='<body>\\n<main>x</main>\\n<footer class="site-footer">y</footer>\\n</body>'
e="openings/ruy-lopez/index.html"
w={("openings/ruy-lopez","es"):"AbC12"}
a=p.place(h,e,"es",w)
print(json.dumps([a, p.place(a,e,"es",w)==a, p.place(a,e,"es",{})==h, p.place(h,e,None,w)==h, p.place(h,e,"fr",w)==h]))`);
  assert.ok(r[0].indexOf('https://payhip.com/b/AbC12') > r[0].indexOf('</main>'));
  assert.ok(r[0].indexOf('https://payhip.com/b/AbC12') < r[0].indexOf('<footer'));
  assert.deepEqual(r.slice(1), [true, true, true, true]);
});

test('every translated page can take one link, in its visible part, and gives it up cleanly', () => {
  const bad = py(`
import re
bad=[]
for rel,en,lang in i18n.all_pages():
    if not lang: continue
    h=p.BLOCK_RE.sub("",i18n.read(rel))
    a=p.place(h,en,lang,{(p.page_key(en),lang):"AbC12"})
    seen=re.sub(r"<(script|style)\\b.*?</\\1\\s*>","",a[a.find("<body"):],flags=re.S|re.I)
    if seen.count("payhip.com/b/AbC12")!=1 or a.count("payhip.com/b/AbC12")!=1 or p.place(a,en,lang,{})!=h: bad.append(rel)
print(json.dumps(bad))`);
  assert.deepEqual(bad, []);
});

test('every site language has its link text, and the real list is valid', () => {
  assert.ok(py('print(json.dumps(set(p.TEXT)==set(i18n.CODES) and isinstance(p.rows(),list)))'));
});
