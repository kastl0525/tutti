import { writable, get } from 'svelte/store';

export type Theme = 'light' | 'dark';
const KEY = 'tutti.theme';

export const theme = writable<Theme>('light');

function apply(t: Theme): void {
  theme.set(t);
  if (typeof document !== 'undefined') document.documentElement.dataset.theme = t;
}

function stored(): Theme | null {
  try {
    const v = localStorage.getItem(KEY);
    return v === 'dark' || v === 'light' ? v : null;
  } catch {
    return null;
  }
}

function system(): Theme {
  try {
    return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  } catch {
    return 'light';
  }
}

export function initTheme(): void {
  apply(stored() ?? system());
}

export function setTheme(t: Theme): void {
  apply(t);
  try {
    localStorage.setItem(KEY, t);
  } catch {
    // privater Modus o. Ä. – Wahl gilt dann nur für diese Sitzung
  }
}

export function toggleTheme(): void {
  setTheme(get(theme) === 'dark' ? 'light' : 'dark');
}
