/* Shop floor view: each casting moves through the work instruction steps. Rules live in shop-data.js, data in Supabase (supabase-shop.sql). */
const ShopUI = (() => {
  const S = ShopRules, $ = id => document.getElementById(id), LS = 'tsrs_shop_who';
  const PEOPLE = ['Jorge Velasco', 'Alejandro Velasco', 'Ryan Ramos', 'Ryan Looney', 'Ernie Guzman'];  /* everyone who works in the shop, whether or not they see the boards */
  let items = [], jobs = [], where = '', chan = null, seq = 0, job = '', stepF = '', open = '', log = null, adding = false, busy = false, who = '';
  try { who = localStorage.getItem(LS) || ''; } catch (e) {}
  if (!PEOPLE.includes(who)) who = '';
  const on = () => document.body.classList.contains('shop-mode');
  const key = i => i.card_id || 'x:' + i.job;
  const name = i => `${S.COMPS[i.comp]} ${i.num}`;

  async function load() {
    const my = ++seq, all = [];
    if (!can('shop')) return;
    const jr = await sb.rpc('shop_jobs'); if (my !== seq) return;
    jobs = jr.data || [];
    if (!who && PEOPLE.includes(ME.name)) who = ME.name;
    for (let from = 0; ; from += 1000) {
      const { data, error } = await sb.from('shop_items').select('*').order('id').range(from, from + 999);
      if (my !== seq) return;
      if (error) { where = /PGRST205|42P01/.test(error.code || '') ? 'off' : 'error'; items = []; return paint(); }
      all.push(...data); if (data.length < 1000) break;
    }
    items = all; where = 'on';
    if (!chan) chan = sb.channel('shop-live').on('postgres_changes', { event: '*', schema: 'public', table: 'shop_items' }, p => { if (p.new && p.new.id) { put(p.new); paint(); } })
      .subscribe(s => { if (s === 'SUBSCRIBED' && chan && chan.again) load(); if (chan) chan.again = true; });
    paint();
  }
  function clear() { seq++; if (chan) { sb.removeChannel(chan); chan = null; } items = []; jobs = []; where = ''; job = stepF = open = ''; log = null; adding = false; paint(); }
  function put(n) { const i = items.findIndex(x => x.id === n.id); if (i < 0) items.push(n); else items[i] = n; }
  /* A phone or tablet that was asleep may have missed updates */
  document.addEventListener('visibilitychange', () => { if (!document.hidden && on() && where === 'on') load(); });

  function needWho() { if (who) return false; toast('Pick your name first'); $('shWho').focus(); return true; }
  /* Saves only if the piece is still where this screen shows it, so two people cannot move it twice */
  async function change(i, patch, msg) {
    if (busy || needWho()) return; busy = true;
    try {
      const { data, error } = await sb.from('shop_items').update({ ...patch, by_name: who }).eq('id', i.id).eq('step', i.step).eq('state', i.state).select();
      if (error) { console.error(error); toast('Not saved. Check your connection and try again.'); return; }
      if (!data.length) { toast('Someone else just updated this piece'); await load(); return; }
      put(data[0]); toast(msg); if (open === i.id) loadLog(i.id);
    } finally { busy = false; paint(); }
  }
  async function loadLog(id) {
    log = null; const { data, error } = await sb.from('shop_events').select('*').eq('item_id', id).order('id', { ascending: false });
    if (open !== id) return; log = error ? 'error' : data; paint();
  }

  function paint() {
    if (!on()) return;
    const v = $('shopView'), a = document.activeElement;
    if (v.contains(a) && /^(INPUT|TEXTAREA)$/.test(a.tagName)) return;  /* do not wipe what someone is typing */
    render();
  }
  function render() {
    const v = $('shopView'), ed = can('shop', 'edit');
    if (where !== 'on') {
      v.innerHTML = `<div class="sh-empty">${where === 'off' ? '<b>Shop tracking is not switched on yet</b>The database tables still need to be added.' : where === 'error' ? '<b>Could not load the shop</b>Check your connection.<br/><button class="sh-btn" data-a="retry">Try again</button>' : 'Loading…'}</div>`; return;
    }
    const groups = {}; items.forEach(i => (groups[key(i)] = groups[key(i)] || []).push(i));
    if (job && !groups[job]) job = '';
    const label = k => { const c = jobs.find(x => x.id === k); return c ? c.company : groups[k][0].job; };
    const live = Object.keys(groups).filter(k => { const s = S.summary(groups[k]); return k === job || s.shipped < s.total; }).sort((a, b) => label(a).localeCompare(label(b)));
    const inJob = items.filter(i => job ? key(i) === job : i.step !== 'shipped' && i.state !== 'scrap');
    const is = (i, f) => f === 'hold' ? i.state === 'hold' : f === 'scrap' ? i.state === 'scrap' : i.step === f && i.state !== 'scrap';
    const filters = [...S.STEPS, { id: 'hold', label: 'On hold' }, { id: 'scrap', label: 'Scrapped' }].map(s => ({ ...s, n: inJob.filter(i => is(i, s.id)).length })).filter(s => s.n);
    if (stepF && !filters.some(f => f.id === stepF)) stepF = '';
    const list = inJob.filter(i => !stepF || is(i, stepF)).sort((a, b) => a.job.localeCompare(b.job) || a.comp.localeCompare(b.comp) || a.num - b.num);
    const sections = [...S.STEPS.map((s, n) => [s.label, list.filter(i => i.step === s.id && i.state !== 'scrap'), `Step ${n + 1} of ${S.STEPS.length}`]), ['Scrapped', list.filter(i => i.state === 'scrap')]].filter(x => x[1].length);
    v.innerHTML = `${ed ? `<div class="sh-head"><label for="shWho">Working as</label><select id="shWho"><option value="">Pick your name</option>${PEOPLE.map(p => `<option${p === who ? ' selected' : ''}>${esc(p)}</option>`).join('')}</select>
        <button class="sh-btn pri" data-a="add">${adding ? 'Close' : '+ Add castings'}</button></div>` : ''}
      <div class="sh-body">${adding ? form() : ''}
      ${live.length ? `<div class="sh-jobs">${live.map(k => { const s = S.summary(groups[k]), p = S.progress(groups[k]);
        return `<button class="sh-job${k === job ? ' on' : ''}" aria-pressed="${k === job}" data-job="${esc(k)}"><b>${esc(label(k))}</b>${p ? `<strong>${p.text}</strong>` : ''}<span>${s.done} of ${s.total} finished${s.hold ? `, ${s.hold} on hold` : ''}${s.scrap ? `, ${s.scrap} scrapped` : ''}</span><i><u style="width:${p ? p.pct : 0}%"></u></i></button>`; }).join('')}</div>` : ''}
      ${filters.length ? `<div class="sh-chips"><button class="sh-chip${stepF ? '' : ' on'}" data-step="">All ${inJob.length}</button>${filters.map(f => `<button class="sh-chip${f.id === stepF ? ' on' : ''}" data-step="${f.id}">${f.label} ${f.n}</button>`).join('')}</div>` : ''}
      ${sections.map(([t, l, n]) => `<h2 class="sh-h">${t}${n ? `<span>${n}</span>` : ''}<span>${l.length} ${l.length === 1 ? 'casting' : 'castings'}</span></h2><div class="sh-list">${l.map(i => row(i, label(key(i)))).join('')}</div>`).join('') || (adding ? '' : `<div class="sh-empty"><b>No castings in the shop</b>${ed ? 'Tap Add castings to start a job.' : ''}</div>`)}</div>`;
  }
  function form() {
    const j = jobs;
    if (!j.length) return '<div class="sh-form">Add the job to the Operations board first, then add its castings here.</div>';
    return `<form class="sh-form" id="shForm"><div><label for="shJob">Job</label><select id="shJob">${j.map(c => `<option value="${esc(c.id)}"${c.id === job ? ' selected' : ''}>${esc(c.company)}</option>`).join('')}</select></div>
      <div><label for="shComp">Casting</label><select id="shComp">${Object.entries(S.COMPS).map(([k, l]) => `<option value="${k}">${l}</option>`).join('')}</select></div>
      <div><label for="shQty">Quantity</label><input id="shQty" type="number" inputmode="numeric" min="1" max="200" value="1"/></div>
      <div class="wide"><label for="shSer">Serial numbers (optional, one per line)</label><textarea id="shSer" rows="3"></textarea></div>
      <button class="sh-btn pri wide">Add to Received</button></form>`;
  }
  function row(i, jobName) {
    const s = S.step(i.step), nx = S.next(i.step), pv = S.prev(i.step), d = S.days(i.step_at), o = open === i.id, ed = can('shop', 'edit'), act = i.state === 'active';
    return `<article class="sh-item ${i.state}"><div class="sh-top"><button class="sh-name" data-open="${esc(i.id)}" aria-expanded="${o}"><b>${name(i)}</b>${i.serial ? `<span>Serial ${esc(i.serial)}</span>` : ''}<span>${esc(jobName)}</span>
        ${i.state === 'hold' ? `<em>On hold: ${esc(i.reason)}</em>` : i.state === 'scrap' ? `<em>Scrapped at ${s.label}: ${esc(i.reason)}</em>` : i.step !== 'shipped' ? `<span>${d ? `${d} ${d === 1 ? 'day' : 'days'} at this step` : 'Here since today'}</span>` : ''}</button>
        ${!ed ? '' : act && nx ? `<button class="sh-btn pri go" data-a="next" data-id="${esc(i.id)}"><small>Done, move to</small>${nx.label}</button>` : i.state === 'hold' ? `<button class="sh-btn go" data-a="release" data-id="${esc(i.id)}">Release hold</button>` : ''}</div>
      ${o ? `<div class="sh-more">${s.does ? `<p><b>Work instruction ${S.doc(i.comp)}, ${/ to /.test(s.wi) ? 'steps' : 'step'} ${s.wi}:</b> ${S.does(i.step, i.comp)}</p>` : ''}
        ${ed ? `<div class="sh-acts"><button class="sh-btn" data-a="serial" data-id="${esc(i.id)}">${i.serial ? 'Change' : 'Add'} serial</button>${act && i.step !== 'shipped' ? `<button class="sh-btn" data-a="hold" data-id="${esc(i.id)}">Hold for Quality Review</button>` : ''}
          ${act && pv ? `<button class="sh-btn" data-a="back" data-id="${esc(i.id)}">Back to ${pv.label}</button>` : ''}${i.state === 'scrap' ? `<button class="sh-btn" data-a="release" data-id="${esc(i.id)}">Undo scrap</button>` : i.step !== 'shipped' ? `<button class="sh-btn bad" data-a="scrap" data-id="${esc(i.id)}">Scrap</button>` : ''}</div>` : ''}
        <h3>History</h3>${log === 'error' ? '<p>Could not load the history.</p>' : log ? `<ul>${log.map(e => `<li><b>${S.step(e.step).label}${e.state === 'hold' ? ', on hold' : e.state === 'scrap' ? ', scrapped' : ''}</b>${e.reason ? ' ' + esc(e.reason) : ''}<span>${esc(e.by_name)}, ${new Date(e.at).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' })}</span></li>`).join('')}</ul>` : '<p>Loading…</p>'}</div>` : ''}</article>`;
  }

  const ask = t => { const r = prompt(t); return r === null ? null : r.trim(); };
  const ACTS = {
    next: i => change(i, { step: S.next(i.step).id, reason: '' }, `${name(i)} moved to ${S.next(i.step).label}`),
    back: i => change(i, { step: S.prev(i.step).id, reason: '' }, `${name(i)} moved back to ${S.prev(i.step).label}`),
    release: i => change(i, { state: 'active', reason: '' }, `${name(i)} is active again`),
    hold: i => { if (needWho()) return; const r = ask(`Why is ${name(i)} on hold?`); if (r) change(i, { state: 'hold', reason: r }, `${name(i)} is on hold`); else if (r === '') toast('A hold needs a reason'); },
    scrap: i => { if (needWho()) return; const r = ask(`Scrap ${name(i)}? Enter the reason.`); if (r) change(i, { state: 'scrap', reason: r }, `${name(i)} scrapped`); else if (r === '') toast('Scrapping needs a reason'); },
    serial: i => { if (needWho()) return; const r = prompt(`Serial number for ${name(i)}`, i.serial); if (r !== null) change(i, { serial: r.trim() }, 'Serial saved'); },
  };
  $('shopView').addEventListener('click', async e => {
    const b = e.target.closest('button'); if (!b) return; const d = b.dataset;
    if (d.id) { const i = items.find(x => x.id === d.id); if (i) ACTS[d.a](i); }
    else if (d.a === 'retry') load();
    else if (d.a === 'add') { adding = !adding; if (adding) { const jr = await sb.rpc('shop_jobs'); if (jr.data) jobs = jr.data; } render(); }
    else if (d.open) { open = open === d.open ? '' : d.open; log = null; render(); if (open) loadLog(open); }
    else if (d.job !== undefined) { job = job === d.job ? '' : d.job; stepF = ''; render(); }
    else if (d.step !== undefined) { stepF = d.step; render(); }
  });
  $('shopView').addEventListener('change', e => { if (e.target.id === 'shWho') { who = e.target.value; try { localStorage.setItem(LS, who); } catch (x) {} } });
  $('shopView').addEventListener('submit', async e => {
    e.preventDefault(); if (busy || needWho()) return;
    const c = jobs.find(x => x.id === $('shJob').value); if (!c) return;
    let rows; try { rows = S.pieces({ card_id: c.id, job: c.company, comp: $('shComp').value, qty: $('shQty').value, serials: $('shSer').value, by_name: who }, items, uid); } catch (x) { toast(x.message); return; }
    busy = true; const { data, error } = await sb.from('shop_items').insert(rows).select(); busy = false;
    if (error) { console.error(error); toast('Not saved. Check your connection and try again.'); return; }
    data.forEach(put); job = c.id; stepF = ''; adding = false; render(); toast(`${data.length} added to Received`);
  });
  function show(x) { document.body.classList.toggle('shop-mode', x); if (x) render(); }
  return { load, clear, show };
})();
