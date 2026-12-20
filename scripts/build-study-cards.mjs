#!/usr/bin/env node
// Builds study-cards.json from the study modules embedded in study.html.
// Every card is taken from a module's own content: quiz questions and explanations,
// glossary terms, chapter concepts, mistakes, walkthroughs, reference numbers,
// reading-section definitions and checklist items. Run after editing a module:
//   node scripts/build-study-cards.mjs
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const studyHtml = fs.readFileSync(path.join(root, 'study.html'), 'utf8');

const gamesLine = studyHtml.split('\n').find(l => l.includes('var GAMES = '));
if (!gamesLine) throw new Error('GAMES not found in study.html');
const GAMES = vm.runInNewContext('(' + gamesLine.trim().replace(/^var GAMES = /, '').replace(/;\s*$/, '') + ')', {});

// Read a balanced [...] or {...} literal that follows "var NAME =" inside a module document.
function grab(src, start) {
  let depth = 0, quote = null;
  for (let i = start; i < src.length; i++) {
    const c = src[i];
    if (quote) {
      if (c === '\\') { i++; continue; }
      if (c === quote) quote = null;
      continue;
    }
    if (c === '"' || c === "'" || c === '`') { quote = c; continue; }
    if (c === '/' && src[i + 1] === '/') { while (i < src.length && src[i] !== '\n') i++; continue; }
    if (c === '/' && src[i + 1] === '*') { i = src.indexOf('*/', i + 2) + 1; continue; }
    if (c === '[' || c === '{' || c === '(') depth++;
    if (c === ']' || c === '}' || c === ')') { depth--; if (depth === 0) return src.slice(start, i + 1); }
  }
  return null;
}

function globals(doc, names) {
  const out = {};
  for (const name of names) {
    const re = new RegExp('(?:var|let|const)\\s+' + name + '\\s*=\\s*(?=[\\[{])', 'g');
    let m;
    while ((m = re.exec(doc))) {
      const text = grab(doc, m.index + m[0].length);
      if (!text) continue;
      out[name] = vm.runInNewContext('(' + text + ')', {});
      break;
    }
  }
  return out;
}

const decodeEntities = s => s
  .replace(/&nbsp;/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
  .replace(/&quot;/g, '"').replace(/&#39;|&#x27;|&apos;/g, "'").replace(/&amp;/g, '&');
const plain = html => decodeEntities(html.replace(/<\/?(strong|em|b|i|code|kbd|a|span|sup|sub)\b[^>]*>/gi, '').replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
const clip = (s, max) => {
  if (s.length <= max) return s;
  const cut = s.slice(0, max);
  return cut.slice(0, Math.max(cut.lastIndexOf(' '), max * 0.6)).replace(/[,;:\s]+$/, '') + '…';
};
const slug = s => s.toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

// FNV-1a: a short, stable id per card so review progress survives rebuilds.
function fnv(str) {
  let h = 0x811c9dc5;
  for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
  return h.toString(36);
}

const modules = [];
const cards = [];
const seenIds = new Set();

function startModule(key, topics) {
  const g = GAMES[key];
  modules.push({ key, title: g.title, topics: topics.map(([id, name]) => ({ id, name })) });
}
function add(m, t, k, q, a, extra) {
  const base = m + '-' + fnv(k + '|' + q + '|' + a);
  let id = base, n = 2;
  while (seenIds.has(id)) id = base + '-' + n++;
  seenIds.add(id);
  const card = { id, m, t, k, q: clip(q.replace(/\s+/g, ' ').trim(), 420), a: clip(a.replace(/\s+/g, ' ').trim(), 700) };
  if (extra && extra.o) card.o = extra.o.map(x => String(x).trim());
  if (extra && extra.n) card.n = clip(String(extra.n).replace(/\s+/g, ' ').trim(), 500);
  if (extra && extra.src) card.src = String(extra.src);
  cards.push(card);
}

// Reading-content extraction for the HTML-based modules (agx, dbml, dsa).
// Walks headings, list items with a bold term, and the first paragraph under each h3.
function htmlItems(doc) {
  const body = doc.slice(doc.indexOf('<body'));
  const re = /<(h2|h3|h4)\b([^>]*)>([\s\S]*?)<\/\1>|<li>\s*<strong>([\s\S]*?)<\/strong>([\s\S]*?)<\/li>|<li>([\s\S]*?)<\/li>|<p\b[^>]*>([\s\S]*?)<\/p>/g;
  const items = [];
  let h2 = null, h3 = null, h4 = null, awaitingP = false, m;
  while ((m = re.exec(body))) {
    if (m[1]) {
      const text = plain(m[3]);
      if (m[1] === 'h2') {
        const id = (m[2].match(/id="([^"]+)"/) || [])[1] || null;
        h2 = { id, text }; h3 = null; h4 = null; awaitingP = false;
      } else if (m[1] === 'h3') {
        h3 = { text }; h4 = null; awaitingP = true;
        items.push({ type: 'h3', h2, text });
      } else {
        h4 = { text }; awaitingP = false;
        if (/^worked example/i.test(text)) awaitingP = 'example';
        else if (/pitfall/i.test(text)) awaitingP = 'pitfalls';
      }
    } else if (m[4] !== undefined) {
      items.push({ type: 'def', h2, term: plain(m[4]).replace(/[.:]+$/, ''), def: plain(m[5]).replace(/^[\s\-–—:.]+/, '') });
    } else if (m[6] !== undefined && awaitingP === 'pitfalls') {
      const text = plain(m[6]);
      if (text.length > 20) items.push({ type: 'pitfall', h2, h3: h3 && h3.text, text });
    } else if (m[7] !== undefined && awaitingP === true) {
      const text = plain(m[7]);
      if (text.length > 40) { items.push({ type: 'p', h2, h3: h3 && h3.text, text }); awaitingP = false; }
    } else if (m[7] !== undefined && awaitingP === 'example') {
      const text = plain(m[7]);
      if (text.length > 40) { items.push({ type: 'example', h2, h3: h3 && h3.text, h4: h4 && h4.text, text }); awaitingP = false; }
    }
  }
  return items;
}

// ---- sdq: System Design Quest ----
{
  const key = 'sdq';
  const d = globals(GAMES[key].doc, ['CHAPTERS', 'EXTRA', 'DEEP', 'G', 'WALK', 'RULES', 'CHEAT_CHECKLIST', 'CHEAT_TRADEOFFS', 'LATENCY', 'UNITS', 'BOSSES']);
  const themes = [...new Set(d.CHAPTERS.map(c => c.theme))];
  const topics = themes.map(t => ['theme-' + slug(t), t]);
  topics.push(['glossary', 'Glossary'], ['walkthroughs', 'Walkthroughs'], ['estimates', 'Estimates and numbers'], ['checklist', 'Checklist and trade-offs'], ['bosses', 'Boss questions']);
  startModule(key, topics);
  for (const c of d.CHAPTERS) {
    const t = 'theme-' + slug(c.theme), label = `Ch ${c.n} · ${c.t}`;
    const extra = d.EXTRA[c.n] || {};
    const deep = d.DEEP[c.n] || {};
    if (extra.intro) add(key, t, 'Concept', `${label}: what does this chapter cover?`, extra.intro, { src: label });
    for (const idea of c.concepts || []) add(key, t, 'Concept', `${label}: name a key idea.`, idea, { src: label });
    if (deep.deep) add(key, t, 'Deep dive', `${label}: the core idea in one sentence?`, deep.deep, { src: label });
    if (deep.mistake) add(key, t, 'Mistake', `${label}: what is a common mistake?`, deep.mistake, { src: label });
    if (extra.tip) add(key, t, 'Tip', `${label}: give a practical tip.`, extra.tip, { src: label });
    for (const q of c.qs || []) add(key, t, 'Quiz', q.q, q.o[q.a], { o: q.o, n: q.ex, src: label });
  }
  for (const [track, b] of Object.entries(d.BOSSES || {})) {
    add(key, 'bosses', 'Quiz', `Boss question (${track}): ${b.q}`, b.o[b.a], { o: b.o, n: b.ex, src: 'Boss' });
  }
  for (const [term, def, ref] of d.G || []) add(key, 'glossary', 'Definition', `What is ${term}?`, def, { src: ref });
  for (const w of d.WALK || []) {
    add(key, 'walkthroughs', 'Walkthrough', `${w.title}: what is the back-of-envelope estimate?`, w.est, { src: w.ch });
    add(key, 'walkthroughs', 'Walkthrough', `${w.title}: what is the request flow?`, w.flow.join(' → '), { src: w.ch });
    (w.steps || []).forEach((s, i) => add(key, 'walkthroughs', 'Step', `${w.title}: step ${i + 1}?`, s, { src: w.ch }));
  }
  (d.RULES || []).forEach((r, i) => add(key, 'estimates', 'Rule', `Estimation rule ${i + 1}: state it.`, r));
  for (const [op, val] of d.LATENCY || []) add(key, 'estimates', 'Numbers', `How long does "${op}" take?`, val);
  for (const [unit, val] of d.UNITS || []) add(key, 'estimates', 'Numbers', `What is ${unit} in powers of ten?`, val);
  (d.CHEAT_CHECKLIST || []).forEach((s, i) => add(key, 'checklist', 'Checklist', `Interview checklist, step ${i + 1}?`, s));
  for (const [name, note] of d.CHEAT_TRADEOFFS || []) add(key, 'checklist', 'Trade-off', `Trade-off: ${name}. What is the note?`, note);
}

// ---- agx and dbml: realm-based quizzes and reading sections ----
for (const key of ['agx', 'dbml']) {
  const d = globals(GAMES[key].doc, ['REALMS', 'QS']);
  const realmOf = {};
  for (const r of d.REALMS) for (const s of r.sections) realmOf[s] = r.id;
  const extraTopics = [];
  const bucket = h2 => realmOf[h2 && h2.id] || (/glossary/i.test(h2 ? h2.text : '') ? 'glossary' : 'overview');
  for (const it of htmlItems(GAMES[key].doc)) {
    const b = bucket(it.h2);
    if (!d.REALMS.some(r => r.id === b) && !extraTopics.some(([id]) => id === b)) extraTopics.push([b, b === 'glossary' ? 'Glossary' : 'Overview']);
  }
  startModule(key, [...d.REALMS.map(r => [r.id, r.name]), ...extraTopics]);
  for (const q of d.QS) add(key, q.realm, 'Quiz', q.q, q.o[q.a], { o: q.o, n: q.ex });
  for (const r of d.REALMS) {
    if (r.boss) add(key, r.id, 'Quiz', `Boss (${r.name}): ${r.boss.q}`, r.boss.o[r.boss.a], { o: r.boss.o, n: r.boss.ex });
  }
  for (const it of htmlItems(GAMES[key].doc)) {
    const t = bucket(it.h2);
    if (it.type === 'def' && it.term && it.def.length > 12) add(key, t, 'Definition', `What is ${it.term}?`, it.def, { src: it.h2 ? it.h2.text : '' });
    else if (it.type === 'p') add(key, t, 'Section', `${it.h3}: what does this section explain?`, it.text, { src: it.h2 ? it.h2.text : '' });
  }
}

// ---- dsa: eight topics, 64 quiz questions, reading sections ----
{
  const key = 'dsa';
  const d = globals(GAMES[key].doc, ['TOPICS']);
  startModule(key, d.TOPICS.map(t => [slug(t.name), t.name]));
  for (const t of d.TOPICS) {
    const tid = slug(t.name);
    for (const q of t.qs) add(key, tid, 'Quiz', q.q, q.o[q.a], { o: q.o, n: q.ex, src: t.name });
  }
  const topicFor = h3 => {
    const hit = d.TOPICS.find(t => h3 && h3.toLowerCase().includes(t.name.toLowerCase().replace(/\s*\(.*\)/, '')));
    return hit ? slug(hit.name) : null;
  };
  for (const it of htmlItems(GAMES[key].doc)) {
    const t = topicFor(it.h3);
    if (!t) continue;
    if (it.type === 'p') add(key, t, 'Section', `${it.h3}: what does this section explain?`, it.text, { src: it.h2 ? it.h2.text : '' });
    else if (it.type === 'example') add(key, t, 'Walkthrough', `${it.h4}: what is the approach?`, it.text, { src: it.h3 });
    else if (it.type === 'pitfall') add(key, t, 'Mistake', `${it.h3}: name a common pitfall.`, it.text, { src: it.h3 });
  }
}

// ---- checklists: built-in samples (none right now; user checklists are not flashcards) ----
{
  const key = 'checklists';
  const ds = globals(GAMES[key].doc, ['DATA']).DATA.ds3 || { title: '', groups: [] };
  startModule(key, ds.groups.map(g => [slug(g.name), g.name]));
  for (const g of ds.groups) {
    const tid = slug(g.name);
    add(key, tid, 'Checklist', `${ds.title} · ${g.name}: how many items?`, String(g.items.length));
    for (const item of g.items) add(key, tid, 'Checklist', `${ds.title}: which group is "${item}" in?`, g.name);
  }
}

const counts = {};
for (const c of cards) { const k = c.m + ' ' + c.k; counts[k] = (counts[k] || 0) + 1; }
const perModule = {};
for (const c of cards) perModule[c.m] = (perModule[c.m] || 0) + 1;
console.log('cards per module:', perModule, 'total', cards.length);
console.log(counts);

const kinds = {
  Quiz: '#5fc9f8', Definition: '#8fdc9a', Concept: '#9d88ff', 'Deep dive': '#f0a34e', Mistake: '#ff6b6b',
  Tip: '#ffd60a', Walkthrough: '#ff8fb8', Step: '#c9a7ff', Numbers: '#6ee7d0', Rule: '#a0a7b4',
  'Trade-off': '#ffb86b', Section: '#7aa2ff', Checklist: '#b5e27a'
};
const out = { version: 1, modules, kinds, cards };
const outPath = process.argv[2] ? path.resolve(process.argv[2]) : path.join(root, 'study-cards.json');
fs.writeFileSync(outPath, JSON.stringify(out) + '\n');
// The app's Content-Security-Policy blocks network reads, so the same data is embedded in index.html.
if (!process.argv[2]) {
  const indexPath = path.join(root, 'index.html');
  const html = fs.readFileSync(indexPath, 'utf8');
  const open = '<script type="application/json" id="study-cards-data">';
  const start = html.indexOf(open);
  const end = start < 0 ? -1 : html.indexOf('</script>', start);
  if (start < 0 || end < 0) throw new Error('index.html is missing the study-cards-data block');
  const json = JSON.stringify(out).replace(/</g, '\\u003c');
  fs.writeFileSync(indexPath, html.slice(0, start + open.length) + json + html.slice(end));
}
