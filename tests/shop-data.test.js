const test = require('node:test'), assert = require('node:assert'), fs = require('node:fs'), path = require('node:path');
const S = require('../portal/shop-data.js');
let n = 0; const uid = () => 'i' + ++n;
test('Steps run in order and match the database', () => {
  let s = 'received', seen = [s]; while (S.next(s)) seen.push(s = S.next(s).id);
  assert.deepEqual(seen, S.STEPS.map(x => x.id));
  assert.equal(S.prev('received'), null);
  assert.ok(seen.indexOf('qa') < seen.indexOf('railinc'));
  const sql = fs.readFileSync(path.join(__dirname, '../supabase-shop.sql'), 'utf8').match(/step IN \(([^)]*)\)/)[1];
  assert.deepEqual(sql.match(/\w+/g), seen);
});
test('New pieces continue the numbering for the same job and casting', () => {
  const have = [{ card_id: 'a', comp: 'bolster', num: 4 }, { card_id: 'a', comp: 'sideframe', num: 9 }, { card_id: 'b', comp: 'bolster', num: 7 }];
  const p = S.pieces({ card_id: 'a', job: 'J', comp: 'bolster', qty: '3', serials: '111, 222', by_name: 'X' }, have, uid);
  assert.deepEqual(p.map(x => [x.num, x.serial]), [[5, '111'], [6, '222'], [7, '']]);
  for (const qty of ['0', '', '1.5', '201']) assert.throws(() => S.pieces({ card_id: 'a', comp: 'bolster', qty }, [], uid), /quantity/);
  assert.throws(() => S.pieces({ card_id: 'a', comp: 'bolster', qty: 1, serials: '1\n2' }, [], uid), /2 serial/);
});
test('Scrapped pieces are not counted as finished', () => {
  const i = (step, state = 'active') => ({ step, state });
  assert.deepEqual(S.summary([i('ready'), i('shipped'), i('qa', 'hold'), i('ready', 'scrap')]), { total: 3, done: 2, shipped: 1, hold: 1, scrap: 1 });
});

test('A job shows the steps its castings are on, leaving out scrap', () => {
  const i = (step, state = 'active') => ({ step, state });
  assert.deepEqual(S.progress([i('inspect')]), { text: 'Step 2 of 11', pct: 18 });
  assert.equal(S.progress([i('received'), i('gage', 'hold'), i('shipped', 'scrap')]).text, 'Steps 1 to 4 of 11');
  assert.equal(S.progress([i('shipped')]).pct, 100);
  assert.equal(S.progress([i('qa', 'scrap')]), null);
});
