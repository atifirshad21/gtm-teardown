// Tiny hand-drawn helper on top of rough.js
const INK = '#1e1e1e';
const C = {
  yellow: '#ffe066', paleYellow: '#fff3bf', pink: '#ffdeeb', blue: '#d0ebff',
  green: '#d3f9d8', orange: '#ffe8cc', purple: '#e5dbff', teal: '#c3fae8',
  red: '#e03131', greenInk: '#2f9e44', amberInk: '#e67700', blueInk: '#1971c2',
  coral: '#ff8787', sky: '#74c0fc', mint: '#63e6be', grey: '#868e96',
};
let svg, rc, target, seed = 7;
const NS = 'http://www.w3.org/2000/svg';
const nextSeed = () => (seed = (seed * 9301 + 49297) % 233280) || 3;

function setup(w, h, bg = '#fffdf7') {
  svg = document.getElementById('c');
  svg.setAttribute('width', w); svg.setAttribute('height', h);
  svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
  rc = rough.svg(svg); target = svg;
  const r = document.createElementNS(NS, 'rect');
  r.setAttribute('width', w); r.setAttribute('height', h); r.setAttribute('fill', bg);
  svg.appendChild(r);
}
const add = (n) => (target.appendChild(n), n);
const opts = (o) => Object.assign({ stroke: INK, strokeWidth: 2, roughness: 1.3, bowing: 1.2, seed: nextSeed() }, o);

function group(transform, fn) {
  const g = document.createElementNS(NS, 'g');
  g.setAttribute('transform', transform); target.appendChild(g);
  const prev = target; target = g; fn(); target = prev; return g;
}
function box(x, y, w, h, o = {}) {
  return add(rc.rectangle(x, y, w, h, opts(Object.assign({ fillStyle: 'hachure', hachureGap: 7, fillWeight: 1.4 }, o))));
}
function solid(x, y, w, h, color, o = {}) {
  return box(x, y, w, h, Object.assign({ fill: color, fillStyle: 'solid' }, o));
}
function ellipse(cx, cy, w, h, o = {}) {
  return add(rc.ellipse(cx, cy, w, h, opts(Object.assign({ fillStyle: 'hachure', hachureGap: 7 }, o))));
}
function line(x1, y1, x2, y2, o = {}) { return add(rc.line(x1, y1, x2, y2, opts(o))); }
function curve(pts, o = {}) { return add(rc.curve(pts, opts(o))); }
function arrow(pts, o = {}) {
  if (pts.length === 2) line(pts[0][0], pts[0][1], pts[1][0], pts[1][1], o); else curve(pts, o);
  const [a, b] = [pts[pts.length - 2], pts[pts.length - 1]];
  const ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
  const L = o.head || 16;
  for (const d of [0.5, -0.5]) {
    line(b[0], b[1], b[0] - L * Math.cos(ang + d), b[1] - L * Math.sin(ang + d), o);
  }
}
// Highlighter swipe behind text
function marker(x, y, w, h, color = C.yellow) {
  return add(rc.rectangle(x, y, w, h, { fill: color, fillStyle: 'solid', stroke: 'none', roughness: 2.2, seed: nextSeed() }));
}
function text(x, y, lines, o = {}) {
  const t = document.createElementNS(NS, 'text');
  const size = o.size || 24, lh = o.lh || 1.25;
  t.setAttribute('x', x); t.setAttribute('y', y);
  t.setAttribute('font-family', o.font || 'Kalam');
  t.setAttribute('font-size', size);
  t.setAttribute('font-weight', o.weight || 400);
  t.setAttribute('fill', o.color || INK);
  t.setAttribute('text-anchor', o.anchor || 'start');
  if (o.rotate) t.setAttribute('transform', `rotate(${o.rotate} ${x} ${y})`);
  (Array.isArray(lines) ? lines : [lines]).forEach((ln, i) => {
    const s = document.createElementNS(NS, 'tspan');
    s.setAttribute('x', x); s.setAttribute('dy', i === 0 ? 0 : size * lh);
    s.textContent = ln; t.appendChild(s);
  });
  return add(t);
}
const hand = (x, y, s, size, o = {}) => text(x, y, s, Object.assign({ font: 'Caveat', weight: 700, size }, o));
function width(el) { return el.getBBox().width; }
// Text with a highlighter swipe placed behind it
function highlighted(x, y, s, size, color, o = {}) {
  const t = hand(x, y, s, size, o);
  const bb = t.getBBox();
  const m = marker(bb.x - 8, bb.y + bb.height * 0.45, bb.width + 16, bb.height * 0.5, color);
  t.parentNode.insertBefore(m, t);
  return t;
}
function underline(x1, x2, y, o = {}) {
  curve([[x1, y], [(x1 + x2) / 2, y + 4], [x2, y - 2]], Object.assign({ strokeWidth: 3 }, o));
}
function check(x, y, color = C.greenInk) {
  curve([[x, y + 8], [x + 7, y + 16], [x + 22, y - 6]], { stroke: color, strokeWidth: 3.5, roughness: 0.8 });
}
function cross(x, y, color = C.red) {
  line(x, y - 6, x + 16, y + 12, { stroke: color, strokeWidth: 3.5, roughness: 0.8 });
  line(x + 16, y - 6, x, y + 12, { stroke: color, strokeWidth: 3.5, roughness: 0.8 });
}
async function ready() {
  await Promise.all([
    document.fonts.load('700 40px Caveat'), document.fonts.load('400 20px Kalam'),
    document.fonts.load('700 20px Kalam'),
  ]);
}
