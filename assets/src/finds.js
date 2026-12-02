setup(1280, 760);
const cx = 640, cy = 385;
const notes = [
  [70, 55, C.paleYellow, 'Cold email', ['lookalike domains,', 'inboxes, emails/day']],
  [515, 40, C.pink, 'Tech stack', ['CRM, sequencer, chat,', 'booking, ad pixels']],
  [960, 55, C.blue, 'Paid ads', ['Meta · LinkedIn · Google', 'copy, offers, dates']],
  [40, 320, C.green, 'Conversion', ['demo or trial?', 'who takes the call?']],
  [990, 320, C.orange, 'SEO & content', ['cadence, real backlinks,', 'content vendors']],
  [70, 585, C.purple, 'AI search', ['crawler rules, llms.txt,', 'AI mentions (w/ tracker)']],
  [515, 600, C.teal, 'Hiring', ['SDR roles = outbound', 'is about to scale']],
  [960, 585, C.pink, 'Events & PR', ['conferences, partners,', 'who vouches for them']],
];
const W = 260, H = 130;
for (const [x, y] of notes) line(cx, cy, x + W / 2, y + H / 2, { stroke: '#495057', strokeWidth: 1.6 });
ellipse(cx, cy, 330, 160, { fill: C.yellow, fillStyle: 'solid' });
hand(cx, cy - 6, 'acme.com', 54, { anchor: 'middle' });
text(cx, cy + 34, 'how do they get customers?', { size: 21, anchor: 'middle' });
notes.forEach(([x, y, col, title, body], i) => {
  group(`rotate(${[-2, 1.5, -1, 1, -1.5, 2, -1, 1.5][i]} ${x + W / 2} ${y + H / 2})`, () => {
    solid(x, y, W, H, col);
    hand(x + 18, y + 44, title, 36);
    text(x + 18, y + 80, body, { size: 20, lh: 1.3 });
  });
});
