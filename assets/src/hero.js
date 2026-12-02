setup(1280, 560);
// Title
highlighted(70, 120, 'GTM Teardown', 104, C.yellow);
text(76, 190, ["Paste a competitor's domain.", 'Get their whole go-to-market.'], { size: 30, lh: 1.35 });

// Browser window
box(80, 300, 420, 190, { fill: '#ffffff', fillStyle: 'solid' });
line(80, 340, 500, 340);
for (const [i, c] of [C.coral, C.yellow, C.mint].entries()) ellipse(102 + i * 24, 320, 14, 14, { fill: c, fillStyle: 'solid', strokeWidth: 1.5 });
box(185, 309, 290, 24, { strokeWidth: 1.5, roughness: 1 });
hand(198, 329, 'acme.com', 26);
line(296, 312, 296, 330, { strokeWidth: 2, roughness: 0.5 });
for (let i = 0; i < 4; i++) line(110, 370 + i * 28, 110 + [340, 260, 300, 180][i], 370 + i * 28, { stroke: '#adb5bd', strokeWidth: 3, roughness: 1.6 });

// Magnifier
ellipse(655, 330, 110, 110, { fill: C.blue, fillStyle: 'hachure', hachureGap: 9 });
line(694, 370, 740, 418, { strokeWidth: 7, roughness: 0.6 });
arrow([[505, 400], [585, 455], [690, 470], [800, 400]], { strokeWidth: 2.5 });

// Report page
group('rotate(2 1010 280)', () => {
  box(820, 50, 390, 450, { fill: '#ffffff', fillStyle: 'solid' });
  hand(845, 100, 'acme.com · GTM teardown', 34);
  underline(845, 1150, 110);
  const rows = [
    ['ok', 'Cold email: 6 lookalike domains'],
    ['ok', 'LinkedIn ads since March'],
    ['ok', 'Founder books every demo'],
    ['no', 'No ad pixel: zero retargeting'],
    ['no', 'Invisible in ChatGPT answers'],
  ];
  rows.forEach(([k, s], i) => {
    const y = 165 + i * 52;
    k === 'ok' ? check(848, y - 14) : cross(850, y - 12);
    text(885, y, s, { size: 22 });
  });
  marker(842, 430, 280, 22, C.paleYellow);
  hand(848, 448, '→ 3 gaps you can use', 32, { color: C.blueInk });
});

// Notes
hand(90, 540, 'public data only · no logins · ~15 min', 28, { color: C.grey });
hand(1000, 548, 'every claim tagged', 26, { color: C.grey, anchor: 'middle' });
