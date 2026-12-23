import { describe, it, expect, beforeEach } from 'vitest';
import { filterMusicians, lastSync, registers } from './musicians';
import { useRealCatalog } from '../test/catalog';
import type { Device, Musician } from './api';

const dev = (over: Partial<Device>): Device => ({
  id: 1,
  serial: 'S',
  model: 'PocketBook Era',
  name: null,
  instruments: [],
  last_seen: null,
  platform: 'pocketbook',
  ...over,
});
const now = new Date('2026-12-20T12:00:00Z');
const ms: Musician[] = [
  { id: 1, name: 'Florian Huber', instruments: ['Horn_1'], devices: [dev({ last_seen: '2026-12-19 12:00:00' })] },
  {
    id: 2,
    name: 'Anna',
    instruments: ['Klarinette_1'],
    devices: [dev({ id: 2, platform: 'android', model: 'SM-X200', last_seen: '2026-11-01 12:00:00' })],
  },
  { id: 3, name: 'Sepp', instruments: [], devices: [] },
];

beforeEach(() => useRealCatalog());

describe('filterMusicians', () => {
  it('searches names, parts and devices, all words must match', () => {
    expect(filterMusicians(ms, { query: 'horn' }).map((m) => m.id)).toEqual([1]);
    expect(filterMusicians(ms, { query: 'klar' }).map((m) => m.id)).toEqual([2]);
    expect(filterMusicians(ms, { query: 'tablet' }).map((m) => m.id)).toEqual([2]);
    expect(filterMusicians(ms, { query: 'florian horn' }).map((m) => m.id)).toEqual([1]);
    expect(filterMusicians(ms, { query: 'florian klar' })).toEqual([]);
  });

  it('filters', () => {
    const ids = (f: Parameters<typeof filterMusicians>[1]) => filterMusicians(ms, f, now).map((m) => m.id);
    expect(ids({ filter: 'ohne-stimme' })).toEqual([3]);
    expect(ids({ filter: 'ohne-geraet' })).toEqual([3]);
    expect(ids({ filter: 'tablet' })).toEqual([2]);
    expect(ids({ filter: 'lange-nicht' })).toEqual([2]);
    expect(ids({ register: 'Horn' })).toEqual([1]);
    expect(ids({})).toEqual([1, 2, 3]);
  });

  it('helpers', () => {
    expect(registers(ms)).toEqual([
      { id: 'Horn', label: 'Horn' },
      { id: 'Klarinette', label: 'Klarinette' },
    ]);
    // Anzeige mit Umlaut, gefiltert wird über die ID
    expect(registers([{ ...ms[0], instruments: ['Floete_1'] }])).toEqual([{ id: 'Floete', label: 'Flöte' }]);
    expect(lastSync(ms[2])).toBeNull();
  });
});
