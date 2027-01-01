// The numbers the bake writes beside the model. Everything here is in inches (u across, v from the windows to the entry).
export const IN = 0.0254;

export type Rect = { u0: number; u1: number; v0: number; v1: number };
type Box6 = [number, number, number, number, number, number];

export interface Plan {
  ceiling: number;
  walls: Box6[];
  openings: Record<string, Box6>;
  passable: string[];
  rooms: Record<string, [number, number, number, number]>;
  fixtures: Record<string, number[]>;   // x0, x1, y0, y1, top[, base]
  lights: [number, number, number, number, string][];
  sunDir: [number, number, number];
  title?: string;
  subtitle?: string;
  model?: string;
  lightmaps?: Record<string, number>;
  full?: Record<string, number>;   // the light a lightmap's brightest value stands for (scripts/pack_lightmaps.py)
  materials?: Record<string, { key: string; rgb: [number, number, number]; plank: string }>;
  mirrors?: [number, number, number, number, number, number][];
  windows?: string[];
  bounds?: { u0: number; u1: number; v0: number; v1: number };
  start?: [number, number, number?];
  tune?: Record<string, number>;
  moves?: number[][];   // per part that opens: hinge x, y, z (metres, y up), turn (radians), slide x, y, z, how far open it starts
  oasis?: { lumens: number; lux: number; kits: string[]; mean?: number[]; lamps: [number, number, number, number, string][] };
  // the rolling television: its number among the moving parts, its way from room to room as [x, y, degrees], the screen's
  // [width, back, face] and the stand's base, and the doors that have to stand open and shut for it
  tv?: { move: number; path: number[][]; size: number[]; base: number[]; doors: { open: number; shut: number } };
}

export let plan: Plan;
export type Span = Rect & { z0: number; z1: number };
export let wallRects: Span[] = [];
export let passRects: Span[] = [];
export let fixtureRects: (Rect & { name: string; h: number; base: number })[] = [];

const rect = (b: number[]): Rect => ({ u0: b[0], u1: b[1], v0: b[2], v1: b[3] });

export async function loadPlan(base: string) {
  plan = await (await fetch(base + 'plan.json')).json();
  const span = (b: number[]): Span => ({ ...rect(b), z0: b[4] ?? -1e9, z1: b[5] ?? 1e9 });
  wallRects = plan.walls.map(span);
  passRects = plan.passable.map((n) => span(plan.openings[n]));
  fixtureRects = Object.entries(plan.fixtures).map(([name, f]) => ({ ...rect(f), name, h: f[4], base: f[5] ?? 0 }));
}

/** Can a person (circle of radius r) stand at u,v? */
export function walkable(u: number, v: number, r = 8): boolean {
  for (const w of wallRects) {
    if (w.z0 < 70 && u > w.u0 - r && u < w.u1 + r && v > w.v0 - r && v < w.v1 + r) {
      // inside a wall's inflated footprint: only fine if we are in a doorway
      const inDoor = passRects.some((p) => {
        const alongV = p.u1 - p.u0 < p.v1 - p.v0;
        return alongV
          ? v > p.v0 + r * 0.6 && v < p.v1 - r * 0.6 && u > p.u0 - r - 1 && u < p.u1 + r + 1
          : u > p.u0 + r * 0.6 && u < p.u1 - r * 0.6 && v > p.v0 - r - 1 && v < p.v1 + r + 1;
      });
      if (!inDoor) return false;
    }
  }
  // a person sidles past furniture closer than past a wall
  const fr = r / 2;
  for (const f of fixtureRects) if (f.base < 70 && u > f.u0 - fr && u < f.u1 + fr && v > f.v0 - fr && v < f.v1 + fr) return false;
  return roomAt(u, v) !== null || passRects.some((p) => u >= p.u0 && u <= p.u1 && v >= p.v0 && v <= p.v1);
}

/** The way on foot from one point to another, as the corners to walk by, or null if there is none. */
export function route(u0: number, v0: number, u1: number, v1: number): [number, number][] | null {
  const S = 3, key = (i: number, j: number) => i * 1000 + j, ok = new Map<number, boolean>();
  const free = (i: number, j: number) => {
    const k = key(i, j);
    if (!ok.has(k)) ok.set(k, walkable(i * S, j * S));
    return ok.get(k)!;
  };
  const near = (u: number, v: number): [number, number] | null => {
    const i0 = Math.round(u / S), j0 = Math.round(v / S);
    for (let r = 0; r < 14; r++) {
      let best: [number, number] | null = null, d = 1e9;
      for (let i = i0 - r; i <= i0 + r; i++) for (let j = j0 - r; j <= j0 + r; j++) {
        const e = Math.hypot(i * S - u, j * S - v);
        if (i >= 0 && j >= 0 && Math.max(Math.abs(i - i0), Math.abs(j - j0)) === r && e < d && free(i, j)) { best = [i, j]; d = e; }
      }
      if (best) return best;
    }
    return null;
  };
  const a = near(u0, v0), b = near(u1, v1);
  if (!a || !b) return null;
  const from = new Map<number, number>([[key(...a), -1]]);
  let ring = [a];
  while (ring.length && !from.has(key(...b))) {   // breadth first, straight steps before diagonal ones
    const next: [number, number][] = [];
    for (const [i, j] of ring) for (const [x, y] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]) {
      const n: [number, number] = [i + x, j + y];
      if (n[0] < 0 || n[1] < 0 || from.has(key(...n)) || !free(...n)) continue;
      from.set(key(...n), key(i, j));
      next.push(n);
    }
    ring = next;
  }
  if (!from.has(key(...b))) return null;
  const all: [number, number][] = [];
  for (let k = key(...b); k !== -1; k = from.get(k)!) all.unshift([Math.floor(k / 1000) * S, (k % 1000) * S]);
  const clear = (p: [number, number], q: [number, number]) => {
    const n = Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / 2);
    for (let i = 1; i < n; i++) if (!walkable(p[0] + ((q[0] - p[0]) * i) / n, p[1] + ((q[1] - p[1]) * i) / n)) return false;
    return true;
  };
  const out: [number, number][] = [];
  for (let i = 0; i < all.length - 1;) {   // cut the corners that can be cut
    let j = all.length - 1;
    while (j > i + 1 && !clear(all[i], all[j])) j--;
    out.push(all[j]);
    i = j;
  }
  return out.length ? out : [all[0]];
}

export function roomAt(u: number, v: number): string | null {
  for (const [name, r] of Object.entries(plan.rooms)) if (u >= r[0] && u <= r[1] && v >= r[2] && v <= r[3]) return name;
  return null;
}

export function fmt(inches: number): string {
  const t = Math.round(Math.abs(inches));
  const ft = Math.floor(t / 12);
  return (inches < 0 ? '-' : '') + (ft ? `${ft}' ${t % 12}"` : `${t}"`);
}
