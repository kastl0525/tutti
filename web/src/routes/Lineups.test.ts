import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import { render, screen, cleanup, within, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import Lineups from './Lineups.svelte';
import ConfirmDialog from '../components/ConfirmDialog.svelte';
import { mockApi, json, apiError, noContent } from '../test/fetch';
import { useRealCatalog } from '../test/catalog';
import { expectNoA11yViolations } from '../test/axe';

const kirche = { id: 1, name: 'Kirche', instruments: ['Horn_1', 'Horn_2'], book_count: 2 };

beforeEach(useRealCatalog);
afterEach(cleanup);

describe('Lineups', () => {
  it('lists variants with their parts and books', async () => {
    mockApi({ 'GET /api/lineups': [kirche], 'GET /api/instruments': [] });
    render(Lineups);
    const card = await screen.findByRole('article', { name: 'Kirche' });
    expect(within(card).getByText('2 Stimmen, in 2 Marschbüchern')).toBeInTheDocument();
    expect(within(card).getByText('Horn 1, Horn 2')).toBeInTheDocument();
    await expectNoA11yViolations();
  });

  it('creates a variant from selected parts', async () => {
    const api = mockApi({
      'GET /api/lineups': [],
      'GET /api/instruments': [],
      'POST /api/lineups': json({ id: 2, name: 'Klein', instruments: ['Horn_1'], book_count: 0 }, 201),
    });
    render(Lineups);
    await userEvent.click(await screen.findByRole('button', { name: 'Neue Besetzung' }));
    const dialog = screen.getByRole('dialog', { name: 'Neue Besetzung' });
    await userEvent.type(within(dialog).getByLabelText('Name'), 'Klein');
    await userEvent.click(within(dialog).getByRole('checkbox', { name: 'Horn 1' }));
    await userEvent.click(within(dialog).getByRole('button', { name: 'Speichern' }));
    expect(await screen.findByRole('article', { name: 'Klein' })).toBeInTheDocument();
    expect(api.calls.at(-1)?.body).toEqual({ name: 'Klein', instruments: ['Horn_1'] });
  });

  it('selects a whole register at once', async () => {
    mockApi({ 'GET /api/lineups': [], 'GET /api/instruments': [] });
    render(Lineups);
    await userEvent.click(await screen.findByRole('button', { name: 'Neue Besetzung' }));
    const dialog = screen.getByRole('dialog', { name: 'Neue Besetzung' });
    await userEvent.click(within(dialog).getByRole('button', { name: 'Alle Blechbläser' }));
    expect(within(dialog).getByRole('checkbox', { name: 'Horn 1' })).toBeChecked();
    expect(within(dialog).getByRole('checkbox', { name: /Klarinette 1/ })).not.toBeChecked();
  });

  it('edits a variant and says that all its books change', async () => {
    const api = mockApi({
      'GET /api/lineups': [kirche],
      'GET /api/instruments': [],
      'PUT /api/lineups/1': json({ ...kirche, instruments: ['Horn_1'] }),
    });
    render(Lineups);
    const card = await screen.findByRole('article', { name: 'Kirche' });
    await userEvent.click(within(card).getByRole('button', { name: 'Bearbeiten' }));
    const dialog = screen.getByRole('dialog', { name: 'Besetzung bearbeiten' });
    expect(within(dialog).getByText(/2 Marschbücher verwenden diese Besetzung/)).toBeInTheDocument();
    await userEvent.click(within(dialog).getByRole('checkbox', { name: 'Horn 2' }));
    await userEvent.click(within(dialog).getByRole('button', { name: 'Speichern' }));
    await waitFor(() => expect(api.calls.at(-1)?.body).toEqual({ name: 'Kirche', instruments: ['Horn_1'] }));
  });

  it('shows why a variant in use cannot be deleted', async () => {
    mockApi({
      'GET /api/lineups': [kirche],
      'GET /api/instruments': [],
      'DELETE /api/lineups/1': apiError(409, 'conflict', 'Die Besetzung wird noch von 2 Marschbuch/-büchern verwendet.'),
    });
    render(Lineups);
    render(ConfirmDialog);
    const card = await screen.findByRole('article', { name: 'Kirche' });
    await userEvent.click(within(card).getByRole('button', { name: 'Löschen' }));
    await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Löschen' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('noch von 2 Marschbuch');
  });

  it('adds a custom part', async () => {
    const api = mockApi({
      'GET /api/lineups': [],
      'GET /api/instruments': [],
      'POST /api/instruments': json({ id: 'Eigen_1', name: 'Akkordeon', group: 'sonstige' }, 201),
      'GET /api/catalog': { groups: [], instruments: [] },
    });
    render(Lineups);
    const form = await screen.findByRole('form', { name: 'Eigene Stimme anlegen' });
    await userEvent.type(within(form).getByLabelText('Name der Stimme'), 'Akkordeon');
    await userEvent.selectOptions(within(form).getByLabelText('Register'), 'sonstige');
    await userEvent.click(within(form).getByRole('button', { name: 'Anlegen' }));
    expect(await screen.findByText('Akkordeon')).toBeInTheDocument();
    expect(api.calls.find((c) => c.method === 'POST')?.body).toEqual({ name: 'Akkordeon', group: 'sonstige' });
  });

  it('deletes a custom part', async () => {
    const api = mockApi({
      'GET /api/lineups': [],
      'GET /api/instruments': [{ id: 'Eigen_1', name: 'Akkordeon', group: 'sonstige' }],
      'DELETE /api/instruments/Eigen_1': noContent(),
      'GET /api/catalog': { groups: [], instruments: [] },
    });
    render(Lineups);
    render(ConfirmDialog);
    await userEvent.click(await screen.findByRole('button', { name: 'Akkordeon löschen' }));
    await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Löschen' }));
    await waitFor(() => expect(screen.queryByText('Akkordeon')).toBeNull());
    expect(api.calls.some((c) => c.method === 'DELETE')).toBe(true);
  });

  it('renames a custom part and reloads the catalog', async () => {
    const api = mockApi({
      'GET /api/lineups': [],
      'GET /api/instruments': [{ id: 'Eigen_1', name: 'Akkordeon', group: 'sonstige' }],
      'PATCH /api/instruments/Eigen_1': json({ id: 'Eigen_1', name: 'Steirische', group: 'sonstige' }),
      'GET /api/catalog': { groups: [], instruments: [] },
    });
    render(Lineups);
    await userEvent.click(await screen.findByRole('button', { name: 'Akkordeon umbenennen' }));
    const input = screen.getByRole('textbox', { name: 'Neuer Name für Akkordeon' });
    await userEvent.clear(input);
    await userEvent.type(input, 'Steirische{Enter}');
    expect(await screen.findByText('Steirische')).toBeInTheDocument();
    expect(api.calls.find((c) => c.method === 'PATCH')?.body).toEqual({ name: 'Steirische' });
    await waitFor(() => expect(api.calls.some((c) => c.url.endsWith('/api/catalog'))).toBe(true));
  });

  it('shows why a rename failed', async () => {
    mockApi({
      'GET /api/lineups': [],
      'GET /api/instruments': [{ id: 'Eigen_1', name: 'Akkordeon', group: 'sonstige' }],
      'PATCH /api/instruments/Eigen_1': apiError(409, 'conflict', 'Name ist bereits vergeben'),
    });
    render(Lineups);
    await userEvent.click(await screen.findByRole('button', { name: 'Akkordeon umbenennen' }));
    const input = screen.getByRole('textbox', { name: 'Neuer Name für Akkordeon' });
    await userEvent.clear(input);
    await userEvent.type(input, 'Horn 1{Enter}');
    expect(await screen.findByRole('alert')).toHaveTextContent('Name ist bereits vergeben');
  });

  it('creates an own part only once when Enter is pressed twice', async () => {
    const api = mockApi({
      'GET /api/lineups': [],
      'GET /api/instruments': [],
      'POST /api/instruments': () => new Promise<Response>(() => {}),
    });
    render(Lineups);
    await userEvent.type(await screen.findByLabelText('Name der Stimme'), 'Akkordeon{Enter}{Enter}');
    expect(api.calls.filter((c) => c.method === 'POST')).toHaveLength(1);
  });
});
