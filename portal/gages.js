/* Gage verification view. Rules live in gage-data.js; the tracker lives behind sign-in (Supabase "gages" table). */
const GageUI = (() => {
  const G = GageRules, LS = 'tsrs_gages_v1', $ = id => document.getElementById(id);
  const FIELDS = ['id', 'w_no', 'oem_no', 'serial', 'description', 'cal_date', 'in_service_date', 'due_date', 'calibrated_by'];
  const blank = () => ({ comp: 'bolster', family: '', size: '', variant: '', stab: '', land: '', year: '', bowl: '', liner: '', slope: '', wall: '', insert: '', roof: '' });
  let tracker = [], stamp = '', drive = null, at = 0, where = '', view = 'check', sel = blank(), done = new Set(), openK = '', dec = null, onlyOpen = false, q = '', tf = 'all', built = false, seq = 0, assumed = new Set(), find = null, offOpen = null, trackAll = false;  /* find = answers of an open code lookup */

  /* ── DATA ── */
  async function load() {
    if (!can('gages')) return;
    const my = ++seq; tracker = []; where = ''; stamp = '';
    const [{ data, error }, st] = await Promise.all([sb.from('gages').select('*').order('id'), sb.from('gage_sync').select('*')]);
    if (my !== seq) return;
    drive = !st.error && st.data && st.data[0] || null; at = Date.now();
    if (!error) { tracker = data || []; where = 'shared'; stamp = tracker.reduce((m, r) => r.updated_at > m ? r.updated_at : m, ''); }
    else {
      /* Table not created yet: keep the tracker in this browser only, so the tool can still be used */
      where = /PGRST205|42P01/.test(error.code || '') ? 'local' : 'error';
      if (where === 'local') try { const s = JSON.parse(localStorage.getItem(LS) || 'null'); if (s) { tracker = s.rows; stamp = s.at; } } catch (e) {}
    }
    if (built) render();
  }
  /* Quiet re-check, so a page left open follows the Google Drive sync */
  async function refresh() {
    if (where !== 'shared' || Date.now() - at < 60000 || document.hidden) return;
    const my = seq; at = Date.now();
    const st = await sb.from('gage_sync').select('*'), now = !st.error && st.data && st.data[0];
    if (my !== seq || !now || (drive && now.synced_at === drive.synced_at && now.error === drive.error)) return;
    const { data, error } = await sb.from('gages').select('*').order('id');
    if (my !== seq || error) return;
    drive = now; tracker = data; stamp = tracker.reduce((m, r) => r.updated_at > m ? r.updated_at : m, '');
    if (built && !$('gageView').contains(document.activeElement)) render(); else if (built) header();
  }
  setInterval(() => { if (document.body.classList.contains('gage-mode')) refresh(); }, 120000);
  document.addEventListener('visibilitychange', () => { if (document.body.classList.contains('gage-mode')) refresh(); });
  function clear() { seq++; assumed.clear(); drive = null; tracker = []; stamp = ''; where = ''; sel = blank(); done.clear(); openK = ''; dec = null; q = ''; try { localStorage.removeItem(LS); } catch (e) {} if (built) { build(); render(); } }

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
  async function readTracker(file) {
    const z = await unzip(await file.arrayBuffer(), /^xl\/(sharedStrings\.xml|worksheets\/[^/]+\.xml)$/);
    const sheets = Object.keys(z).filter(k => /worksheets/.test(k)).sort((a, b) => a.localeCompare(b, 'en', { numeric: true })); let err;
    for (const s of sheets) try { return G.trackerFromRows(G.sheetRows(z[s], z['xl/sharedStrings.xml'])); } catch (e) { err = err && !/header row/.test(err.message) ? err : e; }
    throw err || new Error('No sheets found in that file.');
  }
  async function upload(input) {
    const f = input.files[0]; input.value = ''; if (!f || !can('gages', 'edit')) return;
    /* A browser cannot see which Drive folder a file came from, so ask */
    if (!confirm('Is this the current Gage Tracker?\n\nNever load a copy from a Draft or Archive folder.')) return;
    try {
      const rows = await readTracker(f), at = new Date().toISOString(), keep = new Set(rows.map(r => r.id)), gone = tracker.filter(r => !keep.has(r.id)).map(r => r.id);
      if (gone.length && !confirm(`This file has ${rows.length} gages and no longer lists ${gone.length} now in the portal (${gone.slice(0, 5).join(', ')}${gone.length > 5 ? ', …' : ''}). Remove them from the portal?`)) return;
      const clean = rows.map(r => ({ ...Object.fromEntries(FIELDS.map(k => [k, r[k]])), updated_at: at }));
      if (where === 'shared') {
        const { error } = await sb.from('gages').upsert(clean); if (error) throw new Error('Could not save to the portal: ' + error.message);
        if (gone.length) { const d = await sb.from('gages').delete().in('id', gone); if (d.error) throw new Error('Gages saved, but old rows were not removed: ' + d.error.message); }
      } else if (where === 'local') localStorage.setItem(LS, JSON.stringify({ rows: clean, at }));
      else throw new Error('The portal could not reach the gage table. Reload and try again.');
      tracker = clean; stamp = at; render(); toast(`${rows.length} gages loaded`);
    } catch (e) { console.error(e); alert(e.message); if (where === 'shared') load(); }
  }

  /* ── VIEW ── */
  const fmtDate = s => s ? new Date(s.length === 10 ? s + 'T00:00:00' : s).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : '';

  function build() {
    $('gageView').innerHTML = `
      <div class="gv-head"><div class="sh-chips rf-pick" id="gvTabs" role="group" aria-label="Gage section"><button class="sh-chip" data-v="check">Check a casting</button><button class="sh-chip" data-v="coverage">Coverage</button><button class="sh-chip" data-v="tracker">Tracker</button></div>
        <div class="gv-tracker"><span id="gvStamp"></span><button class="gv-btn" id="gvUp">Update from tracker</button><input type="file" id="gvFile" accept=".xlsx" hidden/></div></div>
      <div class="gv-body" id="gvBody"></div>`;
    $('gvTabs').onclick = e => { const b = e.target.closest('button'); if (b) { view = b.dataset.v; render(); } };
    $('gvUp').onclick = () => $('gvFile').click();
    $('gvFile').onchange = e => upload(e.target);
    built = true;
  }
  const STALE_HOURS = 36;
  function header() {
    const n = `${tracker.length} gages`, el = $('gvStamp'), on = drive && drive.checked_at, late = on && Date.now() - new Date(drive.checked_at) > STALE_HOURS * 3600000;
    const when = s => new Date(s).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
    const bad = on && where === 'shared' && (drive.error ? `Google Drive sync problem: ${drive.error}` : late ? `Google Drive sync has not run since ${when(drive.checked_at)}` : '');
    el.classList.toggle('bad', !!bad); el.parentNode.classList.toggle('quiet', !bad && !!tracker.length && view !== 'tracker');  /* phones show the date on the Tracker tab only, unless something is wrong */
    el.textContent = where === 'error' ? 'Could not load the gage table' : bad ? bad : !tracker.length ? where ? 'No tracker loaded yet' : 'Loading…' : on ? `${n}, synced from Google Drive ${when(stamp)}` : `${n}, updated ${fmtDate(stamp)}${where === 'local' ? ' (this browser only)' : ''}`;
    $('gvUp').hidden = !!on && !bad;  /* the manual button is only a backup once the sync is running */
  }
  function render() {
    $('gvTabs').querySelectorAll('button').forEach(b => { b.classList.toggle('on', b.dataset.v === view); b.setAttribute('aria-pressed', b.dataset.v === view); });
    header();
    ({ check: renderCheck, coverage: renderCoverage, tracker: renderTracker })[view]();
  }

  function renderCheck() {
    const b = $('gvBody');
    b.innerHTML = `<div class="gv-check"><div class="gv-panel gv-form-panel"><form class="gv-form" id="gvForm" onsubmit="return false">
        <div><label for="gvCode">AAR casting code</label><input id="gvCode" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="Example: B9S-58" value="${esc(dec ? dec.raw : '')}"/><div class="gv-msg" id="gvMsg"></div>
          <button type="button" class="gv-btn gv-wide" id="gvFind" aria-expanded="false"></button></div>
        <div id="gvPicks"></div>
        <button type="button" class="gv-btn" id="gvReset">Start over</button></form></div>
      <div class="gv-panel" id="gvOut"></div></div>`;
    $('gvCode').oninput = e => {
      const v = e.target.value; find = null; dec = G.decodeCode(v); if (dec) dec.raw = v; if (dec && dec.ok) assumed.clear();
      if (dec && dec.ok) { sel = { ...blank(), ...dec.set }; openK = ''; done = new Set(Object.keys(dec.set).filter(k => !(dec.partial && k === 'family'))); }
      picks(); result();
    };
    $('gvFind').onclick = () => { find = find ? null : { comp: sel.comp === 'both' ? undefined : sel.comp }; spot = ''; picks(); result(); if (find) { focusOpen(true); } };
    $('gvReset').onclick = () => { find = null; assumed.clear(); sel = blank(); done.clear(); openK = ''; dec = null; renderCheck(); };
    $('gvPicks').onclick = e => {
      const fa = e.target.closest('[data-find]'), fe = e.target.closest('[data-fedit]'), fc = e.target.closest('[data-code]');
      const sp = e.target.closest('[data-spot]');
      if (e.target.closest('[data-type]')) { find = null; picks(); result(); $('gvCode').focus(); return $('gvCode').scrollIntoView({ block: 'center' }); }
      if (e.target.closest('[data-ask]')) return focusOpen();
      if (sp) { spot = sp.dataset.spot; picks(); const b = $('gvPicks').querySelector(`button[data-spot="${spot}"]`); return b.focus({ preventScroll: true }); }
      if (fa || fe) spot = '';
      if (fa) { find = { ...find, [fa.dataset.find]: fa.dataset.val }; picks(); result(); return focusOpen(); }
      if (fe) { const ks = ['comp', 'size', 'maker', 'truck', 'land', 'bowl']; find = Object.fromEntries(Object.entries(find).filter(([k]) => ks.indexOf(k) < ks.indexOf(fe.dataset.fedit))); picks(); result(); return focusOpen(); }
      if (fc) return useCode(fc.dataset.code, fc.dataset.unread === '1');
      const c = e.target.closest('[data-comp]'), o = e.target.closest('[data-set]'), ed = e.target.closest('[data-edit]');
      if (c) { sel.comp = c.dataset.comp; openK = ''; picks(); result(); }
      else if (o) answer(o.dataset.set, o.dataset.val);
      else if (ed) { openK = openK === ed.dataset.edit ? '' : ed.dataset.edit; picks(); focusOpen(); }
    };
    $('gvPicks').addEventListener('toggle', e => { if (e.target.matches('.gv-map') && e.target.isConnected) mapOpen = e.target.open; }, true);
    picks(); result();
  }

  /* Apply a looked-up code to the gage list. unread = the details are right but the exact code is not known, so no code is claimed */
  function useCode(code, unread) {
    const d = G.decodeCode(code); find = null; assumed.clear(); openK = '';
    sel = { ...blank(), ...d.set }; done = new Set(Object.keys(d.set).filter(k => !(d.partial && k === 'family')));
    dec = unread ? null : { ...d, raw: code.slice(0, 3) + '-' + code.slice(3), found: true }; $('gvCode').value = dec ? dec.raw : '';
    picks(); result(); focusOpen();
  }
  /* Where the markings are. Own simplified drawings, not to scale. Locations follow AAR S-312 and S-314 and the Barber marking diagrams; the bolster spot beside the side bearing pad is from a casting in the shop.
     Each spot: name, where and what, then marks as [view, badge x, badge y, [x, y, w, h, optional]...] */
  const RAISED = 'Raised letters about 1 in tall, nine characters. You only need the first five.';
  const MARKS = {
    bolster: { ex: ['B9S-21', 'EA-BX'], views: [['Top of bolster', 124]], spots: {
      code: ['Casting code', `On top, near one end. It can also be at the very tip, or beside the side bearing pad, so check both ends. ${RAISED}`, [0, 294, 11, [289, 40, 9, 44], [303, 46, 7, 32, 1], [229, 42, 8, 40, 1]]],
      maker: ['Maker mark', 'On top, near the other end from the code. This is the foundry that poured it, which may not be the truck designer.', [0, 24, 113, [19, 73, 10, 10]]],
      pattern: ['Pattern number', 'On top, near the other end from the code. This is the foundry\'s own number, so don\'t type it in the code box.', [0, 24, 11, [19, 36, 10, 32]]],
      date: ['Date cast', 'Month and year. On top, between the side bearing pad and the wedge pockets.', [0, 76, 11, [72, 36, 8, 20], [72, 68, 8, 20]]],
      serial: ['Serial number', 'On top beside the wedge pockets, usually at the code end. It can also be on the side wall.', [0, 247, 113, [243, 66, 8, 24]]],
      id: ['AAR ID', 'The letters AAR, the steel grade and a number. This is not the casting code. Castings made before July 1980 may not have it.', [0, 247, 11, [243, 34, 8, 26]]] } },
    sideframe: { ex: ['F9S-07', 'AN-UA'], views: [['Outside face', 138], ['Inside face', 138]], spots: {
      code: ['Casting code', `Outside face, along the top, to the right of center. ${RAISED}`, [0, 216, 11, [198, 31, 36, 9]]],
      truck: ['Truck type', 'Outside face, above the center opening. Some have it below the opening instead. Combination frames may not have it.', [0, 160, 11, [138, 31, 44, 9], [138, 112, 44, 9, 1]]],
      maker: ['Maker mark', 'Outside face, top left. This is the foundry that poured it, which may not be the truck designer.', [0, 62, 11, [57, 31, 10, 10]]],
      pattern: ['Pattern number', 'Outside face, along the top, to the left of center. This is the foundry\'s own number, so don\'t type it in the code box.', [0, 102, 11, [88, 31, 28, 9]]],
      date: ['Date cast', 'Month and year. Outside face, top right.', [0, 262, 11, [249, 31, 26, 9]]],
      serial: ['Serial number', 'Inside face, top right.', [1, 259, 11, [243, 31, 32, 9]]],
      id: ['AAR ID', 'Inside face, above the center opening. The letters AAR, the steel grade and a number. This is not the casting code. Castings made before July 1980 may not have it.', [1, 160, 11, [138, 31, 44, 9], [194, 31, 34, 9, 1]]] } }
  };
  const SHAPE = {
    bolster: () => '<path class="b" d="M8 32h22v-7h7v7h28v-7h7c3 7 9 9 18 9h140c9 0 15-2 18-9h7v7h28v-7h7v7h22v60h-22v7h-7v-7h-28v7h-7c-3-7-9-9-18-9H90c-9 0-15 2-18 9h-7v-7H37v7h-7v-7H8z"/><path class="h" d="M38 32h22v14H38zM38 78h22v14H38zM260 32h22v14h-22zM260 78h22v14h-22z"/><path class="l" d="M92 42h24v40H92zM200 42h24v40h-24z"/><circle class="l" cx="160" cy="62" r="25"/><circle class="h" cx="160" cy="62" r="4"/>',
    sideframe: v => '<path class="b" d="M34 26h252c16 0 26 16 26 36 0 12-7 24-15 32l-4-34h-28v32h-14l-38 34H107L69 92H55V60H27l-4 34C15 86 8 74 8 62c0-20 10-36 26-36z"/><path class="h" d="M80 47h38c5 0 7 3 7 7v42c0 5-4 6-8 3L77 58c-5-5-3-11 3-11zM240 47h-38c-5 0-7 3-7 7v42c0 5 4 6 8 3l40-41c5-5 3-11-3-11zM136 47h48v58h-48z"/>' + (v ? '<path class="l" d="M98 92l26 17-4 7-27-17zM222 92l-26 17 4 7 27-17z"/>' : '')
  };
  const shape = (c, v, h, inner, label) => `<svg viewBox="0 0 320 ${h}" ${label ? `role="img" aria-label="${esc(label)}"` : 'aria-hidden="true"'}>${SHAPE[c](v)}${inner || ''}</svg>`;
  let spot = '', mapOpen = true;
  function markMap(comp, open) {
    const m = MARKS[comp], ks = Object.keys(m.spots), on = m.spots[spot] ? spot : open === 'maker' ? 'maker' : open === 'truck' && m.spots.truck ? 'truck' : 'code', [name, text] = m.spots[on];
    const layer = v => [...ks.filter(k => k !== on), on].filter(k => m.spots[k][2][0] === v).map(k => {
      const [, x, y, ...bars] = m.spots[k][2], b = bars[0];
      return `<g class="mk${k === on ? ' on' : ''}" data-spot="${k}"><path d="M${x} ${y}V${y < 60 ? b[1] : b[1] + b[3]}"/>${bars.map(([bx, by, w, h, opt]) => `<rect x="${bx}" y="${by}" width="${w}" height="${h}" rx="3"${opt ? ' class="opt"' : ''}/>`).join('')}<circle cx="${x}" cy="${y}" r="10"/><text x="${x}" y="${y + 4.5}">${ks.indexOf(k) + 1}</text></g>`;
    }).join('');
    return `<details class="gv-map"${mapOpen ? ' open' : ''}><summary>Where to look on the ${comp === 'bolster' ? 'bolster' : 'side frame'}</summary>
      <div class="gv-mvs">${m.views.map(([l, h], v) => `<div class="gv-mv"><span>${l}</span>${shape(comp, v, h, layer(v), `${l}. ${ks.filter(k => m.spots[k][2][0] === v).map(k => `${ks.indexOf(k) + 1} ${m.spots[k][0]}`).join(', ')}`)}</div>`).join('')}</div>
      <div class="gv-spots" role="group" aria-label="Markings">${ks.map((k, i) => `<button type="button" data-spot="${k}" class="${k === on ? 'on' : ''}" aria-pressed="${k === on}"><b>${i + 1}</b>${m.spots[k][0]}</button>`).join('')}</div>
      <div class="gv-spot" aria-live="polite"><strong>${name}</strong> ${esc(text)}${m.spots[on][2].some(b => b[4]) ? ' <span class="gv-dash">Dashed: other places it can be.</span>' : ''}${on === 'code' ? `<div class="gv-cast" aria-label="Example: ${m.ex.join('')}"><b>${m.ex[0]}</b>${m.ex[1]}</div><div class="gv-rd"><button type="button" class="gv-opt" data-type="1">I can read it</button><button type="button" class="gv-opt" data-ask="1">I can't read it</button></div>` : ''}</div>
      <div class="gv-msg">Simple drawing, not to scale. Places can vary by maker and age.</div></details>`;
  }
  /* Code lookup: answer what the casting is, and the code builds up as you go */
  function finder() {
    const f = G.findCodes(find), one = k => { const s = new Set(f.list.map(x => x.code.slice(...k))); return s.size === 1 ? [...s][0] : ''; }, got = k => f.qs.some(x => x.k === k && x.answer !== undefined) || !f.open;
    const cells = [['Part', got('comp') && one([0, 1])], ['Bearing', got('size') && one([1, 2])], ['Designer', got('maker') && one([2, 3])], ['Design', !f.open && one([3, 5])]];
    const n = f.list.length, many = !f.open && f.groups.some(g => g.codes.length > 1);
    return (find.comp ? markMap(find.comp, f.open) : '') + `<div class="gv-code" role="img" aria-label="Code so far: ${cells.map(c => c[1] || 'blank').join(' ')}">${cells.map(([l, v], i) => `<span class="${v ? 'on' : ''}"><b>${v || (i === 3 ? '- -' : '-')}</b>${l}</span>`).join('')}</div>`
      + f.qs.map(x => x.k === f.open
        ? `<div class="gv-q open" role="group" aria-label="${esc(x.label)}"><div class="gv-ql">${esc(x.label)}</div><div class="gv-opts">${x.list.map(o => `<button type="button" class="gv-opt" data-find="${x.k}" data-val="${esc(o.id)}">${x.k === 'comp' ? shape(o.id, 0, o.id === 'bolster' ? 124 : 138) : ''}${esc(o.label)}</button>`).join('')}</div></div>`
        : `<button type="button" class="gv-q gv-ans" data-fedit="${x.k}"><span class="gv-ql">${esc(x.label)}</span><span class="gv-av">${esc(x.list.find(o => o.id === x.answer).label)}</span><span class="gv-ch">Change</span></button>`).join('')
      + (f.open ? '' : `<div class="gv-q open" role="group" aria-label="Matching codes"><div class="gv-ql">${n === 1 ? 'This is the code. Tap to use it' : `${n} codes match. Tap the one on the casting`}</div>${f.groups.map(g => `<div class="gv-cg"><div class="gv-sub">${esc(g.label)}</div><div class="gv-codes">${g.codes.map(c => `<button type="button" class="gv-opt" data-code="${c}">${c.slice(0, 3)}-${c.slice(3)}</button>`).join('')}</div>${g.codes.length > 1 ? `<button type="button" class="gv-opt gv-unread" data-code="${g.codes[0]}" data-unread="1">Can't read the last two characters</button>` : ''}</div>`).join('')}<div class="gv-msg">${many ? 'Codes listed together need the same gages. ' : ''}Check the code against the one cast on the part. Superseded and special design codes are not listed.</div></div>`);
  }

  /* Questions for the current choices, in order. A question may offer "Not sure" ('' = list every possibility). */
  function questions() {
    const F = G.FAMILIES[sel.family], abc = ['A', 'B', 'C'].includes(sel.stab), out = [], add = (k, label, list, unsure) => out.push({ k, label, list: unsure ? [...list, { id: '', label: unsure }] : list });
    const both = 'Not sure (list both)', yn = [{ id: 'yes', label: 'Yes' }, { id: 'no', label: 'No' }];
    add('family', 'Truck type', Object.entries(G.FAMILIES).map(([id, f]) => ({ id, label: f.label, group: f.aar ? 'AAR approved for TSRS' : 'Not on our AAR approval' })));
    if (!F) return out;
    add('size', 'Capacity and bearing', G.SIZES.filter(s => F.sizes.includes(s.id)));
    if (!sel.size) return out;
    if (sel.family === 'barber') { add('stab', 'Stabilizer', G.STABS); if (abc) add('land', 'Column land', G.LANDS); }
    const vs = (F.variants || []).filter(v => v.size === sel.size);
    if (vs.length) add('variant', 'Version', vs);
    if (sel.comp !== 'sideframe') {
      add('bowl', 'Center bowl', G.BOWLS);
      add('liner', 'Horizontal bowl liner', yn, both);
      const asf = sel.family === 'rc' || sel.family === 'ssrc';
      /* Only the side of the gib gage cutoff matters, so ask that instead of a year */
      const cut = sel.family === 'ssrc' ? (/p$/.test(sel.variant) ? null : ['1982', '1983', '1-1-83']) : sel.variant === 'rc70ll51' ? ['1992', '1994', '9-1-93'] : sel.family === 'rc' || (abc && sel.size !== '50') ? ['1986', '1987', '1-1-87'] : null;
      if (cut) { if (sel.year) sel.year = Number(sel.year) >= Number(cut[1]) ? cut[1] : cut[0]; add('year', 'Bolster cast date', [{ id: cut[0], label: 'Before ' + cut[2] }, { id: cut[1], label: cut[2] + ' or later' }], both); }
      if (asf) add('slope', 'Pocket slope', [{ id: 'cast', label: 'As cast' }, { id: 'plate', label: 'Slope wear plate' }], both);
      if (sel.family === 'barber') {
        if (['D', 'HD', '9C'].includes(sel.stab)) add('wall', 'Outboard pocket sidewall', [{ id: 'straight', label: 'Straight' }, { id: 'angled', label: 'Angled (single piece iron wedge)' }], both);
        add('insert', 'Split wedge inserts', yn, 'Not sure (list if applicable)');
      }
    }
    if (sel.comp !== 'bolster') add('roof', 'Pedestal roof liner', [{ id: 'welded', label: 'Welded' }, { id: 'snap', label: 'Snap-on' }], both);
    return out;
  }
  const current = qs => (qs.find(x => x.k === openK) || qs.find(x => !done.has(x.k)) || {}).k;
  function answer(k, v) {
    const changed = sel[k] !== v;
    sel[k] = v; done.add(k); assumed.delete(k); openK = '';
    if (changed) {
      const reset = { family: ['variant', 'stab', 'land', 'year', 'slope', 'wall', 'insert'], size: ['variant', 'year'], variant: ['year'], stab: ['wall'] }[k] || [];
      reset.forEach(x => { sel[x] = ''; done.delete(x); });
      if (k === 'family') { const z = G.FAMILIES[v].sizes; if (z.length === 1) { sel.size = z[0]; done.add('size'); } else if (!z.includes(sel.size)) { sel.size = ''; done.delete('size'); } }
    }
    picks(); result(); focusOpen();
  }
  /* Bring the next question into view, or the result once everything is answered */
  function focusOpen(first) {
    const el = $('gvPicks').querySelector('.gv-q.open'), calm = matchMedia('(prefers-reduced-motion: reduce)').matches, behavior = calm ? 'auto' : 'smooth';
    const map = first && mapOpen && $('gvPicks').querySelector('.gv-map');
    if (map) { map.querySelector('summary').focus({ preventScroll: true }); if (matchMedia('(max-width: 900px)').matches) $('gvFind').scrollIntoView({ block: 'start', behavior }); return; }  /* opening the lookup starts at the drawing */
    if (el) { el.querySelector('button').focus({ preventScroll: true }); el.scrollIntoView({ block: 'nearest', behavior }); }
    else if (matchMedia('(max-width: 900px)').matches) $('gvOut').scrollIntoView({ block: 'start', behavior });
  }
  function picks() {
    const fb = $('gvFind'), big = !find && !(dec && dec.ok) && !$('gvCode').value.trim();  /* gold while the code box is empty, then a plain button */
    fb.classList.toggle('gv-big', big); fb.innerHTML = find ? 'Close lookup' : big ? `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg><span><b>Don't know the code?</b> Tap here and we'll find it with you</span>` : "Don't know the code? Look it up"; fb.setAttribute('aria-expanded', !!find);
    if (find) { $('gvMsg').className = 'gv-msg'; $('gvMsg').textContent = find.comp ? 'Look for the code first. If you can\'t read it, answer the questions.' : 'Answer what you can see on the casting.'; $('gvPicks').innerHTML = finder(); return; }
    const m = $('gvMsg'), full = dec && dec.ok && !dec.partial, qs = questions(), cur = current(qs);
    m.className = 'gv-msg' + (dec ? full ? ' good' : ' warn' : '');
    m.textContent = !dec ? 'First 5 characters are enough. Example: F9S-07 or B9S-58.' : [dec.found ? 'Found by lookup. Check it against the code cast on the part.' : full ? 'Decoded. Answer what is left below.' : '', dec.alias ? `Chart redirects to ${dec.alias}.` : '', dec.msg].filter(Boolean).join(' ');
    $('gvPicks').innerHTML = `<div class="gv-seg">${[['bolster', 'Bolster'], ['sideframe', 'Side frame'], ['both', 'Both']].map(([k, l]) => `<button type="button" data-comp="${k}" class="${sel.comp === k ? 'on' : ''}" aria-pressed="${sel.comp === k}">${l}</button>`).join('')}</div>`
      + qs.map(x => x.k === cur
        ? `<div class="gv-q open" role="group" aria-label="${esc(x.label)}"><div class="gv-ql">${esc(x.label)}</div><div class="gv-opts">${x.list.map((o, i) => { const on = done.has(x.k) && sel[x.k] === o.id, head = o.group && o.group !== (x.list[i - 1] || {}).group ? `<div class="gv-og${/^Not/.test(o.group) ? ' no' : ''}">${esc(o.group)}</div>` : ''; return head + `<button type="button" class="gv-opt${on ? ' on' : ''}" aria-pressed="${on}" data-set="${x.k}" data-val="${o.id}">${esc(o.label)}</button>`; }).join('')}</div></div>`
        : done.has(x.k) ? `<button type="button" class="gv-q gv-ans" data-edit="${x.k}"><span class="gv-ql">${esc(x.label)}</span><span class="gv-av">${esc((x.list.find(o => o.id === sel[x.k]) || {}).label)}</span><span class="gv-ch">Change</span></button>` : '').join('');
  }
  function describe() {
    const F = G.FAMILIES[sel.family]; if (!F) return '';
    const s = G.SIZES.find(x => x.id === sel.size), v = (F.variants || []).find(x => x.id === sel.variant), st = G.STABS.find(x => x.id === sel.stab), l = G.LANDS.find(x => x.id === sel.land);
    return [sel.family === 'barber' ? 'Barber' + (st ? ' ' + st.label : '') : F.label, v ? v.label : s ? s.label : '', st && l && 'ABC'.includes(sel.stab) ? l.label.toLowerCase() : '',
      { bolster: 'bolster', sideframe: 'side frame', both: 'bolster and side frame' }[sel.comp], sel.comp !== 'sideframe' && sel.bowl ? G.BOWLS.find(b => b.id === sel.bowl).label + ' bowl' : ''].filter(Boolean).join(', ');
  }
  /* Gages alone do not make a casting releasable: the truck type must be on the AAR approval too */
  /* A decoded truck we hold no OEM gage list for is known, so do not call it unidentified */
  const unlisted = () => dec && dec.ok && dec.truck && dec.set.family === 'other' ? `${dec.truck}. Confirm it is covered by our AAR approval (ASF and Barber).` : 'Truck type not identified. TSRS is AAR approved for ASF and Barber only.';
  function approval() {
    const F = G.FAMILIES[sel.family];
    return F.aar ? `<p class="gv-aar">AAR approved: ${esc(F.aar)}</p>` : `<p class="gv-aar no">${sel.family === 'other' ? esc(unlisted()) : 'Not on our AAR approval. TSRS is approved for ASF and Barber only.'}</p>`;
  }
  function verdict(s) {
    const pl = (n, a, b) => `${n} ${n === 1 ? a : b}`;
    if (!tracker.length) return ['', `${pl(s.total, 'gage', 'gages')} required`, 'Ownership and in-service status are not checked yet.'];
    const parts = [s.shelf && `${s.shelf} owned, not in service`, s.overdue && `${s.overdue} overdue for calibration`, s.verify && `${s.verify} on hand but the marking must be read`, s.none && `${s.none} not owned`, s.gaps && `${pl(s.gaps, 'check has', 'checks have')} no listed gage or size yet`].filter(Boolean);
    const warn = s.warn ? ` ${pl(s.warn, 'in-service gage is', 'in-service gages are')} due within 6 months or ${s.warn === 1 ? 'has' : 'have'} a date to fix.` : '';
    if (!parts.length) return s.warn ? ['wa', 'All required gages are in service', warn.trim()] : ['ok', 'Ready: all required gages are in service', `${s.total} of ${s.total} required gages in service and in date.`];
    return ['no', `Not ready: ${s.ready} of ${s.total} required gages in service`, parts.join(', ') + '.' + warn];
  }
  const shortId = i => i.gap ? 'None listed' : i.label && !/^(SK|1-|EC-\d{4}(-\d)?$)/.test(i.id) ? i.label : i.id.replace(/^EC-1157.*/, 'EC-1157-A');
  const date = v => /^\d{4}-\d\d-\d\d$/.test(v || '') ? fmtDate(v) : v ? v + ' (check)' : 'none';
  const facts = r => [['Winchester', r.w_no], ['Serial', String(r.serial || '').replace(/^SN:?\s*/, '')], ...(r.in_service_date || r.due_date ? [['In service', date(r.in_service_date)], ['Due', date(r.due_date)], ['Cal. by', r.calibrated_by]] : [['Dates', 'None in tracker']])]
    .filter(f => f[1]).map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join('');
  /* ── SUMMARY SHEET ── what was chosen, and which choices called for each gage */
  const SHORT = { family: v => v.replace(/ \((Wabtec SCT|ASF)\)/, ''), size: v => v.replace(/ \(.*/, ''), bowl: v => v + ' bowl', liner: v => v === 'Yes' ? 'Horizontal bowl liner' : 'No horizontal bowl liner',
    year: v => 'Cast ' + v.replace(/^B/, 'b'), slope: v => v === 'As cast' ? 'As-cast slope' : v, wall: v => v.replace(/ \(.*/, '') + ' outboard sidewall', insert: v => v === 'Yes' ? 'Split wedge inserts' : 'No split wedge inserts', roof: v => v + ' roof liner', land: v => /land|conveyance/i.test(v) ? v : v + ' land' };
  function traits() {
    const qs = questions(), lab = x => (x.list.find(o => o.id === sel[x.k]) || {}).label;
    const { items, by } = G.qualify(sel, Object.fromEntries(qs.map(x => [x.k, x.list.map(o => o.id)])));
    const list = qs.map(x => { const v = done.has(x.k) && lab(x), sure = !!v && sel[x.k] !== '';
      return { k: x.k, label: x.label, sure, value: !v ? 'Not answered' : sure ? v : 'Not sure, all possibilities listed', short: sure ? (SHORT[x.k] || String)(v) : '',
        from: !v ? 'Open' : assumed.has(x.k) ? 'Assumed, confirm' : dec && dec.ok && dec.set[x.k] === sel[x.k] && !(dec.partial && x.k === 'family') ? dec.found ? 'Code lookup' : 'Casting code' : 'Selected' }; });
    const text = items.map((i, n) => i.support ? 'Every job' : list.filter(t => by[n].includes(t.k) && t.short).map(t => t.short).join(', ') || (by[n].length ? (i.when ? '' : 'Needs an answer: ' + list.filter(t => by[n].includes(t.k)).map(t => t.label.toLowerCase()).join(', ')) : /side frame/.test(i.group) ? 'Every side frame' : 'Every bolster'));
    return { list, by, text };
  }
  /* One page PDF for in-house use: the casting, what qualified the gages, and the gage list */
  function download() {
    const r = G.evaluate(sel, tracker), t = traits(), F = G.FAMILIES[sel.family], have = tracker.length > 0, [cls, h, p] = verdict(r.sum), code = dec && dec.ok ? dec.raw.toUpperCase().trim() : '', looked = code && dec.found ? ' (looked up)' : '';
    const due = x => x.row.due_date ? 'Due ' + date(x.row.due_date) : 'No due date', tone = k => !have ? '' : k === 'ok' ? 'ok' : k === 'none' || k === 'overdue' || k === 'gap' ? 'no' : 'wa', kit = r.items.filter(i => i.support);
    const logo = (() => { try { const m = document.querySelector('.nav-brand img'), c = document.createElement('canvas'); c.width = m.naturalWidth; c.height = m.naturalHeight; const x = c.getContext('2d'); x.fillStyle = '#0D2240'; x.fillRect(0, 0, c.width, c.height); x.drawImage(m, 0, 0); return { jpeg: atob(c.toDataURL('image/jpeg', .92).split(',')[1]), w: c.width, h: c.height }; } catch (e) { return null; } })();
    const bytes = GageSheet.make({ logo, date: fmtDate(new Date().toISOString()), stamp: have && stamp ? fmtDate(stamp) : '', title: [code + looked, { bolster: 'Bolster', sideframe: 'Side frame', both: 'Bolster and side frame' }[sel.comp]].filter(Boolean).join('  '),
      aar: F.aar ? 'AAR approved: ' + F.aar : sel.family === 'other' ? unlisted() : 'Not on our AAR approval', aarOk: !!F.aar, verdict: h, detail: p, tone: cls,
      traits: t.list.map(x => ({ label: x.label, value: x.value + (x.from === 'Assumed, confirm' ? ' (assumed)' : ''), open: !x.sure || x.from === 'Assumed, confirm' })),
      groups: [...new Set(r.items.filter(i => !i.support).map(i => i.group))].map(g => ({ name: g, rows: r.items.map((i, n) => ({ i, n })).filter(x => x.i.group === g).map(({ i, n }) => { const x = i.status.hits[0]; return {
        ts: x ? x.row.id : have ? 'None' : '', serial: x ? String(x.row.serial || '').replace(/^SN:?\s*/, '') : '', name: i.name, cond: i.cond || i.when || '', no: i.gap ? '' : shortId(i), by: t.text[n],
        status: have || i.gap ? i.status.t : 'Not checked', due: x ? due(x) : i.buy ? 'Winchester ' + i.buy : '', tone: i.gap ? 'no' : tone(i.status.k) }; }) })),
      kit: kit.map(i => { const x = i.status.hits[0]; return i.name + (x ? ` ${x.row.id}${i.status.k === 'ok' ? '' : ` (${i.status.t.toLowerCase()})`}` : have ? ' (none in tracker)' : ''); }).join(', '),
      notes: r.notes });
    const file = new File([bytes], `TSRS-Gage-Summary-${(code || F.label + ' ' + sel.comp).replace(/[^A-Za-z0-9]+/g, '-').replace(/-$/, '')}.pdf`, { type: 'application/pdf' });
    /* iPhone and iPad have no reliable download from an installed app: the share sheet saves, prints or sends it */
    if (/iPhone|iPad|Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1 && navigator.canShare && navigator.canShare({ files: [file] })) { navigator.share({ files: [file] }).catch(e => { if (e.name !== 'AbortError') toast('Could not open the sheet'); }); return; }
    const a = document.createElement('a'), u = URL.createObjectURL(file); a.href = u; a.download = file.name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 60000); toast('Summary sheet downloaded');
  }

  function rowHTML(i, by) {
    const s = i.status, [h, ...more] = s.hits, have = tracker.length > 0, no = shortId(i);
    const ref = i.gap || i.support ? '' : `${esc(no)}${i.aar && i.aar !== i.id ? ` (covers ${esc(i.aar)})` : ''}`;
    return `<div class="gv-row"><div class="gv-no">${h ? esc(h.row.id) : have || i.gap ? '<span class="gv-nots">No TS gage</span>' : esc(no)}${have || i.gap ? `<div><span class="gv-chip ${s.k}">${esc(s.t)}</span></div>` : ''}</div>
      <div><div class="gv-name">${esc(i.name)}</div>${ref && (have || i.aar) ? `<div class="gv-ref">${ref}</div>` : ''}${i.cond || i.when ? `<div class="gv-sub when">${esc(i.cond || i.when)}</div>` : ''}${i.why ? `<div class="gv-sub">${esc(i.why)}</div>` : ''}${i.note ? `<div class="gv-sub">${esc(i.note)}</div>` : ''}${by ? `<div class="gv-sub"><b>Qualified by:</b> ${esc(by)}</div>` : ''}<div class="gv-src">${esc(i.src)}</div></div>
      <div class="gv-stat">${h ? `<dl class="gv-facts">${facts(h.row)}</dl>${more.length ? `<div class="gv-sub">Also: ${more.map(x => `<b>${esc(x.row.id)}</b> (${esc(x.t.toLowerCase())})`).join(', ')}</div>` : ''}` : i.buy ? `<div class="gv-sub">${have ? 'Order ' : ''}Winchester <b>${esc(i.buy)}</b>${/X$/.test(i.buy) ? ', state the size or OEM number' : ''}</div>` : ''}</div></div>`;
  }
  /* TS numbers for the whole casting, at the top of the result */
  function pullList(items) {
    if (!tracker.length) return `<div class="gv-load"><div><b>Gage Tracker not loaded here yet</b>Load it to show TS numbers, serials and due dates. Download the current Gage Tracker as Excel (.xlsx) first, never a copy from a Draft or Archive folder.</div><button class="gv-btn gv-primary" id="gvLoad">Load Gage Tracker</button></div>`;
    const own = items.filter(i => i.status.hits.length && !i.support), row = (t, l) => l.length ? `<div class="gv-pull"><span class="gv-ql">${t}</span><div>${l.map(i => `<span class="gv-tag ${i.status.k}"><b>${esc(i.status.hits[0].row.id)}</b> ${esc(shortId(i))}</span>`).join('')}</div></div>` : '';
    const must = own.filter(i => !i.cond), h = row('In service', must.filter(i => G.USABLE.has(i.status.k))) + row('Owned, not in service', must.filter(i => i.status.k === 'shelf')) + row('Overdue or marking to read', must.filter(i => i.status.k !== 'shelf' && !G.USABLE.has(i.status.k))) + row('Only if it applies', own.filter(i => i.cond));
    return h ? `<div class="gv-pulls"><div class="gv-name">TS gages for this casting</div>${h}</div>` : '';
  }
  function result() {
    const o = $('gvOut');
    if (find) { const n = G.findCodes(find).list.length; o.innerHTML = `<div class="gv-empty"><b>${n} ${n === 1 ? 'code matches' : 'codes match'}</b>Pick the code and its gages will show here.</div>`; return; }
    const r = G.evaluate(sel, tracker);
    if (!r.error && questions().some(x => x.k === 'land') && !sel.land) r.error = 'Pick the column land.';
    if (r.error) { o.innerHTML = `<div class="gv-empty"><b>${sel.family ? esc(r.error) : 'Which casting are you reconditioning?'}</b>Enter the AAR casting code, or pick the truck details, to list every gage it needs.</div>`; return; }
    const why = traits().text, by = new Map(r.items.map((i, n) => [i, why[n]]));
    const [cls, h, p] = verdict(r.sum), done = i => !i.gap && G.USABLE.has(i.status.k), list = onlyOpen && tracker.length ? r.items.filter(i => !done(i)) : r.items, groups = [...new Set(list.map(i => i.group))];
    o.innerHTML = `<div class="gv-verdict"><div><h2 class="${cls}">${esc(h)}</h2><p>${esc(p)}</p><p>${esc((dec && dec.ok ? dec.raw.toUpperCase() + (dec.found ? ' (looked up): ' : ': ') : '') + describe())}</p>${approval()}</div>
        <div class="acts">${tracker.length ? `<button class="gv-btn" id="gvOpen" aria-pressed="${onlyOpen}">${onlyOpen ? 'Show all' : 'Only what needs action'}</button>` : ''}<button class="gv-btn" id="gvCopy">Copy list</button><button class="gv-btn gv-primary" id="gvPdf">Download summary</button></div></div>${pullList(r.items)}
      ${groups.map(g => `<div class="gv-group">${esc(g)}</div>${list.filter(i => i.group === g).map(i => rowHTML(i, by.get(i))).join('')}`).join('') || '<div class="gv-empty">Nothing needs action.</div>'}
      <div class="gv-notes">${r.notes.map(n => `<p>${esc(n)}</p>`).join('')}<p>Confirm against the current AAR and OEM manuals before releasing a casting.</p></div>`;
    if ($('gvLoad')) $('gvLoad').onclick = () => $('gvFile').click();
    if ($('gvOpen')) $('gvOpen').onclick = () => { onlyOpen = !onlyOpen; result(); };
    $('gvPdf').onclick = download;
    $('gvCopy').onclick = async () => {
      const t = [describe(), G.FAMILIES[sel.family].aar ? 'AAR approved: ' + G.FAMILIES[sel.family].aar : 'NOT on our AAR approval', h, p, '', ...list.map(i => [i.status.hits.map(x => x.row.id).join(' ') || (tracker.length ? 'No TS gage' : ''), shortId(i), i.name, i.cond || i.when || '', tracker.length || i.gap ? i.status.t : '', i.status.hits.length ? 'Due ' + date(i.status.hits[0].row.due_date) : '', i.status.k === 'none' && i.buy ? 'Winchester ' + i.buy : ''].filter(Boolean).join(' | '))].join('\n');
      try { await navigator.clipboard.writeText(t); toast('List copied'); } catch (e) { toast('Copy was blocked by the browser'); }
    };
  }

  const needLoad = () => `<div class="gv-panel gv-empty"><b>Load the Gage Tracker first</b>In Google Sheets or Drive, download the Gage Tracker as Excel (.xlsx), then load it here.<br/><button class="gv-btn gv-primary" onclick="document.getElementById('gvFile').click()">Load Gage Tracker</button></div>`;
  const preset = (o, comp) => ({ ...blank(), land: 'reg', ...o, comp, bowl: o.size === '70' ? '14x1-1/8' : '16x1-3/4', year: '2000', liner: 'yes', roof: 'welded', slope: 'cast', wall: 'straight', insert: 'no' });
  const phone = matchMedia('(max-width: 700px)'), FIRST = 20;
  function renderCoverage() {
    const b = $('gvBody'); if (!tracker.length) { b.innerHTML = needLoad(); return; }
    const buy = {}, idle = {};
    const cell = (n, o, comp, idx) => { const r = G.evaluate(preset(o, comp), tracker), s = r.sum;
      if (G.FAMILIES[o.family].aar) r.items.filter(i => !i.support && !i.cond && !i.gap).forEach(i => { const m = i.status.k === 'none' ? buy : i.status.k === 'shelf' || i.status.k === 'overdue' ? idle : null; if (m) (m[i.id] = m[i.id] || { i, n: new Set() }).n.add(n); });
      const pc = x => x / s.total * 100, t = [s.shelf + s.overdue && `${s.shelf + s.overdue} to put in service`, s.verify && `${s.verify} to verify`, s.none && `${s.none} to buy`, s.gaps && `${s.gaps} not listed`, s.warn && `${s.warn} in service, due soon or date to fix`].filter(Boolean).join(', ');
      return `<td><button class="gv-link" data-i="${idx}" data-c="${comp}">${s.ready} of ${s.total} in service</button><div class="gv-bar" aria-hidden="true"><i class="a" style="width:${pc(s.ready)}%"></i><i class="b" style="width:${pc(s.shelf + s.overdue)}%"></i><i class="v" style="width:${pc(s.verify)}%"></i><i class="c" style="width:${pc(s.none)}%"></i></div><div class="gv-sub">${t || 'Ready'}</div></td>`; };
    const ok = o => !!G.FAMILIES[o.family].aar, band = (t, no) => `<tr class="gv-band${no ? ' no' : ''}"><th colspan="3">${t}</th></tr>`;
    const line = ([n, o], x) => `<tr><td><b>${esc(n)}</b></td>${cell(n, o, 'bolster', x)}${cell(n, o, 'sideframe', x)}</tr>`;
    const part = on => G.COVERAGE.map((c, x) => ok(c[1]) === on ? line(c, x) : '').join('');
    const off = G.COVERAGE.filter(c => !ok(c[1])).length, shown = offOpen === null ? !phone.matches : offOpen;  /* phones start with these closed */
    const rows = band('AAR approved for TSRS: ASF and Barber') + part(true) + band(`<button class="gv-more" id="gvOff" aria-expanded="${shown}">Not on our AAR approval (${off} trucks)<span>${shown ? 'Hide' : 'Show'}</span></button>`, true) + (shown ? part(false) : '');
    const top = (m, last) => Object.values(m).sort((a, c) => c.n.size - a.n.size || a.i.id.localeCompare(c.i.id)).map(({ i, n }) => `<tr><td class="n"><b>${esc(shortId(i))}</b></td><td>${esc(i.name)}</td><td class="n">${esc(last(i))}</td><td class="n">${n.size}</td></tr>`).join('');
    const tbl = (t, lead, h, m, last) => `<div class="gv-panel gv-rest${Object.keys(m).length > 5 ? '' : ' all'}"><div class="gv-title">${t} (${Object.keys(m).length})</div><div class="gv-lead">${lead}</div><div class="gv-scroll"><table><thead><tr><th>Gage</th><th>Use</th><th>${h}</th><th>Trucks</th></tr></thead><tbody>${top(m, last)}</tbody></table></div><button class="gv-btn gv-wide" data-rest>Show all ${Object.keys(m).length}</button></div>`;
    b.innerHTML = `<div class="gv-stack"><div class="gv-panel"><div class="gv-title">What TSRS can gage today</div><div class="gv-lead">Assumes a casting made after 1993, 14 in bowl on 70 ton and 16 x 1 3/4 on larger, lined bowl, welded roof liner and as-cast slope. Open any cell for the full list.
        <div class="gv-key" style="margin-top:8px"><span><i style="background:#219653"></i>In service</span><span><i style="background:#E9A13B"></i>Owned, not in service</span><span><i style="background:#5B8DEF"></i>Read marking</span><span><i style="background:#D63031"></i>Not owned</span></div></div>
        <div class="gv-scroll"><table><thead><tr><th>Truck</th><th>Bolster</th><th>Side frame</th></tr></thead><tbody>${rows}</tbody></table></div></div>
      <div class="gv-two">${tbl('Owned, needs to go in service', 'Put these in service first. Trucks is how many of the approved rows above need the gage.', 'TSRS ID', idle, i => i.status.hits.map(h => h.row.id).join(', '))}
        ${tbl('Not owned', 'Needed by at least one AAR approved truck above. Buy only for trucks TSRS plans to run.', 'Winchester', buy, i => i.buy || 'Ask OEM')}</div></div>`;
    b.querySelectorAll('[data-rest]').forEach(x => x.onclick = () => x.parentNode.classList.add('all'));
    $('gvOff').onclick = () => { offOpen = !shown; renderCoverage(); $('gvOff').focus({ preventScroll: true }); };
    b.querySelectorAll('[data-i]').forEach(x => x.onclick = () => { sel = preset(G.COVERAGE[x.dataset.i][1], x.dataset.c); done = new Set(Object.keys(sel)); assumed = new Set(Object.keys(sel).filter(k => k !== 'comp' && !(k in G.COVERAGE[x.dataset.i][1]))); openK = ''; dec = null; find = null; view = 'check'; render(); $('gageView').scrollTop = 0; scrollTo(0, 0); focusOpen(); });
  }

  phone.addEventListener('change', () => { if (built && document.body.classList.contains('gage-mode') && view !== 'check') render(); });
  function renderTracker() {
    const b = $('gvBody'); if (!tracker.length) { b.innerHTML = needLoad(); return; }
    const issues = G.auditTracker(tracker), rank = { overdue: 0, soon: 1, check: 2 };
    const all = tracker.map(r => ({ r, s: G.gageState(r) })).sort((a, c) => (rank[a.s.k] ?? 9) - (rank[c.s.k] ?? 9) || (a.s.k in rank ? a.r.due_date.localeCompare(c.r.due_date) : 0) || a.r.id.localeCompare(c.r.id));
    const is = { all: () => true, in: x => x.s.k !== 'shelf', out: x => x.s.k === 'shelf', due: x => x.s.k === 'soon', att: x => x.s.k === 'overdue' || x.s.k === 'check' };
    const tiles = [['all', 'Total gages'], ['in', 'In service'], ['out', 'Owned, not in service'], ['due', 'Due in 6 months'], ['att', 'Overdue or date to fix']];
    b.innerHTML = `<div class="gv-stack"><div class="gv-panel"><div class="gv-title">Gage Tracker recap</div>
        <div class="gv-tiles">${tiles.map(([k, l]) => `<button class="gv-tile ${k}" data-f="${k}"><b>${all.filter(is[k]).length}</b>${l}</button>`).join('')}</div>
        <div class="gv-lead">Highlighted gages are listed first: coming due within 6 months, overdue, or with a date to fix. Tap a box to filter.</div>
        <div class="gv-lead"><input class="gv-search" id="gvQ" aria-label="Search gages" placeholder="Search by ID, W number, OEM number or description" value="${esc(q)}"/></div>
        <div class="gv-scroll"><table class="gv-cards"><thead><tr><th>ID</th><th>Status</th><th>Due</th><th>In service</th><th>Description</th><th>Winchester</th><th>Identified as</th><th>Serial</th></tr></thead><tbody id="gvRows"></tbody></table></div><div id="gvMore"></div></div>
      <div class="gv-panel"><div class="gv-title">Tracker entries to correct (${issues.length})</div><div class="gv-lead">Correct these in the Gage Tracker sheet, then update the portal.</div><div class="gv-scroll"><table><tbody>${issues.map(i => `<tr><td class="n"><b>${esc(i.id)}</b></td><td>${esc(i.msg)}</td></tr>`).join('')}</tbody></table></div></div></div>`;
    const day = v => /^\d{4}-\d\d-\d\d$/.test(v || '') ? date(v) : v || '';
    const fill = () => { const t = q.toLowerCase();
      b.querySelectorAll('[data-f]').forEach(x => { x.classList.toggle('on', x.dataset.f === tf); x.setAttribute('aria-pressed', x.dataset.f === tf); });
      const hits = all.filter(is[tf]).filter(({ r }) => !t || FIELDS.some(k => String(r[k] || '').toLowerCase().includes(t))), cut = phone.matches && !trackAll && hits.length > FIRST;
      $('gvMore').innerHTML = cut ? `<button class="gv-btn gv-wide">Show all ${hits.length} gages</button>` : ''; if (cut) $('gvMore').firstChild.onclick = () => { trackAll = true; fill(); };
      $('gvRows').innerHTML = (cut ? hits.slice(0, FIRST) : hits).map(({ r, s }) => { const m = G.identify(r);
        return `<tr class="${s.k in rank ? 'hl ' + s.k : ''}"><td class="n"><b>${esc(r.id)}</b></td><td class="n"><span class="gv-chip ${s.k}">${esc(s.t)}</span></td><td class="n" data-l="Due">${esc(day(r.due_date))}</td><td class="n" data-l="In service">${esc(day(r.in_service_date))}</td><td class="gv-desc">${esc(r.description)}</td><td class="n" data-l="Winchester">${esc(r.w_no)}</td><td data-l="Identified as">${esc(m.ids.filter(x => !/^INST/.test(x)).join(', ').replace(/BOWL-(GO|SCRAP|DIA|DEPTH)/g, 'Bowl'))}${m.ids.length && !m.sure ? '?' : ''}</td><td class="n" data-l="Serial">${esc(r.serial)}</td></tr>`; }).join('') || '<tr><td colspan="8">No gages match.</td></tr>'; };
    b.querySelectorAll('[data-f]').forEach(x => x.onclick = () => { tf = tf === x.dataset.f ? 'all' : x.dataset.f; trackAll = false; fill(); });
    $('gvQ').oninput = e => { q = e.target.value; fill(); }; fill();
  }

  function show(on) { document.body.classList.toggle('gage-mode', on); if (on) { if (!built) build(); render(); refresh(); } }
  return { load, clear, show };
})();
