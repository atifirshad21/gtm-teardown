setup(1280, 440);
highlighted(70, 80, 'Every claim is tagged', 60, C.yellow);
const tags = [
  [80, C.greenInk, 'CONFIRMED', -4, ['Seen directly:', 'a DNS record, a live ad,', 'a job post.']],
  [500, C.amberInk, 'INFERRED', 2, ['A strong pattern:', '3 domains bought the same', 'minute = one batch.']],
  [920, C.blueInk, 'HYPOTHESIS', -2, ['A plausible story:', 'why an ad campaign', 'stopped. Never sold as fact.']],
];
tags.forEach(([x, col, label, rot, body]) => {
  group(`rotate(${rot} ${x + 140} 170)`, () => {
    box(x, 130, 280, 80, { stroke: col, strokeWidth: 3.5, roughness: 1.1 });
    box(x + 8, 138, 264, 64, { stroke: col, strokeWidth: 1.5, roughness: 1.5 });
    hand(x + 140, 186, label, 46, { anchor: 'middle', color: col });
  });
  text(x + 4, 270, body, { size: 23, lh: 1.35 });
});
hand(640, 415, 'Estimates come with ranges and the method behind them.', 30, { anchor: 'middle', color: C.grey });
