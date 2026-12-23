import { describe, it, expect, afterEach, beforeEach } from 'vitest';
import { render, screen, cleanup, fireEvent, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import Upload from './Upload.svelte';
import { mockApi, json, apiError, noContent } from '../test/fetch';
import { expectNoA11yViolations } from '../test/axe';
import { getEditorSession } from '../lib/editorSessions';

const SID = '3f2504e0-4f89-41d3-9a0c-0305e82c3301';
const routes = {
  'GET /api/books': [{ id: 3, name: 'Gruß aus Seeham', march_count: 2 }],
  'GET /api/books/3/marches': [
    { id: 10, name: 'Arosa', label: '', position: 1, part_count: 0, page_count: 0 },
    { id: 11, name: "Kaiser's / Marsch", label: '', position: 2, part_count: 0, page_count: 0 },
  ],
  'POST /api/editor/sessions': json({ session_id: SID, pages: [{ index: 0 }, { index: 1 }, { index: 2 }] }, 201),
};
const pdf = () => new File(['%PDF'], 'Kaiser.pdf', { type: 'application/pdf' });

beforeEach(() => (window.location.hash = '#/hochladen'));
afterEach(() => cleanup());

describe('Upload', () => {
  it('needs book and march before a file can be chosen', async () => {
    mockApi(routes);
    render(Upload, { props: { bookHint: null, marchHint: null } });
    const input = await screen.findByLabelText(/Datei auswählen/);
    expect(input).toBeDisabled();
    await screen.findByRole('option', { name: 'Gruß aus Seeham' });
    await userEvent.selectOptions(screen.getByLabelText('Marschbuch'), 'Gruß aus Seeham');
    expect(input).toBeDisabled();
    await screen.findByRole('option', { name: "Kaiser's / Marsch" });
    await userEvent.selectOptions(screen.getByLabelText('Marsch'), "Kaiser's / Marsch");
    expect(input).toBeEnabled();
    expect(document.title).toBe('Noten hochladen — Tutti');
    await expectNoA11yViolations();
  });

  it('uploading opens the editor with all pages', async () => {
    const api = mockApi(routes);
    render(Upload, { props: { bookHint: 3, marchHint: 11 } });
    const input = await screen.findByLabelText(/Datei auswählen/);
    await waitFor(() => expect(input).toBeEnabled());
    await userEvent.upload(input, pdf());
    await waitFor(() => expect(window.location.hash).toBe('#/editor/' + SID));
    const post = api.calls.find((c) => c.method === 'POST')!;
    expect(post.body).toBeInstanceOf(FormData);
    expect(getEditorSession(SID)).toMatchObject({ pageCount: 3, bookId: 3, marchId: 11, filename: 'Kaiser.pdf' });
  });

  it('rejects unsupported file types locally', async () => {
    const api = mockApi(routes);
    render(Upload, { props: { bookHint: 3, marchHint: 11 } });
    const input = await screen.findByLabelText(/Datei auswählen/);
    await waitFor(() => expect(input).toBeEnabled());
    await userEvent.upload(input, new File(['x'], 'noten.docx'), { applyAccept: false });
    expect(await screen.findByRole('alert')).toHaveTextContent('PNG, JPG oder PDF');
    expect(api.calls.some((c) => c.method === 'POST')).toBe(false);
  });

  it('shows server errors', async () => {
    mockApi({ ...routes, 'POST /api/editor/sessions': apiError(400, 'invalid', 'Datei nicht lesbar') });
    render(Upload, { props: { bookHint: 3, marchHint: 11 } });
    const input = await screen.findByLabelText(/Datei auswählen/);
    await waitFor(() => expect(input).toBeEnabled());
    await userEvent.upload(input, pdf());
    expect(await screen.findByRole('alert')).toHaveTextContent('Datei nicht lesbar');
  });

  it('without books it points to creating one', async () => {
    mockApi({ ...routes, 'GET /api/books': [] });
    render(Upload, { props: { bookHint: null, marchHint: null } });
    expect(await screen.findByRole('link', { name: 'Marschbuch anlegen' })).toHaveAttribute('href', '#/buecher');
  });

  it('stays where the user went while the upload was running', async () => {
    let answer: (r: Response) => void = () => {};
    const api = mockApi({
      ...routes,
      'POST /api/editor/sessions': () => new Promise<Response>((r) => (answer = r)),
      [`DELETE /api/editor/sessions/${SID}`]: noContent(),
    });
    const view = render(Upload, { props: { bookHint: 3, marchHint: 11 } });
    const input = await screen.findByLabelText(/Datei auswählen/);
    await waitFor(() => expect(input).toBeEnabled());
    await userEvent.upload(input, pdf());
    window.location.hash = '#/musiker';
    view.unmount();
    answer(json({ session_id: SID, pages: [{ index: 0 }] }, 201));
    await waitFor(() => expect(api.calls.some((c) => c.method === 'DELETE')).toBe(true));
    expect(window.location.hash).toBe('#/musiker');
  });

  it('takes a dropped file, but only one at a time', async () => {
    const api = mockApi({ ...routes, 'POST /api/editor/sessions': () => new Promise<Response>(() => {}) });
    const { container } = render(Upload, { props: { bookHint: 3, marchHint: 11 } });
    const input = await screen.findByLabelText(/Datei auswählen/);
    await waitFor(() => expect(input).toBeEnabled());
    const drop = () => fireEvent.drop(container.querySelector('.zone')!, { dataTransfer: { files: [pdf()] } });
    await drop();
    await waitFor(() => expect(input).toBeDisabled());
    await drop();
    const posts = api.calls.filter((c) => c.method === 'POST');
    expect(posts).toHaveLength(1);
    expect(((posts[0].body as FormData).get('file') as File).name).toBe('Kaiser.pdf');
  });
});
