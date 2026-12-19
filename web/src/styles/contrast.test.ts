import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { contrastRatio } from '../lib/contrast';

const tokensCss = readFileSync(resolve(__dirname, 'tokens.css'), 'utf8');

function block(selector: RegExp): Record<string, string> {
  const m = tokensCss.match(selector);
  if (!m) throw new Error('Token-Block fehlt: ' + selector);
  const vars: Record<string, string> = {};
  for (const [, name, value] of m[1].matchAll(/--([\w-]+)\s*:\s*([^;]+);/g)) vars[name] = value.trim();
  return vars;
}

const light = block(/:root\s*\{([^}]*)\}/);
const dark = { ...light, ...block(/\[data-theme='dark'\]\s*\{([^}]*)\}/) };

// Jede Kombination aus Text-Token und Hintergrund-Token, die in der Oberfläche vorkommt.
const TEXT_ON = {
  text: ['bg', 'surface', 'surface-2', 'sunken', 'accent-soft'],
  'text-muted': ['bg', 'surface', 'surface-2', 'sunken'],
  accent: ['bg', 'surface', 'surface-2', 'sunken'],
  'accent-ink': ['bg', 'surface', 'surface-2', 'accent-soft'],
  'accent-text': ['accent'],
  danger: ['bg', 'surface', 'surface-2', 'danger-bg'],
  success: ['bg', 'surface', 'surface-2', 'success-bg'],
  warn: ['bg', 'surface', 'surface-2', 'warn-bg'],
  link: ['bg', 'surface', 'surface-2'],
  'toast-text': ['toast-bg'],
  'toast-error-text': ['toast-error-bg'],
  'brass-ink': ['brass'],
} as const;

// Nicht-Text-Kontraste (WCAG 1.4.11): Eingabefeld-Rahmen und Fokusring ≥ 3:1.
const UI_ON = {
  'border-strong': ['bg', 'surface', 'surface-2'],
  focus: ['bg', 'surface', 'surface-2', 'sunken'],
} as const;

for (const [themeName, t] of [
  ['hell', light],
  ['dunkel', dark],
] as const) {
  describe(`Kontraste ${themeName}`, () => {
    for (const [fg, bgs] of Object.entries(TEXT_ON)) {
      for (const bg of bgs) {
        it(`--${fg} auf --${bg} ≥ 4.5:1`, () => {
          expect(t[fg], `--${fg} fehlt`).toBeDefined();
          expect(t[bg], `--${bg} fehlt`).toBeDefined();
          expect(contrastRatio(t[fg], t[bg])).toBeGreaterThanOrEqual(4.5);
        });
      }
    }
    for (const [fg, bgs] of Object.entries(UI_ON)) {
      for (const bg of bgs) {
        it(`--${fg} auf --${bg} ≥ 3:1`, () => {
          expect(contrastRatio(t[fg], t[bg])).toBeGreaterThanOrEqual(3);
        });
      }
    }
  });
}

describe('Token-Grundwerte (Moos/Senf, aus dem Logo)', () => {
  it('helles Theme', () => {
    expect(light.bg).toBe('#f2f4ee');
    expect(light.surface).toBe('#ffffff');
    expect(light.accent).toBe('#34502a');
    expect(light.brass).toBe('#ecbd4c');
  });
});
