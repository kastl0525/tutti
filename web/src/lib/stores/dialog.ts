import { writable } from 'svelte/store';

export interface DialogRequest {
  title: string;
  text: string;
  confirmLabel: string;
  danger: boolean;
  resolve: (ok: boolean) => void;
}

export const dialog = writable<DialogRequest | null>(null);
let current: DialogRequest | null = null;
dialog.subscribe((d) => (current = d));

export function confirm(
  title: string,
  text: string,
  confirmLabel = 'Löschen',
  opts: { danger?: boolean } = {},
): Promise<boolean> {
  current?.resolve(false);
  return new Promise((resolve) => {
    dialog.set({ title, text, confirmLabel, danger: opts.danger ?? true, resolve });
  });
}

export function closeDialog(ok: boolean): void {
  const d = current;
  dialog.set(null);
  d?.resolve(ok);
}
