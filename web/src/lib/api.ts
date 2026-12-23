// Typisierter Client für die Admin-API von Tutti v2 (siehe docs/api.md).
// URLs werden ausschließlich aus numerischen IDs, Katalog-IDs und Session-UUIDs
// gebaut – Nutzertexte (Buch-, Marsch-, Gerätenamen) gehen nur im JSON-Body raus.

/** Marschbuch (PocketBook, quer) oder Konzertmappe (Tablet, A4 hoch). */
export type BookKind = 'marsch' | 'konzert';

export interface Book {
  id: number;
  name: string;
  march_count: number;
  lineup_id?: number | null;
  lineup_name?: string | null;
  kind?: BookKind;
}

/** Buch mit wirksamer Besetzung (ohne Variante: alle Stimmen). */
export interface BookDetail extends Book {
  instruments: string[];
}

/** Besetzungsvariante; Bücher sind verknüpft, Änderungen wirken auf alle. */
export interface Lineup {
  id: number;
  name: string;
  instruments: string[];
  book_count: number;
}

/** Eigene Stimme der Kapelle (ID "Eigen_<n>" vom Server). */
export interface CustomInstrument {
  id: string;
  name: string;
  group: string;
}

export interface March {
  id: number;
  book_id?: number;
  name: string;
  label: string;
  position: number;
  part_count: number;
  page_count: number;
  /** Stimmen mit Noten außerhalb der Besetzung des Buchs (ausgeblendet). */
  hidden_part_count?: number;
}

export interface Part {
  instrument: string;
  page_count: number;
}

export interface Page {
  id: number;
  number: number;
  hash: string;
  image_url: string;
}

export type Platform = 'pocketbook' | 'android';

export interface Device {
  id: number;
  serial: string;
  model: string | null;
  name: string | null;
  /** Stimmen des Musikers; ohne Musiker leer. */
  instruments: string[];
  last_seen: string | null;
  created_at?: string;
  musician_id?: number | null;
  musician_name?: string | null;
  platform?: Platform;
  /** Zuletzt gemeldete App-Version (null: noch nie gemeldet, ältere Apps). */
  app_version?: string | null;
}

export interface Musician {
  id: number;
  name: string;
  instruments: string[];
  devices: Device[];
}

/** Per USB am Server-PC angeschlossenes PocketBook. */
export interface PocketBookDrive {
  root: string;
  label: string;
  app: 'missing' | 'outdated' | 'current';
  icon: boolean;
  in_bar: boolean;
  logo: boolean;
}

export type Rotation = 0 | 90 | 180 | 270;
export type Crop = [number, number, number, number];

export interface EditOps {
  rotate?: Rotation;
  crop?: Crop | null;
  brightness?: number;
  contrast?: number;
  sharpen?: boolean;
  bw?: boolean;
  bw_threshold?: number;
}

export interface EditorSession {
  session_id: string;
  pages: { index: number }[];
}

export interface EditorSessionFromPage extends EditorSession {
  source: { march_id: number; instrument: string; number: number };
}

export interface SavePageRequest {
  ops: EditOps;
  march_id: number;
  instrument: string;
  number?: number;
}

export interface SavedPage {
  page_id: number;
  number: number;
  hash: string;
}

export interface VersionInfo {
  version: string;
  api: number;
}

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly retryAfter: number | null;

  constructor(code: string, message: string, status: number, retryAfter: number | null = null) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
    this.retryAfter = retryAfter;
  }
}

// ── 401-Behandlung ──────────────────────────────────────────────────────────

type UnauthorizedHandler = (currentPath: string) => void;
let unauthorizedHandler: UnauthorizedHandler | null = null;

/** Ersetzt die Standard-Weiterleitung zu #/login (z. B. für Tests). */
export function setUnauthorizedHandler(h: UnauthorizedHandler | null): void {
  unauthorizedHandler = h;
}

function currentPath(): string {
  const h = window.location.hash.replace(/^#/, '');
  return h.startsWith('/') ? h : '/' + h;
}

function handleUnauthorized(): void {
  const path = currentPath();
  if (unauthorizedHandler) {
    unauthorizedHandler(path);
    return;
  }
  if (path === '/login' || path.startsWith('/login?')) return;
  window.location.hash = '#/login?next=' + encodeURIComponent(path);
}

// ── Pfad-Bausteine ──────────────────────────────────────────────────────────

const INSTRUMENT_RE = /^[A-Za-z]+(?:_[A-Za-z0-9]+)+$/;
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function id(n: number): number {
  if (typeof n !== 'number' || !Number.isInteger(n) || n <= 0) {
    throw new TypeError(`Ungültige ID: ${String(n)}`);
  }
  return n;
}

function index(n: number): number {
  if (typeof n !== 'number' || !Number.isInteger(n) || n < 0) {
    throw new TypeError(`Ungültiger Seitenindex: ${String(n)}`);
  }
  return n;
}

function instr(s: string): string {
  if (typeof s !== 'string' || !INSTRUMENT_RE.test(s)) {
    throw new TypeError(`Ungültige Instrument-ID: ${String(s)}`);
  }
  return s;
}

function sid(s: string): string {
  if (typeof s !== 'string' || !UUID_RE.test(s)) {
    throw new TypeError(`Ungültige Session-ID: ${String(s)}`);
  }
  return s;
}

// ── Kern ────────────────────────────────────────────────────────────────────

const NO_REDIRECT = new Set(['/api/auth/login']);

async function toApiError(res: Response): Promise<ApiError> {
  const ra = res.headers.get('Retry-After');
  const retryAfter = ra !== null && /^\d+$/.test(ra) ? Number(ra) : null;
  try {
    const body = await res.json();
    const e = body?.error;
    if (e && typeof e.code === 'string' && typeof e.message === 'string') {
      return new ApiError(e.code, e.message, res.status, retryAfter);
    }
  } catch {
    // kein JSON – fällt auf generische Meldung zurück
  }
  return new ApiError(`http_${res.status}`, `Serverfehler (HTTP ${res.status})`, res.status, retryAfter);
}

function request<T>(method: string, path: string, body?: unknown, as: 'json' | 'blob' = 'json'): Promise<T> {
  const init: RequestInit = { method, credentials: 'same-origin', headers: { Accept: 'application/json' } };
  if (body instanceof FormData) {
    init.body = body;
  } else if (body !== undefined) {
    init.headers = { ...(init.headers as Record<string, string>), 'Content-Type': 'application/json' };
    init.body = JSON.stringify(body);
  }
  return send<T>(path, init, as);
}

async function send<T>(path: string, init: RequestInit, as: 'json' | 'blob'): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch {
    throw new ApiError('network', 'Keine Verbindung zum Server', 0);
  }
  if (!res.ok) {
    const e = await toApiError(res);
    if (res.status === 401 && !NO_REDIRECT.has(path)) handleUnauthorized();
    throw e;
  }
  if (res.status === 204) return undefined as T;
  if (as === 'blob') return (await res.blob()) as T;
  const type = res.headers.get('Content-Type') ?? '';
  if (!type.includes('application/json')) return undefined as T;
  return (await res.json()) as T;
}

// ── Öffentlich ──────────────────────────────────────────────────────────────

export const getVersion = () => request<VersionInfo>('GET', '/api/version');

// ── Login ───────────────────────────────────────────────────────────────────

export const login = (username: string, password: string) =>
  request<void>('POST', '/api/auth/login', { username, password });
export const logout = () => request<void>('POST', '/api/auth/logout');
export const me = () => request<{ username: string }>('GET', '/api/auth/me');

// ── Bücher und Märsche ──────────────────────────────────────────────────────

export const listBooks = () => request<Book[]>('GET', '/api/books');
export const createBook = (name: string, lineupId: number | null = null, kind: BookKind = 'marsch') =>
  request<Book>('POST', '/api/books', { name, lineup_id: lineupId, kind });
export const getBook = (bookId: number) => request<BookDetail>('GET', `/api/books/${id(bookId)}`);
export const setBookLineup = (bookId: number, lineupId: number | null) =>
  request<Book>('PATCH', `/api/books/${id(bookId)}`, { lineup_id: lineupId });
export const renameBook = (bookId: number, name: string) =>
  request<Book>('PATCH', `/api/books/${id(bookId)}`, { name });
export const deleteBook = (bookId: number) => request<void>('DELETE', `/api/books/${id(bookId)}`);

export const listMarches = (bookId: number) => request<March[]>('GET', `/api/books/${id(bookId)}/marches`);
export const createMarch = (bookId: number, name: string) =>
  request<March>('POST', `/api/books/${id(bookId)}/marches`, { name });
export const reorderMarches = (bookId: number, marchIds: number[]) =>
  request<March[]>('PUT', `/api/books/${id(bookId)}/marches/order`, { march_ids: marchIds.map(id) });
export const updateMarch = (marchId: number, patch: { name?: string; label?: string }) =>
  request<March>('PATCH', `/api/marches/${id(marchId)}`, patch);
export const deleteMarch = (marchId: number) => request<void>('DELETE', `/api/marches/${id(marchId)}`);

// ── Stimmen und Seiten ──────────────────────────────────────────────────────

export const listParts = (marchId: number) => request<Part[]>('GET', `/api/marches/${id(marchId)}/parts`);
export const listPages = (marchId: number, instrument: string) =>
  request<Page[]>('GET', `/api/marches/${id(marchId)}/parts/${instr(instrument)}`);
export const deletePart = (marchId: number, instrument: string) =>
  request<void>('DELETE', `/api/marches/${id(marchId)}/parts/${instr(instrument)}`);
export const pageImageUrl = (pageId: number) => `/api/pages/${id(pageId)}/image`;
export const deletePage = (pageId: number) => request<void>('DELETE', `/api/pages/${id(pageId)}`);

// ── Editor ──────────────────────────────────────────────────────────────────

export function createEditorSession(file: File): Promise<EditorSession> {
  const fd = new FormData();
  fd.append('file', file, file.name);
  return request<EditorSession>('POST', '/api/editor/sessions', fd);
}
export const editorSessionFromPage = (pageId: number) =>
  request<EditorSessionFromPage>('POST', `/api/editor/sessions/from-page/${id(pageId)}`);
export function editorImageUrl(sessionId: string, i: number, kind: 'original' | 'preview', v?: number): string {
  const url = `/api/editor/sessions/${sid(sessionId)}/pages/${index(i)}/${kind}`;
  return v === undefined ? url : `${url}?v=${encodeURIComponent(String(v))}`;
}
/** Rendert die Vorschau serverseitig (immer vom Original) und liefert das PNG direkt. */
export const previewEditorPage = (sessionId: string, i: number, ops: EditOps, format: BookKind = 'marsch') =>
  request<Blob>('POST', `/api/editor/sessions/${sid(sessionId)}/pages/${index(i)}/preview`, { ops, format }, 'blob');
export const saveEditorPage = (sessionId: string, i: number, req: SavePageRequest) =>
  request<SavedPage>('POST', `/api/editor/sessions/${sid(sessionId)}/pages/${index(i)}/save`, {
    ...req,
    march_id: id(req.march_id),
    instrument: instr(req.instrument),
  });
export const closeEditorSession = (sessionId: string) =>
  request<void>('DELETE', `/api/editor/sessions/${sid(sessionId)}`);

// ── Musiker und Geräte ──────────────────────────────────────────────────────

export const listDevices = () => request<Device[]>('GET', '/api/devices');
export const renameDevice = (deviceId: number, name: string) =>
  request<Device>('PATCH', `/api/devices/${id(deviceId)}`, { name });
export const assignDevice = (deviceId: number, musicianId: number | null) =>
  request<Device>('PATCH', `/api/devices/${id(deviceId)}`, {
    musician_id: musicianId === null ? null : id(musicianId),
  });
export const deleteDevice = (deviceId: number) => request<void>('DELETE', `/api/devices/${id(deviceId)}`);

export const listMusicians = () => request<Musician[]>('GET', '/api/musicians');
export const createMusician = (name: string) => request<Musician>('POST', '/api/musicians', { name });
export const renameMusician = (musicianId: number, name: string) =>
  request<Musician>('PATCH', `/api/musicians/${id(musicianId)}`, { name });
export const setMusicianInstruments = (musicianId: number, instruments: string[]) =>
  request<Musician>('PUT', `/api/musicians/${id(musicianId)}/instruments`, {
    instruments: instruments.map(instr),
  });
export const deleteMusician = (musicianId: number) => request<void>('DELETE', `/api/musicians/${id(musicianId)}`);

// ---- PocketBook per USB ----

export const listPocketBooks = () =>
  request<{ bundled: boolean; band_logo: boolean; devices: PocketBookDrive[] }>('GET', '/api/pocketbook');
export const installOnPocketBook = (root: string, addToBar: boolean, setLogo: boolean) =>
  request<{ device: PocketBookDrive }>('POST', '/api/pocketbook/install', {
    root,
    add_to_bar: addToBar,
    set_logo: setLogo,
  });
export const BAND_LOGO_URL = '/api/pocketbook/logo';
export function uploadBandLogo(file: File) {
  const fd = new FormData();
  fd.append('file', file, file.name);
  return request<{ band_logo: boolean }>('PUT', BAND_LOGO_URL, fd);
}
export const deleteBandLogo = () => request<void>('DELETE', BAND_LOGO_URL);

// ---- Besetzungen und eigene Stimmen ----

export const listLineups = () => request<Lineup[]>('GET', '/api/lineups');
export const createLineup = (name: string, instruments: string[]) =>
  request<Lineup>('POST', '/api/lineups', { name, instruments });
export const updateLineup = (lineupId: number, change: { name?: string; instruments?: string[] }) =>
  request<Lineup>('PUT', `/api/lineups/${id(lineupId)}`, change);
export const deleteLineup = (lineupId: number) => request<void>('DELETE', `/api/lineups/${id(lineupId)}`);

export const listCustomInstruments = () => request<CustomInstrument[]>('GET', '/api/instruments');
export const createCustomInstrument = (name: string, group: string) =>
  request<CustomInstrument>('POST', '/api/instruments', { name, group });
export const updateCustomInstrument = (instrumentId: string, change: { name?: string; group?: string }) =>
  request<CustomInstrument>('PATCH', `/api/instruments/${encodeURIComponent(instrumentId)}`, change);
export const deleteCustomInstrument = (instrumentId: string) =>
  request<void>('DELETE', `/api/instruments/${encodeURIComponent(instrumentId)}`);

// ---- Einstellungen: Sicherung und Autostart ----

export interface BackupStatus {
  last: string | null;
  last_size: number;
  count: number;
  keep: number;
  dir: string;
  copy_dir: string | null;
  copy: { at: string; ok: boolean; error: string } | null;
  /** Letztes Backup gescheitert (null: alles gut, fehlt bei älteren Servern). */
  failed?: { at: string; error: string } | null;
}

export interface AutostartState {
  supported: boolean;
  enabled: boolean;
}

export const getBackup = () => request<BackupStatus>('GET', '/api/backup');
export const setBackupCopyDir = (copyDir: string | null) => request<BackupStatus>('PUT', '/api/backup', { copy_dir: copyDir });
export const runBackup = () => request<BackupStatus>('POST', '/api/backup/run');
export const getAutostart = () => request<AutostartState>('GET', '/api/autostart');
export const setAutostart = (enabled: boolean) => request<AutostartState>('PUT', '/api/autostart', { enabled });
