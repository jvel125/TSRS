/* Shop steps, from WI 06 (bolster) and WI 07 (side frame). Numbers are the work instruction steps each one covers.
   Received, Ready to ship and Shipped are not in the work instructions; they bracket the job. Ids must match supabase-shop.sql. */
const ShopRules = (() => {
  const COMPS = { bolster: 'Bolster', sideframe: 'Side frame' };
  const STEPS = [
    { id: 'received', label: 'Received' },
    { id: 'inspect',  label: 'Inspection',        wi: '1 to 3', does: 'Markings and cast date, visual inspection, casting type' },
    { id: 'setup',    label: 'Gage and weld setup', wi: '4 to 7', does: 'Gages identified and checked, welding machine checked, casting prepped' },
    { id: 'gage',     label: 'First gaging',      wi: '8', does: { bolster: 'Bolster bowl and wear liners', sideframe: 'Thrust lugs, pair gage, pedestal roof and squareness' } },
    { id: 'restore',  label: 'Restoration',       wi: '9', does: { bolster: 'Friction pocket: slope face, side wall, gibs', sideframe: 'Column spacing, build-up and bolt torque' } },
    { id: 'final',    label: 'Cleanup and final gage', wi: '10', does: 'Weld cleanup, then final gage check of all repaired areas' },
    { id: 'qa',       label: 'QA hold',           wi: '10', does: 'QA hold review' },
    { id: 'railinc',  label: 'Railinc and label', wi: '11', does: 'Component Registry entry, barcode label, Final Acceptance Indicator' },
    { id: 'signoff',  label: 'Sign-off',          wi: '12', does: 'Inspector and QA sign-off' },
    { id: 'ready',    label: 'Ready to ship' },
    { id: 'shipped',  label: 'Shipped' },
  ];
  const at = id => STEPS.findIndex(s => s.id === id), step = id => STEPS[at(id)];
  const next = id => STEPS[at(id) + 1] || null, prev = id => STEPS[at(id) - 1] || null;
  const does = (id, comp) => { const d = step(id).does; return !d ? '' : typeof d === 'string' ? d : d[comp]; };
  const doc = comp => comp === 'bolster' ? 'WI 06' : 'WI 07';
  const days = (iso, now = Date.now()) => Math.max(0, Math.floor((now - new Date(iso)) / 86400000));
  /* Job counts. Scrapped pieces are counted apart and never as finished. */
  function summary(items) {
    const live = items.filter(i => i.state !== 'scrap');
    return { total: live.length, done: live.filter(i => at(i.step) >= at('ready')).length, shipped: live.filter(i => i.step === 'shipped').length,
      hold: live.filter(i => i.state === 'hold').length, scrap: items.length - live.length };
  }
  /* Where a job stands: the steps its pieces are on, and how far along they are together. Scrapped pieces are left out. */
  function progress(items) {
    const on = items.filter(i => i.state !== 'scrap').map(i => at(i.step) + 1); if (!on.length) return null;
    const lo = Math.min(...on), hi = Math.max(...on), of = STEPS.length;
    return { text: lo === hi ? `Step ${lo} of ${of}` : `Steps ${lo} to ${hi} of ${of}`, pct: Math.round(on.reduce((a, b) => a + b, 0) / on.length / of * 100) };
  }
  /* New pieces for a job, numbered after the ones it already has */
  function pieces({ card_id, job, comp, qty, serials = '', by_name }, items, uid) {
    const list = serials.split(/[\n,]+/).map(s => s.trim()).filter(Boolean), n = Number(qty);
    if (!COMPS[comp]) throw new Error('Pick bolster or side frame.');
    if (!Number.isInteger(n) || n < 1 || n > 200) throw new Error('Enter a quantity from 1 to 200.');
    if (list.length > n) throw new Error(`There are ${list.length} serial numbers for ${n} ${n === 1 ? 'piece' : 'pieces'}.`);
    const from = items.filter(i => i.card_id === card_id && i.comp === comp).reduce((m, i) => Math.max(m, i.num), 0);
    return Array.from({ length: n }, (_, k) => ({ id: uid(), card_id, job, comp, num: from + k + 1, serial: list[k] || '', by_name }));
  }
  return { COMPS, STEPS, step, next, prev, does, doc, days, summary, progress, pieces };
})();
if (typeof module !== 'undefined') module.exports = ShopRules;
