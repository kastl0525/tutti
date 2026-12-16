// Formatierung für die deutsche Oberfläche.

/** Server-Zeitstempel parsen; SQLite liefert "YYYY-MM-DD HH:MM:SS" ohne Zone = UTC. */
export function parseServerTime(s: string | null | undefined): Date | null {
  if (!s) return null;
  let iso = s.trim().replace(' ', 'T');
  if (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?$/.test(iso)) iso += 'Z';
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? null : d;
}

const rtf = new Intl.RelativeTimeFormat('de', { numeric: 'auto' });
const dateFmt = new Intl.DateTimeFormat('de-DE', { day: '2-digit', month: '2-digit', year: 'numeric' });

export function relativeTime(iso: string | null | undefined, now: Date = new Date()): string {
  if (!iso) return 'nie';
  const d = parseServerTime(iso);
  if (!d) return 'unbekannt';
  const sec = Math.max(0, Math.round((now.getTime() - d.getTime()) / 1000));
  if (sec < 60) return 'gerade eben';
  const min = Math.floor(sec / 60);
  if (min < 60) return rtf.format(-min, 'minute');
  const h = Math.floor(min / 60);
  if (h < 24) return rtf.format(-h, 'hour');
  const days = Math.floor(h / 24);
  if (days < 30) return rtf.format(-days, 'day');
  return 'am ' + dateFmt.format(d);
}

export function plural(n: number, one: string, many: string): string {
  return `${n} ${n === 1 ? one : many}`;
}

export const pageCount = (n: number) => plural(n, 'Seite', 'Seiten');
export const marchCount = (n: number) => plural(n, 'Marsch', 'Märsche');

/** Lange Seriennummern kürzen (vollständig im title-Attribut zeigen). */
export function shortSerial(s: string): string {
  return s.length > 12 ? `${s.slice(0, 4)}…${s.slice(-4)}` : s;
}
