import { writable } from 'svelte/store';

export type ToastKind = 'ok' | 'error';
export interface Toast {
  id: number;
  message: string;
  kind: ToastKind;
}

export const toasts = writable<Toast[]>([]);
let seq = 0;

export function dismiss(id: number): void {
  toasts.update((l) => l.filter((t) => t.id !== id));
}

export function toast(message: string, kind: ToastKind = 'ok'): number {
  const id = ++seq;
  toasts.update((l) => [...l, { id, message, kind }]);
  setTimeout(() => dismiss(id), kind === 'error' ? 8000 : 4000);
  return id;
}

/** Fehler aus der API (oder sonstwas) als Fehler-Toast melden. */
export function toastError(e: unknown, fallback = 'Aktion fehlgeschlagen'): void {
  const msg = e instanceof Error && e.message ? e.message : fallback;
  toast(msg, 'error');
}
