// Instrument-Katalog: wird einmal von /api/catalog geladen (Quelle: shared/instruments.json).
// Die App rendert ihre Seiten erst, wenn loadCatalog() erfolgreich war; danach sind
// alle Abfragen synchron.

export interface Instrument {
  id: string;
  register: string;
  stimme: string;
  short: string;
  group: string;
  color: string;
}

export interface Group {
  id: string;
  label: string;
}

export interface CatalogGroup extends Group {
  instruments: Instrument[];
}

export interface Catalog {
  instruments: Instrument[];
  groups: Group[];
}

const FALLBACK_COLOR = '#6b645a';

// Der Katalog nutzt ASCII-Schreibweisen (Ordnernamen aus v1); für die Anzeige
// werden die bekannten Wörter mit Umlaut/ß geschrieben.
const DISPLAY: Record<string, string> = {
  Floete: 'Flöte',
  Fluegelhorn: 'Flügelhorn',
  Grosse: 'Große',
};

let pending: Promise<Catalog> | null = null;
let data: Catalog = { instruments: [], groups: [] };
let byId = new Map<string, Instrument>();
let order = new Map<string, number>();

function apply(c: Catalog): Catalog {
  data = c;
  byId = new Map(c.instruments.map((i) => [i.id, i]));
  order = new Map(c.instruments.map((i, n) => [i.id, n]));
  return c;
}

export function loadCatalog(): Promise<Catalog> {
  if (!pending) {
    pending = fetch('/api/catalog', { headers: { Accept: 'application/json' } })
      .then(async (res) => {
        if (!res.ok) throw new Error(`Katalog konnte nicht geladen werden (HTTP ${res.status})`);
        return apply((await res.json()) as Catalog);
      })
      .catch((e) => {
        pending = null;
        throw e;
      });
  }
  return pending;
}

/** Nur für Tests. */
export function resetCatalog(): void {
  pending = null;
  apply({ instruments: [], groups: [] });
}

/** Für Tests und Storybook-artige Fixtures: Katalog direkt setzen. */
export function setCatalog(c: Catalog): void {
  pending = Promise.resolve(apply(c));
}

export const instruments = (): Instrument[] => data.instruments;

export function groups(): CatalogGroup[] {
  return data.groups.map((g) => ({ ...g, instruments: data.instruments.filter((i) => i.group === g.id) }));
}

export const has = (id: string): boolean => byId.has(id);
export const get = (id: string): Instrument | undefined => byId.get(id);

function words(s: string): string {
  return s
    .split('_')
    .map((w) => DISPLAY[w] ?? w)
    .join(' ');
}

export function label(id: string): string {
  const i = byId.get(id);
  return i ? `${words(i.register)} ${words(i.stimme)}` : words(id);
}

export function shortLabel(id: string): string {
  return byId.get(id)?.short ?? words(id);
}

export function color(id: string): string {
  return byId.get(id)?.color ?? FALLBACK_COLOR;
}

export function sortByCatalog(ids: string[]): string[] {
  return ids.slice().sort((a, b) => (order.get(a) ?? 1e6) - (order.get(b) ?? 1e6) || a.localeCompare(b));
}
