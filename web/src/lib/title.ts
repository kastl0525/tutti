/** Seitentitel im Format "<Seite> — Tutti". */
export function setTitle(page: string): void {
  document.title = page ? `${page} — Tutti` : 'Tutti';
}
