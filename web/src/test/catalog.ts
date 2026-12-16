import raw from '../../../shared/instruments.json';
import { setCatalog, type Catalog } from '../lib/catalog';

export function useRealCatalog(): void {
  setCatalog(raw as Catalog);
}
