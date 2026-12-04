import type { Stats } from '../content/types';

/** A vehicle's suspension as the physics uses it. */
export interface Springs {
  /** How far the body can move before it hits the stops, in metres. */
  travel: number;
  /** Damping: low values bounce on, high values settle at once. */
  zeta: number;
  /** How quickly the springs answer; lighter vehicles are livelier. */
  omega: number;
}

const clamp = (v: number, lo: number, hi: number) => (v < lo ? lo : v > hi ? hi : v);

/**
 * Reads a suspension out of the stats. Packs describe landing and whoop ability as plain numbers;
 * here they become travel and damping, so every part that improves them improves the real thing.
 */
export function springsOf(st: Stats): Springs {
  return {
    travel: clamp(0.22 + (st.land - 0.78) * 1.4, 0.15, 0.6),
    zeta: clamp(0.25 + (st.whoop - 0.955) * 11, 0.2, 0.8),
    omega: 10 / Math.sqrt(clamp(st.mass, 0.4, 2)),
  };
}

/** The body riding on its springs: `sx` is its height off the ride height (negative is squashed), `sv` its speed. */
export interface Sprung { sx: number; sv: number }

/**
 * Moves the body one step. `rest` is where the springs are trying to hold it. Returns how hard it hit the
 * bump stops this step (0 when it did not), in metres a second.
 */
export function stepSprings(b: Sprung, k: Springs, rest: number, dt: number): number {
  b.sv += (-k.omega * k.omega * (b.sx - rest) - 2 * k.zeta * k.omega * b.sv) * dt;
  b.sx += b.sv * dt;
  if (b.sx < -k.travel) {
    const hit = -b.sv;
    b.sx = -k.travel;
    b.sv = hit > 0 ? hit * 0.25 : 0;
    return Math.max(0, hit);
  }
  if (b.sx > k.travel * 0.8) {
    b.sx = k.travel * 0.8;
    b.sv = Math.min(0, b.sv);
  }
  return 0;
}

/** How much of a rough surface the suspension soaks up, 0 (none) to 1 (all of it). */
export function absorb(k: Springs): number {
  return clamp((k.travel - 0.15) / 0.35, 0, 1) * 0.6 + clamp((k.zeta - 0.2) / 0.5, 0, 1) * 0.4;
}

/** Grip from how hard the tyres are pressed down: more while the body is squashed, less while it floats up. */
export function loadGrip(b: Sprung, k: Springs): number {
  return clamp(1 - (b.sx / k.travel) * 0.35, 0.6, 1.25);
}
