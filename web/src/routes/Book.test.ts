import { describe, it, expect, afterEach, beforeEach } from 'vitest';
import { render, screen, cleanup, within, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { get } from 'svelte/store';
import Book from './Book.svelte';
import ConfirmDialog from '../components/ConfirmDialog.svelte';
import { mockApi, json, noContent, apiError } from '../test/fetch';
import { expectNoA11yViolations } from '../test/axe';
import { toasts } from '../lib/stores/toasts';
import { useRealCatalog } from '../test/catalog';
import catalog from '../../../shared/instruments.json';

const ALL = catalog.instruments.map((i) => i.id);

const books = [{ id: 3, name: 'Gruß aus Seeham', march_count: 3 }];
const marches = [
  { id: 10, book_id: 3, name: 'Arosa', label: '1', position: 1, part_count: 2, page_count: 3 },
  { id: 11, book_id: 3, name: "Kaiser's / Marsch", label: '', position: 2, part_count: 0, page_count: 0 },
  { id: 12, book_id: 3, name: 'Zillertaler', label: '7b', position: 3, part_count: 1, page_count: 1 },
];

beforeEach(() => {
  window.location.hash = '#/buecher/3';
  toasts.set([]);
  useRealCatalog();
});
afterEach(() => cleanup());

const rows = () => screen.getAllByRole('row').slice(1);
const names = () => rows().map((r) => within(r).getByRole('link').textContent);

describe('Book', () => {
  const kirche = { id: 7, name: 'Kirche', instruments: ['Horn_1', 'Horn_2'], book_count: 1 };

  it('limits the instrumentation to the book lineup and explains hidden parts', async () => {
    mockApi({
      'GET /api/books': books,
      'GET /api/books/3/marches': [{ ...marches[0], hidden_part_count: 1 }, ...marches.slice(1)],
      'GET /api/marches/10/parts': [{ instrument: 'Horn_1', page_count: 2 }],
      'GET /api/books/3': { ...books[0], lineup_id: 7, lineup_name: 'Kirche', instruments: ['Horn_1', 'Horn_2'] },
      'GET /api/lineups': [kirche],
    });
    render(Book, { props: { bookId: 3, marchId: 10 } });
    const detail = await screen.findByRole('region', { name: 'Arosa' });
    expect(await within(detail).findByText('1 von 2 Stimmen haben Noten.')).toBeInTheDocument();
    expect(within(detail).getByText(/1 Stimme mit Noten gehört nicht zur Besetzung/)).toBeInTheDocument();
    const select = screen.getByRole('combobox', { name: 'Besetzung' });
    await waitFor(() => expect(select).toHaveValue('7'));
    await expectNoA11yViolations();
  });

  it('switches the lineup of the book', async () => {
    let lineup: number | null = null;
    const api = mockApi({
      'GET /api/books': books,
      'GET /api/books/3/marches': marches,
      'GET /api/books/3': () =>
        json({ ...books[0], lineup_id: lineup, lineup_name: lineup ? 'Kirche' : null, instruments: lineup ? kirche.instruments : ALL }),
      'GET /api/lineups': [kirche],
      'PATCH /api/books/3': (req: { body: unknown }) => {
        lineup = (req.body as { lineup_id: number | null }).lineup_id;
        return json({ ...books[0], lineup_id: lineup, lineup_name: 'Kirche' });
      },
    });
    render(Book, { props: { bookId: 3 } });
    const select = await screen.findByRole('combobox', { name: 'Besetzung' });
    await waitFor(() => expect(within(select).getByRole('option', { name: 'Kirche' })).toBeInTheDocument());
    await userEvent.selectOptions(select, '7');
    await waitFor(() => expect(api.calls.find((c) => c.method === 'PATCH')?.body).toEqual({ lineup_id: 7 }));
    expect(await screen.findByRole('status')).toHaveTextContent(/Besetzung „Kirche“/);
  });

  it('shows other books in a side list and the selected march with its parts', async () => {
    mockApi({
      'GET /api/books': [...books, { id: 4, name: 'Kirchenmusik', march_count: 1 }],
      'GET /api/books/3/marches': marches,
      'GET /api/marches/10/parts': [{ instrument: 'Horn_1', page_count: 2 }],
      'GET /api/books/3': { ...books[0], lineup_id: null, lineup_name: null, instruments: ALL },
      'GET /api/lineups': [],
    });
    render(Book, { props: { bookId: 3, marchId: 10 } });
    const side = await screen.findByRole('navigation', { name: 'Marschbücher' });
    expect(within(side).getByRole('link', { name: /Kirchenmusik/ })).toHaveAttribute('href', '#/buecher/4');
    expect(within(side).getByRole('link', { name: /Gruß aus Seeham/ })).toHaveAttribute('aria-current', 'page');
    const detail = await screen.findByRole('region', { name: 'Arosa' });
    expect(await within(detail).findByText('1 von 30 Stimmen haben Noten.')).toBeInTheDocument();
    expect(within(detail).getByRole('link', { name: 'Seiten verwalten' })).toHaveAttribute('href', '#/maersche/10?buch=3');
    await expectNoA11yViolations();
  });

  it('shows breadcrumb, title and marches', async () => {
    mockApi({ 'GET /api/books': books, 'GET /api/books/3/marches': marches });
    render(Book, { props: { bookId: 3 } });
    expect(await screen.findByRole('heading', { level: 1, name: 'Gruß aus Seeham' })).toBeInTheDocument();
    const crumb = screen.getByRole('navigation', { name: 'Navigationspfad' });
    expect(crumb.textContent?.replace(/\s*›\s*/g, '›').trim()).toBe('Marschbücher›Gruß aus Seeham');
    expect(within(crumb).getByRole('link', { name: 'Marschbücher' })).toHaveAttribute('href', '#/buecher');
    expect(names()).toEqual(['Arosa', "Kaiser's / Marsch", 'Zillertaler']);
    expect(screen.getByRole('link', { name: 'Arosa' })).toHaveAttribute('href', '#/buecher/3?marsch=10');
    expect(document.title).toBe('Gruß aus Seeham — Tutti');
    await expectNoA11yViolations();
  });

  it('moving a march saves the complete new order', async () => {
    const api = mockApi({
      'GET /api/books': books,
      'GET /api/books/3/marches': marches,
      'PUT /api/books/3/marches/order': (req: { body: unknown }) => {
        const ids = (req.body as { march_ids: number[] }).march_ids;
        return json(ids.map((id, i) => ({ ...marches.find((m) => m.id === id)!, position: i + 1 })));
      },
    });
    render(Book, { props: { bookId: 3 } });
    await userEvent.click(await screen.findByRole('button', { name: 'Arosa nach unten' }));
    await waitFor(() => expect(names()).toEqual(["Kaiser's / Marsch", 'Arosa', 'Zillertaler']));
    expect(api.calls.find((c) => c.method === 'PUT')?.body).toEqual({ march_ids: [11, 10, 12] });
  });

  it('409 on reorder reloads and explains', async () => {
    let loads = 0;
    mockApi({
      'GET /api/books': books,
      'GET /api/books/3/marches': () => {
        loads++;
        return json(loads === 1 ? marches : [marches[2], marches[0], marches[1]]);
      },
      'PUT /api/books/3/marches/order': apiError(409, 'conflict', 'veraltet'),
    });
    render(Book, { props: { bookId: 3 } });
    await userEvent.click(await screen.findByRole('button', { name: 'Arosa nach unten' }));
    await waitFor(() => expect(names()).toEqual(['Zillertaler', 'Arosa', "Kaiser's / Marsch"]));
    expect(get(toasts).at(-1)?.message).toMatch(/woanders geändert/);
  });

  it('search filters and switches sorting off', async () => {
    mockApi({ 'GET /api/books': books, 'GET /api/books/3/marches': marches });
    render(Book, { props: { bookId: 3 } });
    await screen.findByRole('button', { name: 'Arosa nach unten' });
    await userEvent.type(screen.getByRole('searchbox', { name: 'Märsche durchsuchen' }), 'kaiser');
    expect(names()).toEqual(["Kaiser's / Marsch"]);
    expect(screen.queryByRole('button', { name: /nach unten/ })).toBeNull();
    expect(screen.getByText(/Sortieren nur ohne Suche/)).toBeInTheDocument();
  });

  it('label saves on change', async () => {
    const api = mockApi({
      'GET /api/books': books,
      'GET /api/books/3/marches': marches,
      'PATCH /api/marches/11': json({ ...marches[1], label: '12a' }),
    });
    render(Book, { props: { bookId: 3 } });
    const input = await screen.findByLabelText("Nummer von Kaiser's / Marsch");
    await userEvent.type(input, '12a');
    expect(api.calls.some((c) => c.method === 'PATCH')).toBe(false);
    await userEvent.tab();
    await waitFor(() => expect(api.calls.find((c) => c.method === 'PATCH')?.body).toEqual({ label: '12a' }));
  });

  it('creates, renames and deletes marches', async () => {
    const api = mockApi({
      'GET /api/books': books,
      'GET /api/books/3/marches': marches,
      'POST /api/books/3/marches': json({ id: 13, book_id: 3, name: 'Neu', label: '', position: 4, part_count: 0, page_count: 0 }, 201),
      'PATCH /api/marches/10': json({ ...marches[0], name: 'Arosa-Marsch' }),
      'DELETE /api/marches/12': noContent(),
    });
    render(ConfirmDialog);
    render(Book, { props: { bookId: 3 } });
    await userEvent.type(await screen.findByLabelText('Name des neuen Marsches'), 'Neu{Enter}');
    await waitFor(() => expect(names()).toContain('Neu'));

    await userEvent.click(screen.getByRole('button', { name: 'Arosa umbenennen' }));
    const input = screen.getByLabelText('Neuer Name für Arosa');
    await userEvent.clear(input);
    await userEvent.type(input, 'Arosa-Marsch{Enter}');
    await waitFor(() => expect(names()[0]).toBe('Arosa-Marsch'));
    expect(api.calls.find((c) => c.url === '/api/marches/10')?.body).toEqual({ name: 'Arosa-Marsch' });

    await userEvent.click(screen.getByRole('button', { name: 'Zillertaler löschen' }));
    await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Löschen' }));
    await waitFor(() => expect(names()).not.toContain('Zillertaler'));
  });

  it('auto-numbering patches labels in displayed order', async () => {
    const api = mockApi({
      'GET /api/books': books,
      'GET /api/books/3/marches': marches,
      'PATCH /api/marches/10': json({ ...marches[0], label: '1' }),
      'PATCH /api/marches/11': json({ ...marches[1], label: '2' }),
      'PATCH /api/marches/12': json({ ...marches[2], label: '3' }),
    });
    render(ConfirmDialog);
    render(Book, { props: { bookId: 3 } });
    await userEvent.click(await screen.findByRole('button', { name: 'Automatisch nummerieren' }));
    await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Nummerieren' }));
    await waitFor(() => expect(api.calls.filter((c) => c.method === 'PATCH')).toHaveLength(2));
    expect(api.calls.filter((c) => c.method === 'PATCH').map((c) => [c.url, c.body])).toEqual([
      ['/api/marches/11', { label: '2' }],
      ['/api/marches/12', { label: '3' }],
    ]);
  });

  it('empty book shows a call to action', async () => {
    mockApi({ 'GET /api/books': books, 'GET /api/books/3/marches': [] });
    render(Book, { props: { bookId: 3 } });
    expect(await screen.findByRole('heading', { name: 'Noch keine Märsche' })).toBeInTheDocument();
  });

  it('unknown book shows not found', async () => {
    mockApi({ 'GET /api/books': books, 'GET /api/books/99/marches': apiError(404, 'not_found', 'Buch nicht gefunden') });
    render(Book, { props: { bookId: 99 } });
    expect(await screen.findByRole('heading', { name: 'Nicht gefunden' })).toBeInTheDocument();
  });

  it('creates a march only once when Enter is pressed twice', async () => {
    let answer: (r: Response) => void = () => {};
    const api = mockApi({
      'GET /api/books': books,
      'GET /api/books/3/marches': marches,
      'POST /api/books/3/marches': () => new Promise<Response>((r) => (answer = r)),
    });
    render(Book, { props: { bookId: 3 } });
    const field = await screen.findByLabelText('Name des neuen Marsches');
    await userEvent.type(field, 'Neu{Enter}{Enter}');
    expect(api.calls.filter((c) => c.method === 'POST')).toHaveLength(1);
    answer(json({ ...marches[1], id: 13, name: 'Neu' }, 201));
    expect(await screen.findByRole('link', { name: 'Neu' })).toBeInTheDocument();
    expect(field).toHaveValue('');
  });
});
