import { describe, it, expect, afterEach, beforeEach, vi } from 'vitest';
import { render, screen, cleanup, within, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import Devices from './Devices.svelte';
import ConfirmDialog from '../components/ConfirmDialog.svelte';
import { mockApi, json, noContent } from '../test/fetch';
import { expectNoA11yViolations } from '../test/axe';
import { useRealCatalog } from '../test/catalog';

const named = {
  id: 1,
  serial: 'JZ4E0800667221W000U9',
  model: 'PocketBook Era',
  name: 'Horn Florian',
  instruments: ['Horn_1', 'Horn_2'],
  last_seen: '2026-12-16 11:55:00',
  created_at: '2026-12-01 10:00:00',
};
const fresh = {
  id: 2,
  serial: `<img src=x onerror="alert('x')">`,
  model: 'PocketBook Era',
  name: null,
  instruments: [],
  last_seen: null,
  created_at: '2026-12-16 11:00:00',
};

beforeEach(() => {
  useRealCatalog();
  vi.useFakeTimers({ toFake: ['Date'] });
  vi.setSystemTime(new Date('2026-12-16T12:00:00Z'));
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

const card = (name: RegExp | string) => screen.getByRole('article', { name });

describe('Devices', () => {
  it('cards show name, last seen and instrument chips in catalog colors', async () => {
    mockApi({ 'GET /api/devices': [named, fresh] });
    render(Devices);
    const c = await screen.findByRole('article', { name: 'Horn Florian' });
    expect(c).toHaveTextContent('vor 5 Minuten');
    const chip = within(c).getByText('Horn 1').closest('.chip') as HTMLElement;
    expect(chip.querySelector('.dot')).toHaveStyle({ background: '#5f8a7a' });
    expect(within(c).getByTitle('JZ4E0800667221W000U9')).toHaveTextContent('JZ4E…00U9');
    expect(document.title).toBe('Geräte — Tutti');
    await expectNoA11yViolations();
  });

  it('unnamed device shows model + short serial, serial is plain text, waits for assignment', async () => {
    mockApi({ 'GET /api/devices': [named, fresh] });
    render(Devices);
    const c = await screen.findByRole('article', { name: /PocketBook Era/ });
    expect(document.querySelector('img[src="x"]')).toBeNull();
    expect(within(c).getByTitle(fresh.serial)).toBeInTheDocument();
    expect(c).toHaveTextContent('wartet auf Stimmen');
    expect(c).toHaveClass('waiting');
    expect(c).toHaveTextContent('noch nie');
    expect(card('Horn Florian')).not.toHaveClass('waiting');
  });

  it('popover lists only unassigned instruments, grouped, and closes on Esc and outside click', async () => {
    mockApi({ 'GET /api/devices': [named] });
    render(Devices);
    const c = await screen.findByRole('article', { name: 'Horn Florian' });
    const add = within(c).getByRole('button', { name: 'Stimme hinzufügen' });
    await userEvent.click(add);
    expect(add).toHaveAttribute('aria-expanded', 'true');
    const pop = screen.getByRole('dialog', { name: 'Stimme für Horn Florian hinzufügen' });
    expect(within(pop).queryByRole('button', { name: 'Horn 1' })).toBeNull();
    expect(within(pop).getByRole('button', { name: 'Horn 3' })).toBeInTheDocument();
    expect(within(pop).getAllByRole('group').map((g) => g.getAttribute('aria-label'))).toEqual([
      'Holzbläser',
      'Blechbläser',
      'Schlagwerk',
    ]);
    expect(within(pop).getAllByRole('button')).toHaveLength(28);
    await userEvent.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(document.activeElement).toBe(add);
    await userEvent.click(add);
    await userEvent.click(document.body);
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('adding and removing send the complete list', async () => {
    const api = mockApi({
      'GET /api/devices': [named],
      'PUT /api/devices/1/instruments': (req: { body: unknown }) =>
        json({ ...named, instruments: (req.body as { instruments: string[] }).instruments }),
    });
    render(Devices);
    const c = await screen.findByRole('article', { name: 'Horn Florian' });
    await userEvent.click(within(c).getByRole('button', { name: 'Stimme hinzufügen' }));
    await userEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Klarinette 1' }));
    await waitFor(() => expect(within(c).getByText('Klarinette 1')).toBeInTheDocument());
    expect(api.calls.at(-1)?.body).toEqual({ instruments: ['Klarinette_1', 'Horn_1', 'Horn_2'] });
    await userEvent.click(within(c).getByRole('button', { name: 'Horn 1 entfernen' }));
    await waitFor(() => expect(within(c).queryByText('Horn 1')).toBeNull());
    expect(api.calls.at(-1)?.body).toEqual({ instruments: ['Klarinette_1', 'Horn_2'] });
  });

  it('two quick changes before the server answers keep both', async () => {
    const releases: (() => void)[] = [];
    const api = mockApi({
      'GET /api/devices': [named],
      'PUT /api/devices/1/instruments': (req: { body: unknown }) =>
        new Promise<Response>((resolve) =>
          releases.push(() => resolve(json({ ...named, instruments: (req.body as { instruments: string[] }).instruments }))),
        ),
    });
    render(Devices);
    const c = await screen.findByRole('article', { name: 'Horn Florian' });
    await userEvent.click(within(c).getByRole('button', { name: 'Horn 1 entfernen' }));
    await userEvent.click(within(c).getByRole('button', { name: 'Horn 2 entfernen' }));
    await waitFor(() => expect(releases.length).toBeGreaterThan(0));
    while (releases.length) {
      releases.shift()!();
      await new Promise((r) => setTimeout(r, 0));
    }
    await waitFor(() => expect(within(c).queryByText('Horn 2')).toBeNull());
    expect(within(c).queryByText('Horn 1')).toBeNull();
    expect(api.calls.filter((x) => x.method === 'PUT').at(-1)?.body).toEqual({ instruments: [] });
  });

  it('rename sends the name, empty clears it', async () => {
    const api = mockApi({
      'GET /api/devices': [named],
      'PATCH /api/devices/1': (req: { body: unknown }) => {
        const n = (req.body as { name: string }).name;
        return json({ ...named, name: n || null });
      },
    });
    render(Devices);
    const c = await screen.findByRole('article', { name: 'Horn Florian' });
    const input = within(c).getByLabelText('Name des Geräts');
    await userEvent.clear(input);
    await userEvent.type(input, "Flori's <Horn>{Enter}");
    await waitFor(() => expect(api.calls.at(-1)?.body).toEqual({ name: "Flori's <Horn>" }));
    expect(await screen.findByRole('article', { name: "Flori's <Horn>" })).toBeInTheDocument();
  });

  it('delete asks first', async () => {
    const api = mockApi({ 'GET /api/devices': [named, fresh], 'DELETE /api/devices/1': noContent() });
    render(ConfirmDialog);
    render(Devices);
    const c = await screen.findByRole('article', { name: 'Horn Florian' });
    await userEvent.click(within(c).getByRole('button', { name: 'Gerät Horn Florian löschen' }));
    const dlg = await screen.findByRole('dialog', { name: 'Gerät löschen?' });
    expect(dlg).toHaveTextContent('meldet es wieder an');
    await userEvent.click(within(dlg).getByRole('button', { name: 'Löschen' }));
    await waitFor(() => expect(screen.queryByRole('article', { name: 'Horn Florian' })).toBeNull());
    expect(api.calls.some((c) => c.method === 'DELETE' && c.url === '/api/devices/1')).toBe(true);
  });

  it('empty list explains first registration on the device', async () => {
    mockApi({ 'GET /api/devices': [] });
    render(Devices);
    const h = await screen.findByRole('heading', { name: 'Noch keine Geräte' });
    expect(h.parentElement).toHaveTextContent(/synchronisieren/);
    expect(h.parentElement).toHaveTextContent(/Tutti am PocketBook/);
  });
});
