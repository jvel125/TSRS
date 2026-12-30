const test = require('node:test'), assert = require('node:assert');
const S = require('../portal/gage-sheet.js'), G = require('../portal/gage-data.js');
const data = (rows, x) => ({ date: 'Jan 1, 2027', stamp: '', title: 'B9S-58  Bolster', aar: 'AAR approved: T2 Barber', aarOk: true, verdict: 'Ready', detail: '', tone: 'ok', traits: [{ label: 'Bowl', value: '16 in (x) \\ é', open: true }], kit: 'Rule', notes: [], groups: [{ name: 'OEM: bolster', rows }], ...x });
test('The summary sheet is a valid one page PDF for every truck, even with nothing answered', () => {
  for (const [n, o] of G.COVERAGE) {
    const r = G.required({ ...o, comp: 'both', bowl: '', land: o.stab ? 'reg' : '' }), rows = r.items.filter(i => !i.support).map(i => ({ ts: 'TS-000', serial: '00000000', name: i.name, cond: i.cond || i.when || '', no: i.id || '', by: 'Barber S-2, 100/110 ton, S-2-HD, Regular land, Cast before 1-1-87', status: 'Owned, not in service', due: 'No due date in tracker', tone: 'wa' }));
    const pdf = S.make(data(rows, { notes: r.notes, traits: Array(11).fill({ label: 'Outboard pocket sidewall', value: 'Not sure, all possibilities listed', open: true }) })), s = Buffer.from(pdf).toString('latin1');
    assert.ok(pdf.bottom <= S.END && pdf.scale >= .7, `${n} ${pdf.bottom} at ${pdf.scale}`); assert.match(s, /\/Count 1 /);
    [...s.slice(s.indexOf('xref')).matchAll(/(\d{10}) 00000 n/g)].forEach((m, i) => assert.ok(s.startsWith(`${i + 1} 0 obj`, +m[1])));
  }
});
test('Text is escaped and long words are broken', () => {
  const s = Buffer.from(S.make(data([]))).toString('latin1'); assert.ok(s.includes('(16 in \\(x\\) \\\\ e) Tj'));
  S.wrap('X'.repeat(80) + ' yes', 50, 9).forEach(l => assert.ok(S.width(l, 9) <= 50));
});
