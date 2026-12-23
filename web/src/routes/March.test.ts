import { describe, it, expect, afterEach, beforeEach } from 'vitest';
import { render, screen, cleanup, within, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import March from './March.svelte';
import ConfirmDialog from '../components/ConfirmDialog.svelte';
import { mockApi, json, noContent, apiError } from '../test/fetch';
import { expectNoA11yViolations } from '../test/axe';
import { get } from 'svelte/store';
import { toasts } from '../lib/stores/toasts';
import { useRealCatalog } from '../test/catalog';
import { getEditorSession } from '../lib/editorSessions';

const SID = '3f2504e0-4f89-41d3-9a0c-0305e82c3301';
const books = [
  { id: 2, name: 'Anderes', march_count: 0 },
  { id: 3, name: 'Gruß aus Seeham', march_count: 1 },
];
const marches = [{ id: 10, book_id: 3, name: "Kaiser's / Marsch", label: '4', position: 1, part_count: 2, page_count: 4 }];
const pages = [1, 2, 3].map((n) => ({ id: 100 + n, number: n, hash: 'h' + n, image_url: `/api/pages/${100 + n}/image` }));

function routes(extra = {}) {
  return {
    'GET /api/books': books,
    'GET /api/books/2/marches': [],
    'GET /api/books/3/marches': marches,
    'GET /api/marches/10/parts': [
      { instrument: 'Trompete_1', page_count: 1 },
      { instrument: 'Horn_1', page_count: 3 },
    ],
    'GET /api/marches/10/parts/Horn_1': pages,
    'GET /api/marches/10/parts/Trompete_1': [pages[0]],
    ...extra,
  };
}

beforeEach(() => {
  useRealCatalog();
  window.location.hash = '#/maersche/10';
});
afterEach(() => cleanup());

async function openHorn() {
  await userEvent.click(await screen.findByRole('button', { name: /Horn 1/ }));
  return screen.findByRole('img', { name: 'Horn 1, Seite 1 von 3' });
}

describe('March', () => {
  it('finds the march without a hint and shows breadcrumb + parts in catalog order', async () => {
    mockApi(routes());
    render(March, { props: { marchId: 10, bookHint: null } });
    expect(await screen.findByRole('heading', { level: 1, name: "Kaiser's / Marsch" })).toBeInTheDocument();
    const crumb = screen.getByRole('navigation', { name: 'Navigationspfad' });
    expect(crumb.textContent?.replace(/\s*›\s*/g, '›').trim()).toBe("Marschbücher›Gruß aus Seeham›Kaiser's / Marsch");
    expect(within(crumb).getByRole('link', { name: 'Gruß aus Seeham' })).toHaveAttribute('href', '#/buecher/3');
    const parts = screen.getAllByRole('button', { name: /Seite/ }).map((b) => b.textContent);
    expect(parts[0]).toMatch(/Trompete 1/);
    expect(parts[1]).toMatch(/Horn 1.*3 Seiten/);
    expect(document.title).toBe("Kaiser's / Marsch — Tutti");
    await expectNoA11yViolations();
  });

  it('zeigt nie Seiten einer anderen Stimme, auch wenn deren Antwort später kommt', async () => {
    let release = () => {};
    const slow = new Promise<void>((r) => (release = r));
    mockApi(
      routes({
        'GET /api/marches/10/parts/Horn_1': async () => {
          await slow;
          return json(pages);
        },
      }),
    );
    render(March, { props: { marchId: 10, bookHint: 3 } });
    await userEvent.click(await screen.findByRole('button', { name: /Horn 1/ }));
    await userEvent.click(screen.getByRole('button', { name: /Trompete 1/ }));
    expect(await screen.findByRole('img', { name: 'Trompete 1, Seite 1 von 1' })).toBeInTheDocument();
    release();
    await new Promise((r) => setTimeout(r, 20));
    expect(screen.getByRole('img', { name: 'Trompete 1, Seite 1 von 1' })).toBeInTheDocument();
  });

  it('zählt die Stimmen der Besetzung', async () => {
    mockApi(routes({ 'GET /api/books/3': { ...books[1], instruments: ['Horn_1', 'Trompete_1', 'Eigen_1'] } }));
    render(March, { props: { marchId: 10, bookHint: 3 } });
    expect(await screen.findByText('2 von 3 Stimmen mit Noten')).toBeInTheDocument();
  });

  it('nennt Konzertstücke beim Löschen „Stück“', async () => {
    mockApi(routes({ 'GET /api/books': [books[0], { ...books[1], kind: 'konzert' }], 'GET /api/books/3': { ...books[1], kind: 'konzert' } }));
    render(March, { props: { marchId: 10, bookHint: 3 } });
    render(ConfirmDialog);
    await openHorn();
    await userEvent.click(screen.getByRole('button', { name: 'Stimme löschen: Horn 1' }));
    expect(await screen.findByText(/in diesem Stück/)).toBeInTheDocument();
  });

  it('viewer pages with arrow keys and buttons', async () => {
    mockApi(routes());
    render(March, { props: { marchId: 10, bookHint: 3 } });
    const img = await openHorn();
    expect(img).toHaveAttribute('src', '/api/pages/101/image');
    await userEvent.click(screen.getByRole('button', { name: 'Weiter, nächste Seite' }));
    expect(screen.getByRole('img', { name: 'Horn 1, Seite 2 von 3' })).toBeInTheDocument();
    screen.getByRole('group', { name: 'Seitenansicht Horn 1' }).focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(screen.getByRole('img', { name: 'Horn 1, Seite 3 von 3' })).toBeInTheDocument();
    await userEvent.keyboard('{ArrowRight}');
    expect(screen.getByRole('img', { name: 'Horn 1, Seite 3 von 3' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Weiter, nächste Seite' })).toBeDisabled();
    await userEvent.keyboard('{ArrowLeft}');
    expect(screen.getByRole('img', { name: 'Horn 1, Seite 2 von 3' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('img', { name: 'Horn 1, Seite 2 von 3' }));
    expect(screen.getByRole('img', { name: 'Horn 1, Seite 3 von 3' })).toBeInTheDocument();
  });

  it('delete page asks first', async () => {
    let deleted = false;
    const api = mockApi(
      routes({
        'DELETE /api/pages/101': () => ((deleted = true), noContent()),
        'GET /api/marches/10/parts/Horn_1': () =>
          json(deleted ? pages.slice(1).map((p, i) => ({ ...p, number: i + 1 })) : pages),
      }),
    );
    render(ConfirmDialog);
    render(March, { props: { marchId: 10, bookHint: 3 } });
    await openHorn();
    await userEvent.click(screen.getByRole('button', { name: 'Seite löschen' }));
    const dlg = await screen.findByRole('dialog');
    expect(dlg).toHaveTextContent('Seite 1 von Horn 1');
    await userEvent.click(within(dlg).getByRole('button', { name: 'Löschen' }));
    expect(await screen.findByRole('img', { name: 'Horn 1, Seite 1 von 2' })).toHaveAttribute('src', '/api/pages/102/image');
    expect(api.calls.some((c) => c.method === 'DELETE' && c.url === '/api/pages/101')).toBe(true);
  });

  it('"Im Editor öffnen" starts a from-page session', async () => {
    mockApi(
      routes({
        'POST /api/editor/sessions/from-page/101': json(
          { session_id: SID, pages: [{ index: 0 }], source: { march_id: 10, instrument: 'Horn_1', number: 1 } },
          201,
        ),
      }),
    );
    render(March, { props: { marchId: 10, bookHint: 3 } });
    await openHorn();
    await userEvent.click(screen.getByRole('button', { name: 'Im Editor öffnen' }));
    await waitFor(() => expect(window.location.hash).toBe('#/editor/' + SID));
    expect(getEditorSession(SID)?.source).toEqual({ march_id: 10, instrument: 'Horn_1', number: 1 });
    expect(getEditorSession(SID)?.bookId).toBe(3);
  });

  it('delete part asks first', async () => {
    let gone = false;
    const api = mockApi(
      routes({
        'DELETE /api/marches/10/parts/Horn_1': () => ((gone = true), noContent()),
        'GET /api/marches/10/parts': () =>
          json([{ instrument: 'Trompete_1', page_count: 1 }, ...(gone ? [] : [{ instrument: 'Horn_1', page_count: 3 }])]),
      }),
    );
    render(ConfirmDialog);
    render(March, { props: { marchId: 10, bookHint: 3 } });
    await openHorn();
    await userEvent.click(screen.getByRole('button', { name: 'Stimme löschen: Horn 1' }));
    await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Löschen' }));
    await waitFor(() => expect(screen.queryByRole('button', { name: /Horn 1/ })).toBeNull());
    expect(api.calls.some((c) => c.method === 'DELETE' && c.url === '/api/marches/10/parts/Horn_1')).toBe(true);
  });

  it('march without parts links to upload', async () => {
    mockApi(routes({ 'GET /api/marches/10/parts': [] }));
    render(March, { props: { marchId: 10, bookHint: 3 } });
    expect(await screen.findByRole('heading', { name: 'Noch keine Noten' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Noten hochladen' })).toHaveAttribute('href', '#/hochladen?buch=3&marsch=10');
  });

  it('unknown march shows not found', async () => {
    mockApi(routes());
    render(March, { props: { marchId: 77, bookHint: null } });
    expect(await screen.findByRole('heading', { name: 'Nicht gefunden' })).toBeInTheDocument();
  });

  it('says why a page could not be deleted', async () => {
    toasts.set([]);
    mockApi(routes({ 'DELETE /api/pages/101': apiError(500, 'x', 'Seite ist gesperrt') }));
    render(ConfirmDialog);
    render(March, { props: { marchId: 10, bookHint: 3 } });
    await openHorn();
    await userEvent.click(screen.getByRole('button', { name: 'Seite löschen' }));
    await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: 'Löschen' }));
    await waitFor(() => expect(get(toasts).map((t) => [t.kind, t.message])).toEqual([['error', 'Seite ist gesperrt']]));
  });
});
