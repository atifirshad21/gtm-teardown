setup(1280, 600);
highlighted(70, 85, 'How it spots cold email', 60, C.yellow);
text(72, 130, "Teams don't cold email from their main domain. They buy lookalikes.", { size: 23 });
const doms = ['getacme.com', 'tryacme.com', 'acmehq.io'];
doms.forEach((d, i) => {
  const y = 185 + i * 115;
  solid(70, y, 310, 70, C.paleYellow);
  hand(92, y + 46, d, 36);
  text(300, y + 30, 'MX ✓', { size: 18, color: C.greenInk });
  text(300, y + 55, 'SPF ✓', { size: 18, color: C.greenInk });
  arrow([[385, y + 35], [450, y + 35 + (1 - i) * 10], [535, 330 + (i - 1) * 25]], { strokeWidth: 2.2 });
});
text(410, 215, 'redirects to', { size: 20, color: C.grey, rotate: -8 });
solid(545, 285, 230, 95, C.blue);
hand(660, 345, 'acme.com', 44, { anchor: 'middle' });

// Reasoning column
group('rotate(-1.5 1030 230)', () => {
  box(840, 170, 380, 130, { fill: '#ffffff', fillStyle: 'solid' });
  hand(862, 212, 'All 3 registered on', 32);
  hand(862, 250, '2025-09-08, minutes apart', 32);
  hand(862, 285, '= one purchase wave', 32, { color: C.blueInk });
});
group('rotate(1 1030 420)', () => {
  box(840, 340, 380, 150, { fill: '#ffffff', fillStyle: 'solid' });
  text(862, 380, '3 domains × 2-3 inboxes', { size: 22 });
  text(862, 412, '× 25-40 emails a day', { size: 22 });
  marker(858, 435, 290, 24, C.paleYellow);
  hand(862, 458, '≈ 150-360 cold emails/day', 34);
});
arrow([[1030, 302], [1030, 336]], { strokeWidth: 2 });
// Stamp
group('rotate(-8 1160 535)', () => {
  box(1085, 512, 150, 46, { stroke: C.amberInk, strokeWidth: 3, roughness: 1 });
  hand(1160, 545, 'INFERRED', 30, { anchor: 'middle', color: C.amberInk });
});
hand(72, 560, 'Sending usually starts 2-4 weeks later, once the inboxes are warmed up.', 28, { color: C.grey });
