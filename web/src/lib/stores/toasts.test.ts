import { describe, it, expect, vi, afterEach } from 'vitest';
import { get } from 'svelte/store';
import { toasts, toast, dismiss } from './toasts';

afterEach(() => {
  vi.useRealTimers();
  toasts.set([]);
});

describe('toasts', () => {
  it('adds and auto-dismisses', () => {
    vi.useFakeTimers();
    toast('Gespeichert');
    toast('Kaputt', 'error');
    expect(get(toasts).map((t) => [t.message, t.kind])).toEqual([
      ['Gespeichert', 'ok'],
      ['Kaputt', 'error'],
    ]);
    vi.advanceTimersByTime(4500);
    expect(get(toasts).map((t) => t.message)).toEqual(['Kaputt']);
    vi.advanceTimersByTime(5000);
    expect(get(toasts)).toEqual([]);
  });
  it('can be dismissed', () => {
    const id = toast('x');
    dismiss(id);
    expect(get(toasts)).toEqual([]);
  });
});
