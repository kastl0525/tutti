import { describe, it, expect, beforeEach, vi } from 'vitest';
import { get } from 'svelte/store';
import { parse, safeNext, route, navigate, setLeaveGuard } from './router';

const tick = () => new Promise((r) => setTimeout(r, 0));

beforeEach(() => {
  setLeaveGuard(null);
});

describe('parse', () => {
  it('maps all routes', () => {
    expect(parse('#/login?next=%2Fgeraete')).toMatchObject({ name: 'login', query: { next: '/geraete' } });
    expect(parse('#/buecher')).toMatchObject({ name: 'books' });
    expect(parse('#/buecher/12')).toMatchObject({ name: 'book', params: { bookId: 12 } });
    expect(parse('#/maersche/7')).toMatchObject({ name: 'march', params: { marchId: 7 } });
    expect(parse('#/hochladen')).toMatchObject({ name: 'upload' });
    const sid = '3f2504e0-4f89-41d3-9a0c-0305e82c3301';
    expect(parse('#/editor/' + sid)).toMatchObject({ name: 'editor', params: { sid } });
    expect(parse('#/geraete')).toMatchObject({ name: 'musicians' });
    expect(parse('#/musiker')).toMatchObject({ name: 'musicians' });
    expect(parse('#/konzertmappen')).toMatchObject({ name: 'concerts' });
    expect(parse('#/besetzungen')).toMatchObject({ name: 'lineups' });
    expect(parse('#/einstellungen')).toMatchObject({ name: 'settings' });
  });
  it('empty hash goes to books', () => {
    expect(parse('')).toMatchObject({ name: 'home' });
    expect(parse('#/')).toMatchObject({ name: 'home' });
    expect(parse('#/uebersicht')).toMatchObject({ name: 'home' });
  });
  it('rejects malformed ids', () => {
    expect(parse('#/buecher/0').name).toBe('notfound');
    expect(parse('#/buecher/abc').name).toBe('notfound');
    expect(parse('#/maersche/1.5').name).toBe('notfound');
    expect(parse('#/editor/..%2F..').name).toBe('notfound');
    expect(parse('#/gibtsnicht').name).toBe('notfound');
  });
});

describe('safeNext', () => {
  it('accepts internal paths only', () => {
    expect(safeNext('/geraete')).toBe('/geraete');
    expect(safeNext('/uebersicht')).toBe('/uebersicht');
    expect(safeNext('/buecher/3')).toBe('/buecher/3');
    expect(safeNext(null)).toBe('/uebersicht');
    expect(safeNext('')).toBe('/uebersicht');
    expect(safeNext('//evil.example')).toBe('/uebersicht');
    expect(safeNext('https://evil.example')).toBe('/uebersicht');
    expect(safeNext('/\\evil')).toBe('/uebersicht');
    expect(safeNext('/login?next=/x')).toBe('/uebersicht');
    expect(safeNext('javascript:alert(1)')).toBe('/uebersicht');
    expect(safeNext('/gibtsnicht')).toBe('/uebersicht');
  });
});

describe('navigation', () => {
  it('route store follows the hash', async () => {
    navigate('/geraete');
    await tick();
    expect(get(route).name).toBe('musicians');
  });

  it('leave guard can veto navigation', async () => {
    navigate('/hochladen');
    await tick();
    const guard = vi.fn(async () => false);
    setLeaveGuard(guard);
    navigate('/geraete');
    await tick();
    await tick();
    expect(guard).toHaveBeenCalled();
    expect(window.location.hash).toBe('#/hochladen');
    expect(get(route).name).toBe('upload');
  });

  it('leave guard can allow navigation', async () => {
    navigate('/hochladen');
    await tick();
    setLeaveGuard(async () => true);
    navigate('/geraete');
    await tick();
    await tick();
    expect(get(route).name).toBe('musicians');
  });
});
