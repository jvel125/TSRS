/* TSRS gage verification rules.
   Pure data + functions (no page code), so the same file runs in the portal and in node tests.
   Holds only published gage numbers and selection rules. The TSRS tracker (serials, dates) is never stored here. */
(function (root, make) {
  if (typeof module === 'object' && module.exports) module.exports = make(); else root.GageRules = make();
})(typeof self !== 'undefined' ? self : this, function () {
'use strict';

const SRC = {
  m214: 'AAR M-214 (08/2025), App. D',
  chk:  'M-214 checklist, OEM gages in use',
  rc:   'Amsted Ride Control / SSRC manual (05-13-2025)',
  mc:   'Amsted Motion Control / SSRM manual (05-13-2025)',
  rm:   'Amsted RideMaster manual (2021)',
  sct:  'Wabtec SCT Barber manual (Rev. 9/23)',
  sm:   'Swing Motion maintenance manual',
  tk:   'TrakMaster maintenance manual',
  xcr:  'Buckeye XC-R maintenance manual',
  q4:   'Strato Q4 maintenance manual',
  nat:  'National C-1 / Super C-1 maintenance manual',
  win:  'Winchester M-214 gage list',
};

const SIZES = [
  { id: '50',  label: '50 ton (5 1/2 x 10)',        brg: '5 1/2 x 10' },
  { id: '70',  label: '70 ton (6 x 11, 6 x 8)',            brg: '6 x 11' },
  { id: '100', label: '100/110 ton (6 1/2 x 12, 6 1/2 x 9)', brg: '6 1/2 x 12' },
  { id: '125', label: '125 ton (7 x 12, 7 x 9)',           brg: '7 x 12' },
];
const BOWLS = [
  { id: '12x1-1/8', label: '12 in x 1 1/8' }, { id: '14x1-1/8', label: '14 in x 1 1/8' },
  { id: '15x1-1/8', label: '15 in x 1 1/8' }, { id: '15x1-3/4', label: '15 in x 1 3/4' },
  { id: '16x1-1/8', label: '16 in x 1 1/8' }, { id: '16x1-3/4', label: '16 in x 1 3/4' },
  { id: '16x2', label: '16 in x 2' },
];

/* Families: sizes offered and variant choices */
/* TSRS truck types on the AAR M-214 approval (audit 11/19/2026): T1 ASF, T2 Barber. When AAR adds one, set aar on its family below. */
const FAMILIES = {
  barber: { label: 'Barber S-2 (Wabtec SCT)', aar: 'T2 Barber', sizes: ['50', '70', '100', '125'] },
  rc:     { label: 'Ride Control (ASF)', aar: 'T1 ASF', sizes: ['70', '100', '125'], variants: [
    { id: 'rc70', size: '70', label: '70T Ride Control' },
    { id: 'rc70ll53', size: '70', label: '70T low level, 5 ft 3 in wheel base' },
    { id: 'rc70ll51', size: '70', label: '70T low level, 5 ft 1 in wheel base' },
    { id: 'rc78', size: '100', label: '100T, 7 and 8 coil' },
    { id: 'rc9', size: '100', label: '100T, 9 coil' },
    { id: 'rc125', size: '125', label: '125T Grade C, standard rotation stops' },
    { id: 'rc125wl', size: '125', label: '125T Grade C, wide land rotation stops' } ] },
  ssrc:   { label: 'Super Service Ride Control (ASF)', aar: 'T1 ASF', sizes: ['70', '100'], variants: [
    { id: 'ss70', size: '70', label: '70T, all other patterns' },
    { id: 'ss70p', size: '70', label: '70T, bolster 498 / side frame 496' },
    { id: 'ss100', size: '100', label: '100T, all other patterns' },
    { id: 'ss100p', size: '100', label: '100T, bolster 22444 (C,L,M,N,O,P,R), 22472, 472 / side frame 22470, 470' } ] },
  rm:     { label: 'RideMaster (ASF)', aar: 'T1 ASF', sizes: ['70', '100'] },
  mc:     { label: 'Motion Control / Super Service RideMaster (ASF)', aar: 'T1 ASF', sizes: ['70', '100', '125'] },
  sm:     { label: 'Swing Motion', sizes: ['70', '100', '125'], variants: [
    { id: 'smstd', size: '70', label: '6 x 11 standard' },
    { id: 'smlow', size: '70', label: '6 x 11 low deck' } ] },
  tk:     { label: 'TrakMaster', sizes: ['100'] },
  xcr:    { label: 'Buckeye XC-R', sizes: ['100'] },
  q4:     { label: 'Strato Q4', sizes: ['70'] },
  nat:    { label: 'National C-1 / Super C-1', sizes: ['50', '70', '100', '125'] },
  other:  { label: 'Other / not identified (AAR gages only)', sizes: ['50', '70', '100', '125'] },
};
const STABS = [
  { id: 'A', label: 'S-2-A' }, { id: 'B', label: 'S-2-B' }, { id: 'C', label: 'S-2-C' }, { id: 'D', label: 'S-2-D' },
  { id: 'HD', label: 'S-2-HD' }, { id: '9C', label: 'S-2-HD-9C' }, { id: 'E', label: 'S-2-E' } ];
const LANDS = [
  { id: 'reg', label: 'Regular' }, { id: 'wl', label: 'Wide land' }, { id: 'comb', label: 'Combination' },
  { id: 'lpc', label: 'Low profile combination' }, { id: 'd4', label: 'Low conveyance, D-4 springs' },
  { id: 'd5', label: 'Low conveyance, D-5 springs' } ];

/* ── WINCHESTER W-NUMBER -> OEM / AAR NUMBER ──
   sure:false = the dash is not confirmed by any document we have; the marking on the gage must be read. */
const WMAP = {};
const add = (w, ids, sure) => { WMAP[w] = { ids: [].concat(ids), sure: sure !== false }; };
const series = (fam, oem, dashes) => dashes.forEach(d => add(`${fam}-${d}`, `${oem}-${d}`));
[['2', '14x1-1/8'], ['3', '15x1-1/8'], ['4', '15x1-3/4'], ['5', '16x1-1/8'], ['6', '16x1-3/4'], ['7', '16x2']]
  .forEach(([d, b]) => { add('W880-' + d, 'BOWL-GO ' + b); add('W882-' + d, 'BOWL-SCRAP ' + b); });
add('W883-2', 'BOWL-DIA 14'); add('W883-3', 'BOWL-DIA 15'); add('W883-4', 'BOWL-DIA 16');
add('W1109-1', 'BOWL-DEPTH bare 14'); add('W1109-2', 'BOWL-DEPTH bare 16 shallow'); add('W1109-3', 'BOWL-DEPTH bare 16 max');
add('W1110-1', 'BOWL-DEPTH lined 14'); add('W1110-2', 'BOWL-DEPTH lined 16 shallow'); add('W1110-3', 'BOWL-DEPTH lined 16 max');
add('W849-3', 'EC-1157 welded 6 1/2 x 12'); add('W849-7', 'EC-1157 snap 6 1/2 x 12');
add('W849-4', 'EC-1157 welded 7 x 12', false); add('W849-8', 'EC-1157 snap 7 x 12', false);
add('W889-3', 'SQUARE 6 1/2 x 12'); add('W889-4', 'SQUARE 7 x 12', false);
add('W889-6', 'SQ-BLOCK'); add('W889-7', 'TAPER'); add('W884', 'SHIMS'); add('W884-12', 'FEELER-1/64');
add('W212-2', 'THRUST 6 1/2 x 12'); add('W212-3', 'THRUST 7 x 12', false);
add('W762', 'EC-1107-1'); add('W678', 'EC-1200'); add('W831-3', 'SK-1598-3');
series('W841', '1-8985', [1, 2, 3, 5]); series('W859', '1-9025', [1, 2, 3]); series('W851', '1-8988', [1, 2, 3, 4, 5, 7]);
series('W855', '1-8986', [1, 2, 3, 4]); series('W854', '1-8991', [1, 2, 3, 4]); series('W858', '1-8992', [1, 2, 3, 4]);
add('W852-1', '1-8987-1'); add('W766-1', '1-7927-1'); add('W856-2', '1-8062-2'); add('W856-3', '1-9202');
add('W857-2', '1-8989-2'); add('W857-3', '1-8989-4');
add('W853-3', '1-8990-3'); add('W853-4', '1-8990-4'); add('W853-5', '1-8990-6');
add('W853-9', 'EC-1120', false); add('W853-10', 'EC-1120', false);
add('W862-2', '1-8982-4', false); add('W862-4', ['1-8982-8', '1-8982-9'], false);
[3, 4, 6, 7, 8, 9, 10, 11].forEach(d => add('W765-' + d, 'SK-1689-' + d));
add('W539-1', 'SK-2527-1'); add('W539-2', 'SK-2527-2');
[1, 2, 3, 4].forEach(d => add('W530-' + d, 'SK-2546-' + d)); [1, 2, 3].forEach(d => add('W557-' + d, 'SK-2547-' + d));
add('W537', 'SK-2548');
add('W764-2', 'SK-1504-2A'); add('W764-6', ['SK-1504-5A', 'SK-1504-10A']); add('W764-7', ['SK-1504-6A', 'SK-1504-7A']); add('W764-10', 'SK-1504-11');
add('W780-2', 'SK-1504-2B', false); add('W780-6', ['SK-1504-5B', 'SK-1504-10B', 'SK-1504-6B', 'SK-1504-7B'], false);
add('W801-1', 'SK-1503-4'); add('W801-3', 'SK-1503-7'); add('W800', 'SK-1432'); add('W538', 'SK-2524'); add('W508', 'SK-2265');
add('W563', 'SK-2048'); add('W478', 'SK-2056'); add('W529', 'SK-2052'); add('W505', 'SK-2065');
add('W790-2', 'SK-2014'); add('W452', 'SK-1777'); add('W968', 'SK-1755'); add('W407', 'SK-2041');
add('W996', 'SK-2033'); add('W770-1', 'SK-2013'); add('W451', 'SK-1776'); add('W967', 'SK-1754-1'); add('W408', 'SK-2042');
[['W900', '1-9002'], ['W933', '1-9003'], ['W917', '1-8999'], ['W921', '1-9011'], ['W474', '1-9206'], ['W476', '1-9207'], ['W480', '1-9201'],
 ['W472', '1-9203'], ['W473', '1-9205'], ['W475', '1-9209'], ['W471', '1-9211'], ['W558', '1-9212'], ['W559', '1-9213'],
 ['W985', '51932'], ['W986', '51933']].forEach(([w, o]) => add(w, o));

/* What to ask Winchester for when a gage is missing. Exact W number when known, else family + OEM number. */
const WFAM = [[/^SK-1689/, 'W765-X'], [/^SK-2527/, 'W539-X'], [/^SK-2546/, 'W530-X'], [/^SK-2547/, 'W557-X'],
  [/^SK-1504-\d+B/, 'W780-X'], [/^SK-1504/, 'W764-X'], [/^SK-2264/, 'W507-X'], [/^SK-1503/, 'W801-X'], [/^SK-1560/, 'W828-X'], [/^SK-1754/, 'W967-X'],
  [/^1-7927/, 'W766-X'], [/^1-8062/, 'W856-X'], [/^1-8985/, 'W841-X'], [/^1-9025/, 'W859-X'], [/^1-9031/, 'W860-X'],
  [/^1-8982-(1|3|5|7)$/, 'W781-X'], [/^1-8982/, 'W862-X'], [/^1-8987/, 'W852-X'], [/^1-8988/, 'W851-X'], [/^1-8986/, 'W855-X'],
  [/^1-8989/, 'W857-X'], [/^1-8990/, 'W853-X'], [/^1-8991/, 'W854-X'], [/^1-8992/, 'W858-X'],
  [/^1-9004/, 'W914-X'], [/^1-8997/, 'W918-X'], [/^1-8998/, 'W919-X'], [/^1-9007/, 'W920-X'], [/^1-8995/, 'W922-X'], [/^1-8994/, 'W923-X'],
  [/^51436/, 'W987-X'], [/^48468/, 'W980-X'], [/^51934/, 'W982'], [/^EC-1157/, 'W849-X'], [/^THRUST/, 'W212-X'], [/^SQUARE/, 'W889-X'],
  [/^EC-1120$/, 'W853-X'], [/^EC-1121$/, 'W854-X'], [/^BOWL-GO/, 'W880-X'], [/^BOWL-SCRAP/, 'W882-X'], [/^BOWL-DIA/, 'W883-X'],
  [/^BOWL-DEPTH bare/, 'W1109-X'], [/^BOWL-DEPTH lined/, 'W1110-X']];
function buyNo(id) {
  for (const w in WMAP) if (WMAP[w].sure && WMAP[w].ids.includes(id)) return w;
  const f = WFAM.find(([re]) => re.test(id)); return f ? f[1] : '';
}

/* ── BARBER AAR CASTING CODES (SCT charts SK-1720 side frame, SK-1680 bolster) ──
   Positions 4-5 of the 9 character code. Value = stabilizer:land. */
const parse = s => { const o = {}; s.trim().split(/\s+/).forEach(g => { const [k, v] = g.split('='); k.split(',').forEach(c => { o[c] = v; }); }); return o; };
const SF = {
  '5': parse('01=B:reg 02=C:reg 03=B:wl 04=C:wl'),
  '7': parse('01,02=A:reg 03=B:reg 04=C:reg 05,06=A:wl 07=C:wl 08=HD: 09=E: 10=E:'),
  '9': parse('01=C:reg 02=A:comb 03=C:comb 04=C:wl 05=C:lpc 06,07=HD: 08=A:wl 09=C:wl 10=C:reg 11,12=D: 13,16,17=9C: 14,15,18=E:'),
  'G': parse('01,02=C:reg 03,04=HD: 05=9C:'),
};
const BO = {
  '5': { '12x1-1/8': parse('02=B:reg 03=C:reg 04=A:reg 05=A:wl 06=B:wl 07=C:wl') },
  '7': {
    '14x1-1/8': parse('06=A:reg 07=B:reg 08,16,17,18,19,22=C:reg 11=A:wl 12=B:wl 13=C:wl 14,23=HD: 20,21=E:'),
    '16x1-3/4': parse('56=A:reg 57=B:reg 58,64,66,67,68=C:reg 61=A:wl 62=B:wl 63=C:wl 65,70=HD: 69=E:'),
    '16x2':     parse('AC=A:reg AD=B:reg AA,AB,AE,AF,AK=C:reg AG=A:wl AH=C:wl AJ=HD: AL=E:') },
  '9': {
    '14x1-1/8': parse('08=A:reg 09=B:reg 10,22=C:reg 11,12=A:comb 13=B:comb 14,23,46=C:comb 17=A:wl 18=B:wl 19,24=C:wl 20=A:lpc 21,25=C:lpc 26,30,34,35,37,38,39,40,44,45=HD: 31,32,36,41,42=D: 43,47=E:'),
    '16x1-3/4': parse('58=A:reg 59=B:reg 60,73=C:reg 61,62=A:comb 63=B:comb 64,74,98=C:comb 67=A:wl 68=B:wl 69,75=C:wl 70=A:lpc 71,76=C:lpc 72,78,79,80,85,86,91,92,96,97,5P,5S,5T,5U=HD: 81,82,84,93,94=D: 87,88,89,90,99,5A,5B,5D,5E,5G,5H,5J,5K,5L,5M,5N,5R=9C: 95,5C,5F=E:'),
    '16x2':     parse('AA=A:reg AB=B:reg AC,AU=C:reg AE,AF=A:comb AG=B:comb AH,AW,CA=C:comb AK=A:wl AL=B:wl AM,AY=C:wl AP=A:lpc AR,BA=C:lpc AT,BE,BF,BG,BM,BN,BS,BT,BY,BZ=HD: BH,BJ,BL,BU=D: BO,BP,BQ,BR,CB,CC,CD,CF,CH,CJ,CK,CL,CM,CN,CP,CR=9C: BX,CE,CG=E:') },
  'G': {
    '16x1-3/4': parse('51,53=A:reg 52=C:reg 54,55,56,57,58=HD: 59=9C:'),
    '16x2':     parse('AA,AC=A:reg AB=C:reg AD,AE,AF,AG,AH=HD: AJ=9C:') },
};
/* Superseded designations the chart redirects to a current one */
const ALIAS9 = { '27': '11', '28': '13', '29': '23', '33': '24', '77': '74', '83': '75', AD: 'AC', AJ: 'AH', AN: 'AM', AS: 'AR', AV: 'AU', AX: 'AW', AZ: 'AY', BB: 'BA', BC: 'AW', BD: 'AW', BK: 'AY' };

/* ── ASF, NATIONAL, BUCKEYE AND PENNSY CASTING CODES (AAR MSRP S-II, S-392, 02/2019: EC-3031 to EC-3033, EC-3035 to EC-3037, EC-3040) ──
   Truck per designer letter, F or B, bearing size and design code. Value = family:variant. A family outside FAMILIES has no OEM gage list here. */
const AMSTED = {
  A: { maker: 'ASF', drawing: 'EC-3031 / EC-3035',
    F5: parse('01,02=rc'),
    F7: parse('01,02=rc:rc70 03=rc:rc70ll53 04=rc:rc70ll51 05=rm 06=ssrc'),
    F9: parse('01,02,03,04,05=rc:rc78 06,07=rc:rc9 08,09=ssrc 10=rm 11=ssrc|rm|mc'),
    FG: parse('01,02,03=rc'),
    B5: parse('01,02,03=rc'),
    B7: parse('01,02,03,04,05,06,08,54,55,56,57=rc:rc70 07=rc:rc70ll53 11=rc:rc70ll51 12,58=ssrc 09,10,52,53=rm'),
    B9: parse('01,02,03,04,05,06,07,08,09,10,11,12,13,14,15,16,17,19,20,21,58,59,60,61,62,63,64,65,66,67,69,70,71,AA,BB,CC,DD,EE,FF,GG,TT,HH,JJ,KK=rc:rc78 18,68,MM=rc:rc9 24,90,91,NN=ssrc 92,93,WW,XX=ssrc|mc 22,23,25,26,51,52,53,54,PP,RR,UU,VV=rm 94,95,YY,ZZ=mc 96,AB=tk'),
    BG: parse('01,02,51,52,AA,BB=rc') },
  N: { maker: 'National', drawing: 'EC-3033 / EC-3037',
    F5: parse('01=nat'), F7: parse('01,02,03,05=nat 10=sm:smstd 12,13,14=sm:smlow'), F9: parse('01,02,03,04=nat 10=sm'), FG: parse('02,03,04=nat 10=sm'),
    B5: parse('01,02,03=nat'),
    B7: parse('01,02,03,04,05,06,07,08,09,10,11,12,13,50,51,52=nat 15,16,60,61=sm:smstd 17=sm:smlow'),
    B9: parse('01,02,03,04,05,06,07,08,09,10,11,12,13,14,54,55,56,57,58,59,60,61,62,63,64,6A,6B,6C,6D,6E=nat 20,21,70,71,7A,7B=sm'),
    BG: parse('57,59,65,67,68,69,5A,5B,AA,CC,DD,EE=nat 72,73,FF,GG=sm') },
  B: { maker: 'Buckeye', drawing: 'EC-3032 / EC-3036',
    F5: parse('01=cr'), F7: parse('01=cr 02,03,04=xcr'), F9: parse('01=cr 02,03=xcr'), FG: parse('01,02=xcr'),
    B5: parse('01,02,03=cr'), B7: parse('01,02,03,04,05,06=cr 07,08,09,10,50,51=xcr'), B9: parse('01,02,03,04=cr 50,51,52,AA,BB=xcr'), BG: parse('50,51,AA,BB=xcr') },
  P: { maker: 'Pennsy', drawing: 'EC-3040',
    B5: parse('02,03,06,07=sw'), B7: parse('06,07,08,11,12,13,14,56,57,58,61,62,63=sw'),
    B9: parse('08,09,10,11,12,13,14,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,58,59,60,61,62,63,64,67,68,69,70,71,72,73,74,75,76,77,78,79,80,81,82,AA,AB,AC,AD,AE,AF,AG,AH,AJ,AK,AL,AM,AN,AP,AR,AS,AT,AU,AV,AW,AX,AY,AZ,BA,BB,BC,BD,BE,BF,BG,BH,BJ=sw'),
    BG: parse('54,55,AD,AE=sw') },
};
const TRUCK = { rc: 'Ride Control', ssrc: 'Super Service Ride Control', rm: 'RideMaster', mc: 'Motion Control / Super Service RideMaster', tk: 'TrakMaster', nat: 'C-1 / Super C-1', sm: 'Swing Motion', xcr: 'XC-R', cr: 'Cushion Ride', sw: 'Split Wedge' };
/* These four designers number bowls alike: under 50 is the small bowl, 50 and up is 16 x 1 3/4, any letter is 16 x 2. The chart leaves two ASF codes open. */
const amstedBowl = (mk, z, d) => mk === 'A' && z === '9' && (d === '90' || d === 'AB') ? '' : /[A-Z]/.test(d) ? '16x2' : +d >= 50 ? '16x1-3/4' : z === '5' ? '12x1-1/8' : '14x1-1/8';
/* Old bolster codes the chart sends to a current one (gib spacing) */
const USE = { A7: { '01': '04', '02': '05', '03': '06' }, A9: { '01': '08', '02': '09', '03': '10', '04': '11', '05': '12', '06': '13', '07': '14' },
  N7: { '01': '04', '02': '05', '03': '06' }, N9: { '01': '04', '02': '05', '03': '06' } };
function amsted(out, mk, d, z) {
  const M = AMSTED[mk], set = out.set, v = (M[(out.comp === 'bolster' ? 'B' : 'F') + z] || {})[d];
  if (!v) {
    const why = /^S[A-Z]$/.test(d) ? 'Special design. AAR says to contact the manufacturer.' : `Design "${d}" is not on the AAR chart for this size (${M.drawing}). Check the casting.`;
    const family = mk === 'A' ? 'rc' : mk === 'N' ? 'nat' : mk === 'B' && out.size === '100' ? 'xcr' : 'other';
    return { ...out, partial: true, set: { ...set, family }, msg: `${M.maker} casting. ${why} Pick the truck type by hand.` };
  }
  const [fams, variant] = v.split(':'), pick = fams.split('|'), bowl = out.comp === 'bolster' ? amstedBowl(mk, z, d) : '';
  if (bowl) set.bowl = bowl;
  const use = out.comp === 'bolster' && (USE[mk + z] || {})[d]; if (use) out.alias = use;
  if (pick.length > 1) return { ...out, partial: true, pick, set: { ...set, family: pick[0] }, msg: `ASF casting. The AAR chart allows ${pick.map(f => TRUCK[f]).join(' or ')} for this code. Confirm the truck type below.` };
  const truck = `${M.maker} ${TRUCK[fams]}`, F = FAMILIES[fams];
  if (!F || !F.sizes.includes(out.size)) return { ...out, truck, set: { ...set, family: 'other' }, msg: `${truck}. We have no OEM gage list for it in this size, so only the AAR gages are listed.` };
  if (variant) set.variant = variant;
  return { ...out, truck, set: { ...set, family: fams }, msg: truck + '.' };
}

function decodeCode(raw) {
  const s = String(raw || '').toUpperCase().replace(/[^A-Z0-9]/g, '');
  if (!s) return null;
  const bad = msg => ({ ok: false, code: s, msg });
  if (!/^[FB]/.test(s)) return bad('AAR casting codes start with F (side frame) or B (bolster).');
  if (s.length < 5) return bad('Enter at least the first 5 characters, for example F9S-05 or B9S-21.');
  const comp = s[0] === 'F' ? 'sideframe' : 'bolster';
  const size = { '5': '50', '7': '70', '9': '100', G: '125' }[s[1]];
  if (!size) return bad(`Bearing size "${s[1]}" is not one of 5, 7, 9 or G.`);
  const out = { ok: true, code: s, comp, size, set: { comp, size } };
  const d = s.slice(3, 5), mk = s[2];
  if (mk === 'S' || (mk === 'C' && comp === 'sideframe')) {
    out.set.family = 'barber';
    if (d === 'OO' || d === '00') return { ...out, partial: true, msg: 'Unknown original drawing (OO). Pick the truck details by hand.' };
    if (/^S[A-Z]$/.test(d)) return { ...out, partial: true, msg: 'Special design. SCT says to contact the manufacturer; pick the truck details by hand.' };
    let v = null;
    if (comp === 'sideframe') v = SF[s[1]][d];
    else {
      const k = s[1] === '9' && ALIAS9[d] ? ALIAS9[d] : d;
      if (k !== d) out.alias = k;
      for (const b in BO[s[1]]) if (BO[s[1]][b][k]) { v = BO[s[1]][b][k]; out.set.bowl = b; }
    }
    const only = comp === 'bolster' && s[1] === '9' && { '48': '14x1-1/8', '5V': '16x1-3/4' }[d];  /* on the AAR chart (drawing 6619), not on SCT's */
    if (only) return { ...out, partial: true, set: { ...out.set, bowl: only }, msg: 'On the AAR chart, but it does not name the stabilizer. Pick that by hand.' };
    if (!v) return { ...out, partial: true, msg: `Design "${d}" is not on the SCT chart for this size. Check the casting, or pick the details by hand.` };
    const [stab, land] = v.split(':');
    out.set.stab = stab; out.set.land = land || 'reg';
    if (mk === 'C') out.msg = 'Combination Barber / Ride Control frame. Gages below are the Barber set; switch to Ride Control if that is how the truck is equipped.';
    return out;
  }
  if (AMSTED[mk]) return amsted(out, mk, d, s[1]);
  return { ...out, partial: true, set: { ...out.set, family: 'other' }, msg: `Designer letter "${mk}" is not decoded here. Pick the truck type by hand.` };
}

/* ── CODE LOOKUP ── the charts above read the other way: what the casting is, to the codes it can carry.
   Codes the charts redirect, special designs and codes with no stabilizer on the chart are left out. */
const MAKERS = { S: 'Barber (Standard Car Truck, Wabtec)', A: 'ASF (Amsted Rail)', N: 'National', B: 'Buckeye', P: 'Pennsy' };
let codeCache = null;
function codeList() {
  if (codeCache) return codeCache;
  const out = [], put = code => {
    const d = decodeCode(code); if (!d.ok || d.alias || (d.partial && !d.pick)) return;
    const s = d.set, mk = code[2], abc = ['A', 'B', 'C'].includes(s.stab);
    let truck = mk === 'S' ? STABS.find(x => x.id === s.stab).label : d.pick ? d.pick.map(f => TRUCK[f]).join(' or ') : d.truck.replace(AMSTED[mk].maker + ' ', '');
    const v = !d.pick && s.variant && FAMILIES[s.family].variants.find(x => x.id === s.variant).label.replace(/^\d+T,? /, ''); if (v && v !== truck) truck += ', ' + v;
    out.push({ code, comp: s.comp, size: s.size, maker: mk, truck, land: mk === 'S' && abc ? s.land : '', bowl: s.bowl || '' });
  };
  for (const z in SF) for (const d in SF[z]) put('F' + z + 'S' + d);
  for (const z in BO) for (const b in BO[z]) for (const d in BO[z][b]) put('B' + z + 'S' + d);
  for (const mk in AMSTED) for (const k in AMSTED[mk]) if (/^[FB][579G]$/.test(k)) for (const d in AMSTED[mk][k]) put(k + mk + d);
  return codeCache = out.sort((a, b) => a.code < b.code ? -1 : 1);
}
/* Questions in order, each offering only what is left on the charts. ans[k] === '' means not sure. */
const FIND = [['comp', 'Part', c => c === 'bolster' ? 'Bolster' : 'Side frame'], ['size', 'Capacity and bearing', c => SIZES.find(s => s.id === c).label], ['maker', 'Truck designer', c => MAKERS[c]],
  ['truck', 'Truck type', c => c], ['land', 'Column land', c => LANDS.find(l => l.id === c).label], ['bowl', 'Center bowl', c => BOWLS.find(b => b.id === c).label]];
function findCodes(ans) {
  let list = codeList(); const qs = [];
  for (const [k, label, name] of FIND) {
    const order = { comp: ['bolster', 'sideframe'], size: SIZES.map(s => s.id), maker: Object.keys(MAKERS), land: LANDS.map(l => l.id), bowl: BOWLS.map(b => b.id) }[k], ids = [...new Set(list.map(x => x[k]))].filter(Boolean);
    if (order) ids.sort((a, b) => order.indexOf(a) - order.indexOf(b));
    if (ids.length < 2 && k !== 'comp') continue;
    const sure = k === 'comp' || k === 'size' || k === 'maker', a = ids.includes(ans[k]) || (ans[k] === '' && !sure) ? ans[k] : undefined;
    qs.push({ k, label: k === 'truck' && ans.maker === 'S' ? 'Stabilizer' : label, list: [...ids.map(id => ({ id, label: name(id) })), ...(sure ? [] : [{ id: '', label: 'Not sure' }])], answer: a });
    if (a === undefined) return { qs, list, open: k };
    if (a) list = list.filter(x => x[k] === a);
  }
  const groups = []; for (const x of list) { const t = [x.truck, x.land && LANDS.find(l => l.id === x.land).label + (/land|conveyance/i.test(LANDS.find(l => l.id === x.land).label) ? '' : ' land'), x.bowl && BOWLS.find(b => b.id === x.bowl).label + ' bowl'].filter(Boolean).join(', '), g = groups.find(y => y.label === t); g ? g.codes.push(x.code) : groups.push({ label: t, codes: [x.code] }); }
  return { qs, list, open: '', groups };
}

/* ── REQUIRED GAGES ── */
const byDate = (year, cut, after, before, label) => {
  const y = Number(year) || 0;
  if (!y || y === cut.amb) return [{ id: before, when: label.b }, { id: after, when: label.a }];
  return [{ id: y >= cut.y ? after : before }];
};
const L87 = { b: 'If cast before 1987', a: 'If cast 1987 or later' };

function bolsterAAR(o, out) {
  const b = o.bowl, dia = b ? b.split('x')[0] : '';
  const g = 'AAR M-214: center bowl';
  if (!b) { out.push({ group: g, gap: true, name: 'Center bowl gages', why: 'Pick the bowl size to get exact gage numbers.', src: SRC.m214 }); return; }
  out.push({ group: g, id: 'BOWL-GO ' + b, label: 'Bowl (EC-1126)', name: `Bowl gage, ${b.replace('x', ' in x ')}`, why: 'Finished bowl diameter and depth', src: SRC.m214 + '; ' + SRC.win });
  out.push({ group: g, id: 'BOWL-SCRAP ' + b, label: 'Bowl scrap / rework', name: `Bowl scrap / rework gage, ${b.replace('x', ' in x ')}`, why: 'Incoming check: rework or scrap the bowl', src: SRC.m214 + '; ' + SRC.win });
  const dep = dia === '14' ? '14' : b === '16x2' ? '16 max' : dia === '16' ? '16 shallow' : '';
  const liners = o.liner === 'yes' ? ['lined'] : o.liner === 'no' ? ['bare'] : ['bare', 'lined'];
  if (!dep) out.push({ group: g, gap: true, name: 'Bowl depth gage', why: `No W1109 / W1110 size found for a ${dia} in bowl. Ask Winchester.`, src: SRC.win });
  else liners.forEach(k => out.push({ group: g, id: `BOWL-DEPTH ${k} ${dep}`, label: k === 'lined' ? 'Bowl depth, lined' : 'Bowl depth, no liner',
    name: `Bowl depth gage, ${k === 'lined' ? 'with' : 'without'} wear liner, ${dep.replace('16 shallow', '16 in shallow').replace('16 max', '16 in max depth').replace(/^14$/, '14 in')}`,
    why: 'Bowl depth', when: liners.length > 1 ? (k === 'lined' ? 'If a horizontal liner is used' : 'If no horizontal liner') : '', src: SRC.win }));
  out.push({ group: g, id: 'BOWL-DIA ' + dia, label: 'Bowl ring (EC-1127)', name: `Center bowl diameter gage, ${dia} in`, why: 'Bowl with a vertical ring wear liner', cond: 'Only if a vertical ring liner is used', src: SRC.m214 });
}
function sideframeAAR(o, out, hasOem) {
  const g = 'AAR M-214: side frame', brg = SIZES.find(s => s.id === o.size).brg;
  out.push({ group: g, id: 'EC-1107-1', name: 'Wheel base (pairing) gage with EC-1107-2 scale', why: 'Wheel base button and pairing', src: SRC.m214 });
  out.push({ group: g, id: 'EC-1200', name: 'Pedestal roof wear limits gage', why: 'Under 1/16 OK, 1/16 to 3/16 needs a liner, over 3/16 scrap', src: SRC.m214 });
  const ks = o.roof === 'welded' ? ['welded'] : o.roof === 'snap' ? ['snap'] : ['welded', 'snap'];
  ks.forEach(k => out.push({ group: g, id: `EC-1157 ${k} ${brg}`, label: 'EC-1157-A', name: `Journal roof to key slot GO gage, ${brg}, ${k === 'snap' ? 'snap-on' : 'welded'} liner`, why: 'Used in place of EC-1090-2',
    when: ks.length > 1 ? (k === 'snap' ? 'If a snap-on roof liner is used' : 'If a welded roof liner is used') : '', src: SRC.m214 }));
  out.push({ group: g, id: 'SQUARE ' + brg, label: 'S-327', name: `Pedestal squareness gage, ${brg}`, why: 'Pedestal roof square to the frame', src: SRC.m214 + ', 3.2.1.2 and 4.2.2.2' });
  out.push({ group: g, id: 'SQ-BLOCK', label: 'Square and block', name: 'Squareness support block', why: 'Used with the squareness gage', src: SRC.chk });
  out.push({ group: g, id: 'THRUST ' + brg, label: 'Thrust lug', name: `Pedestal thrust lug gage, ${brg}`, why: 'Thrust lug wear and restoration', src: SRC.chk });
  if (!hasOem) {
    out.push({ group: g, id: 'EC-1120', name: 'Column GO gage', why: 'Finished column spacing', src: SRC.m214 });
    out.push({ group: g, id: 'EC-1121', name: 'Column NO-GO gage', why: 'Column wear limit', src: SRC.m214 });
  }
}

const RCT = {
  slope: { rc70ll53: 2, rc70ll51: 4, _: 1 },
  wing:  { ss70: 1, ss70p: 1, ss100: 1, ss100p: 1, rc70ll51: 3, rc70ll53: 3, _: 2 },
  cp:    { rc70: 1, rc70ll53: 1, ss100: 1, ss100p: 1, rc78: 2, rc125: 2, rc9: 3, rc125wl: 3, ss70: 5, ss70p: 5 },
  cpwp:  { rc70: 1, rc70ll53: 1, ss100: 1, ss100p: 1, rc78: 2, rc125: 2, rc9: 3, rc125wl: 3 },
  land:  { ss100p: 1, rc125wl: 1, ss70: 3, ss70p: 3 },
  outer: { rc70ll51: 1, rc70: 2, rc70ll53: 2, rc78: 3, rc125: 3, rc9: 4, ss100: 4, ss100p: 4, rc125wl: 5, ss70: 7, ss70p: 7 },
  stop:  { rc70ll51: 1, rc70: 2, rc70ll53: 2, rc78: 3, rc125: 3, rc9: 4, ss70: 4, ss100: 4 },
  width: { rc70ll51: 1, rc70: 2, rc78: 2, rc9: 2, rc70ll53: 2, rc125: 2, rc125wl: 4, ss70: 5, ss100: 5, ss70p: 6, ss100p: 6 },
  go:    { rc70ll51: 1, rc70: 2, rc70ll53: 2, rc78: 3, rc125: 3, rc9: 4, ss100p: 6, rc125wl: 6, ss100: 7, ss70: 9, ss70p: 9 },
  nogo:  { rc70ll51: 1, rc70: 2, rc70ll53: 2, ss70: 2, ss70p: 2, rc78: 3, rc125: 3, rc9: 4, ss100: 4, ss100p: 4, rc125wl: 4 },
  lug:   { rc70ll51: 1, rc70: 2, rc70ll53: 2, rc78: 3, rc125: 3, rc9: 4, ss70: 4, ss100: 4 },
};
function rcBolster(o, out) {
  const v = o.variant, g = 'OEM: bolster', p = (id, name, why, x) => out.push({ group: g, id, name, why, src: SRC.rc, ...x });
  p('1-7927-' + (RCT.slope[v] || RCT.slope._), 'Slope angle gage', '3/16 feeler to inspect, 3/32 to accept', v === 'rc70' ? { note: 'With D7 load springs use 1-7927-2.' } : {});
  p('1-8062-' + (RCT.wing[v] || RCT.wing._), 'Winged clearance gage', 'Friction casting pocket clearance (or a new friction casting)');
  const asCast = o.slope !== 'plate', plate = o.slope !== 'cast', both = asCast && plate;
  const cp = v === 'rc70ll51' ? ['1-9031-1', '1-9031-2'] : ['1-8985-' + RCT.cp[v], RCT.cpwp[v] ? '1-9025-' + RCT.cpwp[v] : null];
  if (asCast) p(cp[0], 'Construction point gage, as-cast slope', '3/16 NO-GO feeler', { when: both ? 'If the slope is as cast' : '' });
  if (plate) cp[1] ? p(cp[1], 'Construction point gage, slope wear plate', '1/4 NO-GO feeler', { when: both ? 'If slope wear plates are used' : '' })
    : (!both && out.push({ group: g, gap: true, name: 'Construction point gage, slope wear plate', why: 'The manual lists no gage for 70T SSRC with slope wear plates. Ask Amsted.', src: SRC.rc }));
  let gib;
  if (/p$/.test(v)) gib = [{ id: '1-8982-9' }];
  else if (/^ss/.test(v)) gib = byDate(o.year, { y: 1983 }, '1-8982-8', '1-8982-7', { b: 'If cast before 1-1-83', a: 'If cast after 1-1-83' });
  else if (v === 'rc70ll51') gib = byDate(o.year, { y: 1994, amb: 1993 }, '1-8982-2', '1-8982-1', { b: 'If cast before 9-1-93', a: 'If cast after 9-1-93' });
  else if (v === 'rc125wl') gib = byDate(o.year, { y: 1987 }, '1-8982-6', '1-8982-5', L87);
  else gib = byDate(o.year, { y: 1987 }, '1-8982-4', '1-8982-3', L87);
  gib.forEach(x => p(x.id, 'Bolster gib gage', 'Gib restoration, 3/32 feeler', { when: x.when || '', label: x.id, aar: 'EC-1148-C' }));
  if (RCT.stop[v]) p('1-8986-' + RCT.stop[v], 'Inner rotation stop gib gage', 'Inner gib restoration');
  if (RCT.land[v]) p('1-8987-' + RCT.land[v], 'Column land gage', '3/16 feeler');
  p('1-8988-' + RCT.outer[v], 'Outer gib contour gage', 'Outer gib shape');
}
function rcSide(o, out) {
  const v = o.variant, g = 'OEM: side frame', p = (id, name, why, x) => out.push({ group: g, id, name, why, src: SRC.rc, ...x });
  p('1-8989-' + RCT.width[v], 'Column guide width GO gage', '3/16 feeler');
  p('1-8990-' + RCT.go[v], 'Column wear plate spacing GO gage', 'Finished column spacing', { aar: 'EC-1120' });
  p('1-8991-' + RCT.nogo[v], 'Column wear plate spacing NO-GO gage', 'Fails if it enters more than 1/2 in', { aar: 'EC-1121' });
  if (RCT.lug[v]) p('1-8992-' + RCT.lug[v], 'Rotation stop lug gage', 'Rotation stop lug wear');
}

function barberBolster(o, out) {
  const g = 'OEM: bolster', z = o.size, s = o.stab, big = z === '70' || z === '100', abc = 'ABC'.includes(s) && s.length === 1;
  const p = (id, name, why, x) => out.push({ group: g, id, name, why, src: SRC.sct, ...x });
  const gap = name => out.push({ group: g, gap: true, name, why: `SCT Rev. 9/23 lists no ${name.toLowerCase()} for S-2-${s === '9C' ? 'HD-9C' : s} at ${z} ton. Confirm with SCT before gaging.`, src: SRC.sct });
  /* slopewall */
  let sl = null;
  if (s === 'A') sl = { '50': 2, '70': 3, '100': 3, '125': 4 }[z];
  else if (s === 'B' && o.land === 'd4' && z === '70') sl = 10;
  else if (s === 'B' || s === 'C') sl = { '50': 5, '70': 6, '100': 6, '125': 4 }[z];
  else if (s === 'HD') sl = { '70': 7, '100': 7, '125': 9 }[z];
  else if (s === 'D' && z === '100') sl = 8; else if (s === '9C' && z === '100') sl = 11;
  if (s === 'E' && big) p('SK-2527-' + (z === '100' ? 1 : 2), 'Pocket slopewall gage', 'Slope angle and construction point');
  else sl ? p('SK-1689-' + sl, 'Pocket slopewall gage', 'Slope angle and construction point') : gap('Pocket slopewall gage');
  /* sidewall */
  let sw = null;
  if (abc) sw = z === '50' ? 7 : z === '125' ? (s === 'B' ? null : 6) : 1;
  else if (z === '100') sw = { D: 2, HD: 3, '9C': 4 }[s]; else if (z === '125' && s === 'HD') sw = 5;
  if (s === 'E' && big) p('SK-2548', 'Pocket sidewall gage', 'Sidewall restoration');
  else if (!sw) gap('Pocket sidewall gage');
  else {
    const ang = z === '100' ? { D: 1, HD: 2, '9C': 3 }[s] : z === '125' && s === 'HD' ? 4 : null;
    if (!ang || o.wall !== 'angled') p('SK-2546-' + sw, 'Pocket sidewall gage, straight', 'Sidewall restoration');
    if (ang && o.wall === 'angled') p('SK-2547-' + ang, 'Pocket sidewall gage, angled', 'Angled outboard sidewall, single piece iron wedges only');
    else if (ang && o.wall !== 'straight') p('SK-2547-' + ang, 'Pocket sidewall gage, angled', 'Single piece iron wedges only', { cond: 'Only if the outboard pocket sidewall is angled' });
  }
  /* gib and land */
  const gb = (n) => byDate(o.year, { y: 1987 }, `SK-1504-${n}A`, `SK-1504-${n}B`, L87).forEach(x => p(x.id, 'Bolster gib and land gage', 'Gib and land restoration', { when: x.when || '', aar: 'EC-1148-C' }));
  const one = id => p(id, 'Bolster gib and land gage', 'Gib and land restoration', { aar: 'EC-1148-C' });
  if (s === 'E' && big) one('SK-2264-' + (z === '70' ? 1 : 2));
  else if ((s === 'HD' || s === '9C') && z === '100') one('SK-1504-11');
  else if (s === 'HD' && z === '125') one('SK-1504-12');
  else if (s === 'D' && z === '100') one('SK-1504-13');
  else if (abc && z === '50') one(o.land === 'wl' ? 'SK-1504-9' : 'SK-1504-1');
  else if (abc && z === '125') gb(3);
  else if (abc) {
    const n = { reg: 2, wl: 10, comb: z === '100' ? 6 : null, lpc: z === '100' ? 7 : null, d4: z === '70' ? 4 : null, d5: z === '70' ? 5 : null }[o.land || 'reg'];
    n ? gb(n) : gap('Bolster gib and land gage');
  } else gap('Bolster gib and land gage');
  /* split wedge inserts */
  if (o.insert === 'no') return;
  let ins = null;
  if (s === 'A' && big) ins = ['955-SW', 'SK-2048', 'SK-2014', 'SK-2033']; else if (abc && big) ins = ['925-SW', 'SK-2048', 'SK-2014', 'SK-2013'];
  else if (s === 'D' && z === '100') ins = ['905-SW', 'SK-2056', 'SK-1777', 'SK-1776'];
  else if ((s === 'HD' || s === '9C') && z === '100') ins = ['915-SW', 'SK-2052', 'SK-1755', 'SK-1754-1'];
  else if (s === 'HD' && z === '125') ins = ['915-SW', 'SK-2052', 'SK-1755', 'SK-1754-2'];
  else if (s === 'E' && big) ins = ['945-SW', 'SK-2065', 'SK-2041', 'SK-2042'];
  if (!ins) { if (o.insert === 'yes') gap('Split wedge insert gages'); return; }
  const c = o.insert === 'yes' ? '' : 'Only if the pockets have split wedge inserts';
  [['condemning', 'Insert wear limit'], ['centering', 'Locates the new insert'], ['elevation', 'Sets insert height']].forEach(([n, w], i) =>
    p(ins[i + 1], `Split wedge insert ${n} gage (${ins[0]})`, w, { cond: c }));
}
function barberSide(o, out) {
  const z = o.size, s = o.stab, abc = 'ABC'.includes(s) && s.length === 1, lc = o.land === 'd4' || o.land === 'd5';
  let id = null;
  if (abc) id = z === '50' || (z === '70' && lc) ? 'SK-1503-1' : z === '125' ? 'SK-1560-1' : 'SK-1503-4';
  else if (s === 'E') id = { '70': 'SK-2265', '100': 'SK-2524' }[z];
  else if (s === 'HD') id = { '100': 'SK-1432', '125': 'SK-1560-2' }[z];
  else if (z === '100') id = 'SK-1503-7';
  const g = 'OEM: side frame';
  if (id) out.push({ group: g, id, name: 'Column spacing and guide gage', why: 'Inspect with a 3/8 shim, accept at 1/8 or less', aar: 'EC-1120 / EC-1121', src: SRC.sct + ', 4-A-1',
    note: 'One gage does both checks: the 3/8 shim is the wear limit, so SCT has no separate NO-GO gage.' });
  else out.push({ group: g, gap: true, name: 'Column spacing and guide gage', why: `SCT Rev. 9/23 lists no column gage for S-2-${s === '9C' ? 'HD-9C' : s} at ${z} ton. Confirm with SCT before gaging.`, src: SRC.sct });
}

/* Trucks with one fixed gage set */
const FIXED = {
  rm: { src: SRC.rm, bolster: [['1-9002', 'Slope angle gage'], ['1-9003', 'Pocket contour gage'], ['1-9004', 'Construction point gage'], ['1-8999', 'Gib gage', 'EC-1148-C'], ['1-8997', 'Column land gage, outer'], ['1-8998', 'Column land gage, inner'], ['1-9007', 'Outer gib contour gage']],
        sideframe: [['1-9011', 'Column guide GO gage'], ['1-8995', 'Column wear plate GO gage', 'EC-1120'], ['1-8994', 'Column wear plate NO-GO gage', 'EC-1121']] },
  mc: { src: SRC.mc, bolster: [['1-9201', 'Slope angle gage'], ['1-9202', 'Winged clearance gage'], ['1-9203', 'Construction point gage'], ['1-9205', 'Gib gage (7/64 feeler)', 'EC-1148-C'], ['1-9206', 'Column land gage, outer'], ['1-9207', 'Column land gage, inner'], ['1-9209', 'Outer gib contour gage']],
        sideframe: [['1-9211', 'Column guide GO gage (7/32 feeler)'], ['1-9212', 'Column wear plate GO gage', 'EC-1120'], ['1-9213', 'Column wear plate NO-GO gage', 'EC-1121']] },
  tk: { src: SRC.tk, bolster: [['2-10087', 'Gib gage', 'EC-1148-C'], ['2-10088', 'Pocket width gage'], ['1-9206', 'Column land gage, outer'], ['1-9207', 'Column land gage, inner']],
        sideframe: [['1-9211', 'Column guide GO gage'], ['1-9212', 'Column wear plate GO gage', 'EC-1120']], needs: ['EC-1121'] },
  xcr: { src: SRC.xcr, bolster: [['EC-1148-C', 'Gib gage'], ['BGA-184-20', 'Wedge pocket gage']],
        sideframe: [['FG-20-C', 'Side frame wedge pocket gage'], ['FG-16-D', 'Bolster opening and column guide gage (1/8 limit)']], needs: ['EC-1120', 'EC-1121'] },
  q4: { src: SRC.q4, bolster: [['G-1294', 'Pocket insert wear gage'], ['G-1295', 'Gib gage', 'EC-1148-C'], ['G-1296', 'Outer and inner land gage'], ['G-1144', 'Insert installation gage'], ['G-1298', 'Split wedge gage']],
        sideframe: [['G-1262', 'Column gage', 'EC-1120']], needs: ['EC-1121'] },
};
const AAR_NAMES = { 'EC-1120': 'Column GO gage', 'EC-1121': 'Column NO-GO gage' };

function required(input) {
  const o = { ...input }, out = [], notes = [];
  const F = FAMILIES[o.family]; if (!F || !SIZES.some(s => s.id === o.size)) return { items: [], notes, error: 'Pick a truck type and size.' };
  if (!F.sizes.includes(o.size)) return { items: [], notes, error: `${F.label} is not covered at ${o.size} ton.` };
  if (o.family === 'rc' || o.family === 'ssrc') {
    const v = F.variants.find(x => x.id === o.variant && x.size === o.size); if (!v) return { items: [], notes, error: 'Pick the truck version.' };
  }
  if (o.family === 'barber' && !STABS.some(s => s.id === o.stab)) return { items: [], notes, error: 'Pick the Barber stabilizer type.' };
  const B = o.comp !== 'sideframe', S = o.comp !== 'bolster', fx = FIXED[o.family];

  if (B) {
    if (o.family === 'barber') barberBolster(o, out);
    else if (o.family === 'rc' || o.family === 'ssrc') rcBolster(o, out);
    else if (fx) fx.bolster.forEach(([id, name, aar]) => out.push({ group: 'OEM: bolster', id, name, aar, why: '', src: fx.src }));
    else if (o.family === 'sm') {
      const d = o.size === '125' ? 2 : o.variant === 'smlow' ? 1 : 0;
      [['51932', 'Rocker seat gage', '3/32 feeler'], ['51933', 'Rocker seat bearing gage', '1/16 feeler'], ['49706-1', 'Rocker clearance gage', ''],
       ['51436' + (d ? '-' + d : ''), 'Wedge pocket gage', ''], ['48468-' + (d + 1), 'Bolster land gage', 'Width of bolster ends']]
        .forEach(([id, name, why]) => out.push({ group: 'OEM: bolster', id, name, why, src: SRC.sm }));
    } else out.push({ group: 'OEM: bolster', id: 'EC-1148-C', name: 'Bolster gib restoration gage', why: 'Use the Fig. D.5 line for the truck design', src: SRC.m214 });
    bolsterAAR(o, out);
  }
  if (S) {
    let covered = false;
    if (o.family === 'barber') { barberSide(o, out); covered = true; }
    else if (o.family === 'rc' || o.family === 'ssrc') { rcSide(o, out); covered = true; }
    else if (fx) {
      fx.sideframe.forEach(([id, name, aar]) => out.push({ group: 'OEM: side frame', id, name, aar, why: '', src: fx.src }));
      (fx.needs || []).forEach(id => out.push({ group: 'AAR M-214: side frame', id, name: AAR_NAMES[id], why: 'No OEM gage for this check', src: SRC.m214 }));
      covered = true;
    } else if (o.family === 'sm') {
      const d = o.size === '125' ? 2 : o.variant === 'smlow' ? 1 : 0;
      out.push({ group: 'OEM: side frame', id: '51934' + (d ? '-' + d : ''), name: 'Column wear plate gage', why: 'Column opening', aar: 'EC-1120 / EC-1121', src: SRC.sm }); covered = true;
    }
    sideframeAAR(o, out, covered);
  }
  [['SHIMS', 'Feeler / shim set', 'Feeler checks called out above'], ['INST-WELD', 'Weld gage', 'Weld size and contour'],
   ['INST-RULE', 'Steel rule', 'Measured checks'], ['INST-TEMP', 'Temperature gun', 'Preheat and interpass temperature']]
    .forEach(([id, name, why]) => out.push({ group: 'Shop instruments', id, label: 'Shop', name, why, support: true, src: 'TSRS shop kit (not an M-214 gage)' }));

  if (o.family === 'nat') notes.push('The National C-1 and Super C-1 manuals call out no OEM gages. Column, pocket and land wear is measured by caliper or tape against the manual tables.');
  if (o.family === 'xcr') notes.push('The XC-R manual also uses a transfer caliper for measured checks.');
  if (o.family === 'tk') notes.push('The mustache gage 2-9924 is an assembled truck check, not a casting gage.');
  if (o.family === 'q4') notes.push('G-1297 (same as SK-1546-1) is an assembled truck check, not a casting gage.');
  if (o.family === 'mc') notes.push('The manual gives one gage set with no size split. Confirm it covers your size before buying.');
  if (B && o.bowl && /^16x1/.test(o.bowl)) notes.push('Winchester calls the 16 in depth gages "shallow" and "max depth" without giving the depth. Check the marking against this bowl.');
  if (o.family === 'other') notes.push('This list has AAR gages only. M-214 also needs the OEM gages for the actual truck.');
  return { items: out, notes };
}

/* Which answers put each gage on the list. Changes one answer at a time: if the gage drops off for any other choice, that answer qualified it.
   opts = { question: [choices] }. Returns { items, by } with by[n] = the questions behind items[n]; an empty list means every casting of that kind needs it. */
function qualify(input, opts) {
  const { items } = required(input), key = i => i.id || i.name, by = items.map(() => []);
  for (const k in opts) opts[k].filter(a => a !== '' && a !== input[k]).forEach(a => {
    let r = required({ ...input, [k]: a }), aarOnly = false;
    /* The truck is not made in that size: the AAR gages still show whether size matters */
    if (r.error && k === 'size') { r = required({ ...input, size: a, family: 'other' }); aarOnly = true; }
    if (r.error) return;
    const has = new Set(r.items.map(key));
    items.forEach((i, n) => { if (!has.has(key(i)) && !(aarOnly && /^OEM/.test(i.group)) && !by[n].includes(k)) by[n].push(k); });
  });
  return { items, by };
}

/* ── TRACKER ── */
const normW = s => { const m = String(s || '').toUpperCase().match(/W\s*-?\s*(\d{3,4})(?:\s*-\s*(\d{1,2}))?/); return m ? 'W' + m[1] + (m[2] ? '-' + Number(m[2]) : '') : ''; };
const OEM_RE = /\bSK-?\s?\d{4}(?:-\d{1,2}[AB]?)?\b|\b1-?[789]\d{3}(?:-\d{1,2})?\b|\bEC-?\s?\d{4}(?:-\d)?\b|\b(?:51932|51933|51934|51436|48468|49706)(?:-\d)?\b|\bG-1\d{3}\b|\bFG-\d\d-[A-Z]\b|\b2-10\d{3}\b|\bBGA-184-20\b/g;
const oemIds = s => (String(s || '').toUpperCase().match(OEM_RE) || []).map(x => x.replace(/\s/g, '').replace(/^(SK|EC)-?/, '$1-').replace(/^1(?=[789]\d{3})/, '1-'));
function identify(r) {
  const w = normW(r.w_no), hit = WMAP[w];
  if (hit) return { w, ids: hit.ids, sure: hit.sure };
  const o = oemIds(r.oem_no);
  if (o.length) return { w, ids: o, sure: true };
  const t = String(r.description || '').toLowerCase();
  if (/thermal|temperature/.test(t)) return { w, ids: ['INST-TEMP'], sure: true };
  if (/weld(ing)? cam/.test(t)) return { w, ids: ['INST-WELD'], sure: true };
  if (/steel rule/.test(t)) return { w, ids: ['INST-RULE'], sure: true };
  return { w, ids: [], sure: false };
}
const DAY = 86400000, isoDate = s => /^\d{4}-\d\d-\d\d$/.test(s || '') ? new Date(s + 'T00:00:00') : null;
/* Tracker text -> yyyy-mm-dd, or the raw text when it cannot be read as a sensible date */
function cleanDate(v) {
  if (v === null || v === undefined || v === '') return '';
  const pad = n => String(n).padStart(2, '0');
  if (typeof v === 'number' || /^\d{5}(\.\d+)?$/.test(String(v))) return new Date(Math.round((Number(v) - 25569) * DAY)).toISOString().slice(0, 10);
  const s = String(v).trim();
  if (/^\d{4}-\d\d-\d\d/.test(s)) return s.slice(0, 10);
  const m = s.match(/^(\d{1,2})\/(\d{1,2})\/(\d{2}|\d{4})$/);
  if (m) { const y = m[3].length === 2 ? 2000 + Number(m[3]) : Number(m[3]); if (y >= 2000 && y < 2100 && m[1] >= 1 && m[1] <= 12 && m[2] >= 1 && m[2] <= 31) return `${y}-${pad(m[1])}-${pad(m[2])}`; }
  return s;
}
/* Status runs on the in service and due dates only. The calibration date does not affect it. */
const SOON_MONTHS = 6;
const soonBy = t => { const d = new Date(t), day = d.getDate(); d.setMonth(d.getMonth() + SOON_MONTHS); if (d.getDate() !== day) d.setDate(0); return d; };
function gageState(r, today) {
  const t = today || new Date(), due = isoDate(r.due_date), insD = isoDate(r.in_service_date);
  if (!r.in_service_date) return { k: 'shelf', t: 'Owned, not in service' };
  if (due && t - due >= DAY) return { k: 'overdue', t: 'Calibration overdue' };
  if (due && due <= soonBy(t)) { const n = Math.ceil((due - t) / DAY); return { k: 'soon', t: n <= 0 ? 'Due today' : `Due in ${n} day${n === 1 ? '' : 's'}` }; }
  if (!due) return { k: 'check', t: r.due_date ? 'Fix due date' : 'No due date' };
  if (!insD || insD > t) return { k: 'check', t: 'Fix in service date' };
  return { k: 'ok', t: 'In service' };
}
const RANK = { ok: 0, soon: 1, check: 2, overdue: 3, shelf: 4, verify: 5, none: 6 };
const USABLE = new Set(['ok', 'soon', 'check']);
function matchGage(id, tracker, today) {
  const hits = [];
  tracker.forEach(r => { const m = identify(r);
    const same = m.ids.includes(id) || (id === 'EC-1148-C' && m.ids.includes('EC-1148'));
    if (same) hits.push({ row: r, sure: m.sure, state: gageState(r, today) }); });
  const best = hits.map(h => ({ ...h, k: h.sure ? h.state.k : 'verify', t: h.sure ? h.state.t : 'Read marking to confirm' })).sort((a, b) => RANK[a.k] - RANK[b.k]);
  return best.length ? { k: best[0].k, t: best[0].t, hits: best } : { k: 'none', t: 'Not owned', hits: [] };
}
function evaluate(input, tracker, today) {
  const r = required(input);
  const items = r.items.map(i => ({ ...i, status: i.gap ? { k: 'gap', t: 'No listed gage', hits: [] } : matchGage(i.id, tracker, today), buy: i.gap ? '' : buyNo(i.id) }));
  const must = items.filter(i => !i.cond && !i.support && !i.gap), n = k => must.filter(i => i.status.k === k).length;
  const ready = must.filter(i => USABLE.has(i.status.k)).length;
  return { ...r, items, sum: { total: must.length, ready, shelf: n('shelf'), overdue: n('overdue'), verify: n('verify'), none: n('none'), gaps: items.filter(i => i.gap).length,
    warn: must.filter(i => i.status.k === 'soon' || i.status.k === 'check').length } };
}

/* Data problems worth fixing in the tracker */
function auditTracker(rows, today) {
  const t = today || new Date(), out = [], add = (r, msg) => out.push({ id: r.id, msg });
  rows.forEach(r => {
    const m = identify(r), ins = isoDate(r.in_service_date), due = isoDate(r.due_date);
    [['in service', r.in_service_date], ['due', r.due_date]].forEach(([n, v]) => { if (v && !isoDate(v)) add(r, `Unreadable ${n} date: "${v}"`); });
    if (ins && due && due < ins) add(r, `In service date ${r.in_service_date} is after the due date ${r.due_date}`);
    if (ins && ins > t) add(r, `In service date ${r.in_service_date} is in the future`);
    if (r.in_service_date && !r.due_date) add(r, 'In service with no due date');
    const fam = x => x.replace(/^(1-\d{4}|SK-\d{4}|EC-\d{4}).*/, '$1');
    const o = oemIds(r.oem_no);
    if (WMAP[m.w] && m.sure && o.length && /^(1-|SK-)/.test(m.ids[0]) && !o.some(x => m.ids.includes(x) || (x === fam(x) && m.ids.some(i => fam(i) === x)))) add(r, `OEM # "${r.oem_no}" does not match ${m.w}, which is ${m.ids.join(' / ')}`);
    if (/^\d{6,}(\.\d+)?$/.test(r.oem_no)) add(r, `OEM # was turned into a date by the spreadsheet${WMAP[m.w] && m.sure ? `. It should read ${m.ids.join(' / ')}` : ''}`);
    const twin = r.serial && rows.find(x => x !== r && x.id < r.id && x.serial === r.serial && m.w && identify(x).w.split('-')[0] === m.w.split('-')[0]);
    if (twin) add(r, `Same serial (${r.serial}) as ${twin.id}. One is likely mistyped`);
    if (WMAP[m.w] && !m.sure) add(r, `${m.w}: dash or size not confirmed by our documents. Read the marking on the gage`);
  });
  return out;
}

/* ── XLSX READER (no library): needs an unzip function, see gages.js ── */
const unx = s => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n)).replace(/&#x([0-9a-f]+);/gi, (_, n) => String.fromCodePoint(parseInt(n, 16))).replace(/&amp;/g, '&');
const texts = x => [...x.replace(/<rPh[\s\S]*?<\/rPh>/g, '').matchAll(/<t(?:\s[^>]*)?>([\s\S]*?)<\/t>/g)].map(m => unx(m[1])).join('');
function sheetRows(sheetXml, sharedXml) {
  const shared = sharedXml ? [...sharedXml.matchAll(/<si>([\s\S]*?)<\/si>/g)].map(m => texts(m[1])) : [];
  return [...sheetXml.matchAll(/<row\b[^>]*?(?:\/>|>([\s\S]*?)<\/row>)/g)].map(rm => {
    const row = [];
    for (const c of (rm[1] || '').matchAll(/<c\b([^>]*?)(?:\/>|>([\s\S]*?)<\/c>)/g)) {
      const ref = (c[1].match(/\br="([A-Z]+)\d+"/) || [])[1]; if (!ref || !c[2]) continue;
      const col = [...ref].reduce((n, ch) => n * 26 + ch.charCodeAt(0) - 64, 0) - 1, t = (c[1].match(/\bt="(\w+)"/) || [])[1];
      const v = (c[2].match(/<v[^>]*>([\s\S]*?)<\/v>/) || [])[1];
      row[col] = t === 's' ? shared[+v] : t === 'inlineStr' ? texts(c[2]) : v === undefined ? '' : t === 'str' ? unx(v) : t === 'e' ? '' : Number(v);
    }
    return row;
  });
}
const COLS = [['id', /unique id/i], ['w_no', /gage type/i], ['oem_no', /^oem/i], ['serial', /^id #/i], ['description', /gage group/i], ['cal_date', /^calibration date/i],
  ['in_service_date', /in service/i], ['due_date', /^due date/i], ['calibrated_by', /calibrated by/i]];
function trackerFromRows(rows) {
  const h = rows.findIndex(r => r.some(c => /unique id/i.test(String(c || ''))));
  if (h < 0) throw new Error('Could not find the "TS Unique ID#" header row.');
  const at = {}; COLS.forEach(([k, re]) => { at[k] = rows[h].findIndex(c => re.test(String(c || '').trim())); });
  const missing = COLS.filter(([k]) => at[k] < 0 && k !== 'calibrated_by').map(([k]) => k);
  if (missing.length) throw new Error('Tracker columns not found: ' + missing.join(', '));
  const out = [], seen = new Set();
  rows.slice(h + 1).forEach(r => {
    const o = {}; COLS.forEach(([k]) => { const v = at[k] < 0 ? '' : r[at[k]]; o[k] = /_date$/.test(k) ? cleanDate(v) : String(v === undefined || v === null ? '' : v).replace(/\s+/g, ' ').trim(); });
    if (!o.id || !(o.w_no || o.oem_no || o.serial || o.description)) return;
    if (seen.has(o.id)) throw new Error(`Tracker lists ${o.id} twice. Fix the tracker and upload again.`);
    seen.add(o.id); out.push(o);
  });
  if (!out.length) throw new Error('No gages found in the tracker.');
  return out;
}

/* Truck set used by the coverage view */
const COVERAGE = [
  ['Barber S-2-C 70T', { family: 'barber', size: '70', stab: 'C', land: 'reg' }], ['Barber S-2-C 100T', { family: 'barber', size: '100', stab: 'C', land: 'reg' }],
  ['Barber S-2-C 100T wide land', { family: 'barber', size: '100', stab: 'C', land: 'wl' }], ['Barber S-2-C 100T combination', { family: 'barber', size: '100', stab: 'C', land: 'comb' }],
  ['Barber S-2-D 100T', { family: 'barber', size: '100', stab: 'D' }], ['Barber S-2-HD 100T', { family: 'barber', size: '100', stab: 'HD' }],
  ['Barber S-2-HD-9C 100T', { family: 'barber', size: '100', stab: '9C' }], ['Barber S-2-E 70T', { family: 'barber', size: '70', stab: 'E' }],
  ['Barber S-2-E 100T', { family: 'barber', size: '100', stab: 'E' }], ['Barber S-2-C 125T', { family: 'barber', size: '125', stab: 'C', land: 'reg' }], ['Barber S-2-HD 125T', { family: 'barber', size: '125', stab: 'HD' }],
  ...FAMILIES.rc.variants.map(v => ['Ride Control ' + v.label.replace(' Ride Control', ''), { family: 'rc', size: v.size, variant: v.id }]),
  ...FAMILIES.ssrc.variants.map(v => ['SSRC ' + v.label.replace(/22444.*?472 \//, '22444 group, 472 /'), { family: 'ssrc', size: v.size, variant: v.id }]),
  ['RideMaster 70T', { family: 'rm', size: '70' }], ['RideMaster 100T', { family: 'rm', size: '100' }], ['Motion Control / SSRM 100T', { family: 'mc', size: '100' }],
  ['Swing Motion 70T', { family: 'sm', size: '70', variant: 'smstd' }], ['Swing Motion 100T', { family: 'sm', size: '100' }], ['Swing Motion 125T', { family: 'sm', size: '125' }],
  ['TrakMaster 100T', { family: 'tk', size: '100' }], ['Buckeye XC-R 100T', { family: 'xcr', size: '100' }], ['Strato Q4 70T', { family: 'q4', size: '70' }], ['National C-1 100T', { family: 'nat', size: '100' }],
];

return { SRC, SIZES, BOWLS, FAMILIES, STABS, LANDS, WMAP, SF, BO, ALIAS9, COVERAGE, USABLE, AMSTED, decodeCode, codeList, findCodes, required, qualify, evaluate, matchGage, gageState, identify, auditTracker, buyNo, cleanDate, sheetRows, trackerFromRows };
});
