// Suche und Filter der Musiker-Liste (reine Funktionen, getestet in musicians.test.ts).
import type { Musician } from './api';
import { get, label, registerLabel, shortLabel } from './catalog';
import { deviceLabel } from './devices';
import { parseServerTime } from './format';

export type MusicianFilter = 'alle' | 'ohne-stimme' | 'ohne-geraet' | 'tablet' | 'lange-nicht';
export type MusicianView = 'kacheln' | 'liste';

export const FILTERS: { id: MusicianFilter; label: string }[] = [
  { id: 'alle', label: 'Alle Musiker' },
  { id: 'ohne-stimme', label: 'Ohne Stimme' },
  { id: 'ohne-geraet', label: 'Ohne Gerät' },
  { id: 'tablet', label: 'Mit Tablet' },
  { id: 'lange-nicht', label: 'Lange nicht synchronisiert' },
];

export const STALE_DAYS = 14;

/** Jüngster Sync über alle Geräte des Musikers. */
export function lastSync(m: Musician): Date | null {
  let best: Date | null = null;
  for (const d of m.devices) {
    const t = parseServerTime(d.last_seen);
    if (t && (!best || t > best)) best = t;
  }
  return best;
}

/** Register der Stimmen aller Musiker (z. B. „Flöte“, ID „Floete“), für den Register-Filter. */
export function registers(ms: Musician[]): { id: string; label: string }[] {
  const out = new Map<string, string>();
  for (const m of ms)
    for (const id of m.instruments) {
      const i = get(id);
      out.set(i?.register ?? id, i ? registerLabel(i) : label(id));
    }
  return [...out].map(([id, name]) => ({ id, label: name })).sort((a, b) => a.label.localeCompare(b.label, 'de'));
}

function haystack(m: Musician): string {
  return [m.name, ...m.instruments.flatMap((id) => [label(id), shortLabel(id)]), ...m.devices.map(deviceLabel)]
    .join(' ')
    .toLocaleLowerCase('de');
}

export function filterMusicians(
  ms: Musician[],
  opts: { query?: string; filter?: MusicianFilter; register?: string },
  now: Date = new Date(),
): Musician[] {
  const words = (opts.query ?? '').toLocaleLowerCase('de').split(/\s+/).filter(Boolean);
  return ms.filter((m) => {
    if (words.length) {
      const h = haystack(m);
      if (!words.every((w) => h.includes(w))) return false;
    }
    if (opts.register && !m.instruments.some((id) => (get(id)?.register ?? id) === opts.register)) return false;
    switch (opts.filter ?? 'alle') {
      case 'ohne-stimme':
        return m.instruments.length === 0;
      case 'ohne-geraet':
        return m.devices.length === 0;
      case 'tablet':
        return m.devices.some((d) => d.platform === 'android');
      case 'lange-nicht': {
        if (m.devices.length === 0) return false;
        const t = lastSync(m);
        return !t || now.getTime() - t.getTime() >= STALE_DAYS * 86400000;
      }
      default:
        return true;
    }
  });
}
