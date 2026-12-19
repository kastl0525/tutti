import { describe, it, expect, afterEach } from 'vitest';
import { render, screen, cleanup, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import PocketBookInstall from './PocketBookInstall.svelte';
import { mockApi, json, apiError } from '../test/fetch';
import { expectNoA11yViolations } from '../test/axe';

const fresh = { root: 'F:\\', label: 'F:\\', app: 'missing', icon: false, in_bar: false };

afterEach(cleanup);

describe('PocketBookInstall', () => {
  it('explains how to connect when no PocketBook is attached', async () => {
    mockApi({ 'GET /api/pocketbook': { bundled: true, devices: [] } });
    render(PocketBookInstall);
    expect(await screen.findByText(/Kein PocketBook per USB angeschlossen/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Erneut suchen' })).toBeInTheDocument();
    await expectNoA11yViolations();
  });

  it('installs with the bottom bar by default and tells what to do next', async () => {
    const api = mockApi({
      'GET /api/pocketbook': { bundled: true, devices: [fresh] },
      'POST /api/pocketbook/install': json({ device: { ...fresh, app: 'current', icon: true, in_bar: true } }),
    });
    render(PocketBookInstall);
    expect(await screen.findByText('Tutti ist noch nicht installiert')).toBeInTheDocument();
    const bar = screen.getByRole('checkbox', { name: /Bodenleiste/ });
    expect(bar).toBeChecked();
    await userEvent.click(screen.getByRole('button', { name: 'Tutti installieren auf F:\\' }));
    expect(await screen.findByText('Tutti ist aktuell')).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(/auswerfen und neu starten/);
    expect(api.calls.at(-1)?.body).toEqual({ root: 'F:\\', add_to_bar: true });
    await expectNoA11yViolations();
  });

  it('can leave the bottom bar alone', async () => {
    const api = mockApi({
      'GET /api/pocketbook': { bundled: true, devices: [fresh] },
      'POST /api/pocketbook/install': json({ device: { ...fresh, app: 'current', icon: true } }),
    });
    render(PocketBookInstall);
    await userEvent.click(await screen.findByRole('checkbox', { name: /Bodenleiste/ }));
    await userEvent.click(screen.getByRole('button', { name: 'Tutti installieren auf F:\\' }));
    await waitFor(() => expect(api.calls.at(-1)?.body).toEqual({ root: 'F:\\', add_to_bar: false }));
  });

  it('offers an update for an outdated app', async () => {
    mockApi({ 'GET /api/pocketbook': { bundled: true, devices: [{ ...fresh, app: 'outdated', icon: true, in_bar: true }] } });
    render(PocketBookInstall);
    expect(await screen.findByRole('button', { name: 'Tutti aktualisieren auf F:\\' })).toBeInTheDocument();
    expect(screen.getByText('Ältere Tutti-Version installiert')).toBeInTheDocument();
  });

  it('shows install errors', async () => {
    mockApi({
      'GET /api/pocketbook': { bundled: true, devices: [fresh] },
      'POST /api/pocketbook/install': apiError(409, 'install_failed', 'view.json auf dem PocketBook ist nicht lesbar'),
    });
    render(PocketBookInstall);
    await userEvent.click(await screen.findByRole('button', { name: 'Tutti installieren auf F:\\' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('view.json auf dem PocketBook ist nicht lesbar');
  });

  it('says when this server build has no app to install', async () => {
    mockApi({ 'GET /api/pocketbook': { bundled: false, devices: [fresh] } });
    render(PocketBookInstall);
    expect(await screen.findByText(/enthält keine PocketBook-App/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /installieren auf/ })).toBeNull();
  });
});
