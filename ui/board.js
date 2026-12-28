// The mapping board (hmkit blocks/ui.md "The mapping board"; from HMC#516 and HMArchive Operations).
// The page works without it: rows list
// their links as text, and a row's name is a link to the row's own page (settings.md, "A menu node
// is a page"), never a sheet over the board.
// With it: wires between rows, a link drawn by dragging a row's dot (or tapping the dot, then the
// target), a click on a wire to light it end to end, a right click or a long press for its menu (Remove,
// and Confirm where the board has suggested links).
// Every change is a form post sent by fetch; the answer is the page again, whose <main> replaces
// this one, so nothing reloads and nothing jumps to the top.
//
// Markup: [data-board][data-action][data-links='[{from,to,tone}]'] > .rb-wires + .rb-col > .rb-node[data-node];
// a node that links out carries data-accept (prefixes of what it links to) and a .rb-knob.
// data-confirm on the board: a link whose tone is not `person` can be confirmed (sent with on=1).
// A page that replaces the board itself (its own forms, a reorder) dispatches `rb:setup` on
// document afterwards, so the wires follow the new rows without a reload.
// The rows are put in the order with the fewest crossing wires on every setup (siblings only, so a
// tree keeps its shape), and a filter field in the last column's heading keeps the rows whose text
// matches every word, with what they link to upstream and downstream. data-filter names the field;
// a page whose last column is too narrow marks another heading line with data-rb-filter.
const SVG = 'http://www.w3.org/2000/svg';
let board = null, links = [], query = '', wire = null, linkFrom = null, pop = null, lit = null, press = null, pressed = false;

const nodeOf = id => board.querySelector(`[data-node="${CSS.escape(id)}"]`);
const nodeAt = (x, y) => document.elementFromPoint(x, y)?.closest?.('[data-board] .rb-node') || null;
const fits = (src, dst) => !!dst && dst !== src &&
  (src.dataset.accept || '').split(' ').some(p => p && dst.dataset.node.startsWith(p));
const curve = (a, b) => {
  const dx = Math.max(24, (b.x - a.x) / 2);
  return `M${a.x} ${a.y} C${a.x + dx} ${a.y} ${b.x - dx} ${b.y} ${b.x} ${b.y}`;
};
const edge = (el, right) => {
  const r = el.getBoundingClientRect(), o = board.getBoundingClientRect();
  return {x: (right ? r.right : r.left) - o.left, y: r.top + r.height / 2 - o.top};
};

const shown = el => el.getClientRects().length > 0;
const colOf = n => n.closest('.rb-col');

// Order: each column's rows by the mean position of what they link to (the barycentre heuristic), swept
// left to right and back; the order with the fewest crossings wins. Only siblings move, so a folder keeps
// its sub-folders; rows that link to nothing follow in their own order.
function order() {
  const cols = [...board.querySelectorAll('.rb-col')];
  const nodes = cols.map(c => [...c.querySelectorAll('.rb-node[data-node]')]);
  const where = new Map();
  const index = () => nodes.forEach((ns, ci) => {
    ns.splice(0, ns.length, ...cols[ci].querySelectorAll('.rb-node[data-node]'));
    ns.forEach((n, i) => where.set(n.dataset.node, {ci, at: (i + .5) / ns.length}));
  });
  const ends = links.filter(l => l.from !== l.to);
  const crossings = () => {
    let n = 0;
    for (let i = 0; i < ends.length; i++) for (let j = i + 1; j < ends.length; j++) {
      const a1 = where.get(ends[i].from), b1 = where.get(ends[i].to), a2 = where.get(ends[j].from), b2 = where.get(ends[j].to);
      if (!a1 || !b1 || !a2 || !b2 || a1.ci !== a2.ci || b1.ci !== b2.ci) continue;
      if ((a1.at - a2.at) * (b1.at - b2.at) < 0) n++;
    }
    return n;
  };
  // The parents whose children are rows, or hold rows: the groups that are sorted.
  const groups = [];
  cols.forEach(c => {
    const ps = new Set();
    c.querySelectorAll('.rb-node[data-node]').forEach(n => {
      for (let el = n; el !== c; el = el.parentElement) ps.add(el.parentElement);
    });
    // A row with its sub-rows beside it (a folder and its sub-folders) is one unit, not a group.
    const unit = p => p !== c && p.querySelector(':scope > .rb-node[data-node]') &&
      [...p.children].some(k => !k.matches('.rb-node') && k.querySelector('.rb-node[data-node]'));
    ps.forEach(p => { if (!unit(p)) groups.push({p, ci: cols.indexOf(c)}); });
  });
  const snapshot = () => groups.map(g => [...g.p.children]);
  const restore = snap => groups.forEach((g, i) => snap[i].forEach(ch => g.p.appendChild(ch)));
  const score = (el, ci, side) => {
    const own = el.matches('.rb-node[data-node]') ? [el] : [...el.querySelectorAll('.rb-node[data-node]')];
    const ids = new Set(own.map(n => n.dataset.node)), at = [];
    for (const l of ends) {
      const other = ids.has(l.from) ? l.to : ids.has(l.to) ? l.from : null;
      const w = other && where.get(other);
      if (w && w.ci !== ci && (!side || Math.sign(w.ci - ci) === side)) at.push(w.at);
    }
    return at.length ? at.reduce((x, y) => x + y) / at.length : null;
  };
  const sweep = (side, cis) => cis.forEach(ci => {
    for (const g of groups.filter(g => g.ci === ci)) {
      const kids = [...g.p.children];
      const rows = kids.filter(k => k.matches('.rb-node[data-node]') || k.querySelector('.rb-node[data-node]'));
      if (rows.length < 2) continue;
      const keyed = rows.map((r, i) => ({r, i, s: score(r, ci, side) ?? score(r, ci, 0)}));
      keyed.sort((x, y) => (x.s ?? 2) - (y.s ?? 2) || x.i - y.i);
      // The rows take the places rows had; a heading or a button between them stays where it was.
      const slots = kids.map(k => rows.includes(k));
      let j = 0;
      kids.map(k => slots[kids.indexOf(k)] ? keyed[j++].r : k).forEach(k => g.p.appendChild(k));
    }
    index();
  });
  index();
  let best = crossings(), keep = snapshot();
  const all = cols.map((_, i) => i);
  for (let pass = 0; pass < 4 && best > 0; pass++) {
    sweep(-1, all.slice(1));
    sweep(1, all.slice(0, -1).reverse());
    const n = crossings();
    if (n < best) { best = n; keep = snapshot(); }
  }
  restore(keep);
}

// Filter: every word somewhere in the row's text, name, path or id; the matches keep what they link to
// upstream and downstream, and the rows they sit in.
function filter() {
  const words = query.toLocaleLowerCase().split(/\s+/).filter(Boolean);
  const rows = [...board.querySelectorAll('.rb-node[data-node]')];
  board.querySelectorAll('.rb-off').forEach(el => el.classList.remove('rb-off'));
  board.classList.toggle('rb-filtered', words.length > 0);
  if (!words.length) return;
  const text = n => [n.textContent, n.dataset.name, n.dataset.path, n.dataset.node].join(' ').toLocaleLowerCase();
  const hit = new Set(rows.filter(n => words.every(w => text(n).includes(w))).map(n => n.dataset.node));
  const keep = new Set(hit);
  for (const dir of ['from', 'to']) {
    const back = dir === 'from' ? 'to' : 'from', todo = [...hit], seen = new Set(hit);
    while (todo.length) {
      const id = todo.pop();
      for (const l of links) if (l[dir] === id && !seen.has(l[back])) { seen.add(l[back]); keep.add(l[back]); todo.push(l[back]); }
    }
  }
  for (const n of rows) {
    if (keep.has(n.dataset.node)) {
      for (let el = n.parentElement; el && !el.classList.contains('rb-col'); el = el.parentElement) {
        const own = el.querySelector(':scope > .rb-node[data-node]');
        if (own) keep.add(own.dataset.node);
      }
    }
  }
  for (const n of rows) if (!keep.has(n.dataset.node)) n.classList.add('rb-off');
  // A row's wrapper goes with it when nothing in it is kept.
  board.querySelectorAll('.rb-col li').forEach(li => {
    if (!li.querySelector('.rb-node[data-node]:not(.rb-off)')) li.classList.add('rb-off');
  });
}

function field() {
  const last = [...board.querySelectorAll('.rb-col')].pop();
  const head = document.querySelector('[data-rb-filter]') || last?.querySelector(':scope > h2, :scope > h3');
  if (!head || head.querySelector('.rb-filter')) return;
  const f = document.createElement('input');
  f.type = 'search'; f.className = 'rb-filter'; f.value = query;
  f.placeholder = board.dataset.filter || 'Filter';
  f.setAttribute('aria-label', f.placeholder);
  f.addEventListener('input', () => { query = f.value; lit = null; filter(); draw(); });
  head.classList.add('rb-head');
  head.appendChild(f);
}

function draw() {
  if (!board) return;
  const svg = board.querySelector('.rb-wires');
  svg.textContent = '';
  for (const l of links) {
    const a = nodeOf(l.from), b = nodeOf(l.to);
    if (!a || !b || colOf(a) === colOf(b) || !shown(a) || !shown(b)) continue;
    // A wire is a group: the drawn line and a wide invisible stroke that takes the pointer.
    const g = document.createElementNS(SVG, 'g'), d = curve(edge(a, true), edge(b, false));
    g.setAttribute('class', l.tone || 'person');
    g.dataset.from = l.from; g.dataset.to = l.to; g.dataset.tone = l.tone || 'person';
    for (const c of ['line', 'hit']) {
      const p = document.createElementNS(SVG, 'path');
      p.setAttribute('d', d); p.setAttribute('class', c);
      g.appendChild(p);
    }
    if (lit && lit.from === l.from && lit.to === l.to) g.classList.add('lit');
    svg.appendChild(g);
  }
  light();
}
// The lit wire and its two rows; every other wire dims.
function light() {
  board.classList.toggle('rb-lit', !!lit);
  board.querySelectorAll('.rb-node.lit').forEach(n => n.classList.remove('lit'));
  if (lit) [lit.from, lit.to].forEach(id => nodeOf(id)?.classList.add('lit'));
}
const redraw = () => requestAnimationFrame(draw);

async function send(fields) {
  lit = null;
  const body = new URLSearchParams(fields);
  const y = window.scrollY;
  const r = await fetch(board.dataset.action, {method: 'POST', body, credentials: 'same-origin'});
  const doc = new DOMParser().parseFromString(await r.text(), 'text/html');
  const next = doc.querySelector('main');
  if (!next) { location.reload(); return; }
  document.querySelector('main').replaceWith(next);
  setup();
  window.scrollTo(0, y);
}
const link = (src, dst, on = 1) => send({from: src, to: dst, on: String(on)});

function cancel() {
  linkFrom?.classList.remove('source');
  linkFrom = null;
  pop?.remove(); pop = null;
  board?.querySelectorAll('.over').forEach(n => n.classList.remove('over'));
}

// A menu at the pointer (hmkit blocks/ui.md "A menu opens where it was asked for"): items are
// [label, act, disabled]; kept inside the viewport, above the pointer when there is no room below.
function popup(x, y, items) {
  cancel();
  pop = document.createElement('div');
  pop.className = 'rb-pop'; pop.setAttribute('role', 'menu');
  for (const [label, act, off] of items) {
    const b = document.createElement('button');
    b.type = 'button'; b.setAttribute('role', 'menuitem'); b.textContent = label; b.disabled = !!off;
    b.addEventListener('click', () => { cancel(); act(); });
    pop.appendChild(b);
  }
  document.body.appendChild(pop);
  const w = pop.offsetWidth, h = pop.offsetHeight;
  pop.style.left = `${Math.max(8, Math.min(x, innerWidth - w - 8))}px`;
  pop.style.top = `${y + 4 + h > innerHeight - 8 ? Math.max(8, y - h - 4) : y + 4}px`;
  pop.querySelector('button:not(:disabled)')?.focus();
}

function setup() {
  board = document.querySelector('[data-board]');
  if (!board) return;
  try { links = JSON.parse(board.dataset.links || '[]'); } catch { links = []; }
  document.documentElement.classList.add('rb-js');
  order();
  field();
  filter();
  draw();
}

document.addEventListener('pointerdown', e => {
  const knob = e.target.closest?.('[data-board] .rb-knob');
  if (!knob) return;
  e.preventDefault();
  const p = document.createElementNS(SVG, 'path');
  p.setAttribute('class', 'drag');
  board.querySelector('.rb-wires').appendChild(p);
  wire = {src: knob.closest('.rb-node'), path: p, x: e.clientX, y: e.clientY, moved: false, over: null};
  try { knob.setPointerCapture(e.pointerId); } catch { /* a synthetic event has no capture */ }
});
document.addEventListener('pointermove', e => {
  if (!wire) return;
  if (Math.abs(e.clientX - wire.x) + Math.abs(e.clientY - wire.y) > 6) wire.moved = true;
  const o = board.getBoundingClientRect();
  wire.path.setAttribute('d', curve(edge(wire.src, true), {x: e.clientX - o.left, y: e.clientY - o.top}));
  const t = nodeAt(e.clientX, e.clientY);
  wire.over?.classList.remove('over');
  wire.over = fits(wire.src, t) ? t : null;
  wire.over?.classList.add('over');
});
// The second tap of tap-to-link is taken on pointerup: WebKit sends no click after a knob's
// pointerdown was prevented, and the target's click never came on a phone.
const end = e => {
  if (!wire) {
    const t = linkFrom && !e.target.closest?.('.rb-knob') && e.target.closest?.('.rb-node');
    if (t) { const src = linkFrom; cancel(); if (fits(src, t)) link(src.dataset.node, t.dataset.node); }
    return;
  }
  const w = wire;
  wire = null;
  w.path.remove();
  if (w.over) { w.over.classList.remove('over'); link(w.src.dataset.node, w.over.dataset.node); return; }
  if (!w.moved) {   // a tap: the next tap on a row it fits is the target
    cancel();
    linkFrom = w.src;
    linkFrom.classList.add('source');
  }
};
document.addEventListener('pointerup', end);
document.addEventListener('pointercancel', () => { if (wire) { wire.path.remove(); wire = null; } });

document.addEventListener('click', e => {
  if (pop && !pop.contains(e.target)) cancel();
  if (!board) return;
  if (linkFrom && !e.target.closest('.rb-knob')) {
    const t = e.target.closest('.rb-node');
    const src = linkFrom;
    cancel();
    if (fits(src, t)) link(src.dataset.node, t.dataset.node);
    return;
  }
  const g = e.target.closest?.('.rb-wires g');
  const next = g && !(lit && lit.from === g.dataset.from && lit.to === g.dataset.to)
    ? {from: g.dataset.from, to: g.dataset.to} : null;
  if (next || (lit && !e.target.closest('.rb-pop'))) { lit = next; draw(); }
});
// A wire's menu: Remove, and Confirm where the board has suggested links.
function menu(g, x, y) {
  lit = {from: g.dataset.from, to: g.dataset.to}; draw();
  if (g.dataset.tone === 'derived') return;
  const items = [['Remove', () => link(g.dataset.from, g.dataset.to, 0)]];
  if (board.hasAttribute('data-confirm')) items.push(['Confirm', () => link(g.dataset.from, g.dataset.to, 1), g.dataset.tone === 'person']);
  popup(x, y, items);
}
document.addEventListener('contextmenu', e => {
  const g = board && e.target.closest?.('.rb-wires g');
  if (!g) return;
  e.preventDefault();
  if (press) unpress();   // Android sends both: the first one opens the menu
  if (!pressed) menu(g, e.clientX, e.clientY);
});
// A long press on a wire is its right click: iOS Safari sends no contextmenu for a touch.
const unpress = () => { clearTimeout(press?.timer); press = null; };
document.addEventListener('pointerdown', e => {
  pressed = false;   // a long press with no click after it (Android) must not eat the next one
  const g = e.pointerType !== 'mouse' && board && e.target.closest?.('.rb-wires g');
  if (!g) return;
  const x = e.clientX, y = e.clientY;
  press = {x, y, timer: setTimeout(() => { press = null; pressed = true; menu(g, x, y); }, 500)};
});
document.addEventListener('pointermove', e => {
  if (press && Math.abs(e.clientX - press.x) + Math.abs(e.clientY - press.y) > 10) unpress();
});
document.addEventListener('pointercancel', unpress);
document.addEventListener('pointerup', unpress);
// The click that ends a long press would light another wire or close the menu it opened.
document.addEventListener('click', e => {
  if (pressed) { pressed = false; e.stopImmediatePropagation(); e.preventDefault(); }
}, true);
document.addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  cancel();
  if (lit) { lit = null; draw(); }
});
addEventListener('resize', redraw);
document.addEventListener('toggle', redraw, true);
document.addEventListener('rb:setup', setup);
setup();
