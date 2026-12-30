/* Reference Center: process flowcharts beside the shop work. The charts live in Supabase (supabase-shop-reference.sql), never in this public code. */
const RefUI = (() => {
  const $ = id => document.getElementById(id), LS = 'tsrs_ref';
  let charts = [], where = '', sel = '', seq = 0;
  try { sel = localStorage.getItem(LS) || ''; } catch (e) {}
  /* **bold**, *italic*, [label](https link) and "- " lists, on escaped text */
  const inline = t => esc(t).replace(/\[([^\]]+)\]\((https:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>').replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\*(.+?)\*/g, '<i>$1</i>');
  const md = t => String(t || '').split('\n').map(l => l.startsWith('- ') ? `<li>${inline(l.slice(2))}</li>` : `<p>${inline(l)}</p>`).join('').replace(/(<li>.*?<\/li>)+/g, m => `<ul>${m}</ul>`);
  const DRAFT = '<span class="rf-draft">DRAFT</span>';

  async function load() {
    const my = ++seq; where = ''; paint();
    if (!can('shop')) return;
    const { data, error } = await sb.from('shop_reference').select('*').order('sort');
    if (my !== seq) return;
    where = error ? (/PGRST205|42P01/.test(error.code || '') ? 'off' : 'error') : 'on'; charts = data || []; paint();
  }
  function clear() { seq++; charts = []; where = ''; paint(); }
  function paint() {
    const v = $('refView');
    if (where !== 'on' || !charts.length) {
      v.innerHTML = `<div class="sh-empty">${where === 'error' ? '<b>Could not load the Reference Center</b>Check your connection.<br/><button class="sh-btn" data-retry>Try again</button>' : where ? '<b>No flowcharts yet</b>The charts still need to be added.' : 'Loading…'}</div>`; return;
    }
    const c = charts.find(x => x.id === sel) || charts[0], d = c.body;
    v.innerHTML = `<div class="rf-note">${DRAFT} Everything in the Reference Center is a draft. Check the controlled work instruction before you act on it.</div>
      <div class="sh-body rf-body"><div class="sh-chips rf-pick">${charts.map(x => `<button class="sh-chip${x === c ? ' on' : ''}" aria-pressed="${x === c}" data-ref="${esc(x.id)}">${esc(x.label)}</button>`).join('')}</div>
      <header class="rf-top"><h1>${esc(d.title)} ${DRAFT}</h1><p>${esc(d.sub)}</p></header>
      ${d.phases.map((p, i) => `<section class="rf-phase${i % 2 ? ' back' : ''}"><h2>${esc(p.name)}</h2><ol>${p.steps.map(s => `<li${s.hold ? ' class="hold"' : ''}><div class="rf-step"><b>${s.n} ${esc(s.title)}</b>${s.note ? `<span>${esc(s.note)}</span>` : ''}</div><div class="rf-refs">${md(s.refs)}</div></li>`).join('')}</ol></section>`).join('')}
      <section class="rf-phase off"><h2>${esc(d.off.name)}</h2><ol>${d.off.steps.map(s => `<li><div class="rf-step">${md(s)}</div></li>`).join('')}</ol><div class="rf-before">${md(d.before)}</div></section>
      ${d.open ? `<section class="rf-open"><h2>To confirm before this leaves draft</h2>${md(d.open)}</section>` : ''}
      <section class="rf-lib"><h2>References</h2><div>${d.refs.map(r => `<div>${md(r)}</div>`).join('')}</div></section></div>`;
  }
  $('refView').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.ref) { sel = b.dataset.ref; try { localStorage.setItem(LS, sel); } catch (x) {} paint(); } else load();
  });
  function show(x) {
    document.body.classList.toggle('ref-mode', x);
    [['subWip', !x], ['subRef', x]].forEach(([id, on]) => { $(id).classList.toggle('on', on); $(id).setAttribute('aria-pressed', on); });
    if (x && ME && where !== 'on') load();
  }
  return { load, clear, show };
})();
