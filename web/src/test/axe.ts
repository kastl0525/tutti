import axe from 'axe-core';
import { expect } from 'vitest';

/**
 * axe-core gegen WCAG 2.1 A/AA. color-contrast braucht echtes Layout und läuft
 * in jsdom nicht – Kontraste prüft styles/contrast.test.ts direkt an den Tokens.
 */
export async function expectNoA11yViolations(el: Element = document.body): Promise<void> {
  const res = await axe.run(el, {
    runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'] },
    rules: { 'color-contrast': { enabled: false } },
  });
  const msgs = res.violations.map(
    (v) => `${v.id}: ${v.help}\n  ${v.nodes.map((n) => n.html).join('\n  ')}`,
  );
  expect(msgs).toEqual([]);
}
