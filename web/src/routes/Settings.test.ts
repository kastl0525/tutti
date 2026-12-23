import { describe, it, expect, afterEach } from 'vitest';
import { render, screen, cleanup, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import Settings from './Settings.svelte';
import { mockApi, json, apiError } from '../test/fetch';
import { expectNoA11yViolations } from '../test/axe';

afterEach(() => cleanup());

const base = {
  last: '2026-12-21T03:00:00',
  last_size: 52_000_000,
  count: 5,
  keep: 7,
  dir: 'C:\\tutti\\backups',
  copy_dir: null,
  copy: null,
};

describe('Einstellungen', () => {
  it('zeigt die Sicherung und richtet einen zweiten Ort ein', async () => {
    const api = mockApi({
      'GET /api/backup': base,
      'GET /api/autostart': { supported: true, enabled: false },
      'GET /api/version': { version: '2.7.0', api: 2 },
      'PUT /api/backup': (req: { body: unknown }) =>
        (req.body as { copy_dir: string }).copy_dir === 'E:\\Tutti'
          ? json({ ...base, copy_dir: 'E:\\Tutti' })
          : apiError(400, 'invalid', 'Ordner gibt es nicht'),
    });
    render(Settings);
    expect(await screen.findByRole('heading', { name: 'Sicherung' })).toBeInTheDocument();
    expect(screen.getByText(/5 Backups in/)).toHaveTextContent('C:\\tutti\\backups');
    expect(screen.getByText(/Nur auf diesem PC/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Lizenzen' })).toHaveAttribute('href', '/api/licenses');
    const field = screen.getByLabelText('Zweiter Ort');
    await userEvent.type(field, 'X:\\gibtsnicht');
    await userEvent.click(screen.getByRole('button', { name: 'Speichern' }));
    expect(await screen.findByText('Ordner gibt es nicht')).toBeInTheDocument();
    await userEvent.clear(field);
    await userEvent.type(field, 'E:\\Tutti');
    await userEvent.click(screen.getByRole('button', { name: 'Speichern' }));
    expect(await screen.findByText(/Kopie nach/)).toHaveTextContent('E:\\Tutti');
    expect(api.calls.some((c) => c.method === 'PUT' && c.url === '/api/backup')).toBe(true);
    await expectNoA11yViolations();
  });

  it('meldet eine fehlgeschlagene Kopie und sichert auf Knopfdruck', async () => {
    const failed = { ...base, copy_dir: 'E:\\Tutti', copy: { at: '2026-12-21T03:00:01', ok: false, error: 'nicht erreichbar' } };
    mockApi({
      'GET /api/backup': failed,
      'GET /api/autostart': { supported: true, enabled: true },
      'GET /api/version': { version: '2.7.0', api: 2 },
      'POST /api/backup/run': { ...failed, count: 6, copy: { at: '2026-12-21T17:00:00', ok: true, error: '' } },
    });
    render(Settings);
    expect(await screen.findByText(/Kopie fehlgeschlagen: nicht erreichbar/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Jetzt sichern' }));
    expect(await screen.findByText(/6 Backups/)).toBeInTheDocument();
    expect(screen.queryByText(/Kopie fehlgeschlagen/)).not.toBeInTheDocument();
  });

  it('schaltet den Autostart', async () => {
    const api = mockApi({
      'GET /api/backup': base,
      'GET /api/autostart': { supported: true, enabled: false },
      'GET /api/version': { version: '2.7.0', api: 2 },
      'PUT /api/autostart': { supported: true, enabled: true },
    });
    render(Settings);
    const box = await screen.findByRole('checkbox', { name: /Nach der Windows-Anmeldung starten/ });
    expect(box).not.toBeChecked();
    await userEvent.click(box);
    expect(await screen.findByRole('checkbox', { name: /Nach der Windows-Anmeldung starten/ })).toBeChecked();
    expect(api.calls.find((c) => c.method === 'PUT' && c.url === '/api/autostart')?.body).toEqual({ enabled: true });
  });

  it('erklärt, wenn es keinen Autostart gibt', async () => {
    mockApi({
      'GET /api/backup': base,
      'GET /api/autostart': { supported: false, enabled: false },
      'GET /api/version': { version: '0.0.0-dev', api: 2 },
    });
    render(Settings);
    expect(await screen.findByText(/nur für tutti-server.exe unter Windows/)).toBeInTheDocument();
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  });

  it('nimmt den Autostart-Haken nach einem Fehler zurück', async () => {
    mockApi({
      'GET /api/backup': base,
      'GET /api/autostart': { supported: true, enabled: false },
      'GET /api/version': { version: '2.7.0', api: 2 },
      'PUT /api/autostart': apiError(500, 'x', 'Zugriff verweigert'),
    });
    render(Settings);
    const box = await screen.findByRole('checkbox', { name: /Nach der Windows-Anmeldung starten/ });
    await userEvent.click(box);
    await waitFor(() => expect(box).not.toBeChecked());
  });

  it('zeigt ein fehlgeschlagenes Backup, auch nach dem Klick auf Jetzt sichern', async () => {
    const failed = { ...base, failed: { at: '2026-12-22T00:05:00', error: 'Datenträger voll' } };
    let status: object = base;
    mockApi({
      'GET /api/backup': () => json(status),
      'GET /api/autostart': { supported: true, enabled: false },
      'GET /api/version': { version: '2.7.0', api: 2 },
      'POST /api/backup/run': () => {
        status = failed;
        return apiError(500, 'backup_failed', 'Backup fehlgeschlagen: Datenträger voll');
      },
    });
    render(Settings);
    await userEvent.click(await screen.findByRole('button', { name: 'Jetzt sichern' }));
    expect(await screen.findByText(/Letztes Backup fehlgeschlagen: Datenträger voll/)).toBeInTheDocument();
  });
});
