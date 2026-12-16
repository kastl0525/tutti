import type { March } from './api';

/** Anzeigenummern "1", "2", … in angezeigter Reihenfolge. */
export function autoNumber(marches: March[]): Map<number, string> {
  return new Map(marches.map((m, i) => [m.id, String(i + 1)]));
}

/** Ziehen/Verschieben nur ohne aktive Suche – sonst wäre die Reihenfolge unvollständig. */
export function sortingEnabled(query: string): boolean {
  return query.trim() === '';
}

function fold(s: string): string {
  return s
    .toLocaleLowerCase('de')
    .replace(/ß/g, 'ss')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '');
}

export function filterMarches(marches: March[], query: string): March[] {
  const q = fold(query.trim());
  if (!q) return marches;
  return marches.filter((m) => fold(m.name).includes(q) || fold(m.label).includes(q));
}

/** Verschiebt id um delta Plätze; außerhalb der Grenzen unverändert. */
export function moveId(ids: number[], id: number, delta: number): number[] {
  const from = ids.indexOf(id);
  const to = from + delta;
  if (from < 0 || to < 0 || to >= ids.length) return ids.slice();
  const out = ids.slice();
  out.splice(from, 1);
  out.splice(to, 0, id);
  return out;
}

// Buchrücken-Farben aus v1 (Text #fbf4e8 darauf ≥ 5.6:1).
export const BOOK_COLORS = [
  { cover: '#6b5a44', spine: '#50412e' },
  { cover: '#5a6450', spine: '#404a38' },
  { cover: '#4e5560', spine: '#383e48' },
  { cover: '#6a5450', spine: '#4e3c38' },
  { cover: '#5c5848', spine: '#444032' },
  { cover: '#574e58', spine: '#3f3840' },
  { cover: '#4a5e6a', spine: '#344450' },
] as const;

export function bookColor(bookId: number): { cover: string; spine: string } {
  return BOOK_COLORS[(bookId - 1) % BOOK_COLORS.length];
}
