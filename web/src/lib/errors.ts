import { ApiError } from './api';

export function errorText(e: unknown, fallback = 'Aktion fehlgeschlagen'): string {
  if (e instanceof ApiError && e.status === 0) return 'Server nicht erreichbar';
  return e instanceof Error && e.message ? e.message : fallback;
}

export const isNotFound = (e: unknown) => e instanceof ApiError && e.status === 404;
export const isConflict = (e: unknown) => e instanceof ApiError && e.status === 409;
