import { describe, it, expect } from 'vitest';
import { relativeTime, pageCount, marchCount, parseServerTime, plural, shortSerial } from './format';

const now = new Date('2026-12-16T12:00:00Z');

describe('relativeTime', () => {
  it('handles missing values', () => {
    expect(relativeTime(null, now)).toBe('nie');
    expect(relativeTime('', now)).toBe('nie');
    expect(relativeTime('kaputt', now)).toBe('unbekannt');
  });
  it('treats naive SQLite timestamps as UTC', () => {
    expect(parseServerTime('2026-12-16 11:59:30')?.toISOString()).toBe('2026-12-16T11:59:30.000Z');
    expect(parseServerTime('2026-12-16T11:59:30+01:00')?.toISOString()).toBe('2026-12-16T10:59:30.000Z');
  });
  it('produces German relative phrases', () => {
    expect(relativeTime('2026-12-16 11:59:30', now)).toBe('gerade eben');
    expect(relativeTime('2026-12-16 11:55:00', now)).toBe('vor 5 Minuten');
    expect(relativeTime('2026-12-16 11:00:00', now)).toBe('vor 1 Stunde');
    expect(relativeTime('2026-12-16 09:00:00', now)).toBe('vor 3 Stunden');
    expect(relativeTime('2026-12-15 10:00:00', now)).toBe('gestern');
    expect(relativeTime('2026-12-12 10:00:00', now)).toBe('vor 4 Tagen');
    expect(relativeTime('2026-10-01 10:00:00', now)).toBe('am 01.10.2026');
  });
  it('clock skew into the future counts as now', () => {
    expect(relativeTime('2026-12-16 12:00:20', now)).toBe('gerade eben');
  });
});

describe('counts', () => {
  it('singular and plural', () => {
    expect(pageCount(0)).toBe('0 Seiten');
    expect(pageCount(1)).toBe('1 Seite');
    expect(pageCount(2)).toBe('2 Seiten');
    expect(marchCount(1)).toBe('1 Marsch');
    expect(marchCount(3)).toBe('3 Märsche');
    expect(plural(1, 'Stimme', 'Stimmen')).toBe('1 Stimme');
  });
});

describe('shortSerial', () => {
  it('keeps short serials and shortens long ones', () => {
    expect(shortSerial('ABC123')).toBe('ABC123');
    expect(shortSerial('JZ4E0800667221W000U9')).toBe('JZ4E…00U9');
  });
});
