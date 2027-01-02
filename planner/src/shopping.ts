// What unit 242 is furnished with. Prices and sizes as on each shop's own page on the day in CHECKED.
export const BUDGET = 3000, CHECKED = '2 January 2027', TAX = 0.1066;   // Seattle sales tax from 1 January 2027

export interface Item {
  name: string;
  what: string;
  size: string;   // width × depth × height unless it says otherwise
  shop: string;
  url: string;
  usd: number;
  n?: number;
  note?: string;
  at?: [number, number, number];   // where it stands, plan inches
  see?: [number, number];          // where to stand to look at it
}

const ikea = (slug: string) => ({ shop: 'IKEA', url: `https://www.ikea.com/us/en/p/${slug}/` });
const BED = [232, 72, 26] as [number, number, number], AT_BED = [176, 128] as [number, number];

export const ROOMS: { room: string; items: Item[] }[] = [
  {
    room: 'Living room',
    items: [
      { name: 'SALTSJÖBADEN sofa with chaise', what: 'L-shaped sofa, light beige, washable cover', size: '87¾ × 58¼ × 35⅜ in', ...ikea('saltsjoebaden-sofa-with-chaise-vittangi-light-beige-white-s89656608'), usd: 729, note: '4.4 of 5 from 35 buyers, who call it soft and very comfortable. The chaise fits either side.', at: [26, 100, 24], see: [112, 150] },
      { name: 'POÄNG armchair', what: 'Walnut effect, light beige cushion', size: '26¾ × 32¼ × 39⅜ in', ...ikea('poaeng-armchair-walnut-effect-knisa-light-beige-s09625343'), usd: 149, note: '4.5 of 5 from 988 buyers. One calls it “the most comfortable chair I’ve ever owned”.', at: [94, 30, 24], see: [80, 100] },
      { name: 'VITTSJÖ coffee table', what: 'Glass top, light beige frame', size: '29½ across, 17¾ high', ...ikea('vittsjoe-coffee-table-light-beige-glass-30604348'), usd: 89.99, at: [64, 119, 14], see: [108, 168] },
      { name: 'ÄRENDE rug', what: 'High pile, off-white', size: '7′10″ × 10′', ...ikea('aerende-rug-high-pile-off-white-80635451'), usd: 149.99, note: 'Some buyers air it for a few days first because of the smell.', at: [84, 126, 1], see: [108, 190] },
      { name: 'Rfiver rolling TV stand', what: 'White with wood base, four outlets, locking wheels, for 32 to 60 inch TVs', size: 'Base 16.7 × 15.1, screen centre at 49.5 or 52 in', shop: 'Rfiver', url: 'https://www.rfiver.com/products/tavr-furniture-modern-mobile-tv-stand-with-wheels-for-32-60-inch-screens-white-rolling-tv-stand-with-power-outlet-shelf', usd: 119.99, note: 'Shown with a 55 inch TV. It passes the bedroom door with at least 2½ inches to spare on every side.', at: [129, 102, 46], see: [62, 78] },
      { name: 'KINNAHULT floor lamp', what: 'Ash, white shade. The living room has no ceiling light', size: '15 across, 59 high', ...ikea('kinnahult-floor-lamp-ash-white-20559266'), usd: 89.99, at: [11, 161, 44], see: [88, 178] },
      { name: 'SOLHETTA bulb', what: 'E26, 450 lumen, for the lamp', size: '', ...ikea('solhetta-led-bulb-e26-450-lumen-globe-opal-10591479'), usd: 2.49 },
      { name: 'VALLKRASSING throw', what: 'Beige-yellow', size: '59 × 79 in', ...ikea('vallkrassing-throw-beige-yellow-20645392'), usd: 19.99, at: [46, 78, 19], see: [104, 124] },
      { name: 'STENFRÖ sheer curtains', what: 'White, one pair', size: '57 × 98 in each', ...ikea('stenfroe-sheer-curtains-1-pair-white-with-heading-tape-90594855'), usd: 24.99, at: [67, 1, 70], see: [72, 176] },
      { name: 'RÄCKA curtain rod', what: 'White, for the living room', size: '82¾ to 151½ in', ...ikea('raecka-curtain-rod-combination-with-wall-ceiling-brackets-with-finials-white-s09634074'), usd: 23, at: [67, 1, 98], see: [72, 176] },
    ],
  },
  {
    room: 'Desk',
    items: [
      { name: 'SANDSBERG table', what: 'Black, steel legs. Its top is solid board, so a monitor arm can clamp to it', size: '43¼ × 26⅜ × 29½ in', ...ikea('sandsberg-table-black-s29420393'), usd: 69.99, note: '4.7 of 5 from 1,208 buyers. An outlet sits right behind it.', at: [12, 196, 32], see: [86, 200] },
      { name: 'FLINTAN office chair', what: 'Beige, with armrests, mesh back and lumbar support', size: 'Seat 18⅛ × 19¼, 17¾ to 22⅞ high', ...ikea('flintan-office-chair-with-armrests-beige-s49424465'), usd: 119.99, note: '4.5 of 5 from 764 buyers. “Very comfy and easy to put together.”', at: [43, 195, 24], see: [96, 164] },
    ],
  },
  {
    room: 'Records',
    items: [
      { name: 'Victrola Premiere T1 system', what: 'Record player with its own pair of speakers, magnetic cartridge, Bluetooth', size: 'Player 16½ × 13⅝ in, each speaker 6⅛ wide', shop: 'Victrola', url: 'https://www.victrola.com/products/victrola-premiere-t1-turntable-system', usd: 149.99, at: [132, 46, 35], see: [78, 62] },
      { name: 'KALLAX shelf', what: 'White, under the player. Records fit in it upright', size: '30⅛ × 15⅜ × 30⅛ in', ...ikea('kallax-shelf-unit-white-20631639'), usd: 49.99, note: '4.7 of 5 from 5,837 buyers.', at: [132, 46, 18], see: [78, 62] },
    ],
  },
  {
    room: 'Kitchen',
    items: [
      { name: 'BERGMUND counter stool', what: 'Padded seat and back, medium grey, washable cover', size: '17¾ × 18⅞ × 38¼ in, seat 24⅜', ...ikea('bergmund-bar-stool-with-backrest-counter-height-white-gunnared-medium-grey-s39471787'), usd: 155, n: 2, note: '4.3 of 5 from 107 buyers. “The seat and backrest cushioning is so comfortable.”', at: [75, 215, 28], see: [112, 176] },
    ],
  },
  {
    room: 'Bedroom',
    items: [
      { name: 'KLEPPSTAD queen bed', what: 'White frame, beige padded headboard', size: '62¼ × 81⅞ × 33⅞ in', ...ikea('kleppstad-bed-frame-white-vissle-beige-00492682'), usd: 199, at: BED, see: AT_BED },
      { name: 'VESTERÖY queen mattress', what: 'Pocket springs, firm', size: '59⅞ × 79½ in', ...ikea('vesteroey-pocket-spring-mattress-firm-white-00645005'), usd: 299, note: '4.2 of 5 from 3,646 buyers.', at: BED, see: AT_BED },
      { name: 'KRONÖREN nightstand', what: 'Pine, one drawer', size: '15⅜ × 12⅝ × 21⅝ in', ...ikea('kronoeren-nightstand-pine-60637074'), usd: 19.99, at: [266, 114, 22], see: [214, 138] },
      { name: 'ÄNGSLILJA duvet cover set', what: 'White, full/queen, with pillowcases', size: '86 × 86 in', ...ikea('aengslilja-duvet-cover-and-pillowcase-s-white-00318541'), usd: 39.99, at: BED, see: AT_BED },
      { name: 'SÄFFEROT duvet', what: 'Light warm, full/queen', size: '86 × 86 in', ...ikea('saefferot-duvet-insert-light-warm-30457074'), usd: 29.99, at: BED, see: AT_BED },
      { name: 'LAPPTÅTEL pillow', what: 'For side and back sleepers', size: '20 × 26 in', ...ikea('lapptatel-pillow-side-back-sleeper-90460380'), usd: 7.99, n: 2, at: [262, 72, 26], see: AT_BED },
      { name: 'DVALA fitted sheet', what: 'Grey-green, queen', size: '60 × 80 in', ...ikea('dvala-fitted-sheet-gray-green-60549652'), usd: 10.99, at: BED, see: AT_BED },
      { name: 'ROSENMANDEL curtains', what: 'Yellow-beige, room darkening, one pair', size: '53 × 98 in each', ...ikea('rosenmandel-room-darkening-curtains-1-pair-yellow-beige-with-heading-tape-20539075'), usd: 29.99, at: [211, 1, 66], see: [190, 128] },
      { name: 'RÄCKA curtain rod', what: 'Black, for the bedroom', size: '47¼ to 82⅝ in', ...ikea('raecka-curtain-rod-combination-black-s99929241'), usd: 15, at: [211, 1, 98], see: [190, 128] },
      { name: 'FLAKNAN mirror', what: 'Full length, white', size: '11¾ × 59 in', ...ikea('flaknan-floor-mirror-white-40341568'), usd: 24.99, at: [257, 156, 54], see: [262, 128] },
    ],
  },
  {
    room: 'Plants',
    items: [
      { name: 'Fiddle-leaf fig', what: 'Ficus lyrata, by the living room window', size: '33 high, 9½ in pot', ...ikea('ficus-lyrata-potted-plant-fiddle-leaf-fig-90399175'), usd: 24.99, at: [12, 13, 26], see: [72, 46] },
      { name: 'FÖRENLIG pot', what: 'White, for the fig', size: '9½ in', ...ikea('foerenlig-plant-pot-indoor-outdoor-white-40454819'), usd: 14.99, at: [12, 13, 8], see: [72, 46] },
      { name: 'Bird of paradise', what: 'Strelitzia, the tall one between the fig and the sofa', size: '42 high, 9¼ in pot', ...ikea('strelitzia-potted-plant-white-bird-of-paradise-10287049'), usd: 36.99, note: '4.8 of 5 from 114 buyers.', at: [15, 43, 28], see: [84, 78] },
      { name: 'FRÄKENVÄXT pot', what: 'Grey-beige, for the bird of paradise', size: '9½ in', ...ikea('fraekenvaext-plant-pot-indoor-outdoor-dark-gray-beige-00610609'), usd: 12.99, at: [15, 43, 8], see: [84, 78] },
      { name: 'Dragon tree', what: 'Dracaena, the small one on the desk', size: '13¾ high, 4¼ in pot', ...ikea('dracaena-marginata-potted-plant-dragon-tree-1-stem-80177170'), usd: 5.99, at: [6, 177, 36], see: [58, 168] },
      { name: 'KVASTSPIREA pot', what: 'Off-white, for the dragon tree', size: '4¾ in', ...ikea('kvastspirea-plant-pot-indoor-outdoor-off-white-20611028'), usd: 3.99, at: [6, 177, 32], see: [58, 168] },
      { name: 'Snake plant', what: 'Sansevieria, by the bed', size: '23½ high, 8 in pot', ...ikea('sansevieria-potted-plant-mother-in-laws-tongue-20426691'), usd: 24.99, note: 'Copes with little light, which suits a north window.', at: [262, 12, 18], see: [206, 24] },
      { name: 'NYPON pot', what: 'Grey, for the snake plant', size: '9½ in', ...ikea('nypon-plant-pot-indoor-outdoor-gray-00395624'), usd: 14.99, at: [262, 12, 8], see: [206, 24] },
      { name: 'Peace lily', what: 'Spathiphyllum, white flowers, beside the snake plant', size: '27½ high, 6 in pot', ...ikea('spathiphyllum-potted-plant-peace-lily-00197902'), usd: 14.99, at: [243, 14, 18], see: [200, 34] },
      { name: 'SOJABÖNA pot', what: 'White, for the peace lily', size: '6 in', ...ikea('sojaboena-plant-pot-white-70533575'), usd: 8.99, at: [243, 14, 4], see: [200, 34] },
      { name: 'ZZ plant', what: 'Zamioculcas, on the counter', size: '17¾ high, 6 in pot', ...ikea('zamioculcas-potted-plant-aroid-palm-10069107'), usd: 12.99, at: [50, 229, 48], see: [88, 186] },
      { name: 'KÖRSBÄRSBJÖRK pot', what: 'Light grey-beige, for the ZZ plant', size: '6 in', ...ikea('koersbaersbjoerk-plant-pot-light-grey-beige-40591736'), usd: 8.99, at: [50, 229, 40], see: [88, 186] },
    ],
  },
  {
    room: 'Bath',
    items: [
      { name: 'LUDDHAGTORN shower curtain', what: 'Light beige', size: '72 × 72 in', ...ikea('luddhagtorn-shower-curtain-light-beige-50649666'), usd: 4.99, at: [262, 267, 50], see: [206, 306] },
      { name: 'NÄLK curtain liner', what: 'Goes behind it', size: '71 × 71 in', ...ikea('naelk-shower-curtain-liner-clear-00626498'), usd: 4.99, at: [262, 267, 50], see: [206, 306] },
      { name: 'RUDSJÖN rings', what: 'For the curtain', size: '', ...ikea('rudsjoen-shower-curtain-rings-stainless-steel-50466015'), usd: 2.99, at: [262, 267, 72], see: [206, 306] },
      { name: 'TOFTBO bath mat', what: 'Grey-white', size: '20 × 31 in', ...ikea('toftbo-bath-mat-gray-white-melange-20610279'), usd: 9.99, at: [243, 280, 1], see: [196, 308] },
    ],
  },
];

export const LIGHTS: Item = {
  name: 'Oasis Ambient, pack of four', what: '1000 to 4000 K, 500 lumen each, dimmed by app. They stand on the floor or a shelf and light the wall', size: '3.9 across, 3.5 high, 6.5 ft cord',
  shop: 'Oasis', url: 'https://heyoasis.com/en/shop/products/ambients-starter-pack', usd: 160, note: 'By the window, beside the TV, on the nightstand and on the kitchen counter.', at: [132, 66, 3], see: [84, 92],
};

const money = (x: number) => '$' + x.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

/** Draws the list into `root`. Tapping a piece shows it in the room; the switch adds or leaves out the Oasis lights. */
export function shoppingList(root: HTMLElement, show: (it: Item) => void, onLights: (on: boolean) => void, on: boolean) {
  root.innerHTML = '';
  const el = (tag: string, cls = '', text = '') => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  };
  const head = el('div', 'l-head'), total = el('b'), left = el('span'), bar = el('div', 'l-bar'), fill = el('i'), tax = el('p', 'l-note');
  bar.append(fill);
  head.append(total, left, bar, tax);
  root.append(head);

  let sum = 0;
  const row = (it: Item) => {
    const n = it.n ?? 1, r = el('div', 'l-item'), open = el('button', 'l-show');
    sum += n * it.usd;
    open.append(el('b', '', it.name + (n > 1 ? ` × ${n}` : '')), el('span', '', it.what));
    if (it.size) open.append(el('span', 'l-size', it.size));
    if (it.note) open.append(el('span', 'l-say', it.note));
    if (it.see) open.onclick = () => show(it); else (open as HTMLButtonElement).disabled = true;
    const buy = el('a', 'l-shop', it.shop) as HTMLAnchorElement;
    Object.assign(buy, { href: it.url, target: '_blank', rel: 'noopener' });
    buy.setAttribute('aria-label', `${it.name} at ${it.shop}`);
    const cost = el('div', 'l-cost');
    const each = n > 1 ? `2 at ${money(it.usd)}` : '';
    cost.append(el('b', '', money(n * it.usd)), ...(each ? [el('span', '', each)] : []), buy, el('span', 'l-run', `so far ${money(sum)}`));
    r.append(open, cost);
    return r;
  };
  for (const { room, items } of ROOMS) root.append(el('h3', '', room), ...items.map(row));
  const furniture = sum;

  const opt = el('label', 'l-opt'), box = Object.assign(el('input') as HTMLInputElement, { type: 'checkbox', checked: on });
  opt.append(el('span', '', 'Oasis lights, optional'), box);
  const lamp = row(LIGHTS);
  root.append(opt, lamp);
  box.onchange = () => onLights(box.checked);

  const foot = el('div', 'l-foot');
  foot.innerHTML = `<h3>Not counted</h3><p>Your TV, MacBook, monitor and its arm, Keychron, three records, and the magnetic knife holder you already have. The strips that hold the records on the wall are about $10.</p>
    <p>Prices are from each shop’s own page on ${CHECKED}. Some are sale prices and can change. Delivery is extra: IKEA’s starts at $19 to $29 and depends on your address.</p>
    <h3>Measurements</h3><p>Rooms follow the floor plan. What it does not give, such as the 9 ft ceiling, the windows and the cabinets, is read from your video and can be off by an inch or two. Measure the bedroom door and the sofa wall before you order.</p>
    <p>The plan draws a sliding door with a balcony in the living room. Your video shows a window there, so the model has the window.</p>`;
  root.append(foot);

  const lights = (now: boolean) => {
    box.checked = now;
    const t = furniture + (now ? LIGHTS.usd : 0);
    total.textContent = money(t);
    const most = money(BUDGET).slice(0, -3), over = Math.round(t - BUDGET);
    left.textContent = `${over > 0 ? `$${over} over ${most}` : `of ${most}`}, ${now ? 'Oasis lights included' : 'without the Oasis lights'}`;
    fill.style.width = Math.min(100, (100 * t) / BUDGET) + '%';
    tax.textContent = `About ${money(t * (1 + TAX)).slice(0, -3)} with Seattle sales tax. Delivery is extra.`;
    lamp.classList.toggle('off', !now);
  };
  lights(on);
  return { lights };
}
