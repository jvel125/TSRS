import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import zlib from 'node:zlib'; import crypto from 'node:crypto';
import { handle } from '../supabase/functions/gage-sync/sync.js';

const H = ['COUNT:', 'TS Unique ID#', 'GAGE TYPE:', 'OEM #', 'ID #:', 'GAGE GROUP:', 'CALIBRATION DATE:', 'IN SERVICE DATE:', 'DUE DATE:', 'CALIBRATED BY:'];
const xml = rows => '<sheetData>' + rows.map((r, y) => `<row r="${y + 1}">` + r.map((v, x) => `<c r="${String.fromCharCode(65 + x)}${y + 1}" t="inlineStr"><is><t>${v}</t></is></c>`).join('') + '</row>').join('') + '</sheetData>';
function xlsx(rows) {
  const name = Buffer.from('xl/worksheets/sheet1.xml'), raw = Buffer.from(xml(rows)), d = zlib.deflateRawSync(raw), l = Buffer.alloc(30), c = Buffer.alloc(46), e = Buffer.alloc(22);
  l.writeUInt32LE(0x04034b50, 0); l.writeUInt16LE(8, 8); l.writeUInt16LE(name.length, 26);
  c.writeUInt32LE(0x02014b50, 0); c.writeUInt16LE(8, 10); c.writeUInt32LE(d.length, 20); c.writeUInt16LE(name.length, 28);
  e.writeUInt32LE(0x06054b50, 0); e.writeUInt16LE(1, 10); e.writeUInt32LE(30 + name.length + d.length, 16);
  return Buffer.concat([l, name, d, c, name, e]);
}
const list = n => Array.from({ length: n }, (_, i) => [i + 1, 'X-' + (i + 1), 'W678', '', 'S' + i, 'Gage', '', '2/1/26', '2/1/28', 'W']);
const env = { url: 'http://db', key: 'k', tokenHash: crypto.createHash('sha256').update('good').digest('hex') };
async function run(body, have, token = 'good') {
  const calls = [];
  const fetcher = async (u, o) => { calls.push({ u, m: o.method, b: o.body && JSON.parse(o.body) }); return new Response(o.method === 'GET' ? JSON.stringify(have.map(id => ({ id }))) : null, { status: 200 }); };
  const r = await handle(new Request('http://f', { method: 'POST', headers: { 'x-sync-token': token }, body }), env, fetcher);
  return { status: r.status, j: await r.json(), calls };
}
test('Sync writes every row, removes dropped gages and records success', async () => {
  const r = await run(xlsx([[], H, ...list(12)]), ['X-1', 'OLD "1"']);
  assert.equal(r.status, 200); assert.equal(r.j.gages, 12); assert.deepEqual(r.j.removed, ['OLD "1"']);
  assert.equal(r.calls[1].b.length, 12); assert.equal(r.calls[1].b[0].due_date, '2028-02-01'); assert.equal(r.calls[2].m, 'DELETE'); assert.equal(r.calls[3].b[0].error, '');
});
test('Wrong token touches nothing', async () => { const r = await run(xlsx([H, ...list(2)]), [], 'bad'); assert.equal(r.status, 401); assert.equal(r.calls.length, 0); });
test('Bad files never change the gages', async () => {
  for (const [f, have, msg] of [[Buffer.from('nope, not a workbook at all'), [], /not an Excel/], [xlsx([['a']]), [], /header row/], [xlsx([H, ...list(1), ...list(1)]), [], /twice/], [xlsx([H, ...list(1)]), Array.from({ length: 30 }, (_, i) => 'X-' + (i + 1)), /missing 29/]]) {
    const r = await run(f, have); assert.equal(r.status, 422); assert.match(r.j.error, msg);
    assert.ok(r.calls.every(c => c.m === 'GET' || c.u.includes('gage_sync'))); assert.match(r.calls.at(-1).b[0].error, msg); assert.ok(!('synced_at' in r.calls.at(-1).b[0]));
  }
});
test('Sync reads the sheet exactly as the portal does', () => {
  const sync = fs.readFileSync(new URL('../supabase/functions/gage-sync/sync.js', import.meta.url), 'utf8'), rules = fs.readFileSync(new URL('../portal/gage-data.js', import.meta.url), 'utf8');
  for (const [a, b] of [['function cleanDate(v) {', '/* Status runs'], ['const unx = s =>', '/* Truck set used']]) { const part = rules.slice(rules.indexOf(a), rules.indexOf(b)).trim(); assert.ok(part.length > 400 && sync.includes(part)); }
});
