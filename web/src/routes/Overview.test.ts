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
const dev = { model: 'PB700', name: null, platform: 'pocketbook', created_at: iso(30) };
const devices = [
  { ...dev, id: 1, serial: 'PB1', instruments: [], last_seen: null, musician_id: null, musician_name: null },
  { ...dev, id: 2, serial: 'PB2', instruments: ['Horn_1'], last_seen: iso(20), musician_id: 5, musician_name: 'Florian' },
  { ...dev, id: 3, serial: 'PB3', instruments: ['Trompete_1'], last_seen: iso(1), musician_id: 6, musician_name: 'Sepp' },
];
const musicians = [
  { id: 5, name: 'Florian', instruments: ['Horn_1'], devices: [] },
  { id: 6, name: 'Sepp', instruments: ['Trompete_1'], devices: [] },
  { id: 7, name: 'Anna', instruments: [], devices: [] },
];

describe('Overview', () => {
  it('lists what needs doing, with actions', async () => {
    mockApi({
      'GET /api/books': books,
      'GET /api/books/3/marches': marches,
      'GET /api/devices': devices,
      'GET /api/musicians': musicians,
    });
    render(Overview);
    const todo = await screen.findByRole('region', { name: 'Zu erledigen' });
    const items = await within(todo).findAllByRole('listitem');
    expect(items).toHaveLength(4);
    expect(items[0]).toHaveTextContent('Neues Gerät: PocketBook PB700');
    expect(within(items[0]).getByRole('link', { name: 'Musiker zuordnen' })).toHaveAttribute('href', '#/musiker');
    expect(items[1]).toHaveTextContent('Anna hat noch keine Stimme');
    expect(within(items[1]).getByRole('link', { name: 'Stimme zuweisen' })).toHaveAttribute('href', '#/musiker');
    expect(items[2]).toHaveTextContent('Mein Heimatland hat noch keine Noten');
    expect(within(items[2]).getByRole('link', { name: 'Noten hochladen' })).toHaveAttribute('href', '#/hochladen?buch=3&marsch=11');
    expect(items[3]).toHaveTextContent('PocketBook PB700 von Florian hat seit 20 Tagen nicht synchronisiert');
    expect(screen.getByRole('link', { name: /Noten hinzufügen/ })).toHaveAttribute('href', '#/hochladen');
    expect(screen.getByRole('link', { name: /Marschbuch 1/ })).toHaveAttribute('href', '#/buecher/3');
    expect(document.title).toBe('Übersicht — Tutti');
    await expectNoA11yViolations();
  });

  it('shows a calm empty state when nothing is open', async () => {
    mockApi({
      'GET /api/books': books,
      'GET /api/books/3/marches': [marches[0]],
      'GET /api/devices': [devices[2]],
      'GET /api/musicians': [musicians[1]],
    });
    render(Overview);
    expect(
      await screen.findByText('Alles erledigt.'),
    ).toBeInTheDocument();
  });
});

describe('Overview: Sicherung und App-Versionen', () => {
  it('meldet fehlende Kopie, fehlgeschlagene Kopie und alte Apps', async () => {
    const backup = { last: null, last_size: 0, count: 0, keep: 7, dir: 'C:\\tutti\\backups', copy_dir: null, copy: null };
    const old = [
      { ...devices[1], app_version: '2.6.0', platform: 'android', model: 'SM-X200', last_seen: iso(1) },
      { ...devices[2], app_version: '2.7.0' },
    ];
    mockApi({
      'GET /api/books': [],
      'GET /api/devices': old,
      'GET /api/musicians': musicians.slice(0, 2),
      'GET /api/backup': backup,
      'GET /api/version': { version: '2.7.0', api: 2 },
    });
    render(Overview);
    const todo = await screen.findByRole('region', { name: 'Zu erledigen' });
    const items = await within(todo).findAllByRole('listitem');
    expect(items.map((i) => i.querySelector('.t')?.textContent)).toEqual([
      'Tablet SM-X200 von Florian hat noch App 2.6.0',
      'Backups liegen nur auf diesem PC',
    ]);
    expect(within(items[1]).getByRole('link', { name: 'Zweiten Ort einstellen' })).toHaveAttribute('href', '#/einstellungen');
  });

  it('fehlgeschlagene Kopie steht oben', async () => {
    const backup = {
      last: null, last_size: 0, count: 1, keep: 7, dir: 'x', copy_dir: 'E:\\T',
      copy: { at: '2026-12-21T03:00:00', ok: false, error: 'nicht erreichbar' },
    };
    mockApi({
      'GET /api/books': [],
      'GET /api/devices': [],
      'GET /api/musicians': [],
      'GET /api/backup': backup,
      'GET /api/version': { version: '2.7.0', api: 2 },
    });
    render(Overview);
    const items = await within(await screen.findByRole('region', { name: 'Zu erledigen' })).findAllByRole('listitem');
    expect(items[0]).toHaveTextContent('Backup-Kopie fehlgeschlagen');
  });

  it('puts a failed backup first', async () => {
    mockApi({
      'GET /api/books': [],
      'GET /api/devices': devices.slice(0, 1),
      'GET /api/musicians': [],
      'GET /api/backup': { copy_dir: 'E:\\Tutti', copy: null, failed: { at: '2026-12-22T00:05:00', error: 'Datenträger voll' } },
    });
    render(Overview);
    const todo = await screen.findByRole('region', { name: 'Zu erledigen' });
    const items = await within(todo).findAllByRole('listitem');
    expect(items[0]).toHaveTextContent('Backup fehlgeschlagen');
    expect(items[0]).toHaveTextContent('Datenträger voll');
  });
});
