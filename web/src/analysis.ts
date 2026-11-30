import type { Solution } from './types';

export interface Stats {
  missing: number;
  extra: number;
  wrong: number;
  mse: number;
}

export function buildTarget(sol: Solution): Uint8Array {
  const target = new Uint8Array(sol.n);
  for (const [a, b] of sol.target_runs) {
    for (let i = a; i < b; i++) target[i] = 1;
  }
  return target;
}

export function buildCover(sol: Solution, active: boolean[]): Int16Array {
  const cover = new Int16Array(sol.n);
  sol.craft.forEach((c, k) => {
    if (!active[k]) return;
    for (const [a, b] of c.runs) {
      for (let i = a; i < b; i++) cover[i] += 1;
    }
  });
  return cover;
}

export function computeStats(target: Uint8Array, cover: Int16Array): Stats {
  let missing = 0;
  let extra = 0;
  for (let i = 0; i < target.length; i++) {
    const on = cover[i] > 0;
    if (target[i] === 1 && !on) missing++;
    else if (target[i] === 0 && on) extra++;
  }
  const wrong = missing + extra;
  return { missing, extra, wrong, mse: wrong / target.length };
}

export function computeEffects(
  sol: Solution,
  active: boolean[],
  target: Uint8Array,
  cover: Int16Array,
): number[] {
  return sol.craft.map((c, k) => {
    let d = 0;
    for (const [a, b] of c.runs) {
      for (let i = a; i < b; i++) {
        if (active[k]) {
          if (cover[i] === 1) d += target[i] === 1 ? 1 : -1;
        } else if (cover[i] === 0) {
          d += target[i] === 1 ? -1 : 1;
        }
      }
    }
    return d;
  });
}

export function errorBins(sol: Solution, target: Uint8Array, cover: Int16Array): number[] {
  const bins: number[] = new Array<number>(Math.max(1, Math.ceil(sol.days))).fill(0);
  for (let i = 0; i < sol.n; i++) {
    const on = cover[i] > 0;
    if ((target[i] === 1) !== on) {
      const b = Math.min(bins.length - 1, Math.floor(i * sol.dt));
      bins[b] += 1;
    }
  }
  return bins;
}
