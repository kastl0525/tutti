import { vi } from 'vitest';

export type Handler = (req: { method: string; url: string; body: unknown }) => Response | Promise<Response>;

export const json = (body: unknown, status = 200, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', ...headers } });
export const noContent = () => new Response(null, { status: 204 });
export const apiError = (status: number, code: string, message = 'Fehler', headers: Record<string, string> = {}) =>
  json({ error: { code, message } }, status, headers);

/**
 * Ersetzt fetch durch eine Routen-Tabelle "METHOD /pfad" → Handler/Antwort.
 * Unbekannte Routen liefern 404 und werden protokolliert.
 */
export function mockApi(routes: Record<string, Handler | Response | unknown>) {
  const calls: { method: string; url: string; body: unknown }[] = [];
  const fn = vi.fn(async (input: string | URL | Request, init: RequestInit = {}) => {
    const url = String(input);
    const method = (init.method ?? 'GET').toUpperCase();
    let body: unknown = init.body;
    if (typeof body === 'string') {
      try {
        body = JSON.parse(body);
      } catch {
        /* roh lassen */
      }
    }
    const req = { method, url, body };
    calls.push(req);
    const key = `${method} ${url.split('?')[0]}`;
    const r = routes[key];
    if (r === undefined) return apiError(404, 'not_found', `Unerwartet: ${key}`);
    if (typeof r === 'function') return (r as Handler)(req);
    if (r instanceof Response) return r.clone();
    return json(r);
  });
  vi.stubGlobal('fetch', fn);
  return { calls, fn, routes };
}
