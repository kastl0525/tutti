import { describe, it, expect } from 'vitest';
import { autoNumber, sortingEnabled, filterMarches, bookColor, moveId } from './marches';
import type { March } from './api';

const m = (id: number, name: string, label = ''): March => ({
  id, name, label, position: id, part_count: 0, page_count: 0,
});

describe('marches helpers', () => {
  it('autoNumber numbers in displayed order', () => {
    const r = autoNumber([m(7, 'B'), m(3, 'A'), m(9, 'C')]);
    expect([...r.entries()]).toEqual([[7, '1'], [3, '2'], [9, '3']]);
  });
  it('sorting only without search', () => {
    expect(sortingEnabled('')).toBe(true);
    expect(sortingEnabled('   ')).toBe(true);
    expect(sortingEnabled('gruß')).toBe(false);
  });
  it('filter matches name and label, case- and accent-insensitive for umlauts', () => {
    const list = [m(1, 'Gruß aus Seeham', '12'), m(2, "Kaiser's Marsch", '3a'), m(3, 'Arosa')];
    expect(filterMarches(list, 'GRUSS').map((x) => x.id)).toEqual([1]);
    expect(filterMarches(list, 'kaiser').map((x) => x.id)).toEqual([2]);
    expect(filterMarches(list, '3a').map((x) => x.id)).toEqual([2]);
    expect(filterMarches(list, '').map((x) => x.id)).toEqual([1, 2, 3]);
  });
  it('moveId moves within bounds', () => {
    expect(moveId([1, 2, 3], 1, 1)).toEqual([2, 1, 3]);
    expect(moveId([1, 2, 3], 3, 1)).toEqual([1, 2, 3]);
    expect(moveId([1, 2, 3], 1, -1)).toEqual([1, 2, 3]);
    expect(moveId([1, 2, 3], 3, -2)).toEqual([3, 1, 2]);
  });
  it('bookColor is stable per id', () => {
    expect(bookColor(1)).toEqual(bookColor(8));
    expect(bookColor(1)).not.toEqual(bookColor(2));
    expect(bookColor(3)).toHaveProperty('spine');
  });
});
