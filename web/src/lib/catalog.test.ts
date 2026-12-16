import { describe, it, expect, vi, beforeEach } from 'vitest';
import raw from '../../../shared/instruments.json';
import * as catalog from './catalog';

beforeEach(() => {
  catalog.resetCatalog();
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(JSON.stringify(raw), { headers: { 'Content-Type': 'application/json' } })),
  );
});

describe('catalog', () => {
  it('loads /api/catalog only once', async () => {
    await Promise.all([catalog.loadCatalog(), catalog.loadCatalog()]);
    await catalog.loadCatalog();
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(vi.mocked(fetch).mock.calls[0][0]).toBe('/api/catalog');
  });

  it('exposes 30 instruments in catalog order', async () => {
    await catalog.loadCatalog();
    const ids = catalog.instruments().map((i) => i.id);
    expect(ids).toHaveLength(30);
    expect(ids[0]).toBe('Klarinette_Es');
    expect(ids.at(-1)).toBe('Schlagwerk_Becken');
  });

  it('groups contain every id exactly once', async () => {
    await catalog.loadCatalog();
    const grouped = catalog.groups().flatMap((g) => g.instruments.map((i) => i.id));
    expect(grouped.slice().sort()).toEqual(catalog.instruments().map((i) => i.id).sort());
    expect(new Set(grouped).size).toBe(grouped.length);
    expect(catalog.groups().map((g) => g.label)).toEqual(['Holzbläser', 'Blechbläser', 'Schlagwerk']);
  });

  it('label and color', async () => {
    await catalog.loadCatalog();
    expect(catalog.label('Horn_1')).toBe('Horn 1');
    expect(catalog.label('Fluegelhorn_2')).toBe('Flügelhorn 2');
    expect(catalog.label('Floete_Pikolo')).toBe('Flöte Pikolo');
    expect(catalog.label('Schlagwerk_Grosse_Trommel')).toBe('Schlagwerk Große Trommel');
    expect(catalog.shortLabel('Klarinette_1')).toBe('Klar. 1');
    expect(catalog.color('Horn_1')).toBe('#5f8a7a');
    expect(catalog.color('Fagott_1')).toBe('#6a73a8');
  });

  it('unknown ids degrade gracefully', async () => {
    await catalog.loadCatalog();
    expect(catalog.label('Alphorn_1')).toBe('Alphorn 1');
    expect(catalog.color('Alphorn_1')).toMatch(/^#[0-9a-f]{6}$/);
    expect(catalog.has('Alphorn_1')).toBe(false);
    expect(catalog.has('Horn_1')).toBe(true);
  });

  it('sortByCatalog orders ids like the catalog', async () => {
    await catalog.loadCatalog();
    expect(catalog.sortByCatalog(['Schlagwerk_Becken', 'Horn_1', 'Klarinette_Es'])).toEqual([
      'Klarinette_Es',
      'Horn_1',
      'Schlagwerk_Becken',
    ]);
  });

  it('a failed load can be retried', async () => {
    vi.mocked(fetch).mockRejectedValueOnce(new TypeError('offline'));
    await expect(catalog.loadCatalog()).rejects.toBeTruthy();
    await expect(catalog.loadCatalog()).resolves.toBeTruthy();
  });
});
