const CORS = { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'authorization, x-client-info, apikey, content-type', 'access-control-allow-methods': 'POST, OPTIONS' };
const reply = (status, body) => new Response(JSON.stringify(body), { status, headers: { ...CORS, 'content-type': 'application/json' } });
const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;

export async function handle(req, env, fetcher = fetch) {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: CORS });
  if (req.method !== 'POST') return reply(405, { error: 'Not allowed.' });
  const secret = { apikey: env.key, authorization: 'Bearer ' + env.key, 'content-type': 'application/json' };
  try {
    const token = (req.headers.get('authorization') || '').replace(/^Bearer /i, '');
    const who = token && await fetcher(env.url + '/auth/v1/user', { headers: { apikey: env.key, authorization: 'Bearer ' + token } });
    const caller = who && who.ok ? await who.json() : null;
    if (!caller || !UUID.test(caller.id || '')) return reply(401, { error: 'Sign in again.' });
    const row = await fetcher(`${env.url}/rest/v1/portal_users?select=admin&user_id=eq.${caller.id}`, { headers: secret });
    if (!row.ok) throw new Error('admin check ' + row.status);
    if ((await row.json())[0]?.admin !== true) return reply(403, { error: 'Only an admin can manage users.' });

    const b = await req.json().catch(() => ({}));
    const password = typeof b.password === 'string' ? b.password : '';
    if (password.length < 8) return reply(422, { error: 'The password needs at least 8 characters.' });
    let r;
    if (b.action === 'create') {
      const email = String(b.email || '').trim().toLowerCase();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return reply(422, { error: 'Enter a valid email.' });
      r = await fetcher(env.url + '/auth/v1/admin/users', { method: 'POST', headers: secret, body: JSON.stringify({ email, password, email_confirm: true }) });
    } else if (b.action === 'password') {
      if (!UUID.test(b.user_id || '')) return reply(422, { error: 'Unknown user.' });
      // Only a locked user can change its own password
      const target = await fetcher(`${env.url}/rest/v1/portal_users?select=locked&user_id=eq.${b.user_id}`, { headers: secret });
      if (!target.ok) throw new Error('lock check ' + target.status);
      const found = (await target.json())[0];
      if (!found) return reply(422, { error: 'Unknown user.' });
      if (found.locked !== false && b.user_id.toLowerCase() !== caller.id.toLowerCase()) return reply(403, { error: 'This login is locked. Only it can change its own password.' });
      r = await fetcher(env.url + '/auth/v1/admin/users/' + b.user_id, { method: 'PUT', headers: secret, body: JSON.stringify({ password }) });
    } else return reply(422, { error: 'Unknown request.' });
    const out = await r.json().catch(() => ({}));
    if (r.ok) return reply(200, { user_id: out.id });
    if (out.error_code === 'email_exists') return reply(422, { error: 'That email already has a login. Set its access in the list below.' });
    if (out.error_code === 'weak_password') return reply(422, { error: 'That password is too weak. Try a longer one.' });
    throw new Error('auth ' + r.status + ' ' + (out.error_code || ''));
  } catch (e) { console.error(e.message); return reply(500, { error: 'Something went wrong. Try again.' }); }
}
