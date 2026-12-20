import { describe, it, expect, afterEach, beforeEach } from 'vitest';
import { render, screen, cleanup, within, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import Books from './Books.svelte';
import ConfirmDialog from '../components/ConfirmDialog.svelte';
import { mockApi, json, noContent, apiError } from '../test/fetch';
import { expectNoA11yViolations } from '../test/axe';

const books = [
  { id: 1, name: 'Gruß aus Seeham', march_count: 12 },
  { id: 2, name: "Kaiser's <b>Buch</b>", march_count: 1 },
];

beforeEach(() => (window.location.hash = '#/buecher'));
afterEach(() => cleanup());

describe('Books', () => {
  it('shows tiles with names as text and counts', async () => {
    mockApi({ 'GET /api/books': books });
    render(Books);
    const link = await screen.findByRole('link', { name: /Gruß aus Seeham/ });
    expect(link).toHaveAttribute('href', '#/buecher/1');
    expect(link).toHaveTextContent('12 Märsche');
    expect(screen.getByRole('link', { name: /Kaiser's <b>Buch<\/b>/ })).toHaveTextContent('1 Marsch');
    expect(document.title).toBe('Marschbücher — Tutti');
    await expectNoA11yViolations();
  });

  it('Konzertmappen list only concert books and create with kind konzert', async () => {
    const api = mockApi({
      'GET /api/books': [...books, { id: 9, name: 'Frühjahrskonzert', march_count: 3, kind: 'konzert' }],
      'POST /api/books': json({ id: 10, name: 'Herbst', march_count: 0, kind: 'konzert' }, 201),
    });
    render(Books, { props: { kind: 'konzert' } });
    const link = await screen.findByRole('link', { name: /Frühjahrskonzert/ });
    expect(link).toHaveTextContent('3 Stücke');
    expect(screen.queryByRole('link', { name: /Gruß aus Seeham/ })).toBeNull();
    expect(document.title).toBe('Konzertmappen — Tutti');
    await userEvent.type(screen.getByLabelText('Name der neuen Konzertmappe'), 'Herbst{Enter}');
    await waitFor(() => expect(api.calls.some((c) => c.method === 'POST')).toBe(true));
    expect(api.calls.find((c) => c.method === 'POST')?.body).toEqual({ name: 'Herbst', lineup_id: null, kind: 'konzert' });
  });

  it('empty state asks to create a book', async () => {
    mockApi({ 'GET /api/books': [] });
    render(Books);
    expect(await screen.findByRole('heading', { name: 'Noch keine Marschbücher' })).toBeInTheDocument();
    expect(screen.getByLabelText('Name des neuen Marschbuchs')).toBeInTheDocument();
  });

  it('creates a book', async () => {
    const api = mockApi({
      'GET /api/books': [],
      'POST /api/books': json({ id: 5, name: 'Neu', march_count: 0 }, 201),
    });
    render(Books);
    await userEvent.type(await screen.findByLabelText('Name des neuen Marschbuchs'), 'Neu{Enter}');
    expect(await screen.findByRole('link', { name: /Neu/ })).toBeInTheDocument();
    expect(api.calls.find((c) => c.method === 'POST')?.body).toEqual({ name: 'Neu', lineup_id: null, kind: 'marsch' });
  });

  it('creates a book with a lineup and shows it on the tile', async () => {
    const api = mockApi({
      'GET /api/books': [],
      'GET /api/lineups': [{ id: 7, name: 'Kirche', instruments: ['Horn_1'], book_count: 0 }],
      'POST /api/books': json({ id: 5, name: 'Kirchenbuch', march_count: 0, lineup_id: 7, lineup_name: 'Kirche' }, 201),
    });
    render(Books);
    const select = await screen.findByRole('combobox', { name: 'Besetzung des neuen Marschbuchs' });
    await waitFor(() => expect(within(select).getByRole('option', { name: 'Kirche' })).toBeInTheDocument());
    expect(select).toHaveValue('');
    await userEvent.selectOptions(select, '7');
    await userEvent.type(screen.getByLabelText('Name des neuen Marschbuchs'), 'Kirchenbuch{Enter}');
    const link = await screen.findByRole('link', { name: /Kirchenbuch/ });
    expect(link).toHaveTextContent('Besetzung Kirche');
    expect(api.calls.find((c) => c.method === 'POST')?.body).toEqual({ name: 'Kirchenbuch', lineup_id: 7, kind: 'marsch' });
  });

  it('duplicate name shows the server message', async () => {
    mockApi({
      'GET /api/books': books,
      'POST /api/books': apiError(409, 'conflict', 'Name ist bereits vergeben'),
    });
    render(Books);
    await userEvent.type(await screen.findByLabelText('Name des neuen Marschbuchs'), 'gruß aus seeham{Enter}');
    expect(await screen.findByText(/Name ist bereits vergeben/)).toBeInTheDocument();
  });

  it('renames inline', async () => {
    const api = mockApi({
      'GET /api/books': books,
      'PATCH /api/books/1': json({ id: 1, name: 'Gruß aus Salzburg', march_count: 12 }),
    });
    render(Books);
    await userEvent.click(await screen.findByRole('button', { name: 'Gruß aus Seeham umbenennen' }));
    const input = screen.getByLabelText('Neuer Name für Gruß aus Seeham');
    await userEvent.clear(input);
    await userEvent.type(input, 'Gruß aus Salzburg{Enter}');
    expect(await screen.findByRole('link', { name: /Gruß aus Salzburg/ })).toBeInTheDocument();
    expect(api.calls.find((c) => c.method === 'PATCH')?.body).toEqual({ name: 'Gruß aus Salzburg' });
  });

  it('Esc cancels rename', async () => {
    const api = mockApi({ 'GET /api/books': books });
    render(Books);
    await userEvent.click(await screen.findByRole('button', { name: 'Gruß aus Seeham umbenennen' }));
    await userEvent.type(screen.getByLabelText('Neuer Name für Gruß aus Seeham'), 'xx{Escape}');
    expect(screen.getByRole('link', { name: /Gruß aus Seeham/ })).toBeInTheDocument();
    expect(api.calls.some((c) => c.method === 'PATCH')).toBe(false);
  });

  it('delete asks first', async () => {
    const api = mockApi({ 'GET /api/books': books, 'DELETE /api/books/1': noContent() });
    render(ConfirmDialog);
    render(Books);
    await userEvent.click(await screen.findByRole('button', { name: 'Gruß aus Seeham löschen' }));
    const dlg = await screen.findByRole('dialog');
    expect(dlg).toHaveTextContent('Gruß aus Seeham');
    await userEvent.click(within(dlg).getByRole('button', { name: 'Abbrechen' }));
    expect(api.calls.some((c) => c.method === 'DELETE')).toBe(false);
    await userEvent.click(screen.getByRole('button', { name: 'Gruß aus Seeham löschen' }));
    await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Löschen' }));
    await waitFor(() => expect(screen.queryByRole('link', { name: /Gruß aus Seeham/ })).toBeNull());
    expect(api.calls.some((c) => c.method === 'DELETE' && c.url === '/api/books/1')).toBe(true);
  });
});
