/**
 * What the feed menu item gives the cat, and when.
 *
 * Most of the year it is a dried fish. Over the 2027 Spring Festival, from New Year's
 * Eve (5 February) to the Lantern Festival (20 February), both days included, it is a
 * dumpling instead -- with a fish filling, this being a cat.
 *
 * DOM-free, like Brain: data plus one function of the date, so it loads in Node too.
 * The renderer asks `treatOn()` which treat is current, draws that one, and tells the
 * native side, so the menu item names the same thing that falls into the cat's mouth.
 *
 * Every treat has one picture per bite (FISH_BITES in behavior.js); past the last one
 * it has been eaten. The pictures of one treat share a canvas and a scale, which
 * tools/build_treat.py sees to, so swapping them mid-chew never makes the treat jump.
 */

export const TREATS = {
  fish: {
    stages: ['../icons/fish.png', '../icons/fish_bitten.png', '../icons/fish_crumbs.png'],
    // The fish is held crosswise in the mouth by its head end, the body sticking out
    // to the cat's left (screen right): this fraction of the image's width, measured
    // from its head end, sits on the mouth. 0.22 is where the bitten-down pieces
    // start, so the fish still reaches the mouth after each bite.
    bite: 0.22,
    // And this fraction of its height, from the top, sits on the mouth line.
    hold: 0.5,
    // Length as a multiple of what the treat-size slider says.
    scale: 1,
    // The treat-size slider's label (src/i18n.js).
    sizeLabel: 'fishSize',
  },
  dumpling: {
    stages: [
      '../icons/dumpling.png',
      '../icons/dumpling_bitten.png',
      '../icons/dumpling_last.png',
    ],
    // Held by its left horn and eaten from that end. The pieces are lined up on their
    // left edge, so whatever is left, its bitten edge is the part in the mouth.
    bite: 0.12,
    // The horn and the bitten edges sit below the dumpling's middle.
    hold: 0.6,
    // A dumpling is much chunkier than a dried fish. At 85% of the fish's length it
    // is about as tall as the fish and reaches no further across the cat's face.
    scale: 0.85,
    sizeLabel: 'dumplingSize',
  },
};

/** The treat outside every limited-time window. */
export const DEFAULT_TREAT = 'fish';

/**
 * Limited-time treats, by calendar day in local time, both ends included. Days rather
 * than instants, so the switch happens at the user's own midnight wherever they are.
 */
const LIMITED = [
  // 2027 Spring Festival: 除夕 to 元宵.
  { treat: 'dumpling', from: [2026, 2, 5], to: [2027, 2, 20] },
];

/** A calendar day as one comparable number, e.g. 20270205. */
const day = (year, month, date) => year * 10000 + month * 100 + date;

/** Which treat is current on `date` (default: now), as a key of TREATS. */
export function treatOn(date = new Date()) {
  const today = day(date.getFullYear(), date.getMonth() + 1, date.getDate());
  const period = LIMITED.find(({ from, to }) => today >= day(...from) && today <= day(...to));
  return period ? period.treat : DEFAULT_TREAT;
}
