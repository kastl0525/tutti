// Reine Logik des Bildeditors (ohne DOM-Rendering), damit sie testbar bleibt.
import type { Crop, EditOps, Rotation } from './api';

export interface FullOps {
  rotate: Rotation;
  crop: Crop | null;
  brightness: number;
  contrast: number;
  sharpen: boolean;
  bw: boolean;
  bw_threshold: number;
}

export const defaultOps = (): FullOps => ({
  rotate: 0,
  crop: null,
  brightness: 1,
  contrast: 1,
  sharpen: false,
  bw: false,
  bw_threshold: 128,
});

export function canSave(marchId: number | null, instrument: string | null): boolean {
  return marchId !== null && marchId > 0 && !!instrument;
}

const EPS = 0.002;
const round = (n: number) => Math.round(n * 10000) / 10000;
const clamp01 = (n: number) => Math.min(1, Math.max(0, n));

/** [links, oben, rechts, unten] als Anteile; null bei vollem oder leerem Rahmen. */
export function clampCrop(c: Crop | null): Crop | null {
  if (!c) return null;
  const l = clamp01(Math.min(c[0], c[2]));
  const r = clamp01(Math.max(c[0], c[2]));
  const t = clamp01(Math.min(c[1], c[3]));
  const b = clamp01(Math.max(c[1], c[3]));
  if (r - l < EPS || b - t < EPS) return null;
  if (l < EPS && t < EPS && r > 1 - EPS && b > 1 - EPS) return null;
  return [round(l), round(t), round(r), round(b)];
}

export function toRelativeCrop(
  rect: { x: number; y: number; w: number; h: number },
  w: number,
  h: number,
): Crop | null {
  if (!(w > 0) || !(h > 0)) return null;
  return clampCrop([rect.x / w, rect.y / h, (rect.x + rect.w) / w, (rect.y + rect.h) / h]);
}

export function normalizeRotation(deg: number): Rotation {
  const q = Math.round(deg / 90);
  return ((((q % 4) + 4) % 4) * 90) as Rotation;
}

/** Zuschnitt mit dem Bild drehen (im Uhrzeigersinn, Vielfache von 90°), damit er dieselben Noten trifft. */
export function rotateCrop(c: Crop | null, deg: number): Crop | null {
  if (!c) return null;
  const [l, t, r, b] = c;
  switch (normalizeRotation(deg)) {
    case 90:
      return clampCrop([1 - b, l, 1 - t, r]);
    case 180:
      return clampCrop([1 - r, 1 - b, 1 - l, 1 - t]);
    case 270:
      return clampCrop([t, 1 - r, b, 1 - l]);
    default:
      return c;
  }
}

/** Nur die vom Server erwarteten Schlüssel (unbekannte → 400). */
export function opsForApi(o: FullOps): EditOps {
  return {
    rotate: normalizeRotation(o.rotate),
    crop: clampCrop(o.crop),
    brightness: o.brightness,
    contrast: o.contrast,
    sharpen: !!o.sharpen,
    bw: !!o.bw,
    bw_threshold: Math.round(Math.min(255, Math.max(0, o.bw_threshold))),
  };
}

export function isDefaultOps(o: FullOps): boolean {
  return JSON.stringify(opsForApi(o)) === JSON.stringify(opsForApi(defaultOps()));
}

export interface Debounced<A extends unknown[]> {
  (...args: A): void;
  cancel(): void;
  flush(): void;
}

export function debounce<A extends unknown[]>(fn: (...args: A) => void, ms: number): Debounced<A> {
  let timer: ReturnType<typeof setTimeout> | null = null;
  let last: A | null = null;
  const d = ((...args: A) => {
    last = args;
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => {
      timer = null;
      const a = last!;
      last = null;
      fn(...a);
    }, ms);
  }) as Debounced<A>;
  d.cancel = () => {
    if (timer) clearTimeout(timer);
    timer = null;
    last = null;
  };
  d.flush = () => {
    if (timer && last) {
      clearTimeout(timer);
      timer = null;
      const a = last;
      last = null;
      fn(...a);
    }
  };
  return d;
}

export interface InstrumentSlot {
  instrument: string | null;
  explicit: boolean;
  saved: boolean;
}

/** Instrument für Seite i wählen und an folgende, noch offene Seiten weitergeben. */
export function propagateInstrument<T extends InstrumentSlot>(pages: T[], i: number, instrument: string): T[] {
  return pages.map((p, n) => {
    if (n === i) return { ...p, instrument, explicit: true };
    if (n > i && !p.explicit && !p.saved) return { ...p, instrument };
    return p;
  });
}

export function isTypingTarget(el: EventTarget | null): boolean {
  if (!(el instanceof HTMLElement)) return false;
  return el.isContentEditable || ['INPUT', 'SELECT', 'TEXTAREA'].includes(el.tagName);
}
