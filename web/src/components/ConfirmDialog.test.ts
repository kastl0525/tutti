import { describe, it, expect, afterEach } from 'vitest';
import { render, screen, cleanup } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { tick } from 'svelte';
import ConfirmDialog from './ConfirmDialog.svelte';
import { confirm } from '../lib/stores/dialog';
import { expectNoA11yViolations } from '../test/axe';

afterEach(() => {
  cleanup();
  document.body.innerHTML = '';
});

function setup() {
  const opener = document.createElement('button');
  opener.textContent = 'Öffnen';
  document.body.appendChild(opener);
  opener.focus();
  render(ConfirmDialog);
  return opener;
}

describe('ConfirmDialog', () => {
  it('shows title and text, resolves true on confirm', async () => {
    setup();
    const p = confirm('Buch löschen?', '„Gruß aus Seeham" und alle Märsche werden gelöscht.');
    await tick();
    const dlg = screen.getByRole('dialog', { name: 'Buch löschen?' });
    expect(dlg).toHaveAttribute('aria-modal', 'true');
    expect(dlg).toHaveAccessibleDescription('„Gruß aus Seeham" und alle Märsche werden gelöscht.');
    await userEvent.click(screen.getByRole('button', { name: 'Löschen' }));
    await expect(p).resolves.toBe(true);
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('Esc resolves false and focus returns to the opener', async () => {
    const opener = setup();
    const p = confirm('Gerät löschen?', 'Text');
    await tick();
    expect(screen.getByRole('dialog')).toContainElement(document.activeElement as HTMLElement);
    await userEvent.keyboard('{Escape}');
    await expect(p).resolves.toBe(false);
    await tick();
    expect(document.activeElement).toBe(opener);
  });

  it('keeps focus inside (Tab wraps around)', async () => {
    setup();
    confirm('Titel', 'Text', 'Entfernen');
    await tick();
    const dlg = screen.getByRole('dialog');
    for (let i = 0; i < 5; i++) {
      await userEvent.tab();
      expect(dlg).toContainElement(document.activeElement as HTMLElement);
    }
    for (let i = 0; i < 5; i++) {
      await userEvent.tab({ shift: true });
      expect(dlg).toContainElement(document.activeElement as HTMLElement);
    }
    expect(screen.getByRole('button', { name: 'Entfernen' })).toBeInTheDocument();
  });

  it('cancel button resolves false', async () => {
    setup();
    const p = confirm('Titel', 'Text');
    await tick();
    await userEvent.click(screen.getByRole('button', { name: 'Abbrechen' }));
    await expect(p).resolves.toBe(false);
  });

  it('has no axe violations', async () => {
    setup();
    confirm('Titel', 'Text');
    await tick();
    await expectNoA11yViolations();
  });
});
