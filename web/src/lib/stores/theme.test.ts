import { describe, it, expect, beforeEach, vi } from 'vitest';
import { get } from 'svelte/store';
import { theme, initTheme, setTheme, toggleTheme } from './theme';

beforeEach(() => {
  localStorage.clear();
  delete document.documentElement.dataset.theme;
});

describe('theme', () => {
  it('defaults to light and applies data-theme', () => {
    initTheme();
    expect(get(theme)).toBe('light');
    expect(document.documentElement.dataset.theme).toBe('light');
  });
  it('persists and restores', () => {
    initTheme();
    setTheme('dark');
    expect(localStorage.getItem('tutti.theme')).toBe('dark');
    setTheme('light');
    localStorage.setItem('tutti.theme', 'dark');
    initTheme();
    expect(get(theme)).toBe('dark');
    expect(document.documentElement.dataset.theme).toBe('dark');
  });
  it('toggles', () => {
    initTheme();
    toggleTheme();
    expect(get(theme)).toBe('dark');
    toggleTheme();
    expect(get(theme)).toBe('light');
  });
  it('survives a broken localStorage', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('SecurityError');
    });
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('QuotaExceeded');
    });
    expect(() => initTheme()).not.toThrow();
    expect(() => setTheme('dark')).not.toThrow();
    expect(get(theme)).toBe('dark');
  });
});
