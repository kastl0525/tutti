import { describe, it, expect } from 'vitest';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';

// Schutz gegen typische KI-Design-Muster (sloppatterns.com): Monospace als Kostüm (A104),
// schreiende Großbuchstaben-Labels (A23), Serife als Premium-Abkürzung (A107), Creme-Reflex (A21).
const root = resolve(__dirname, '..');
function files(dir: string): string[] {
  return readdirSync(dir).flatMap((n) => {
    const p = join(dir, n);
    if (statSync(p).isDirectory()) return files(p);
    return /\.(svelte|css)$/.test(n) ? [p] : [];
  });
}
const sources = files(root).map((p) => [p, readFileSync(p, 'utf8')] as const);

describe('Anti-Slop', () => {
  it.each([
    ['Monospace', /font-mono|monospace|class="[^"]*\bmono\b/],
    ['Großbuchstaben-Labels', /text-transform:\s*uppercase/],
    ['Serifenschrift', /Spectral|Georgia|serif['"]?\s*[;,]/],
    ['Creme-Hintergrund', /#ece9e2|#f7f4ee|#f4f1ea/i],
  ])('kein %s', (_name, re) => {
    const hits = sources.filter(([, src]) => re.test(src.replace(/sans-serif/g, ''))).map(([p]) => p.slice(root.length));
    expect(hits).toEqual([]);
  });
  it('Fließtext mindestens 16px', () => {
    const base = readFileSync(join(root, 'styles/base.css'), 'utf8');
    const tokens = readFileSync(join(root, 'styles/tokens.css'), 'utf8');
    expect(base).toMatch(/body\s*\{[^}]*font-size:\s*var\(--fs-body\)/);
    expect(tokens).toMatch(/--fs-body:\s*16px/);
  });
});
