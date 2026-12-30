/* Gage summary sheet: writes a one page, letter size PDF. No library; text uses the PDF built-in Helvetica.
   make(data) lays the page out at full size and shrinks the type only as far as needed to stay on one page. */
(function (root, make) {
  if (typeof module === 'object' && module.exports) module.exports = make(); else root.GageSheet = make();
})(typeof self !== 'undefined' ? self : this, function () {
'use strict';
const W = 612, H = 792, M = 36, END = H - 40;
/* Helvetica character widths, codes 32 to 126 */
const REG = '278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 278 278 584 584 584 556 1015 667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 556 556 500 556 556 278 556 556 222 222 500 222 833 556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584'.split(' ').map(Number);
const BOLD = '278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 333 333 584 584 584 611 975 722 722 722 722 667 611 778 722 278 556 722 611 833 722 778 667 778 722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 556 611 556 611 556 333 611 611 278 278 556 278 889 611 611 611 611 389 556 333 611 556 778 556 556 500 389 280 389 584'.split(' ').map(Number);
const INK = '0.07 0.07 0.07', SOFT = '0.33 0.36 0.42', NAVY = '0.051 0.133 0.251', GOLD = '0.784 0.592 0.165', WHITE = '1 1 1', LINE = '0.8 0.82 0.86';
const TONE = { ok: '0.09 0.42 0.23', wa: '0.55 0.29 0', no: '0.67 0.12 0.12' };
const clean = s => String(s == null ? '' : s).normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[\u2010-\u2015]/g, '-').replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"').replace(/\s+/g, ' ').replace(/[^ -~]/g, '?').trim();
const width = (s, size, bold) => { let n = 0; for (const c of s) n += (bold ? BOLD : REG)[c.charCodeAt(0) - 32] || 556; return n * size / 1000; };
function wrap(text, max, size, bold) {
  const out = []; let cur = '';
  for (let w of clean(text).split(' ')) {
    while (width(w, size, bold) > max && w.length > 1) { let k = w.length; while (k > 1 && width(w.slice(0, k), size, bold) > max) k--; if (cur) { out.push(cur); cur = ''; } out.push(w.slice(0, k)); w = w.slice(k); }
    const t = cur ? cur + ' ' + w : w;
    if (cur && width(t, size, bold) > max) { out.push(cur); cur = w; } else cur = t;
  }
  if (cur) out.push(cur); return out;
}

function layout(d, k) {
  const ops = [], n = v => +v.toFixed(2); let y = 0;
  const rect = (x, t, w, h, c) => ops.push(`${c} rg ${n(x)} ${n(H - t - h)} ${n(w)} ${n(h)} re f`);
  const text = (s, x, base, size, bold, c) => { s = clean(s); if (s) ops.push(`BT ${c || INK} rg /${bold ? 'B' : 'R'} ${n(size)} Tf ${n(x)} ${n(H - base)} Td (${s.replace(/[\\()]/g, '\\$&')}) Tj ET`); };
  const right = (s, x, base, size, bold, c) => text(s, x - width(clean(s), size, bold), base, size, bold, c);
  const para = (s, x, w, size, bold, c) => { for (const l of wrap(s, w, size, bold)) { y += size * 1.25; text(l, x, y, size, bold, c); } };

  rect(M, 30, W - 2 * M, 46, NAVY); rect(M, 76, W - 2 * M, 3, GOLD);
  let lx = M + 12; if (d.logo) { const h = 32, w = h * d.logo.w / d.logo.h; ops.push(`q ${n(w)} 0 0 ${h} ${lx} ${H - 69} cm /L Do Q`); lx += w + 12; }
  text('Gage Summary Sheet', lx, 53, 17, true, WHITE); text('Truck Systems Rail Services, internal use', lx, 67, 8.5, false, '0.93 0.76 0.4');
  right(d.date, W - M - 12, 53, 9.5, true, WHITE); if (d.stamp) right('Gage Tracker as of ' + d.stamp, W - M - 12, 67, 8.5, false, '0.93 0.76 0.4');
  y = 83; para(d.title, M, W - 2 * M, 14 * k, true, NAVY);
  y += 1; para(d.aar, M, W - 2 * M, 9 * k, true, TONE[d.aarOk ? 'ok' : 'no']);
  y += 3; para(d.verdict, M, W - 2 * M, 10.5 * k, true, TONE[d.tone] || INK); para(d.detail, M, W - 2 * M, 8.5 * k, false, SOFT);

  const head = s => { y += 18 * k; text(s, M, y, 10.5 * k, true, NAVY); y += 4; rect(M, y, W - 2 * M, 1.2, GOLD); y += 1.2; };
  head('Characteristics that qualified the gages');
  const per = 4, cw = (W - 2 * M) / per;
  for (let r = 0; r < d.traits.length; r += per) {
    const top = y + 3; let low = top;
    d.traits.slice(r, r + per).forEach((t, c) => { const x = M + c * cw; y = top; para(t.label, x, cw - 8, 7.5 * k, false, SOFT); para(t.value, x, cw - 8, 9 * k, true, t.open ? TONE.wa : INK); low = Math.max(low, y); });
    y = low + 2 * k;
  }
  if (d.traits.some(t => t.open)) { y += 2; para('Amber items are not confirmed. The gage list can change with the answer.', M, W - 2 * M, 8 * k, false, TONE.wa); }

  head('Gages required');
  const cols = [['TS gage', 50], ['Serial', 50], ['Gage', 160], ['Gage number', 78], ['Qualified by', 112], ['Status', 90]], xs = []; cols.reduce((x, c) => { xs.push(x); return x + c[1]; }, M);
  const fs = 8.2 * k, pad = 4;
  y += 3; rect(M, y, W - 2 * M, 13 * k, NAVY); cols.forEach((c, i) => text(c[0], xs[i] + pad, y + 9.2 * k, 7.8 * k, true, WHITE)); y += 13 * k;
  d.groups.forEach(g => {
    rect(M, y, W - 2 * M, 11.5 * k, '0.93 0.945 0.965'); text(g.name, M + pad, y + 8.4 * k, 7.8 * k, true, NAVY); y += 11.5 * k;
    g.rows.forEach(r => {
      const top = y + 1.2 * k; let low = top;
      const cell = (i, parts) => { y = top; parts.forEach(([s, bold, c, f]) => para(s, xs[i] + pad, cols[i][1] - pad * 1.5, f || fs, bold, c)); low = Math.max(low, y); };
      cell(0, [[r.ts, true, r.ts === 'None' ? TONE.no : INK, 9 * k]]); cell(1, [[r.serial]]); cell(2, [[r.name, true], [r.cond, false, TONE.wa, 7.6 * k]]); cell(3, [[r.no]]); cell(4, [[r.by]]); cell(5, [[r.status, true, TONE[r.tone]], [r.due, false, SOFT, 7.6 * k]]);
      y = low + 3.2 * k; rect(M, y, W - 2 * M, .5, LINE); y += .5;
    });
  });
  y += 4 * k; if (d.kit) para('Shop instruments: ' + d.kit + '.', M, W - 2 * M, 8 * k);
  d.notes.concat('Confirm against the current AAR and OEM manuals before releasing a casting.').forEach(s => { y += 1.5; para(s, M, W - 2 * M, 7.6 * k, false, SOFT); });
  return { ops, y };
}

function make(d) {
  let k = 1, p = layout(d, k); while (p.y > END && k > .5) p = layout(d, k = +(k - .02).toFixed(2));
  const objs = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${W} ${H}] /Contents 4 0 R /Resources << /Font << /R 5 0 R /B 6 0 R >>${d.logo ? ' /XObject << /L 8 0 R >>' : ''} >> >>`,
    `<< /Length ${p.ops.join('\n').length} >>\nstream\n${p.ops.join('\n')}\nendstream`,
    ...['Helvetica', 'Helvetica-Bold'].map(f => `<< /Type /Font /Subtype /Type1 /BaseFont /${f} /Encoding /WinAnsiEncoding >>`), `<< /Title (${clean('TSRS Gage Summary ' + d.title).replace(/[\\()]/g, '\\$&')}) >>`];
  if (d.logo) objs.push(`<< /Type /XObject /Subtype /Image /Width ${d.logo.w} /Height ${d.logo.h} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${d.logo.jpeg.length} >>\nstream\n${d.logo.jpeg}\nendstream`);
  let s = '%PDF-1.4\n'; const at = objs.map((o, i) => { const a = s.length; s += `${i + 1} 0 obj\n${o}\nendobj\n`; return a; }), x = s.length;
  s += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n${at.map(a => String(a).padStart(10, '0') + ' 00000 n \n').join('')}trailer\n<< /Size ${objs.length + 1} /Root 1 0 R /Info 7 0 R >>\nstartxref\n${x}\n%%EOF`;
  const out = Uint8Array.from(s, c => c.charCodeAt(0)); out.scale = k; out.bottom = p.y; return out;
}
return { make, width, wrap, END };
});
