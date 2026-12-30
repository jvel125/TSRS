/* Gage verification view. Rules live in gage-data.js; the tracker lives behind sign-in (Supabase "gages" table). */
const GageUI = (() => {
  const G = GageRules, LS = 'tsrs_gages_v1', $ = id => document.getElementById(id);
  const FIELDS = ['id', 'w_no', 'oem_no', 'serial', 'description', 'cal_date', 'in_service_date', 'due_date', 'calibrated_by'];
  const blank = () => ({ comp: 'bolster', family: '', size: '', variant: '', stab: '', land: '', year: '', bowl: '', liner: '', slope: '', wall: '', insert: '', roof: '' });
  let tracker = [], stamp = '', drive = null, at = 0, where = '', view = 'check', sel = blank(), done = new Set(), openK = '', dec = null, onlyOpen = false, q = '', tf = 'all', built = false, seq = 0, assumed = new Set(), job = {};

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
  function clear() { seq++; job = {}; assumed.clear(); if ($('gvSheet')) $('gvSheet').innerHTML = ''; drive = null; tracker = []; stamp = ''; where = ''; sel = blank(); done.clear(); openK = ''; dec = null; q = ''; try { localStorage.removeItem(LS); } catch (e) {} if (built) { build(); render(); } }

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
      <div class="gv-head"><span class="page-title">Gage Verification</span>
        <div class="gv-seg" id="gvTabs"><button data-v="check">Check a casting</button><button data-v="coverage">Coverage</button><button data-v="tracker">Tracker</button></div>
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
    el.classList.toggle('bad', !!bad);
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
        <div><label for="gvCode">AAR casting code</label><input id="gvCode" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="B9S-58" value="${esc(dec ? dec.raw : '')}"/><div class="gv-msg" id="gvMsg"></div></div>
        <div id="gvPicks"></div>
        <button type="button" class="gv-btn" id="gvReset">Start over</button></form></div>
      <div class="gv-panel" id="gvOut"></div></div>`;
    $('gvCode').oninput = e => {
      const v = e.target.value; dec = G.decodeCode(v); if (dec) dec.raw = v; if (dec && dec.ok) assumed.clear();
      if (dec && dec.ok) { sel = { ...blank(), ...dec.set }; openK = ''; done = new Set(Object.keys(dec.set).filter(k => !(dec.partial && k === 'family'))); }
      picks(); result();
    };
    $('gvReset').onclick = () => { job = {}; assumed.clear(); sel = blank(); done.clear(); openK = ''; dec = null; renderCheck(); };
    $('gvPicks').onclick = e => {
      const c = e.target.closest('[data-comp]'), o = e.target.closest('[data-set]'), ed = e.target.closest('[data-edit]');
      if (c) { sel.comp = c.dataset.comp; openK = ''; picks(); result(); }
      else if (o) answer(o.dataset.set, o.dataset.val);
      else if (ed) { openK = openK === ed.dataset.edit ? '' : ed.dataset.edit; picks(); focusOpen(); }
    };
    picks(); result();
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
  function focusOpen() {
    const el = $('gvPicks').querySelector('.gv-q.open'), calm = matchMedia('(prefers-reduced-motion: reduce)').matches, behavior = calm ? 'auto' : 'smooth';
    if (el) { el.querySelector('button').focus({ preventScroll: true }); el.scrollIntoView({ block: 'nearest', behavior }); }
    else if (matchMedia('(max-width: 900px)').matches) $('gvOut').scrollIntoView({ block: 'start', behavior });
  }
  function picks() {
    const m = $('gvMsg'), full = dec && dec.ok && !dec.partial, qs = questions(), cur = current(qs);
    m.className = 'gv-msg' + (dec ? full ? ' good' : ' warn' : '');
    m.textContent = !dec ? 'First 5 characters are enough. Example: F9S-07 or B9S-58.' : [full ? 'Decoded. Answer what is left below.' : '', dec.alias ? `Chart redirects to ${dec.alias}.` : '', dec.msg].filter(Boolean).join(' ');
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
  function approval() {
    const F = G.FAMILIES[sel.family];
    return F.aar ? `<p class="gv-aar">AAR approved: ${esc(F.aar)}</p>` : `<p class="gv-aar no">${sel.family === 'other' ? 'Truck type not identified. TSRS is AAR approved for ASF and Barber only.' : 'Not on our AAR approval. TSRS is approved for ASF and Barber only.'}</p>`;
  }
  function verdict(s) {
    const pl = (n, a, b) => `${n} ${n === 1 ? a : b}`;
    if (!tracker.length) return ['', `${pl(s.total, 'gage', 'gages')} required`, 'Ownership and in-service status are not checked yet.'];
    const parts = [s.shelf && `${s.shelf} owned but not in service`, s.overdue && `${s.overdue} overdue for calibration`, s.verify && `${s.verify} on hand but the marking must be read`, s.none && `${s.none} not owned`, s.gaps && `${pl(s.gaps, 'check has', 'checks have')} no listed gage or size yet`].filter(Boolean);
    const warn = s.warn ? ` ${pl(s.warn, 'in-service gage is', 'in-service gages are')} due within 6 months or ${s.warn === 1 ? 'has' : 'have'} a date to fix.` : '';
    if (!parts.length) return s.warn ? ['wa', 'All required gages are in service', warn.trim()] : ['ok', 'Ready: all required gages are in service', `${s.total} of ${s.total} required gages in service and in date.`];
    return ['no', `Not ready: ${s.ready} of ${s.total} required gages in service`, parts.join(', ') + '.' + warn];
  }
  const shortId = i => i.gap ? 'None listed' : i.label && !/^(SK|1-|EC-\d{4}(-\d)?$)/.test(i.id) ? i.label : i.id.replace(/^EC-1157.*/, 'EC-1157-A');
  const date = v => /^\d{4}-\d\d-\d\d$/.test(v || '') ? fmtDate(v) : v ? v + ' (check)' : 'none';
  const facts = r => [['Winchester', r.w_no], ['Serial', String(r.serial || '').replace(/^SN:?\s*/, '')], ...(r.in_service_date || r.due_date ? [['In service', date(r.in_service_date)], ['Due', date(r.due_date)], ['Cal. by', r.calibrated_by]] : [['Dates', 'None in tracker']])]
    .filter(f => f[1]).map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join('');
  /* ── PRINTED ORDER ── what was chosen, and which choices called for each gage */
  const SHORT = { family: v => v.replace(/ \((Wabtec SCT|ASF)\)/, ''), size: v => v.replace(/ \(.*/, ''), bowl: v => v + ' bowl', liner: v => v === 'Yes' ? 'Horizontal bowl liner' : 'No horizontal bowl liner',
    year: v => 'Cast ' + v.replace(/^B/, 'b'), slope: v => v === 'As cast' ? 'As-cast slope' : v, wall: v => v.replace(/ \(.*/, '') + ' outboard sidewall', insert: v => v === 'Yes' ? 'Split wedge inserts' : 'No split wedge inserts', roof: v => v + ' roof liner', land: v => /land|conveyance/i.test(v) ? v : v + ' land' };
  function traits() {
    const qs = questions(), lab = x => (x.list.find(o => o.id === sel[x.k]) || {}).label;
    const { items, by } = G.qualify(sel, Object.fromEntries(qs.map(x => [x.k, x.list.map(o => o.id)])));
    const list = qs.map(x => { const v = done.has(x.k) && lab(x), sure = !!v && sel[x.k] !== '';
      return { k: x.k, label: x.label, sure, value: !v ? 'Not answered' : sure ? v : 'Not sure, all possibilities listed', short: sure ? (SHORT[x.k] || String)(v) : '',
        from: !v ? 'Open' : assumed.has(x.k) ? 'Assumed, confirm' : dec && dec.ok && dec.set[x.k] === sel[x.k] && !(dec.partial && x.k === 'family') ? 'Casting code' : 'Selected' }; });
    const text = items.map((i, n) => i.support ? 'Every job' : list.filter(t => by[n].includes(t.k) && t.short).map(t => t.short).join(', ') || (by[n].length ? (i.when ? '' : 'Needs an answer: ' + list.filter(t => by[n].includes(t.k)).map(t => t.label.toLowerCase()).join(', ')) : /side frame/.test(i.group) ? 'Every side frame' : 'Every bolster'));
    return { list, by, text };
  }
  const usDay = new Intl.DateTimeFormat('en-US', { month: 'long', day: 'numeric', year: 'numeric' });
  function sheet() {
    const r = G.evaluate(sel, tracker), t = traits(), F = G.FAMILIES[sel.family], have = tracker.length > 0, [cls, h, p] = verdict(r.sum), open = t.list.filter(x => x.from === 'Open' || x.from === 'Assumed, confirm' || !x.sure);
    const comp = { bolster: 'Bolster', sideframe: 'Side frame', both: 'Bolster and side frame' }[sel.comp], code = dec && dec.ok ? dec.raw.toUpperCase().trim() : '', groups = [...new Set(r.items.map(i => i.group))];
    const field = (l, v) => `<div><dt>${l}</dt><dd>${v ? esc(v) : '&nbsp;'}</dd></div>`, lines = k => { const n = t.by.map((b, i) => b.includes(k) ? i + 1 : 0).filter(Boolean); return n.length ? n.join(', ') : 'No added gage'; };
    const line = (i, n) => { const s = i.status, x = s.hits[0], no = shortId(i), w = i.cond || i.when;
      return `<tr><td class="c">${n + 1}</td><td><b class="no">${x ? esc(x.row.id) : i.support ? 'Shop kit' : have ? 'No TS gage' : ''}</b>${x && x.row.serial ? `<span>SN ${esc(String(x.row.serial).replace(/^SN:?\s*/, ''))}</span>` : ''}${!x && i.buy ? `<span>Order Winchester ${esc(i.buy)}</span>` : ''}${s.hits.length > 1 ? `<span>Also ${s.hits.slice(1).map(y => esc(y.row.id)).join(', ')}</span>` : ''}</td>
        <td><b>${esc(i.name)}</b>${i.gap || i.support ? '' : `<span>${esc(no)}${i.aar && i.aar !== i.id ? `, covers ${esc(i.aar)}` : ''}</span>`}${i.why ? `<span>${esc(i.why)}</span>` : ''}${i.note ? `<span>${esc(i.note)}</span>` : ''}</td>
        <td>${t.text[n].split(', ').map(x => x.length < 24 ? `<bdi>${esc(x)}</bdi>` : esc(x)).join(', ')}${w ? `<span class="if">${esc(w)}</span>` : ''}</td><td>${have || i.gap ? esc(s.t) : 'Not checked'}${x ? `<span>${x.row.due_date ? 'Due ' + esc(date(x.row.due_date)) : 'No due date in tracker'}</span>` : ''}</td><td class="c"><i class="box"></i></td></tr>`; };
    let el = $('gvSheet'); if (!el) { el = document.createElement('div'); el.id = 'gvSheet'; document.body.append(el); }
    el.innerHTML = `<header><img src="/images/tsrs-monogram.png" alt="TSRS"/><div><h1>Casting Gage Order</h1><p>Truck Systems Rail Services</p></div><dl>${field('Date', usDay.format(new Date()))}${field('Prepared by', ME && (ME.name || ME.email))}</dl></header>
      <dl class="job">${field('Customer', job.customer)}${field('Job or PO number', job.po)}${field('Casting serial number', job.serial)}${field('Quantity', job.qty)}</dl>
      <h2>Casting</h2><dl class="cast">${field('Component', comp)}${field('AAR casting code', code || 'Not entered')}${field('Truck type', F.label)}${field('AAR M-214 approval', F.aar ? 'Approved: ' + F.aar : sel.family === 'other' ? 'NOT CONFIRMED: truck not identified' : 'NOT ON TSRS APPROVAL')}</dl>
      <h2>Characteristics that qualified the gages</h2><table><thead><tr><th>Characteristic</th><th>This casting</th><th>Taken from</th><th>Calls for gage lines</th></tr></thead><tbody>${t.list.map(x => `<tr${open.includes(x) ? ' class="open"' : ''}><td><b>${esc(x.label)}</b></td><td>${esc(x.value)}</td><td>${x.from}</td><td>${!x.sure && !t.by.some(b => b.includes(x.k)) ? 'Depends on answer' : lines(x.k)}</td></tr>`).join('')}</tbody></table>
      ${open.length ? `<p class="flag"><b>Confirm before use:</b> ${open.map(x => esc(x.label.toLowerCase())).join(', ')}. The gage list can change with the answer.</p>` : ''}
      <h2>Gages required</h2><p class="sum"><b>${esc(h)}.</b> ${esc(p)}${have && stamp ? ` Tracker as of ${esc(fmtDate(stamp))}.` : ''}</p>
      <table class="gages"><thead><tr><th>Line</th><th>TS gage</th><th>Gage and use</th><th>Qualified by</th><th>Status</th><th>Pulled</th></tr></thead>${groups.map(g => `<tbody><tr class="grp"><th colspan="6">${esc(g)}</th></tr>${r.items.map((i, n) => i.group === g ? line(i, n) : '').join('')}</tbody>`).join('')}</table>
      <div class="end"><h2>Notes and references</h2><ul>${r.notes.map(n => `<li>${esc(n)}</li>`).join('')}<li>References: ${esc([...new Set(r.items.filter(i => !i.support).flatMap(i => i.src.split('; ')))].join('; '))}.</li><li>Confirm against the current AAR and OEM manuals before releasing a casting.</li></ul>
      <div class="sign">${['Gages pulled by', 'Verified by (QA)'].map(x => `<div><i></i><span>${x}</span><i></i><span>Date</span></div>`).join('')}</div>
      <footer><b>Truck Systems Rail Services LLC</b> | Sales@TSRSTX.com | 9335 FM 1960 E, Suite A, Dayton, TX 77535</footer></div>`;
    return el;
  }
  const ready = () => document.body.classList.contains('gage-mode') && view === 'check' && !!$('gvPrint');
  let title = '';
  /* Also covers the browser's own Print command */
  addEventListener('beforeprint', () => { const on = built && ready(); document.body.classList.toggle('gv-order', on); if (!on) return; sheet(); title = title || document.title; document.title = ['TSRS Gage Order', dec && dec.ok ? dec.raw.toUpperCase().trim() : '', job.po].filter(Boolean).join(' '); });
  addEventListener('afterprint', () => { if (title) { document.title = title; title = ''; } });
  async function printOrder() { document.body.classList.add('gv-order'); try { await sheet().querySelector('img').decode(); } catch (e) {} print(); }

  function rowHTML(i, by) {
    const s = i.status, [h, ...more] = s.hits, have = tracker.length > 0, no = shortId(i);
    const ref = i.gap || i.support ? '' : `${esc(no)}${i.aar && i.aar !== i.id ? ` (covers ${esc(i.aar)})` : ''}`;
    return `<div class="gv-row"><div class="gv-no">${h ? esc(h.row.id) : have || i.gap ? '<span class="gv-nots">No TS gage</span>' : esc(no)}${have || i.gap ? `<div><span class="gv-chip ${s.k}">${esc(s.t)}</span></div>` : ''}</div>
      <div><div class="gv-name">${esc(i.name)}</div>${ref && (have || i.aar) ? `<div class="gv-ref">${ref}</div>` : ''}${i.cond || i.when ? `<div class="gv-sub when">${esc(i.cond || i.when)}</div>` : ''}${i.why ? `<div class="gv-sub">${esc(i.why)}</div>` : ''}${i.note ? `<div class="gv-sub">${esc(i.note)}</div>` : ''}${by ? `<div class="gv-sub"><b>Qualified by:</b> ${esc(by)}</div>` : ''}<div class="gv-src">${esc(i.src)}</div></div>
      <div class="gv-stat">${h ? `<dl class="gv-facts">${facts(h.row)}</dl>${more.length ? `<div class="gv-sub">Also: ${more.map(x => `<b>${esc(x.row.id)}</b> (${esc(x.t.toLowerCase())})`).join(', ')}</div>` : ''}` : i.buy ? `<div class="gv-sub">${have ? 'Order ' : ''}Winchester <b>${esc(i.buy)}</b>${/X$/.test(i.buy) ? ', state the size or OEM number' : ''}</div>` : ''}</div></div>`;
  }
  /* TS numbers for the whole casting, at the top of the result */
  function pullList(items) {
    if (!tracker.length) return `<div class="gv-load"><div><b>Gage Tracker not loaded here yet</b>Load it to show TS numbers, serials and due dates. Download the Gage Tracker sheet as Excel (.xlsx) first.</div><button class="gv-btn gv-primary" id="gvLoad">Load Gage Tracker</button></div>`;
    const own = items.filter(i => i.status.hits.length && !i.support), row = (t, l) => l.length ? `<div class="gv-pull"><span class="gv-ql">${t}</span><div>${l.map(i => `<span class="gv-tag ${i.status.k}"><b>${esc(i.status.hits[0].row.id)}</b> ${esc(shortId(i))}</span>`).join('')}</div></div>` : '';
    const must = own.filter(i => !i.cond), h = row('In service', must.filter(i => G.USABLE.has(i.status.k))) + row('Owned, not usable yet', must.filter(i => !G.USABLE.has(i.status.k))) + row('Only if it applies', own.filter(i => i.cond));
    return h ? `<div class="gv-pulls"><div class="gv-name">TS gages for this casting</div>${h}</div>` : '';
  }
  function result() {
    const o = $('gvOut'), r = G.evaluate(sel, tracker);
    if (!r.error && questions().some(x => x.k === 'land') && !sel.land) r.error = 'Pick the column land.';
    if (r.error) { o.innerHTML = `<div class="gv-empty"><b>${sel.family ? esc(r.error) : 'Which casting are you reconditioning?'}</b>Enter the AAR casting code, or pick the truck details, to list every gage it needs.</div>`; return; }
    const why = traits().text, by = new Map(r.items.map((i, n) => [i, why[n]]));
    const [cls, h, p] = verdict(r.sum), done = i => !i.gap && G.USABLE.has(i.status.k), list = onlyOpen && tracker.length ? r.items.filter(i => !done(i)) : r.items, groups = [...new Set(list.map(i => i.group))];
    o.innerHTML = `<div class="gv-verdict"><div><h2 class="${cls}">${esc(h)}</h2><p>${esc(p)}</p><p>${esc((dec && dec.ok ? dec.raw.toUpperCase() + ': ' : '') + describe())}</p>${approval()}</div>
        <div class="acts">${tracker.length ? `<button class="gv-btn" id="gvOpen" aria-pressed="${onlyOpen}">${onlyOpen ? 'Show all' : 'Only what needs action'}</button>` : ''}<button class="gv-btn" id="gvCopy">Copy list</button><button class="gv-btn gv-primary" id="gvPrint">Print order</button></div></div>
      <div class="gv-job"><div class="gv-ql">For the printed order (optional, blanks print as lines to fill in)</div><div>${[['customer', 'Customer'], ['po', 'Job or PO number'], ['serial', 'Casting serial number'], ['qty', 'Quantity']].map(([k, l]) => `<label>${l}<input data-job="${k}" autocomplete="off" maxlength="60" value="${esc(job[k] || '')}"/></label>`).join('')}</div></div>${pullList(r.items)}
      ${groups.map(g => `<div class="gv-group">${esc(g)}</div>${list.filter(i => i.group === g).map(i => rowHTML(i, by.get(i))).join('')}`).join('') || '<div class="gv-empty">Nothing needs action.</div>'}
      <div class="gv-notes">${r.notes.map(n => `<p>${esc(n)}</p>`).join('')}<p>Confirm against the current AAR and OEM manuals before releasing a casting.</p></div>`;
    if ($('gvLoad')) $('gvLoad').onclick = () => $('gvFile').click();
    if ($('gvOpen')) $('gvOpen').onclick = () => { onlyOpen = !onlyOpen; result(); };
    $('gvPrint').onclick = printOrder;
    o.querySelectorAll('[data-job]').forEach(x => { x.oninput = () => { job[x.dataset.job] = x.value.trim(); }; });
    $('gvCopy').onclick = async () => {
      const t = [describe(), G.FAMILIES[sel.family].aar ? 'AAR approved: ' + G.FAMILIES[sel.family].aar : 'NOT on our AAR approval', h, p, '', ...list.map(i => [i.status.hits.map(x => x.row.id).join(' ') || (tracker.length ? 'No TS gage' : ''), shortId(i), i.name, i.cond || i.when || '', tracker.length || i.gap ? i.status.t : '', i.status.hits.length ? 'Due ' + date(i.status.hits[0].row.due_date) : '', i.status.k === 'none' && i.buy ? 'Winchester ' + i.buy : ''].filter(Boolean).join(' | '))].join('\n');
      try { await navigator.clipboard.writeText(t); toast('List copied'); } catch (e) { toast('Copy was blocked by the browser'); }
    };
  }

  const needLoad = () => `<div class="gv-panel gv-empty"><b>Load the Gage Tracker first</b>In Google Sheets or Drive, download the Gage Tracker as Excel (.xlsx), then load it here.<br/><button class="gv-btn gv-primary" onclick="document.getElementById('gvFile').click()">Load Gage Tracker</button></div>`;
  const preset = (o, comp) => ({ ...blank(), land: 'reg', ...o, comp, bowl: o.size === '70' ? '14x1-1/8' : '16x1-3/4', year: '2000', liner: 'yes', roof: 'welded', slope: 'cast', wall: 'straight', insert: 'no' });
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
    const rows = band('AAR approved for TSRS: ASF and Barber') + part(true) + band('Not on our AAR approval', true) + part(false);
    const top = (m, last) => Object.values(m).sort((a, c) => c.n.size - a.n.size || a.i.id.localeCompare(c.i.id)).map(({ i, n }) => `<tr><td class="n"><b>${esc(shortId(i))}</b></td><td>${esc(i.name)}</td><td class="n">${esc(last(i))}</td><td class="n">${n.size}</td></tr>`).join('');
    const tbl = (t, lead, h, m, last) => `<div class="gv-panel"><div class="gv-title">${t} (${Object.keys(m).length})</div><div class="gv-lead">${lead}</div><div class="gv-scroll"><table><thead><tr><th>Gage</th><th>Use</th><th>${h}</th><th>Trucks</th></tr></thead><tbody>${top(m, last)}</tbody></table></div></div>`;
    b.innerHTML = `<div class="gv-stack"><div class="gv-panel"><div class="gv-title">What TSRS can gage today</div><div class="gv-lead">Assumes a casting made after 1993, 14 in bowl on 70 ton and 16 x 1 3/4 on larger, lined bowl, welded roof liner and as-cast slope. Open any cell for the full list.
        <div class="gv-key" style="margin-top:8px"><span><i style="background:#219653"></i>In service</span><span><i style="background:#E9A13B"></i>Owned, not in service</span><span><i style="background:#5B8DEF"></i>Read marking</span><span><i style="background:#D63031"></i>Not owned</span></div></div>
        <div class="gv-scroll"><table><thead><tr><th>Truck</th><th>Bolster</th><th>Side frame</th></tr></thead><tbody>${rows}</tbody></table></div></div>
      <div class="gv-two">${tbl('Owned, needs to go in service', 'Put these in service first. Trucks is how many of the approved rows above need the gage.', 'TSRS ID', idle, i => i.status.hits.map(h => h.row.id).join(', '))}
        ${tbl('Not owned', 'Needed by at least one AAR approved truck above. Buy only for trucks TSRS plans to run.', 'Winchester', buy, i => i.buy || 'Ask OEM')}</div></div>`;
    b.querySelectorAll('[data-i]').forEach(x => x.onclick = () => { sel = preset(G.COVERAGE[x.dataset.i][1], x.dataset.c); done = new Set(Object.keys(sel)); assumed = new Set(Object.keys(sel).filter(k => k !== 'comp' && !(k in G.COVERAGE[x.dataset.i][1]))); openK = ''; dec = null; view = 'check'; render(); $('gageView').scrollTop = 0; scrollTo(0, 0); focusOpen(); });
  }

  function renderTracker() {
    const b = $('gvBody'); if (!tracker.length) { b.innerHTML = needLoad(); return; }
    const issues = G.auditTracker(tracker), rank = { overdue: 0, soon: 1, check: 2 };
    const all = tracker.map(r => ({ r, s: G.gageState(r) })).sort((a, c) => (rank[a.s.k] ?? 9) - (rank[c.s.k] ?? 9) || (a.s.k in rank ? a.r.due_date.localeCompare(c.r.due_date) : 0) || a.r.id.localeCompare(c.r.id));
    const is = { all: () => true, in: x => x.s.k !== 'shelf', out: x => x.s.k === 'shelf', due: x => x.s.k === 'soon', att: x => x.s.k === 'overdue' || x.s.k === 'check' };
    const tiles = [['all', 'Total gages'], ['in', 'In service'], ['out', 'Not in service'], ['due', 'Due in 6 months'], ['att', 'Overdue or date to fix']];
    b.innerHTML = `<div class="gv-stack"><div class="gv-panel"><div class="gv-title">Gage Tracker recap</div>
        <div class="gv-tiles">${tiles.map(([k, l]) => `<button class="gv-tile ${k}" data-f="${k}"><b>${all.filter(is[k]).length}</b>${l}</button>`).join('')}</div>
        <div class="gv-lead">Highlighted gages are listed first: coming due within 6 months, overdue, or with a date to fix. Tap a box to filter.</div>
        <div class="gv-lead"><input class="gv-search" id="gvQ" aria-label="Search gages" placeholder="Search by ID, W number, OEM number or description" value="${esc(q)}"/></div>
        <div class="gv-scroll"><table><thead><tr><th>ID</th><th>Status</th><th>Due</th><th>In service</th><th>Description</th><th>Winchester</th><th>Identified as</th><th>Serial</th></tr></thead><tbody id="gvRows"></tbody></table></div></div>
      <div class="gv-panel"><div class="gv-title">Tracker entries to correct (${issues.length})</div><div class="gv-lead">Correct these in the Gage Tracker sheet, then update the portal.</div><div class="gv-scroll"><table><tbody>${issues.map(i => `<tr><td class="n"><b>${esc(i.id)}</b></td><td>${esc(i.msg)}</td></tr>`).join('')}</tbody></table></div></div></div>`;
    const day = v => /^\d{4}-\d\d-\d\d$/.test(v || '') ? date(v) : v || '';
    const fill = () => { const t = q.toLowerCase();
      b.querySelectorAll('[data-f]').forEach(x => { x.classList.toggle('on', x.dataset.f === tf); x.setAttribute('aria-pressed', x.dataset.f === tf); });
      $('gvRows').innerHTML = all.filter(is[tf]).filter(({ r }) => !t || FIELDS.some(k => String(r[k] || '').toLowerCase().includes(t))).map(({ r, s }) => { const m = G.identify(r);
        return `<tr class="${s.k in rank ? 'hl ' + s.k : ''}"><td class="n"><b>${esc(r.id)}</b></td><td class="n"><span class="gv-chip ${s.k}">${esc(s.t)}</span></td><td class="n">${esc(day(r.due_date))}</td><td class="n">${esc(day(r.in_service_date))}</td><td class="gv-desc">${esc(r.description)}</td><td class="n">${esc(r.w_no)}</td><td>${esc(m.ids.filter(x => !/^INST/.test(x)).join(', ').replace(/BOWL-(GO|SCRAP|DIA|DEPTH)/g, 'Bowl'))}${m.ids.length && !m.sure ? '?' : ''}</td><td class="n">${esc(r.serial)}</td></tr>`; }).join('') || '<tr><td colspan="8">No gages match.</td></tr>'; };
    b.querySelectorAll('[data-f]').forEach(x => x.onclick = () => { tf = tf === x.dataset.f ? 'all' : x.dataset.f; fill(); });
    $('gvQ').oninput = e => { q = e.target.value; fill(); }; fill();
  }

  function show(on) { document.body.classList.toggle('gage-mode', on); if (on) { if (!built) build(); render(); refresh(); } }
  return { load, clear, show };
})();
