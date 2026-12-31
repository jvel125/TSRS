/* Receives the Gage Tracker .xlsx from the Google Drive script and updates the portal's gages table.
   The parsing functions are copies of the ones in portal/gage-data.js and portal/gages.js; a test keeps them identical. */
const DAY = 86400000;
function cleanDate(v) {
  if (v === null || v === undefined || v === '') return '';
  const pad = n => String(n).padStart(2, '0');
  if (typeof v === 'number' || /^\d{5}(\.\d+)?$/.test(String(v))) return new Date(Math.round((Number(v) - 25569) * DAY)).toISOString().slice(0, 10);
  const s = String(v).trim();
  if (/^\d{4}-\d\d-\d\d/.test(s)) return s.slice(0, 10);
  const m = s.match(/^(\d{1,2})\/(\d{1,2})\/(\d{2}|\d{4})$/);
  if (m) { const y = m[3].length === 2 ? 2000 + Number(m[3]) : Number(m[3]); if (y >= 2000 && y < 2100 && m[1] >= 1 && m[1] <= 12 && m[2] >= 1 && m[2] <= 31) return `${y}-${pad(m[1])}-${pad(m[2])}`; }
  return s;
}
const unx = s => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n)).replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16))).replace(/&amp;/g, '&');
const texts = x => [...x.replace(/<rPh[\s\S]*?<\/rPh>/g, '').matchAll(/<t(?:\s[^>]*)?>([\s\S]*?)<\/t>/g)].map(m => unx(m[1])).join('');
function sheetRows(sheetXml, sharedXml) {
  const shared = sharedXml ? [...sharedXml.matchAll(/<si>([\s\S]*?)<\/si>/g)].map(m => texts(m[1])) : [];
  return [...sheetXml.matchAll(/<row\b[^>]*?(?:\/>|>([\s\S]*?)<\/row>)/g)].map(rm => {
    const row = [];
    for (const c of (rm[1] || '').matchAll(/<c\b([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g)) {
      const ref = (c[1].match(/\br="([A-Z]+)\d+"/) || [])[1]; if (!ref || !c[2]) continue;
      const col = [...ref].reduce((n, ch) => n * 26 + ch.charCodeAt(0) - 64, 0) - 1, t = (c[1].match(/\bt="(\w+)"/) || [])[1];
      const v = (c[2].match(/<v[^>]*>([\s\S]*?)<\/v>/) || [])[1];
      row[col] = t === 's' ? shared[+v] : t === 'inlineStr' ? texts(c[2]) : v === undefined ? '' : t === 'str' ? unx(v) : t === 'e' ? '' : Number(v);
    }
    return row;
  });
}
const COLS = [['id', /unique id/i], ['w_no', /gage type/i], ['oem_no', /^oem/i], ['serial', /^id #/i], ['description', /gage group/i], ['cal_date', /^calibration date/i],
  ['in_service_date', /in service/i], ['due_date', /^due date/i], ['calibrated_by', /calibrated by/i]];
function trackerFromRows(rows) {
  const h = rows.findIndex(r => r.some(c => /unique id/i.test(String(c || ''))));
  if (h < 0) throw new Error('Could not find the "TS Unique ID#" header row.');
  const at = {}; COLS.forEach(([k, re]) => { at[k] = rows[h].findIndex(c => re.test(String(c || '').trim())); });
  const missing = COLS.filter(([k]) => at[k] < 0 && k !== 'calibrated_by').map(([k]) => k);
  if (missing.length) throw new Error('Tracker columns not found: ' + missing.join(', '));
  const out = [], seen = new Set();
  rows.slice(h + 1).forEach(r => {
    const o = {}; COLS.forEach(([k]) => { const v = at[k] < 0 ? '' : r[at[k]]; o[k] = /_date$/.test(k) ? cleanDate(v) : String(v === undefined || v === null ? '' : v).replace(/\s+/g, ' ').trim(); });
    if (!o.id || !(o.w_no || o.oem_no || o.serial || o.description)) return;
    if (seen.has(o.id)) throw new Error(`Tracker lists ${o.id} twice. Fix the tracker and upload again.`);
    seen.add(o.id); out.push(o);
  });
  if (!out.length) throw new Error('No gages found in the tracker.');
  return out;
}
async function unzip(buf, names) {
  const dv = new DataView(buf), u8 = new Uint8Array(buf), out = {}; let e = buf.byteLength - 22;
  while (e >= 0 && dv.getUint32(e, true) !== 0x06054b50) e--;
  if (e < 0) throw new Error('That is not an Excel (.xlsx) file.');
  let p = dv.getUint32(e + 16, true);
  for (let n = dv.getUint16(e + 10, true); n--;) {
    const method = dv.getUint16(p + 10, true), size = dv.getUint32(p + 20, true), nl = dv.getUint16(p + 28, true), lo = dv.getUint32(p + 42, true);
    const name = new TextDecoder().decode(u8.subarray(p + 46, p + 46 + nl));
    p += 46 + nl + dv.getUint16(p + 30, true) + dv.getUint16(p + 32, true);
    if (!names.test(name)) continue;
    const at = lo + 30 + dv.getUint16(lo + 26, true) + dv.getUint16(lo + 28, true), raw = u8.slice(at, at + size);
    out[name] = method === 0 ? new TextDecoder().decode(raw) : await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();
  }
  return out;
}
async function readTracker(buf) {
  const z = await unzip(buf, /^xl\/(sharedStrings\.xml|worksheets\/[^/]+\.xml)$/);
  const sheets = Object.keys(z).filter(k => /worksheets/.test(k)).sort((a, b) => a.localeCompare(b, 'en', { numeric: true })); let err;
  for (const s of sheets) try { return trackerFromRows(sheetRows(z[s], z['xl/sharedStrings.xml'])); } catch (e) { err = err && !/header row/.test(err.message) ? err : e; }
  throw err || new Error('No sheets found in that file.');
}

/* A bad file must never empty the portal: refuse one that drops more gages than this at once. */
const MAX_DROP = 10, MAX_BYTES = 5e6;
/* Standing rule: nothing from a Draft or Archive folder in Google Drive ever reaches the portal.
   No folder list means the rule cannot be checked, so that is refused too. */
const BLOCKED = /draft|archiv/i;
function checkFolders(header) {
  let f; try { f = JSON.parse(decodeURIComponent(header || '')); } catch (e) {}
  if (!Array.isArray(f) || !f.length || !f.every(n => typeof n === 'string')) throw new Error('Could not confirm which Google Drive folder the tracker is in. Nothing was changed.');
  const bad = f.find(n => BLOCKED.test(n));
  if (bad) throw new Error(`The tracker is in the "${bad.slice(0, 80)}" folder. The portal never uses Draft or Archive files. Nothing was changed.`);
}
const hex = async s => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)))].map(b => b.toString(16).padStart(2, '0')).join('');
const reply = (status, body) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } });

/* env: { url, key, tokenHash }. Only the token's hash is stored here; the token itself is in the Google script. */
async function handle(req, env, fetcher = fetch) {
  if (req.method !== 'POST') return reply(405, { error: 'POST only' });
  if (await hex(req.headers.get('x-sync-token') || '') !== env.tokenHash) return reply(401, { error: 'Bad sync token' });
  const db = async (path, method, body, prefer) => {
    const r = await fetcher(`${env.url}/rest/v1/${path}`, { method, headers: { apikey: env.key, authorization: `Bearer ${env.key}`, 'content-type': 'application/json', ...(prefer && { prefer }) }, body: body && JSON.stringify(body) });
    if (!r.ok) throw Object.assign(new Error('Database error: ' + (await r.text()).slice(0, 200)), { db: true });
    return r;
  };
  const at = new Date().toISOString(), note = o => db('gage_sync?on_conflict=id', 'POST', [{ id: 1, checked_at: at, ...o }], 'resolution=merge-duplicates');
  try {
    checkFolders(req.headers.get('x-drive-folders'));
    const buf = await req.arrayBuffer();
    if (!buf.byteLength || buf.byteLength > MAX_BYTES) throw new Error('The tracker file is empty or too large.');
    const rows = await readTracker(buf), keep = new Set(rows.map(r => r.id));
    const gone = (await (await db('gages?select=id', 'GET')).json()).map(r => r.id).filter(id => !keep.has(id));
    if (gone.length > MAX_DROP) throw new Error(`The sheet is missing ${gone.length} gages that are in the portal. Nothing was changed. If that is correct, load the file by hand.`);
    await db('gages?on_conflict=id', 'POST', rows.map(r => ({ ...r, updated_at: at })), 'resolution=merge-duplicates');
    if (gone.length) await db(`gages?id=in.(${encodeURIComponent(gone.map(x => JSON.stringify(x)).join(','))})`, 'DELETE');
    await note({ synced_at: at, error: '' });
    return reply(200, { ok: true, gages: rows.length, removed: gone });
  } catch (e) {
    if (!e.db) await note({ error: e.message }).catch(() => {});
    return reply(e.db ? 502 : 422, { error: e.message });
  }
}
export { handle, readTracker, cleanDate, sheetRows, trackerFromRows };
