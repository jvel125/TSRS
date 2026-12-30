import test from 'node:test'; import assert from 'node:assert/strict';
import { handle } from '../supabase/functions/portal-users/users.js';
const ID = '00000000-0000-0000-0000-000000000001', NEW = '00000000-0000-0000-0000-000000000002';
async function run(body, { admin = true, token = 'good', auth = [200, { id: NEW }], target = [{ locked: false }], lock = 200 } = {}) {
  const calls = [], json = (s, b) => new Response(JSON.stringify(b), { status: s });
  const r = await handle(new Request('http://f', { method: 'POST', headers: token ? { authorization: 'Bearer ' + token } : {}, body: JSON.stringify(body) }), { url: 'http://x', key: 'secret' }, async (u, o) => {
    if (u.endsWith('/auth/v1/user')) return o.headers.authorization === 'Bearer good' ? json(200, { id: ID }) : json(401, {});
    if (u.includes('select=locked')) return json(lock, target);
    if (u.includes('/rest/v1/')) return json(200, admin === null ? [] : [{ admin }]);
    calls.push({ u, m: o.method, b: JSON.parse(o.body) }); return json(...auth);
  });
  return { status: r.status, j: await r.json(), calls };
}
const make = { action: 'create', email: ' New.User@Example.com ', password: 'longenough' };
test('An admin can add a login and set a password', async () => {
  const a = await run(make); assert.equal(a.status, 200); assert.equal(a.j.user_id, NEW); assert.deepEqual(a.calls[0].b, { email: 'new.user@example.com', password: 'longenough', email_confirm: true });
  const p = await run({ action: 'password', user_id: NEW, password: 'longenough' }); assert.equal(p.status, 200); assert.equal(p.calls[0].m, 'PUT'); assert.ok(p.calls[0].u.endsWith(NEW));
});
test('Nobody else can', async () => {
  for (const [o, s] of [[{ admin: false }, 403], [{ admin: null }, 403], [{ token: 'bad' }, 401], [{ token: '' }, 401]]) { const r = await run(make, o); assert.equal(r.status, s); assert.equal(r.calls.length, 0); }
});
test('Bad input and taken emails are explained', async () => {
  for (const b of [{ ...make, password: 'short' }, { ...make, email: 'nope' }, { action: 'password', user_id: '../x', password: 'longenough' }, { action: 'other', password: 'longenough' }]) { const r = await run(b); assert.equal(r.status, 422); assert.equal(r.calls.length, 0); }
  assert.match((await run(make, { auth: [422, { error_code: 'email_exists' }] })).j.error, /already has a login/);
});
test('A locked login can only change its own password', async () => {
  const pw = id => ({ action: 'password', user_id: id, password: 'longenough' }), locked = [{ locked: true }];
  const other = await run(pw(NEW), { target: locked }); assert.equal(other.status, 403); assert.match(other.j.error, /locked/); assert.equal(other.calls.length, 0);
  const self = await run(pw(ID), { target: locked }); assert.equal(self.status, 200); assert.equal(self.calls.length, 1);
  for (const [o, s] of [[{ target: [] }, 422], [{ target: [{}] }, 403], [{ lock: 500 }, 500]]) { const r = await run(pw(NEW), o); assert.equal(r.status, s); assert.equal(r.calls.length, 0); }
});
