import { describe, it, expect, afterEach, beforeEach, vi } from 'vitest';
import { render, screen, cleanup, waitFor, within, fireEvent } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import Editor from './Editor.svelte';
import ConfirmDialog from '../components/ConfirmDialog.svelte';
import { mockApi, json, noContent } from '../test/fetch';
import { expectNoA11yViolations } from '../test/axe';
import { useRealCatalog } from '../test/catalog';
import { rememberEditorSession } from '../lib/editorSessions';
import { navigate, setLeaveGuard, syncFromLocation } from '../lib/router';

const SID = '3f2504e0-4f89-41d3-9a0c-0305e82c3301';
const png = () => new Response(new Uint8Array([137, 80, 78, 71]), { headers: { 'Content-Type': 'image/png' } });

function routes(extra = {}) {
  let n = 0;
  return {
    'GET /api/books': [{ id: 3, name: 'Gruß aus Seeham', march_count: 2 }],
    'GET /api/books/3/marches': [
      { id: 10, name: 'Arosa', label: '', position: 1, part_count: 0, page_count: 0 },
      { id: 11, name: "Kaiser's / Marsch", label: '', position: 2, part_count: 0, page_count: 0 },
    ],
    [`POST /api/editor/sessions/${SID}/pages/0/preview`]: png,
    [`POST /api/editor/sessions/${SID}/pages/1/preview`]: png,
    [`POST /api/editor/sessions/${SID}/pages/2/preview`]: png,
    [`POST /api/editor/sessions/${SID}/pages/0/save`]: () => json({ page_id: 500 + ++n, number: n, hash: 'h' }, 201),
    [`POST /api/editor/sessions/${SID}/pages/1/save`]: () => json({ page_id: 500 + ++n, number: n, hash: 'h' }, 201),
    [`DELETE /api/editor/sessions/${SID}`]: noContent(),
    ...extra,
  };
}

const previews = (calls: { method: string; url: string }[]) => calls.filter((c) => c.url.endsWith('/preview'));
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

beforeEach(() => {
  useRealCatalog();
  window.location.hash = '#/editor/' + SID;
  syncFromLocation();
  setLeaveGuard(null);
  rememberEditorSession({ sessionId: SID, pageCount: 3, bookId: 3, marchId: 11, filename: 'Kaiser.pdf' });
  vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: vi.fn(() => 'blob:x'), revokeObjectURL: vi.fn() }));
});
afterEach(() => {
  cleanup();
  setLeaveGuard(null);
});

async function ready() {
  return screen.findByRole('button', { name: /^Seite speichern/ });
}

describe('Editor', () => {
  it('offers only the parts of the target book lineup', async () => {
    mockApi(routes({ 'GET /api/books/3': { id: 3, name: 'Gruß aus Seeham', march_count: 2, lineup_id: 7, lineup_name: 'Kirche', instruments: ['Horn_1', 'Horn_2'] } }));
    render(Editor, { props: { sid: SID } });
    await ready();
    await waitFor(() => expect(screen.getAllByRole('radio').map((r) => (r as HTMLInputElement).value)).toEqual(['Horn']));
    expect(screen.getByText(/Besetzung „Kirche“/)).toBeInTheDocument();
  });

  it('renders portrait previews for a Konzertmappe', async () => {
    const api = mockApi(
      routes({
        'GET /api/books': [{ id: 3, name: 'Frühjahrskonzert', march_count: 2, kind: 'konzert' }],
        'GET /api/books/3': { id: 3, name: 'Frühjahrskonzert', march_count: 2, kind: 'konzert', instruments: ['Horn_1'] },
      }),
    );
    render(Editor, { props: { sid: SID } });
    await ready();
    expect(await screen.findByRole('heading', { name: 'Ergebnis (A4 hoch, 1654 × 2339)' })).toBeInTheDocument();
    expect(screen.getByLabelText('Stück')).toBeInTheDocument();
    await waitFor(() => expect(api.calls.some((c) => c.url.endsWith('/preview') && (c.body as { format?: string })?.format === 'konzert')).toBe(true));
  });

  it('shows all pages as thumbnails and the title', async () => {
    mockApi(routes());
    render(Editor, { props: { sid: SID } });
    await ready();
    const thumbs = screen.getByRole('list', { name: 'Seiten' });
    expect(within(thumbs).getAllByRole('button')).toHaveLength(3);
    expect(within(thumbs).getByRole('button', { name: /Seite 1/ })).toHaveAttribute('aria-current', 'true');
    expect(within(thumbs).getAllByRole('img')[2]).toHaveAttribute(
      'src',
      `/api/editor/sessions/${SID}/pages/2/original`,
    );
    expect(document.title).toBe('Bildeditor — Tutti');
    await expectNoA11yViolations();
  });

  it('save needs an instrument; instrument carries over to following pages', async () => {
    mockApi(routes());
    render(Editor, { props: { sid: SID } });
    const save = await ready();
    expect(save).toBeDisabled();
    await userEvent.click(screen.getByRole('radio', { name: 'Horn' }));
    expect(save).toBeEnabled();
    await userEvent.click(screen.getByRole('button', { name: /Seite 2/ }));
    expect(screen.getByRole('radio', { name: 'Horn 1' })).toBeChecked();
  });

  it('eine Änderung während des Speicherns bleibt als nicht gespeichert sichtbar', async () => {
    let release = () => {};
    const slow = new Promise<void>((r) => (release = r));
    mockApi(
      routes({
        [`POST /api/editor/sessions/${SID}/pages/0/save`]: async () => {
          await slow;
          return json({ page_id: 501, number: 1, hash: 'h' }, 201);
        },
      }),
    );
    render(Editor, { props: { sid: SID } });
    const save = await ready();
    await userEvent.click(screen.getByRole('radio', { name: 'Horn' }));
    await userEvent.click(save);
    await fireEvent.input(screen.getByLabelText('Helligkeit'), { target: { value: '130' } });
    release();
    await waitFor(() => expect(save).toBeEnabled());
    expect(screen.getByText(/3 noch nicht gespeichert/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Seite 1' })).toHaveAttribute('aria-current', 'true');
    // erneut speichern ersetzt dieselbe Seite
    expect(screen.getByText(/Speichern ersetzt Seite 1/)).toBeInTheDocument();
  });

  it('preview is debounced (one call per 300 ms burst)', async () => {
    const api = mockApi(routes());
    render(Editor, { props: { sid: SID } });
    await ready();
    await waitFor(() => expect(previews(api.calls)).toHaveLength(1));
    await userEvent.click(screen.getByRole('button', { name: '90° nach rechts drehen' }));
    await userEvent.click(screen.getByRole('button', { name: '90° nach rechts drehen' }));
    await fireEvent.input(screen.getByLabelText('Helligkeit'), { target: { value: '130' } });
    await fireEvent.input(screen.getByLabelText('Helligkeit'), { target: { value: '140' } });
    await userEvent.click(screen.getByRole('button', { name: '90° nach rechts drehen' }));
    expect(previews(api.calls)).toHaveLength(1);
    await sleep(400);
    expect(previews(api.calls)).toHaveLength(2);
    const body = previews(api.calls)[1] as unknown as { body: { ops: Record<string, unknown> } };
    expect(body.body.ops).toMatchObject({ rotate: 270, brightness: 1.4 });
  });

  it('saving marks the page and moves on', async () => {
    const api = mockApi(routes());
    render(Editor, { props: { sid: SID } });
    await ready();
    await userEvent.click(screen.getByRole('radio', { name: 'Horn' }));
    await userEvent.click(screen.getByRole('button', { name: /^Seite speichern/ }));
    expect(await screen.findByRole('button', { name: 'Seite 1, gespeichert' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Seite 2/ })).toHaveAttribute('aria-current', 'true');
    const save = api.calls.find((c) => c.url.endsWith('/save'))!;
    expect(save.body).toMatchObject({ march_id: 11, instrument: 'Horn_1', ops: { rotate: 0 } });
    expect(save.body).not.toHaveProperty('number');
  });

  it('leaving with unsaved pages asks first', async () => {
    mockApi(routes());
    render(ConfirmDialog);
    render(Editor, { props: { sid: SID } });
    await ready();
    navigate('/geraete');
    const dlg = await screen.findByRole('dialog', { name: 'Editor verlassen?' });
    expect(dlg).toHaveTextContent('3 Seiten');
    await userEvent.click(within(dlg).getByRole('button', { name: 'Abbrechen' }));
    await waitFor(() => expect(window.location.hash).toBe('#/editor/' + SID));
  });

  it('Strg+S speichert auch nach Stimmenwahl und Regler, Pfeile blättern nur außerhalb', async () => {
    const api = mockApi(routes());
    render(Editor, { props: { sid: SID } });
    await ready();
    await userEvent.click(screen.getByRole('radio', { name: 'Horn' }));
    const slider = screen.getByLabelText('Helligkeit');
    slider.focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(api.calls.some((c) => c.url.endsWith('/save'))).toBe(false);
    expect(screen.getByRole('button', { name: /Seite 1/ })).toHaveAttribute('aria-current', 'true');
    (document.activeElement as HTMLElement).blur();
    await userEvent.keyboard('{ArrowRight}');
    expect(screen.getByRole('button', { name: /Seite 2/ })).toHaveAttribute('aria-current', 'true');
    await userEvent.keyboard('{Control>}s{/Control}');
    await waitFor(() => expect(api.calls.some((c) => c.url.endsWith('/pages/1/save'))).toBe(true));
  });

  it.each(['Regler', 'Stimme'])('Strg+S speichert mit dem Fokus auf: %s', async (where) => {
    const api = mockApi(routes());
    render(Editor, { props: { sid: SID } });
    await ready();
    await userEvent.click(screen.getByRole('radio', { name: 'Horn' }));
    if (where === 'Regler') screen.getByLabelText('Helligkeit').focus();
    await userEvent.keyboard('{Control>}s{/Control}');
    await waitFor(() => expect(api.calls.some((c) => c.url.endsWith('/pages/0/save'))).toBe(true));
  });

  it('from-page session replaces the source page', async () => {
    rememberEditorSession({
      sessionId: SID,
      pageCount: 1,
      bookId: 3,
      marchId: 10,
      instrument: 'Horn_1',
      source: { march_id: 10, instrument: 'Horn_1', number: 2 },
    });
    const api = mockApi(routes());
    render(Editor, { props: { sid: SID } });
    const save = await ready();
    expect(screen.getByRole('radio', { name: 'Horn 1' })).toBeChecked();
    expect(screen.getByText(/ersetzt Seite 2/)).toBeInTheDocument();
    await userEvent.click(save);
    await waitFor(() => expect(api.calls.some((c) => c.url.endsWith('/save'))).toBe(true));
    expect(api.calls.find((c) => c.url.endsWith('/save'))!.body).toMatchObject({ march_id: 10, instrument: 'Horn_1', number: 2 });
  });

  it('unknown session explains and links to upload', async () => {
    mockApi(routes());
    render(Editor, { props: { sid: 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa' } });
    expect(await screen.findByRole('heading', { name: 'Bearbeitung nicht mehr verfügbar' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Noten hochladen' })).toHaveAttribute('href', '#/hochladen');
  });
});
