import { describe, it, expect, vi, beforeEach } from 'vitest';
import * as api from './api';
import { ApiError } from './api';

type Call = { url: string; init: RequestInit };

function mockFetch(responses: Array<Response | (() => Response)> | ((url: string) => Response)) {
  const calls: Call[] = [];
  let i = 0;
  const fn = vi.fn(async (url: string | URL | Request, init: RequestInit = {}) => {
    calls.push({ url: String(url), init });
    if (typeof responses === 'function') return responses(String(url));
    const r = responses[Math.min(i++, responses.length - 1)];
    return typeof r === 'function' ? r() : r.clone();
  });
  vi.stubGlobal('fetch', fn);
  return calls;
}

const json = (body: unknown, status = 200, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', ...headers },
  });
const empty = (status = 204) => new Response(null, { status });
const err = (status: number, code: string, message = 'Fehler', headers: Record<string, string> = {}) =>
  json({ error: { code, message } }, status, headers);

beforeEach(() => {
  vi.unstubAllGlobals();
  window.location.hash = '#/buecher';
  api.setUnauthorizedHandler(null);
});

describe('URLs are built from IDs only', () => {
  const NASTY = "Gruß aus Seeham / Kaiser's ../a?b#c";

  it('library routes', async () => {
    const calls = mockFetch(() => json({}));
    await api.listBooks();
    await api.createBook(NASTY);
    await api.renameBook(3, NASTY);
    await api.deleteBook(3);
    await api.listMarches(3);
    await api.createMarch(3, NASTY);
    await api.reorderMarches(3, [5, 4, 6]);
    await api.updateMarch(5, { name: NASTY, label: '12a' });
    await api.deleteMarch(5);
    await api.listParts(5);
    await api.listPages(5, 'Horn_1');
    await api.deletePart(5, 'Horn_1');
    await api.deletePage(9);
    expect(calls.map((c) => `${c.init.method ?? 'GET'} ${c.url}`)).toEqual([
      'GET /api/books',
      'POST /api/books',
      'PATCH /api/books/3',
      'DELETE /api/books/3',
      'GET /api/books/3/marches',
      'POST /api/books/3/marches',
      'PUT /api/books/3/marches/order',
      'PATCH /api/marches/5',
      'DELETE /api/marches/5',
      'GET /api/marches/5/parts',
      'GET /api/marches/5/parts/Horn_1',
      'DELETE /api/marches/5/parts/Horn_1',
      'DELETE /api/pages/9',
    ]);
    for (const c of calls) expect(c.url).not.toContain('Seeham');
    expect(JSON.parse(calls[1].init.body as string)).toEqual({ name: NASTY, lineup_id: null, kind: 'marsch' });
    expect(JSON.parse(calls[6].init.body as string)).toEqual({ march_ids: [5, 4, 6] });
    expect(JSON.parse(calls[7].init.body as string)).toEqual({ name: NASTY, label: '12a' });
  });

  it('device and editor routes', async () => {
    const sid = '3f2504e0-4f89-41d3-9a0c-0305e82c3301';
    const calls = mockFetch(() => json({ session_id: sid, pages: [{ index: 0 }], page_id: 7 }));
    await api.listDevices();
    await api.renameDevice(2, '<b>"x"</b>');
    await api.deleteDevice(2);
    await api.assignDevice(2, 4);
    await api.listMusicians();
    await api.createMusician('Florian');
    await api.setMusicianInstruments(4, ['Horn_1', 'Trompete_2']);
    await api.deleteMusician(4);
    await api.createEditorSession(new File(['x'], 'a b.pdf', { type: 'application/pdf' }));
    await api.editorSessionFromPage(9);
    await api.previewEditorPage(sid, 0, { rotate: 90 });
    await api.saveEditorPage(sid, 0, { ops: {}, march_id: 5, instrument: 'Horn_1' });
    await api.closeEditorSession(sid);
    expect(calls.map((c) => `${c.init.method ?? 'GET'} ${c.url}`)).toEqual([
      'GET /api/devices',
      'PATCH /api/devices/2',
      'DELETE /api/devices/2',
      'PATCH /api/devices/2',
      'GET /api/musicians',
      'POST /api/musicians',
      'PUT /api/musicians/4/instruments',
      'DELETE /api/musicians/4',
      'POST /api/editor/sessions',
      'POST /api/editor/sessions/from-page/9',
      `POST /api/editor/sessions/${sid}/pages/0/preview`,
      `POST /api/editor/sessions/${sid}/pages/0/save`,
      `DELETE /api/editor/sessions/${sid}`,
    ]);
    expect(calls[8].init.body).toBeInstanceOf(FormData);
    expect(JSON.parse(calls[3].init.body as string)).toEqual({ musician_id: 4 });
    expect(JSON.parse(calls[6].init.body as string)).toEqual({ instruments: ['Horn_1', 'Trompete_2'] });
    expect(JSON.parse(calls[10].init.body as string)).toEqual({ ops: { rotate: 90 }, format: 'marsch' });
  });

  it('image URLs', () => {
    const sid = '3f2504e0-4f89-41d3-9a0c-0305e82c3301';
    expect(api.pageImageUrl(9)).toBe('/api/pages/9/image');
    expect(api.editorImageUrl(sid, 2, 'original')).toBe(`/api/editor/sessions/${sid}/pages/2/original`);
    expect(api.editorImageUrl(sid, 2, 'preview', 4)).toBe(`/api/editor/sessions/${sid}/pages/2/preview?v=4`);
  });

  it('rejects anything that is not a positive integer id', async () => {
    mockFetch(() => json([]));
    for (const bad of [0, -1, 1.5, NaN, '3' as unknown as number, '../x' as unknown as number]) {
      expect(() => api.listMarches(bad)).toThrow(TypeError);
    }
    expect(() => api.pageImageUrl(0)).toThrow(TypeError);
  });

  it('rejects unknown-looking instruments and session ids', () => {
    mockFetch(() => json([]));
    expect(() => api.listPages(5, '../books')).toThrow(TypeError);
    expect(() => api.listPages(5, 'Horn 1')).toThrow(TypeError);
    expect(() => api.editorImageUrl('../../data', 0, 'original')).toThrow(TypeError);
    expect(() => api.closeEditorSession('x/y')).toThrow(TypeError);
  });
});

describe('errors', () => {
  it('409 becomes ApiError with code and message', async () => {
    mockFetch([err(409, 'conflict', 'Reihenfolge veraltet')]);
    const e = await api.reorderMarches(1, [1]).catch((x) => x);
    expect(e).toBeInstanceOf(ApiError);
    expect(e).toMatchObject({ code: 'conflict', message: 'Reihenfolge veraltet', status: 409 });
  });

  it('non-JSON error bodies still become ApiError', async () => {
    mockFetch([new Response('<html>Bad Gateway</html>', { status: 502 })]);
    const e = await api.listBooks().catch((x) => x);
    expect(e).toBeInstanceOf(ApiError);
    expect(e.status).toBe(502);
    expect(e.code).toBe('http_502');
  });

  it('network failure becomes ApiError with status 0', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('Failed to fetch'); }));
    const e = await api.listBooks().catch((x) => x);
    expect(e).toBeInstanceOf(ApiError);
    expect(e).toMatchObject({ code: 'network', status: 0 });
  });

  it('429 carries Retry-After', async () => {
    mockFetch([err(429, 'too_many_attempts', 'Zu viele', { 'Retry-After': '120' })]);
    const e = await api.login('a', 'b').catch((x) => x);
    expect(e).toMatchObject({ status: 429, retryAfter: 120 });
  });

  it('preview returns the PNG body as Blob', async () => {
    mockFetch([new Response(new Uint8Array([137, 80, 78, 71]), { headers: { 'Content-Type': 'image/png' } })]);
    const b = await api.previewEditorPage('3f2504e0-4f89-41d3-9a0c-0305e82c3301', 0, { rotate: 90 });
    expect(b.type).toBe('image/png');
    expect(b.size).toBe(4);
  });

  it('204 resolves to undefined', async () => {
    mockFetch([empty()]);
    await expect(api.deleteBook(1)).resolves.toBeUndefined();
  });
});

describe('401 handling', () => {
  it('redirects to #/login with next', async () => {
    window.location.hash = '#/buecher/3';
    mockFetch([err(401, 'unauthorized', 'Bitte anmelden')]);
    await expect(api.listMarches(3)).rejects.toBeInstanceOf(ApiError);
    expect(window.location.hash).toBe('#/login?next=' + encodeURIComponent('/buecher/3'));
  });

  it('does not redirect for a failed login attempt', async () => {
    window.location.hash = '#/login';
    mockFetch([err(401, 'invalid_credentials')]);
    await expect(api.login('a', 'b')).rejects.toMatchObject({ status: 401 });
    expect(window.location.hash).toBe('#/login');
  });

  it('does not nest next when already on login', async () => {
    window.location.hash = '#/login?next=%2Fgeraete';
    mockFetch([err(401, 'unauthorized')]);
    await api.listDevices().catch(() => {});
    expect(window.location.hash).toBe('#/login?next=%2Fgeraete');
  });

  it('uses a custom handler when set', async () => {
    const h = vi.fn();
    api.setUnauthorizedHandler(h);
    mockFetch([err(401, 'unauthorized')]);
    await api.listDevices().catch(() => {});
    expect(h).toHaveBeenCalledWith('/buecher');
  });
});

describe('auth', () => {
  it('login posts credentials as JSON', async () => {
    const calls = mockFetch([empty()]);
    await api.login('kapellmeister', 'geheim123');
    expect(calls[0].url).toBe('/api/auth/login');
    expect(calls[0].init.method).toBe('POST');
    expect(JSON.parse(calls[0].init.body as string)).toEqual({ username: 'kapellmeister', password: 'geheim123' });
    expect((calls[0].init.headers as Record<string, string>)['Content-Type']).toBe('application/json');
  });

  it('me returns the user', async () => {
    mockFetch([json({ username: 'kapellmeister' })]);
    await expect(api.me()).resolves.toEqual({ username: 'kapellmeister' });
  });
});
