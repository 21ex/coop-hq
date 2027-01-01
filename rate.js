/* Fit score for U of T Co-op Portal openings. It follows tools/feed.py, and runs here so a change to it reaches
   every saved opening at once, with no new version of the clipper. */
(() => {
const GTA = /toronto|markham|mississauga|scarborough|vaughan|thornhill|concord|richmond hill|oshawa|whitby|ajax|pickering|bowmanville|clarington|durham|brampton|oakville|burlington|north york|etobicoke|newmarket|aurora|\bgta\b/i;
const ONT = /, on\b|ontario|ottawa|kanata|waterloo|kitchener|hamilton|guelph/i;
const FIELD = /software|develop|full.?stack|front.?end|back.?end|web|mobile|ios\b|android|programm|\bqa\b|quality assurance|\btest|automation|\bdata\b|analytic|\bbi\b|business intelligence|business system|systems? analyst|business analyst|\bit\b|information (tech|system)|technology|technical|cyber|security|cloud|devops|platform|\bai\b|machine learning|\bml\b|digital|application|product|site reliability|infrastructure|agile|database|\bsql\b|\brpa\b|\bux\b|comput/i;
const NOT = /electrical|mechanical|\bcivil\b|hardware|manufactur|chemical|structural|geotech|supply chain|marketing|human resources|\bhr\b|\bsales\b|accounting|\btax\b|actuar|pharma|clinical|physics|materials/i;
const HARD = /\bphd\b|doctoral|master.?s|\bmba\b|embedded|firmware|\bfpga\b/i, CODE = /software|developer|programmer/i;
const PICKY = /jane street|citadel|hudson river|two sigma|optiver|nvidia|google|\bmeta\b|apple|microsoft|openai|anthropic|databricks|stripe|figma|palantir|cohere|amazon|\baws\b|mozilla|ebay|roblox/i;
const CORE = /software|develop|programm|back.?end|front.?end|full.?stack|\bweb\b|mobile|devops|cloud|machine learning|\bml\b|\bai\b|data (scien|engineer|analyst|analytics|specialist|quality|manage)|business intelligence|\bbi\b|cyber|information security|\bqa\b|quality (assurance|engineer)|automation|database|\bsql\b|systems? analyst|business systems|information (tech|system)|\bit\b|application (support|develop)|network|infrastructure|technology|technical (consult|analyst|business|product|program)|\bux\b|site reliability|comput/i;
const BIZ = /administrat|coordinator|communicat|marketing|\bsales\b|pricing|treasury|tax|audit|accounting|underwrit|claims|human resource|recruit|legal|procurement|supply chain|operations|credit|lending|wealth|advis|client|customer|strateg|risk|compliance|design|brand|content|events?|research/i;
const KINDS = [
  [/\bqa\b|quality assurance|quality engineer|\btest|sdet/i, 'QA / test', 35, 'QA role'],
  [/data scien|machine learning|\bml\b/i, 'AI / ML', 15, 'ML-heavy so a stretch'],
  [/\bdata\b|analytic|\bbi\b|business intelligence|\bsql\b|database/i, 'Data / BI', 31, 'data role'],
  [/cyber|security|privacy|\biam\b/i, 'Security', 27, 'security role'],
  [/full.?stack|front.?end|\bweb\b|back.?end|mobile/i, 'Web / full stack', 31, 'web role'],
  [/software|develop|programm|devops|cloud|comput/i, 'Software', 26, 'developer role'],
  [/\bai\b/i, 'AI / ML', 15, 'ML-heavy so a stretch'],
  [/./, 'IT / BSA / product', 29, 'IT or analyst role']
];
const dayGap = (a, b) => Math.round((Date.parse(a) - Date.parse(b)) / 864e5);

window.ratePortal = function (p, day) {
  const t = p.role || '', place = `${p.loc || ''} ${p.mode || ''}`, when = `${p.term || ''} ${t}`.toLowerCase(), why = []; let s = 10; // 10 for being posted to U of T co-op students
  if (GTA.test(place)) { s += 25; why.push('GTA'); } else if (/remote/i.test(place)) { s += 22; why.push('remote'); } else if (ONT.test(place)) { s += 12; why.push('Ontario but not GTA'); } else if (!p.loc || /multiple|various|nationwide|^canada$/i.test(p.loc)) { s += 8; why.push(p.loc ? 'several cities so check it' : 'no city listed'); } else { s -= 10; why.push('not GTA or remote'); }
  const fits = FIELD.test(t) && !HARD.test(t) && (CODE.test(t) || !NOT.test(t)), kind = fits ? KINDS.find(k => k[0].test(t)) : [0, 'Other', -20, 'not a tech role'];
  s += kind[2]; why.push(kind[3], 'posted to U of T co-op students');
  const years = when.match(/20\d\d/g) || [], other = years.length && !years.includes('2027') || /winter|fall|autumn|january|september/.test(when) && !/summer|spring|may/.test(when);
  if (other) { s -= 40; why.push('looks like another work term so check it'); } else if (/summer|may 2027|spring 2027/.test(when)) s += 15; else { s += 5; why.push('confirm the term'); }
  if (!p.posted) { s += 5; why.push('posting date not listed'); } else { const age = dayGap(day, p.posted); s += age <= 3 ? 18 : age <= 7 ? 14 : age <= 14 ? 10 : age <= 30 ? 5 : 0; }
  if (/senior|graduate student|4th year|final year/i.test(t)) s -= 12;
  if (PICKY.test(p.co || '')) { s -= 22; why.push('very selective'); }
  if (fits && !CORE.test(t) && BIZ.test(t)) { s -= 35; why.push('mostly a business role'); }
  return { score: Math.max(0, Math.min(100, s)), track: kind[1], why: why.join(', ') };
};

// One job listed both in the portal and on the public lists becomes one row. The portal row stays, because that is where a co-op student applies.
const coKey = c => c.toLowerCase().replace(/\(.*?\)/g, '').replace(/royal bank of canada/, 'rbc').replace(/bank of montreal/, 'bmo').replace(/\b(inc|ltd|canada|group|corp|corporation|limited|llp|the|company)\b|[^a-z0-9]/g, '');
const roleKey = t => [...new Set(t.toLowerCase().replace(/\(.*?\)|\[.*?\]/g, ' ').replace(/quality assurance/g, 'qa').replace(/developer|development|engineering/g, 'engineer').split(/[^a-z0-9+#]+/).filter(w => w && !/^(\d+|intern(ship)?|co|op|coop|student|summer|months?|and|of|for|the|in|a|toronto|may|opportunities)$/.test(w)))].sort().join(' ');
const words = l => l.toLowerCase().split(/[^a-z]+/).filter(w => w.length > 3 && !/^(ontario|canada|multiple|locations?|remote|hybrid)$/.test(w));
const sameTown = (a, b) => { const A = words(a), B = words(b); return !A.length || !B.length || A.some(w => B.includes(w)); };
const span = l => { const n = (l || '').match(/\d+/g); return n && [+n[0], +(n[1] || n[0])]; };
const sameLen = (a, b) => { const A = span(a), B = span(b); return !A || !B || A[0] <= B[1] && B[0] <= A[1]; };
window.joinPortal = (feed, own) => {
  const by = new Map(), used = new Set();
  for (const f of feed) { const k = coKey(f.co) + '|' + roleKey(f.role); by.has(k) ? by.get(k).push(f) : by.set(k, [f]); }
  const mine = own.map(p => {
    const rk = roleKey(p.role), f = rk && (by.get(coKey(p.co) + '|' + rk) || []).find(f => sameTown(f.loc || '', p.loc) && sameLen(f.len, p.len)); if (!f) return p;
    used.add(f.id); return { ...p, alt: f.id, altUrl: f.url, len: p.len || f.len || '', deadline: p.deadline || f.deadline || '' };
  });
  return [...feed.filter(f => !used.has(f.id)), ...mine];
};
})();
