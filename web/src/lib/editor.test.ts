import { describe, it, expect, vi } from 'vitest';
import {
  canSave,
  toRelativeCrop,
  normalizeRotation,
  debounce,
  defaultOps,
  opsForApi,
  clampCrop,
  isTypingTarget,
  propagateInstrument,
  rotateCrop,
} from './editor';

describe('canSave', () => {
  it('needs march and instrument', () => {
    expect(canSave(null, null)).toBe(false);
    expect(canSave(3, null)).toBe(false);
    expect(canSave(null, 'Horn_1')).toBe(false);
    expect(canSave(3, 'Horn_1')).toBe(true);
  });
});

describe('toRelativeCrop', () => {
  it('converts pixels to fractions', () => {
    expect(toRelativeCrop({ x: 0, y: 0, w: 50, h: 100 }, 100, 100)).toEqual([0, 0, 0.5, 1]);
    expect(toRelativeCrop({ x: 10, y: 20, w: 30, h: 40 }, 200, 100)).toEqual([0.05, 0.2, 0.2, 0.6]);
  });
  it('normalizes negative drags and clamps', () => {
    expect(toRelativeCrop({ x: 60, y: 80, w: -40, h: -60 }, 100, 100)).toEqual([0.2, 0.2, 0.6, 0.8]);
    expect(toRelativeCrop({ x: -10, y: -10, w: 70, h: 70 }, 100, 100)).toEqual([0, 0, 0.6, 0.6]);
  });
  it('full image and empty rects are null', () => {
    expect(toRelativeCrop({ x: 0, y: 0, w: 100, h: 100 }, 100, 100)).toBeNull();
    expect(toRelativeCrop({ x: -5, y: -5, w: 120, h: 120 }, 100, 100)).toBeNull();
    expect(toRelativeCrop({ x: 10, y: 10, w: 0, h: 50 }, 100, 100)).toBeNull();
    expect(toRelativeCrop({ x: 10, y: 10, w: 20, h: 20 }, 0, 0)).toBeNull();
  });
});

describe('clampCrop', () => {
  it('keeps order and bounds, null for full', () => {
    expect(clampCrop([0.5, 0.5, 0.2, 0.9])).toEqual([0.2, 0.5, 0.5, 0.9]);
    expect(clampCrop([-0.1, 0, 1.2, 1])).toBeNull();
    expect(clampCrop([0.3, 0.3, 0.3, 0.6])).toBeNull();
  });
});

describe('normalizeRotation', () => {
  it('maps to 0/90/180/270', () => {
    expect(normalizeRotation(0)).toBe(0);
    expect(normalizeRotation(90)).toBe(90);
    expect(normalizeRotation(-90)).toBe(270);
    expect(normalizeRotation(450)).toBe(90);
    expect(normalizeRotation(360)).toBe(0);
    expect(normalizeRotation(-540)).toBe(180);
    expect(normalizeRotation(100)).toBe(90);
  });
});

describe('opsForApi', () => {
  it('sends only known keys with valid types', () => {
    const o = { ...defaultOps(), rotate: 90 as const, brightness: 1.2, bw: true, bw_threshold: 140.6 };
    expect(opsForApi(o)).toEqual({
      rotate: 90,
      crop: null,
      brightness: 1.2,
      contrast: 1,
      sharpen: false,
      bw: true,
      bw_threshold: 141,
    });
  });
});

describe('debounce', () => {
  it('calls at most once per window with the last args', () => {
    vi.useFakeTimers();
    const fn = vi.fn();
    const d = debounce(fn, 300);
    d(1);
    d(2);
    vi.advanceTimersByTime(299);
    d(3);
    vi.advanceTimersByTime(299);
    expect(fn).not.toHaveBeenCalled();
    vi.advanceTimersByTime(1);
    expect(fn).toHaveBeenCalledTimes(1);
    expect(fn).toHaveBeenCalledWith(3);
    d(4);
    d.cancel();
    vi.advanceTimersByTime(500);
    expect(fn).toHaveBeenCalledTimes(1);
    vi.useRealTimers();
  });
});

describe('propagateInstrument', () => {
  it('sets the page and following pages that were not chosen explicitly or saved', () => {
    const pages = [
      { instrument: null, explicit: false, saved: false },
      { instrument: null, explicit: false, saved: false },
      { instrument: 'Bass_1', explicit: true, saved: false },
      { instrument: null, explicit: false, saved: true },
      { instrument: null, explicit: false, saved: false },
    ];
    const out = propagateInstrument(pages, 1, 'Horn_1');
    expect(out.map((p) => p.instrument)).toEqual([null, 'Horn_1', 'Bass_1', null, 'Horn_1']);
    expect(out[1].explicit).toBe(true);
    expect(out[4].explicit).toBe(false);
  });
});

describe('isTypingTarget', () => {
  it('detects form fields', () => {
    for (const html of ['<input type="text">', '<input type="range">', '<select></select>', '<textarea></textarea>']) {
      const d = document.createElement('div');
      d.innerHTML = html;
      expect(isTypingTarget(d.firstElementChild)).toBe(true);
    }
    expect(isTypingTarget(document.createElement('button'))).toBe(false);
    expect(isTypingTarget(null)).toBe(false);
  });
});

describe('rotateCrop', () => {
  it('dreht den Rahmen mit dem Bild', () => {
    const c: [number, number, number, number] = [0.1, 0.2, 0.4, 0.9];
    const close = (a: number[] | null, b: number[]) => a!.forEach((v, i) => expect(v).toBeCloseTo(b[i], 4));
    close(rotateCrop(c, 90), [0.1, 0.1, 0.8, 0.4]);
    close(rotateCrop(c, 180), [0.6, 0.1, 0.9, 0.8]);
    close(rotateCrop(c, -90), [0.2, 0.6, 0.9, 0.9]);
    close(rotateCrop(rotateCrop(c, 90), -90), c);
    expect(rotateCrop(null, 90)).toBeNull();
  });
});
