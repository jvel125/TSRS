/* Users view, admins only: add logins and set what each one can open. Rules live in supabase-access.sql, account changes in the portal-users function. */
const UsersUI = (() => {
  const $ = id => document.getElementById(id), SECTIONS = [['boards', 'Boards'], ['shop', 'Shop'], ['gages', 'Gages']], NAMES = [['none', 'None'], ['view', 'View'], ['edit', 'Edit']];
  let users = [], state = '', busy = false, adding = false;
  const on = () => document.body.classList.contains('users-mode');
  const pick = (k, l, v, off) => `<label>${l}<select data-k="${k}"${off ? ' disabled' : ''}>${NAMES.map(([id, t]) => `<option value="${id}"${id === v ? ' selected' : ''}>${t}</option>`).join('')}</select></label>`;
  async function load() {
    const { data, error } = await sb.from('portal_users').select('*').order('added_at');
    state = error ? 'error' : 'ok'; users = data || []; if (error) console.error(error); render();
  }
  /* Account changes need the secret key, so they run in the portal-users function, which checks for an admin again */
  async function call(body) {
    const { data, error } = await sb.functions.invoke('portal-users', { body });
    if (!error) return data;
    let msg = ''; try { msg = (await error.context.json()).error; } catch (e) {}
    throw new Error(msg || 'Not saved. Check your connection and try again.');
  }
  function render() {
    if (!on() || !ME || !ME.admin) return;
    /* The form is built once, so a list refresh never clears what is being typed */
    if (!$('usList')) $('usersView').innerHTML = `<div class="us-head"><h2>Users</h2><button class="us-btn pri" id="usOpen" aria-controls="usForm" aria-expanded="false">+ Add user</button></div>
      <form class="us-card" id="usForm" autocomplete="off" hidden>
        <div class="us-grid who"><label>Name<input id="usName" required/></label><label>Email<input id="usEmail" type="email" autocomplete="off" required/></label><label>Password<input id="usPass" type="text" minlength="8" autocomplete="off" required/></label></div>
        <div class="us-grid">${SECTIONS.map(([k, l]) => pick(k, l, 'none')).join('')}</div>
        <div class="us-err" id="usErr" role="alert"></div><button class="us-btn pri" id="usAdd">Add user</button></form>
      <p class="us-note">Admins can edit everything and manage users.</p><div id="usList"></div>`;
    $('usList').innerHTML = `${state === 'error' ? '<p class="us-note">Could not load the users. Reload to try again.</p>' : !state ? '<p class="us-note">Loading…</p>' : users.map(u => { const self = u.user_id === ME.user_id;
        return `<section class="us-card" data-u="${esc(u.user_id)}"><div class="us-top"><div><b>${esc(u.name || u.email)}</b>${u.name ? `<span>${esc(u.email)}</span>` : ''}</div>${u.locked && !self ? '' : '<button class="us-btn" data-pw>Set new password</button>'}</div>
          ${u.admin ? `<div class="us-full">Admin: full access${u.locked ? ' (locked)' : self ? ' (you)' : ''}</div>` : `<div class="us-grid">${SECTIONS.map(([k, l]) => pick(k, l, u[k])).join('')}</div>`}
          ${self || u.locked ? '' : `<label class="us-admin"><input type="checkbox" data-k="admin"${u.admin ? ' checked' : ''}/>Admin</label>`}</section>`; }).join('')}`;
  }
  function openForm(x) { adding = x; $('usForm').hidden = !x; const b = $('usOpen'); b.textContent = x ? 'Cancel' : '+ Add user'; b.classList.toggle('pri', !x); b.setAttribute('aria-expanded', x); if (x) $('usName').focus(); else { $('usForm').reset(); $('usErr').textContent = ''; } }
  async function save(id, patch) {
    const { data, error } = await sb.from('portal_users').update(patch).eq('user_id', id).select();
    if (error || !data.length) throw error || new Error('No row changed');
    const i = users.findIndex(u => u.user_id === id); if (i >= 0) users[i] = data[0]; else users.push(data[0]);
    return data[0];
  }
  $('usersView').addEventListener('change', async e => {
    const c = e.target.closest('[data-u]'), k = e.target.dataset.k; if (!c || !k) return;
    const u = users.find(x => x.user_id === c.dataset.u), v = k === 'admin' ? e.target.checked : e.target.value;
    if (k === 'admin' && v && !confirm(`Make ${u.name || u.email} an admin? They will be able to edit everything and manage users.`)) { e.target.checked = false; return; }
    try { await save(u.user_id, { [k]: v }); toast(`${u.name || u.email} updated`); if (k === 'admin') render(); }
    catch (x) { console.error(x); toast('Not saved. Check your connection and try again.'); await load(); }
  });
  $('usersView').addEventListener('click', async e => {
    if (e.target.id === 'usOpen' && !busy) return openForm(!adding);
    if (!e.target.closest('[data-pw]') || busy) return;
    const u = users.find(x => x.user_id === e.target.closest('[data-u]').dataset.u), p = prompt(`New password for ${u.name || u.email} (at least 8 characters)`);
    if (p === null) return; busy = true;
    try { await call({ action: 'password', user_id: u.user_id, password: p }); toast('Password changed'); } catch (x) { toast(x.message); } finally { busy = false; }
  });
  $('usersView').addEventListener('submit', async e => {
    e.preventDefault(); if (busy) return; busy = true;
    const b = $('usAdd'), err = $('usErr'), name = $('usName').value.trim(), access = Object.fromEntries([...document.querySelectorAll('#usForm [data-k]')].map(s => [s.dataset.k, s.value]));
    err.textContent = ''; b.disabled = true; b.textContent = 'Adding…';
    try {
      const { user_id } = await call({ action: 'create', email: $('usEmail').value.trim(), password: $('usPass').value });
      try { await save(user_id, { name, ...access }); } catch (x) { console.error(x); await load(); openForm(false); toast('Login made, but its access was not saved. Set it below.'); return; }
      render(); openForm(false); toast(`${name} added`);
    } catch (x) { err.textContent = x.message; } finally { busy = false; b.disabled = false; b.textContent = 'Add user'; }
  });
  function clear() { users = []; state = ''; adding = false; $('usersView').innerHTML = ''; }
  function show(x) { document.body.classList.toggle('users-mode', x); if (x && ME && ME.admin) { render(); load(); } }
  return { clear, show };
})();
