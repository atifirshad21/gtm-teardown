setup(1280, 540);
highlighted(70, 80, 'How a teardown runs', 60, C.yellow);
const cols = [
  [60, C.green, '1', 'Free recon', 'seconds', ['company basics', 'dns_recon.py', 'lookalike_sweep.py', 'site_stack.py'], 'no API keys needed'],
  [475, C.blue, '2', 'Deep dive', 'a few minutes', ['ad libraries', 'SEO + AI search', 'reviews + press', 'job posts'], 'paid data optional'],
  [890, C.pink, '3', 'The report', 'ready to share', ['channel map', 'dated timeline', 'ICP + motion', 'gaps to exploit'], 'one Markdown file'],
];
cols.forEach(([x, col, n, title, time, items, note], i) => {
  box(x, 130, 330, 320, { fill: col, fillStyle: 'hachure', hachureGap: 10, fillWeight: 1 });
  solid(x + 18, 150, 300, 280, '#ffffff', { strokeWidth: 1.5 });
  ellipse(x + 50, 190, 50, 50, { fill: C.yellow, fillStyle: 'solid' });
  hand(x + 50, 203, n, 36, { anchor: 'middle' });
  hand(x + 88, 202, title, 40);
  text(x + 88, 230, time, { size: 18, color: C.grey });
  items.forEach((s, j) => {
    ellipse(x + 52, 272 + j * 40, 9, 9, { fill: INK, fillStyle: 'solid', strokeWidth: 1 });
    text(x + 68, 280 + j * 40, s, { size: 22 });
  });
  hand(x + 165, 495, note, 30, { anchor: 'middle', color: C.grey });
  if (i < 2) arrow([[x + 340, 290], [x + 375, 280], [x + 410, 290]], { strokeWidth: 2.5 });
});
