import { describe, it, expect, afterEach } from 'vitest';
import { render, screen, cleanup, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import PocketBookInstall from './PocketBookInstall.svelte';
import { mockApi, json, apiError, noContent } from '../test/fetch';
import { expectNoA11yViolations } from '../test/axe';

const fresh = { root: 'F:\\', label: 'F:\\', app: 'missing', icon: false, in_bar: false, logo: false };

afterEach(cleanup);

describe('PocketBookInstall', () => {
  it('explains how to connect when no PocketBook is attached', async () => {
    mockApi({ 'GET /api/pocketbook': { bundled: true, band_logo: false, devices: [] } });
    render(PocketBookInstall);
    expect(await screen.findByText(/Kein PocketBook per USB angeschlossen/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Erneut suchen' })).toBeInTheDocument();
    await expectNoA11yViolations();
  });

  it('installs with the bottom bar by default and tells what to do next', async () => {
    const api = mockApi({
      'GET /api/pocketbook': { bundled: true, band_logo: false, devices: [fresh] },
      'POST /api/pocketbook/install': json({ device: { ...fresh, app: 'current', icon: true, in_bar: true } }),
    });
    render(PocketBookInstall);
    expect(await screen.findByText('Tutti ist noch nicht installiert')).toBeInTheDocument();
    const bar = screen.getByRole('checkbox', { name: /Bodenleiste/ });
    expect(bar).toBeChecked();
    await userEvent.click(screen.getByRole('button', { name: 'Tutti installieren auf F:\\' }));
    expect(await screen.findByText('Tutti ist aktuell')).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(/auswerfen und neu starten/);
    expect(api.calls.at(-1)?.body).toEqual({ root: 'F:\\', add_to_bar: true, set_logo: false });
    await expectNoA11yViolations();
  });

  it('can leave the bottom bar alone', async () => {
    const api = mockApi({
      'GET /api/pocketbook': { bundled: true, band_logo: false, devices: [fresh] },
      'POST /api/pocketbook/install': json({ device: { ...fresh, app: 'current', icon: true } }),
    });
    render(PocketBookInstall);
    await userEvent.click(await screen.findByRole('checkbox', { name: /Bodenleiste/ }));
    await userEvent.click(screen.getByRole('button', { name: 'Tutti installieren auf F:\\' }));
    await waitFor(() => expect(api.calls.at(-1)?.body).toEqual({ root: 'F:\\', add_to_bar: false, set_logo: false }));
  });

  it('offers an update for an outdated app', async () => {
    mockApi({ 'GET /api/pocketbook': { bundled: true, band_logo: false, devices: [{ ...fresh, app: 'outdated', icon: true, in_bar: true }] } });
    render(PocketBookInstall);
    expect(await screen.findByRole('button', { name: 'Tutti aktualisieren auf F:\\' })).toBeInTheDocument();
    expect(screen.getByText('Ältere Tutti-Version installiert')).toBeInTheDocument();
  });

  it('shows install errors', async () => {
    mockApi({
      'GET /api/pocketbook': { bundled: true, band_logo: false, devices: [fresh] },
      'POST /api/pocketbook/install': apiError(409, 'install_failed', 'view.json auf dem PocketBook ist nicht lesbar'),
    });
    render(PocketBookInstall);
    await userEvent.click(await screen.findByRole('button', { name: 'Tutti installieren auf F:\\' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('view.json auf dem PocketBook ist nicht lesbar');
  });

  it('says when this server build has no app to install', async () => {
    mockApi({ 'GET /api/pocketbook': { bundled: false, band_logo: false, devices: [fresh] } });
    render(PocketBookInstall);
    expect(await screen.findByText(/enthält keine PocketBook-App/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /installieren auf/ })).toBeNull();
  });

  it('uploads a band logo and then offers it as the switch-off picture', async () => {
    const api = mockApi({
      'GET /api/pocketbook': { bundled: true, band_logo: false, devices: [fresh] },
      'PUT /api/pocketbook/logo': json({ band_logo: true }),
      'POST /api/pocketbook/install': json({ device: { ...fresh, app: 'current', icon: true, in_bar: true, logo: true } }),
    });
    render(PocketBookInstall);
    const input = await screen.findByLabelText('Kapellen-Logo hochladen');
    expect(screen.queryByRole('checkbox', { name: /Ausschaltbild/ })).toBeNull();
    await userEvent.upload(input, new File(['png'], 'kapelle.png', { type: 'image/png' }));
    expect(await screen.findByRole('img', { name: 'Kapellen-Logo' })).toBeInTheDocument();
    const logo = screen.getByRole('checkbox', { name: /Ausschaltbild/ });
    expect(logo).toBeChecked();
    await userEvent.click(screen.getByRole('button', { name: 'Tutti installieren auf F:\\' }));
    await waitFor(() =>
      expect(api.calls.at(-1)?.body).toEqual({ root: 'F:\\', add_to_bar: true, set_logo: true }),
    );
    expect(await screen.findByText('Kapellen-Logo ist gesetzt')).toBeInTheDocument();
    await expectNoA11yViolations();
  });

  it('removes the band logo', async () => {
    const api = mockApi({
      'GET /api/pocketbook': { bundled: true, band_logo: true, devices: [] },
      'DELETE /api/pocketbook/logo': noContent(),
    });
    render(PocketBookInstall);
    await userEvent.click(await screen.findByRole('button', { name: 'Logo entfernen' }));
    expect(await screen.findByLabelText('Kapellen-Logo hochladen')).toBeInTheDocument();
    expect(api.calls.some((c) => c.method === 'DELETE')).toBe(true);
  });

  it('shows why a logo was rejected', async () => {
    mockApi({
      'GET /api/pocketbook': { bundled: true, band_logo: false, devices: [] },
      'PUT /api/pocketbook/logo': apiError(400, 'invalid_image', 'Kein lesbares Bild (PNG, JPG oder BMP).'),
    });
    render(PocketBookInstall);
    await userEvent.upload(await screen.findByLabelText('Kapellen-Logo hochladen'), new File(['x'], 'x.png', { type: 'image/png' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Kein lesbares Bild');
  });
});
