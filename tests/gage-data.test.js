// Run: node --test tests/*.test.js
const test = require('node:test'), assert = require('node:assert');
const G = require('../portal/gage-data.js');
const ids = (o, f = () => true) => G.required({ year: 2000, liner: 'yes', roof: 'welded', slope: 'cast', wall: 'straight', insert: 'no', bowl: '16x1-3/4', ...o }).items.filter(i => /^OEM/.test(i.group) && f(i)).map(i => i.gap ? 'GAP' : i.id).join(' ');
const bol = o => ids({ comp: 'bolster', ...o }), sf = o => ids({ comp: 'sideframe', ...o });

test('Ride Control and SSRC dash selection matches the Amsted tables', () => {
  const rc = (variant, size) => ({ family: variant.startsWith('ss') ? 'ssrc' : 'rc', variant, size });
  assert.equal(bol(rc('rc70', '70')), '1-7927-1 1-8062-2 1-8985-1 1-8982-4 1-8986-2 1-8988-2');
  assert.equal(bol(rc('rc70ll53', '70')), '1-7927-2 1-8062-3 1-8985-1 1-8982-4 1-8986-2 1-8988-2');
  assert.equal(bol(rc('rc70ll51', '70')), '1-7927-4 1-8062-3 1-9031-1 1-8982-2 1-8986-1 1-8988-1');
  assert.equal(bol(rc('rc78', '100')), '1-7927-1 1-8062-2 1-8985-2 1-8982-4 1-8986-3 1-8988-3');
  assert.equal(bol(rc('rc9', '100')), '1-7927-1 1-8062-2 1-8985-3 1-8982-4 1-8986-4 1-8988-4');
  assert.equal(bol(rc('rc125', '125')), '1-7927-1 1-8062-2 1-8985-2 1-8982-4 1-8986-3 1-8988-3');
  assert.equal(bol(rc('rc125wl', '125')), '1-7927-1 1-8062-2 1-8985-3 1-8982-6 1-8987-1 1-8988-5');
  assert.equal(bol(rc('ss70', '70')), '1-7927-1 1-8062-1 1-8985-5 1-8982-8 1-8986-4 1-8987-3 1-8988-7');
  assert.equal(bol(rc('ss100', '100')), '1-7927-1 1-8062-1 1-8985-1 1-8982-8 1-8986-4 1-8988-4');
  assert.equal(bol(rc('ss100p', '100')), '1-7927-1 1-8062-1 1-8985-1 1-8982-9 1-8987-1 1-8988-4');
  assert.equal(sf(rc('rc70', '70')), '1-8989-2 1-8990-2 1-8991-2 1-8992-2');
  assert.equal(sf(rc('rc78', '100')), '1-8989-2 1-8990-3 1-8991-3 1-8992-3');
  assert.equal(sf(rc('rc9', '100')), '1-8989-2 1-8990-4 1-8991-4 1-8992-4');
  assert.equal(sf(rc('rc125wl', '125')), '1-8989-4 1-8990-6 1-8991-4');
  assert.equal(sf(rc('ss70', '70')), '1-8989-5 1-8990-9 1-8991-2 1-8992-4');
  assert.equal(sf(rc('ss100', '100')), '1-8989-5 1-8990-7 1-8991-4 1-8992-4');
  assert.equal(sf(rc('ss100p', '100')), '1-8989-6 1-8990-6 1-8991-4');
});
test('Slope wear plates switch the construction point gage', () => {
  assert.match(bol({ family: 'rc', size: '100', variant: 'rc9', slope: 'plate' }), /1-9025-3/);
  assert.match(bol({ family: 'rc', size: '100', variant: 'rc9', slope: '' }), /1-8985-3 1-9025-3/);
  assert.match(bol({ family: 'ssrc', size: '70', variant: 'ss70', slope: 'plate' }), /GAP/);
});
test('Cast date picks the gib gage, and an unknown date lists both', () => {
  const b = { family: 'barber', size: '100', stab: 'C', land: 'reg' };
  assert.match(bol({ ...b, year: 1987 }), /SK-1504-2A/); assert.match(bol({ ...b, year: 1986 }), /SK-1504-2B/); assert.match(bol({ ...b, year: '' }), /SK-1504-2B SK-1504-2A/);
  assert.match(bol({ family: 'rc', size: '70', variant: 'rc70ll51', year: 1993 }), /1-8982-1 1-8982-2/);
});
test('Barber selection matches the SCT tables', () => {
  const b = (stab, size, land = 'reg') => ({ family: 'barber', stab, size, land });
  assert.equal(bol(b('C', '100', 'comb')), 'SK-1689-6 SK-2546-1 SK-1504-6A');
  assert.equal(bol(b('A', '70', 'wl')), 'SK-1689-3 SK-2546-1 SK-1504-10A');
  assert.equal(bol(b('B', '70', 'd4')), 'SK-1689-10 SK-2546-1 SK-1504-4A');
  assert.equal(bol(b('D', '100')), 'SK-1689-8 SK-2546-2 SK-1504-13');
  assert.equal(bol(b('HD', '100')), 'SK-1689-7 SK-2546-3 SK-1504-11');
  assert.equal(bol(b('9C', '100')), 'SK-1689-11 SK-2546-4 SK-1504-11');
  assert.equal(bol(b('E', '100')), 'SK-2527-1 SK-2548 SK-2264-2');
  assert.equal(bol(b('E', '70')), 'SK-2527-2 SK-2548 SK-2264-1');
  assert.equal(bol(b('C', '125')), 'SK-1689-4 SK-2546-6 SK-1504-3A');
  assert.equal(bol(b('HD', '125')), 'SK-1689-9 SK-2546-5 SK-1504-12');
  assert.equal(bol(b('9C', '125')), 'GAP GAP GAP');
  const col = { 'C 50': 'SK-1503-1', 'C 70': 'SK-1503-4', 'C 100': 'SK-1503-4', 'C 125': 'SK-1560-1', 'D 100': 'SK-1503-7', '9C 100': 'SK-1503-7', 'HD 100': 'SK-1432', 'HD 125': 'SK-1560-2', 'E 70': 'SK-2265', 'E 100': 'SK-2524', 'HD 70': 'GAP', '9C 125': 'GAP' };
  for (const k in col) { const [s, z] = k.split(' '); assert.equal(sf(b(s, z)), col[k], k); }
});
test('Casting codes decode', () => {
  const d = c => { const r = G.decodeCode(c); return r.ok ? [r.set.comp, r.set.family, r.size, r.set.stab, r.set.land, r.set.bowl].join('|') : r.msg; };
  assert.equal(d('B9S-21EA-BX'), 'bolster|barber|100|C|lpc|14x1-1/8');
  assert.equal(d('b9s 58'), 'bolster|barber|100|A|reg|16x1-3/4');
  assert.equal(d('B9S-BC'), 'bolster|barber|100|C|comb|16x2'); // chart alias of AW
  assert.equal(d('F9S-05BN-UA'), 'sideframe|barber|100|C|lpc|');
  assert.equal(d('FGS03'), 'sideframe|barber|125|HD|reg|');
  assert.equal(G.decodeCode('F9S').ok, false); assert.equal(G.decodeCode('X9S01').ok, false); assert.equal(G.decodeCode('F8S01').ok, false);
  assert.ok(G.decodeCode('F9A11').pick); assert.ok(G.decodeCode('B9SSA').partial); assert.ok(G.decodeCode('F9SZZ').partial);
});
test('No bolster design code sits under two bowl sizes, and aliases resolve', () => {
  for (const z in G.BO) { const all = Object.values(G.BO[z]).flatMap(Object.keys); assert.equal(new Set(all).size, all.length, z); }
  const nine = Object.values(G.BO['9']).flatMap(Object.keys);
  for (const a in G.ALIAS9) { assert.ok(!nine.includes(a), a); assert.ok(nine.includes(G.ALIAS9[a]), a); }
});
test('Every offered truck and size gives a list', () => {
  for (const [n, o] of G.COVERAGE) for (const comp of ['bolster', 'sideframe', 'both']) { const r = G.required({ ...o, comp, bowl: '16x2' }); assert.ok(!r.error && r.items.length > 5, n); r.items.forEach(i => assert.ok(!/undefined|NaN|null/.test(JSON.stringify([i.id, i.name, i.src])), n + JSON.stringify(i))); }
});
const T = new Date('2026-06-01T00:00:00'), row = x => ({ id: 'X-1', w_no: 'W841-2', oem_no: '', serial: '', description: '', cal_date: '2026-01-05', in_service_date: '2026-02-01', due_date: '2028-02-01', ...x });
test('Gage states', () => {
  const s = x => G.matchGage('1-8985-2', [row(x)], T).k;
  assert.equal(s({}), 'ok'); assert.equal(s({ in_service_date: '' }), 'shelf'); assert.equal(s({ due_date: '2026-05-01' }), 'overdue'); assert.equal(s({ due_date: '2026-06-20' }), 'soon');
  assert.equal(s({ cal_date: '2018-01-01' }), 'ok'); assert.equal(s({ cal_date: '5/28/0205' }), 'ok'); assert.equal(s({ cal_date: '' }), 'ok');
  assert.equal(s({ due_date: '2026-12-01' }), 'soon'); assert.equal(s({ due_date: '2026-12-02' }), 'ok'); assert.equal(s({ due_date: '' }), 'check'); assert.equal(s({ in_service_date: '2027-01-01' }), 'check'); assert.equal(s({ due_date: '2//2028' }), 'check'); assert.equal(s({ w_no: 'W841-3' }), 'none');
  assert.equal(G.matchGage('1-8982-4', [row({ w_no: 'W862-2' })], T).k, 'verify');
  assert.equal(G.matchGage('1-8989-2', [row({ w_no: 'W857-2', oem_no: '1-8982-2' })], T).k, 'ok'); // W number wins over a mistyped OEM number
  assert.equal(G.matchGage('1-9201', [row({ w_no: '', oem_no: '1-9201' })], T).k, 'ok');
  assert.equal(G.matchGage('1-8985-2', [row({ in_service_date: '' }), row({ id: 'X-2' })], T).k, 'ok'); // best copy wins
});
test('Tracker dates and header parsing', () => {
  assert.equal(G.cleanDate(46054), '2026-02-01'); assert.equal(G.cleanDate('2/1/28'), '2028-02-01'); assert.equal(G.cleanDate('2//2028'), '2//2028'); assert.equal(G.cleanDate('5/28/0205'), '5/28/0205');
  const h = ['COUNT:', 'TS Unique ID#', 'GAGE TYPE:', 'OEM #', 'ID #:', 'GAGE GROUP:', 'CALIBRATION DATE:', 'IN SERVICE DATE:', 'DUE DATE:', 'CALIBRATED BY:'];
  const r = G.trackerFromRows([[], h, [1, 'X-1', 'W678', 'EC-1200', 'S1', 'Roof', 46054, '', '', 'W'], [2, 'X-2']]);
  assert.equal(r.length, 1); assert.equal(r[0].cal_date, '2026-02-01');
  assert.throws(() => G.trackerFromRows([['a']]), /header/); assert.throws(() => G.trackerFromRows([h, [1, 'X', 'W1'], [1, 'X', 'W2']]), /twice/);
});
test('Only ASF and Barber trucks are marked AAR approved', () => {
  assert.deepEqual(Object.entries(G.FAMILIES).filter(([, f]) => f.aar).map(([k, f]) => k + ' ' + f.aar), ['barber T2 Barber', 'rc T1 ASF', 'ssrc T1 ASF', 'rm T1 ASF', 'mc T1 ASF']);
});
test('Each gage reports the characteristics that qualified it', () => {
  const opts = { family: Object.keys(G.FAMILIES), size: G.SIZES.map(s => s.id), stab: G.STABS.map(s => s.id), land: G.LANDS.map(s => s.id), bowl: G.BOWLS.map(b => b.id), liner: ['yes', 'no', ''], year: ['1986', '1987', ''], insert: ['yes', 'no', ''], roof: ['welded', 'snap', ''] };
  const base = { family: 'barber', size: '100', stab: 'C', land: 'reg', bowl: '16x1-3/4', liner: 'yes', year: '1987', insert: 'no', roof: 'welded' };
  const why = (o, id) => { const r = G.qualify(o, opts), n = r.items.findIndex(i => i.id === id); assert.ok(n >= 0, id); return r.by[n].join(' '); };
  const b = { ...base, comp: 'bolster' }, s = { ...base, comp: 'sideframe' };
  assert.equal(why(b, 'SK-1504-2A'), 'family size stab land year'); assert.equal(why(b, 'BOWL-GO 16x1-3/4'), 'bowl'); assert.equal(why(b, 'BOWL-DEPTH lined 16 shallow'), 'bowl liner');
  assert.equal(why(s, 'EC-1157 welded 6 1/2 x 12'), 'size roof'); assert.equal(why(s, 'EC-1200'), '');
  assert.equal(why({ comp: 'sideframe', family: 'tk', size: '100', roof: 'welded' }, 'EC-1157 welded 6 1/2 x 12'), 'size roof'); // offered in one size only
  assert.equal(why({ ...b, liner: '' }, 'BOWL-DEPTH bare 16 shallow'), 'bowl liner');
  /* Every OEM gage traces back to at least one characteristic, and the list matches required() */
  for (const [n, o] of G.COVERAGE) { const x = { ...base, ...o, comp: 'both' }, r = G.qualify(x, opts); assert.deepEqual(r.items, G.required(x).items); r.items.forEach((i, k) => { if (/^OEM/.test(i.group)) assert.ok(r.by[k].length, n + ' ' + (i.id || i.name)); }); }
});

test('ASF, National, Buckeye and Pennsy codes decode from AAR S-II', () => {
  const d = c => { const r = G.decodeCode(c); return [r.set.family, r.size, r.set.variant || '', r.set.bowl || '', r.partial ? 'ask' : ''].join('|'); };
  const want = { 'B9A-61EA-BN': 'rc|100|rc78|16x1-3/4|', B9A58: 'rc|100|rc78|16x1-3/4|', B9A18: 'rc|100|rc9|14x1-1/8|', B9AMM: 'rc|100|rc9|16x2|', B7A04: 'rc|70|rc70|14x1-1/8|', B7A07: 'rc|70|rc70ll53|14x1-1/8|',
    B7A11: 'rc|70|rc70ll51|14x1-1/8|', B7A58: 'ssrc|70||16x1-3/4|', B9A91: 'ssrc|100||16x1-3/4|', B9A90: 'ssrc|100|||', B9APP: 'rm|100||16x2|', B9A94: 'mc|100||16x1-3/4|', B9A96: 'tk|100||16x1-3/4|', B9AAB: 'tk|100|||',
    B9A92: 'ssrc|100||16x1-3/4|ask', BGA52: 'rc|125||16x1-3/4|', B5A01: 'other|50||12x1-1/8|', B9ASA: 'rc|100|||ask', F9A06: 'rc|100|rc9||', F9A08: 'ssrc|100|||', F9A10: 'rm|100|||', F9A11: 'ssrc|100|||ask', F7A03: 'rc|70|rc70ll53||',
    B9N54: 'nat|100||16x1-3/4|', B9N6A: 'nat|100||16x2|', BGN5A: 'nat|125||16x2|', B9N20: 'sm|100||14x1-1/8|', B7N17: 'sm|70|smlow|14x1-1/8|', F7N10: 'sm|70|smstd||', B9B50: 'xcr|100||16x1-3/4|', B7B07: 'other|70||14x1-1/8|',
    B9P58: 'other|100||16x1-3/4|', B9S48: 'barber|100||14x1-1/8|ask' };
  for (const c in want) assert.equal(d(c), want[c], c);
  assert.equal(G.decodeCode('B9A04').alias, '11'); assert.deepEqual(G.decodeCode('F9A11').pick, ['ssrc', 'rm', 'mc']);
});
test('Every AAR chart code gives a truck and size the gage list can use', () => {
  for (const mk in G.AMSTED) for (const k in G.AMSTED[mk]) if (/^[FB][579G]$/.test(k)) for (const c in G.AMSTED[mk][k]) {
    const r = G.decodeCode(k + mk + c), F = G.FAMILIES[r.set.family]; assert.ok(r.ok && F.sizes.includes(r.size), k + mk + c);
    if (r.set.variant) assert.ok(F.variants.some(v => v.id === r.set.variant && v.size === r.size), k + mk + c);
    if (r.set.bowl) assert.ok(G.BOWLS.some(b => b.id === r.set.bowl), k + mk + c);
  }
});
test('Code lookup: every code it offers decodes back to what was picked', () => {
  const all = G.codeList(), ask = {}; assert.ok(all.length > 500); assert.equal(new Set(all.map(x => x.code)).size, all.length);
  for (const x of all) { const d = G.decodeCode(x.code); assert.ok(d.ok && !d.alias && d.set.comp === x.comp && d.size === x.size && (d.set.bowl || '') === x.bowl, x.code);
    const f = G.findCodes(x); assert.equal(f.open, '', x.code); assert.ok(f.list.some(y => y.code === x.code), x.code);
    for (const g of f.groups) { const key = c => { const r = G.decodeCode(c); return JSON.stringify([r.set, r.pick]); }; for (const c of g.codes) assert.equal(key(c), key(g.codes[0]), c); } }
});
test('Code lookup: narrows one question at a time', () => {
  assert.equal(G.findCodes({}).open, 'comp'); assert.equal(G.findCodes({ comp: 'bolster' }).open, 'size');
  const f = G.findCodes({ comp: 'bolster', size: '100', maker: 'S', truck: 'S-2-A', land: 'reg', bowl: '16x1-3/4' }); assert.deepEqual(f.groups.map(g => g.codes), [['B9S58']]);
  const u = G.findCodes({ comp: 'sideframe', size: '100', maker: 'S', truck: 'S-2-C', land: '' }); assert.ok(u.groups.length > 1); assert.ok(u.list.some(x => x.code === 'F9S05'));
  assert.ok(!G.codeList().some(x => x.code === 'B9S27' || x.code === 'B9A04'));
});
