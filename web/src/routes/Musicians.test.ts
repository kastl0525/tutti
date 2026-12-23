import { describe, it, expect, afterEach, beforeEach, vi } from 'vitest';
import { render, screen, cleanup, within, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import Musicians from './Musicians.svelte';
import ConfirmDialog from '../components/ConfirmDialog.svelte';
import { mockApi, json, noContent } from '../test/fetch';
import { expectNoA11yViolations } from '../test/axe';
import { useRealCatalog } from '../test/catalog';

const pb = {
  id: 1,
  serial: 'JZ4E0800667221W000U9',
  model: 'PB700',
  name: null,
  instruments: ['Horn_1'],
  last_seen: '2026-12-16 11:55:00',
  created_at: '2026-12-01 10:00:00',
  musician_id: 5,
  musician_name: 'Florian',
  platform: 'pocketbook',
};
const tablet = {
  id: 2,
  serial: `<img src=x onerror="alert('x')">`,
  model: 'SM-X200',
  name: null,
  instruments: [],
  last_seen: null,
  created_at: '2026-12-16 11:00:00',
  musician_id: null,
  musician_name: null,
  platform: 'android',
};
const florian = { id: 5, name: 'Florian', instruments: ['Horn_1', 'Horn_2'], devices: [pb] };
const anna = { id: 6, name: 'Anna', instruments: [], devices: [] };

beforeEach(() => {
  localStorage.clear();
  useRealCatalog();
  vi.useFakeTimers({ toFake: ['Date'] });
  vi.setSystemTime(new Date('2026-12-16T12:00:00Z'));
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

const base = (over: Record<string, unknown> = {}) => ({
  'GET /api/musicians': [anna, florian],
  'GET /api/devices': [pb, tablet],
  'GET /api/pocketbook': { bundled: true, band_logo: false, devices: [] },
  ...over,
});

describe('Musicians', () => {
  it('zeigt die App-Version und ein fälliges Update', async () => {
    const old = { ...pb, app_version: '2.6.0' };
    mockApi(base({ 'GET /api/musicians': [{ ...florian, devices: [old] }], 'GET /api/devices': [old], 'GET /api/version': { version: '2.7.0', api: 2 } }));
    render(Musicians);
    expect(await screen.findByText(/App 2\.6\.0/)).toBeInTheDocument();
    expect(screen.getByText('Update fällig')).toBeInTheDocument();
  });


  it('shows musicians with parts and devices, and new devices on top', async () => {
    mockApi(base());
    render(Musicians);
    const card = await screen.findByRole('article', { name: 'Florian' });
    expect(within(card).getByText('Horn 1')).toBeInTheDocument();
    expect(within(card).getByText('PocketBook PB700')).toBeInTheDocument();
    expect(card).toHaveTextContent('zuletzt vor 5 Minuten');
    const fresh = screen.getByRole('region', { name: 'Neue Geräte' });
    expect(fresh).toHaveTextContent('Tablet SM-X200');
    expect(document.querySelector('img[src="x"]')).toBeNull();
    expect(screen.getByRole('article', { name: 'Anna' })).toHaveTextContent('Noch keine Stimme');
    expect(document.title).toBe('Musiker — Tutti');
    await expectNoA11yViolations();
  });

  it('assigns a new device to an existing musician', async () => {
    const api = mockApi(base({ 'PATCH /api/devices/2': json({ ...tablet, musician_id: 5 }) }));
    render(Musicians);
    const select = await screen.findByLabelText('Tablet SM-X200 zuordnen');
    await userEvent.selectOptions(select, 'Florian');
    await waitFor(() => expect(api.calls.some((c) => c.method === 'PATCH')).toBe(true));
    expect(api.calls.find((c) => c.method === 'PATCH')?.body).toEqual({ musician_id: 5 });
  });

  it('creates a musician for a new device', async () => {
    const api = mockApi(
      base({
        'POST /api/musicians': json({ id: 9, name: 'Sepp', instruments: [], devices: [] }, 201),
        'PATCH /api/devices/2': json({ ...tablet, musician_id: 9 }),
      }),
    );
    render(Musicians);
    await userEvent.selectOptions(await screen.findByLabelText('Tablet SM-X200 zuordnen'), 'Neuer Musiker …');
    await userEvent.type(screen.getByLabelText('Name des neuen Musikers', { selector: '#new-for-2' }), 'Sepp');
    await userEvent.click(within(screen.getByRole('region', { name: 'Neue Geräte' })).getByRole('button', { name: 'Anlegen' }));
    await waitFor(() => expect(api.calls.some((c) => c.method === 'PATCH')).toBe(true));
    expect(api.calls.find((c) => c.method === 'POST')?.body).toEqual({ name: 'Sepp' });
    expect(api.calls.find((c) => c.method === 'PATCH')?.body).toEqual({ musician_id: 9 });
  });

  it('adding and removing parts sends the complete list for the musician', async () => {
    const api = mockApi(
      base({ 'PUT /api/musicians/5/instruments': (r: { body: unknown }) => json({ ...florian, ...(r.body as object) }) }),
    );
    render(Musicians);
    const card = await screen.findByRole('article', { name: 'Florian' });
    await userEvent.click(within(card).getByRole('button', { name: 'Horn 2 entfernen' }));
    await waitFor(() => expect(api.calls.filter((c) => c.method === 'PUT')).toHaveLength(1));
    expect(api.calls.find((c) => c.method === 'PUT')?.body).toEqual({ instruments: ['Horn_1'] });
  });

  it('unassigns a device', async () => {
    const api = mockApi(base({ 'PATCH /api/devices/1': json({ ...pb, musician_id: null }) }));
    render(Musicians);
    const card = await screen.findByRole('article', { name: 'Florian' });
    await userEvent.click(within(card).getByRole('button', { name: 'PocketBook PB700 von Florian lösen' }));
    await waitFor(() => expect(api.calls.some((c) => c.method === 'PATCH')).toBe(true));
    expect(api.calls.find((c) => c.method === 'PATCH')?.body).toEqual({ musician_id: null });
  });

  it('delete asks first and says what happens to the devices', async () => {
    const api = mockApi(base({ 'DELETE /api/musicians/5': noContent() }));
    render(Musicians);
    render(ConfirmDialog);
    const card = await screen.findByRole('article', { name: 'Florian' });
    await userEvent.click(within(card).getByRole('button', { name: 'Florian löschen' }));
    const dlg = await screen.findByRole('dialog', { name: 'Musiker löschen?' });
    expect(dlg).toHaveTextContent('Das Gerät steht danach wieder unter „Neue Geräte“');
    await userEvent.click(within(dlg).getByRole('button', { name: 'Löschen' }));
    await waitFor(() => expect(api.calls.some((c) => c.method === 'DELETE')).toBe(true));
  });

  it('switches to a list with search and filter, and remembers the view', async () => {
    localStorage.removeItem('tutti.musiker.ansicht');
    mockApi(base());
    render(Musicians);
    await screen.findByRole('article', { name: 'Florian' });
    await userEvent.click(screen.getByRole('button', { name: 'Liste' }));
    expect(screen.getByRole('button', { name: 'Liste' })).toHaveAttribute('aria-pressed', 'true');
    const table = screen.getByRole('table');
    expect(within(table).getByRole('rowheader', { name: 'Florian' })).toBeInTheDocument();
    expect(localStorage.getItem('tutti.musiker.ansicht')).toBe('liste');
    await userEvent.type(screen.getByLabelText('Musiker durchsuchen'), 'horn');
    expect(within(table).queryByRole('rowheader', { name: 'Anna' })).toBeNull();
    expect(screen.getByRole('status')).toHaveTextContent('1 von 2 Musikern');
    await userEvent.clear(screen.getByLabelText('Musiker durchsuchen'));
    await userEvent.selectOptions(screen.getByLabelText('Filter'), 'Ohne Stimme');
    expect(within(table).getByRole('rowheader', { name: 'Anna' })).toBeInTheDocument();
    expect(within(table).queryByRole('rowheader', { name: 'Florian' })).toBeNull();
    await expectNoA11yViolations();
  });

  it('empty page explains musicians and first sync', async () => {
    mockApi(base({ 'GET /api/musicians': [], 'GET /api/devices': [] }));
    render(Musicians);
    const h = await screen.findByRole('heading', { name: 'Noch keine Musiker' });
    expect(h.parentElement).toHaveTextContent(/Synchronisieren/);
  });

  it('closes the part list on a pick, on Escape and on a click elsewhere', async () => {
    mockApi(base({ 'PUT /api/musicians/6/instruments': { ...anna, instruments: ['Horn_3'] } }));
    render(Musicians);
    const card = await screen.findByRole('article', { name: 'Anna' });
    const add = within(card).getByRole('button', { name: /Stimme hinzufügen/ });
    const list = () => screen.queryByRole('dialog', { name: 'Stimme für Anna hinzufügen' });
    await userEvent.click(add);
    expect(list()).toBeInTheDocument();
    await userEvent.click(screen.getByRole('heading', { name: 'Musiker' }));
    expect(list()).not.toBeInTheDocument();
    await userEvent.click(add);
    await userEvent.keyboard('{Escape}');
    expect(list()).not.toBeInTheDocument();
    expect(add).toHaveFocus();
    await userEvent.click(add);
    await userEvent.click(within(list()!).getByRole('button', { name: 'Horn 3' }));
    expect(list()).not.toBeInTheDocument();
  });

  it('closes the name field after renaming', async () => {
    mockApi(base({ 'PATCH /api/musicians/6': { ...anna, name: 'Anna Huber' } }));
    render(Musicians);
    await userEvent.click(await screen.findByRole('button', { name: 'Anna umbenennen' }));
    const field = screen.getByLabelText('Neuer Name für Anna');
    await userEvent.clear(field);
    await userEvent.type(field, 'Anna Huber{Enter}');
    expect(await screen.findByRole('article', { name: 'Anna Huber' })).toBeInTheDocument();
    expect(screen.queryByLabelText(/Neuer Name/)).not.toBeInTheDocument();
  });
});
