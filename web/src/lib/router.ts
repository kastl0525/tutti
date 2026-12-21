// Hash-Router: #/login, #/uebersicht, #/buecher, #/buecher/:bookId, #/maersche/:marchId,
// #/konzertmappen, #/hochladen, #/editor/:sid, #/musiker (alt: #/geraete), #/besetzungen, #/einstellungen. Optionaler Verlassen-Schutz (Editor).
import { writable, type Readable } from 'svelte/store';

export type RouteName =
  | 'login'
  | 'home'
  | 'books'
  | 'book'
  | 'march'
  | 'upload'
  | 'editor'
  | 'concerts'
  | 'musicians'
  | 'lineups'
  | 'settings'
  | 'notfound';

export interface Route {
  name: RouteName;
  path: string;
  params: { bookId?: number; marchId?: number; sid?: string };
  query: Record<string, string>;
}

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const ID_RE = /^[1-9]\d{0,15}$/;

export const DEFAULT_PATH = '/uebersicht';

export function parse(hash: string): Route {
  let full = hash.replace(/^#/, '');
  if (!full.startsWith('/')) full = '/' + full;
  const [pathPart, queryPart = ''] = full.split('?', 2);
  const query: Record<string, string> = {};
  for (const [k, v] of new URLSearchParams(queryPart)) query[k] = v;
  const segs = pathPart.split('/').filter(Boolean);
  const r = (name: RouteName, params: Route['params'] = {}): Route => ({ name, path: pathPart, params, query });

  if (segs.length === 0) return r('home');
  const [a, b, ...rest] = segs;
  if (rest.length) return r('notfound');
  if (b === undefined) {
    switch (a) {
      case 'login':
        return r('login');
      case 'uebersicht':
        return r('home');
      case 'buecher':
        return r('books');
      case 'hochladen':
        return r('upload');
      case 'konzertmappen':
        return r('concerts');
      case 'musiker':
      case 'geraete':
        return r('musicians');
      case 'besetzungen':
        return r('lineups');
      case 'einstellungen':
        return r('settings');
    }
    return r('notfound');
  }
  if (a === 'buecher' && ID_RE.test(b)) return r('book', { bookId: Number(b) });
  if (a === 'maersche' && ID_RE.test(b)) return r('march', { marchId: Number(b) });
  if (a === 'editor' && UUID_RE.test(b)) return r('editor', { sid: b });
  return r('notfound');
}

/** Nur interne, bekannte Pfade als Ziel nach dem Login zulassen. */
export function safeNext(next: string | null | undefined): string {
  if (!next || !next.startsWith('/') || next.startsWith('//') || next.includes('\\')) return DEFAULT_PATH;
  const r = parse(next);
  if (r.name === 'notfound' || r.name === 'login') return DEFAULT_PATH;
  return next;
}

type LeaveGuard = (to: Route) => boolean | Promise<boolean>;
let guard: LeaveGuard | null = null;
let currentHash = typeof window !== 'undefined' ? window.location.hash : '';

export function setLeaveGuard(g: LeaveGuard | null): void {
  guard = g;
}

const store = writable<Route>(parse(currentHash));
export const route: Readable<Route> = { subscribe: store.subscribe };

let checking = false;

async function onHashChange(): Promise<void> {
  const next = window.location.hash;
  if (next === currentHash || checking) return;
  const to = parse(next);
  if (guard) {
    checking = true;
    let ok: boolean;
    try {
      ok = await guard(to);
    } catch {
      ok = false;
    } finally {
      checking = false;
    }
    if (!ok) {
      // Zurück auf den alten Hash, ohne erneut zu prüfen.
      history.replaceState(history.state, '', currentHash || '#' + DEFAULT_PATH);
      return;
    }
  }
  currentHash = window.location.hash;
  store.set(parse(currentHash));
}

if (typeof window !== 'undefined') {
  window.addEventListener('hashchange', () => void onHashChange());
}

export function navigate(path: string, opts: { replace?: boolean } = {}): void {
  const hash = '#' + path;
  if (opts.replace && !guard) {
    history.replaceState(history.state, '', hash);
    currentHash = hash;
    store.set(parse(hash));
    return;
  }
  if (window.location.hash === hash) {
    // gleicher Pfad: trotzdem neu auswerten (z. B. nach Test-Manipulation)
    currentHash = hash;
    store.set(parse(hash));
    return;
  }
  window.location.hash = hash;
  // jsdom und alte Browser feuern hashchange asynchron – direkt auswerten.
  void onHashChange();
}

/** Für Tests: Router-Zustand an den aktuellen Hash angleichen. */
export function syncFromLocation(): void {
  currentHash = window.location.hash;
  store.set(parse(currentHash));
}
