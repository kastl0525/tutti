import { describe, it, expect, afterEach } from 'vitest';
import { render, screen, cleanup, within } from '@testing-library/svelte';
import Overview from './Overview.svelte';
import { mockApi } from '../test/fetch';
import { expectNoA11yViolations } from '../test/axe';

afterEach(() => cleanup());

const now = Date.now();
const iso = (daysAgo: number) => new Date(now - daysAgo * 86400000).toISOString().slice(0, 19).replace('T', ' ');
const books = [{ id: 3, name: 'Marschbuch 1', march_count: 2 }];
const marches = [
  { id: 10, book_id: 3, name: 'Arosa', label: '1', position: 1, part_count: 2, page_count: 3 },
  { id: 11, book_id: 3, name: 'Mein Heimatland', label: '', position: 2, part_count: 0, page_count: 0 },
];
const devices = [
  { id: 1, serial: 'PB1', model: 'PB700', name: null, instruments: [], last_seen: null, created_at: iso(0) },
  { id: 2, serial: 'PB2', model: 'PB700', name: 'Horn Florian', instruments: ['Horn_1'], last_seen: iso(20), created_at: iso(30) },
  { id: 3, serial: 'PB3', model: 'PB700', name: 'Trompete Sepp', instruments: ['Trompete_1'], last_seen: iso(1), created_at: iso(30) },
];

describe('Overview', () => {
  it('lists what needs doing, with actions', async () => {
    mockApi({ 'GET /api/books': books, 'GET /api/books/3/marches': marches, 'GET /api/devices': devices });
    render(Overview);
    const todo = await screen.findByRole('region', { name: 'Zu erledigen' });
    const items = await within(todo).findAllByRole('listitem');
    expect(items).toHaveLength(3);
    expect(items[0]).toHaveTextContent('Neues Gerät wartet auf ein Instrument');
    expect(within(items[0]).getByRole('link', { name: 'Instrument zuweisen' })).toHaveAttribute('href', '#/geraete');
    expect(items[1]).toHaveTextContent('Mein Heimatland hat noch keine Noten');
    expect(within(items[1]).getByRole('link', { name: 'Noten hochladen' })).toHaveAttribute('href', '#/hochladen?buch=3&marsch=11');
    expect(items[2]).toHaveTextContent('Horn Florian war seit 20 Tagen nicht mehr da');
    expect(screen.getByRole('link', { name: /Noten hinzufügen/ })).toHaveAttribute('href', '#/hochladen');
    expect(screen.getByRole('link', { name: /Marschbuch 1/ })).toHaveAttribute('href', '#/buecher/3');
    expect(document.title).toBe('Übersicht — Tutti');
    await expectNoA11yViolations();
  });

  it('shows a calm empty state when nothing is open', async () => {
    mockApi({ 'GET /api/books': books, 'GET /api/books/3/marches': [marches[0]], 'GET /api/devices': [devices[2]] });
    render(Overview);
    expect(await screen.findByText('Alles erledigt. Alle Geräte haben Instrumente, alle Märsche haben Noten.')).toBeInTheDocument();
  });
});
