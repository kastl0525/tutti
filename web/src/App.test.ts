import { describe, it, expect, afterEach, beforeEach } from 'vitest';
import { render, screen, cleanup, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import raw from '../../shared/instruments.json';
import App from './App.svelte';
import { mockApi, json, apiError, noContent } from './test/fetch';
import { expectNoA11yViolations } from './test/axe';
import { resetCatalog } from './lib/catalog';
import { session } from './lib/stores/session';

const base = {
  'GET /api/catalog': raw,
  'GET /api/version': { version: '2.0.0', api: 2 },
  'GET /api/auth/me': { username: 'kapellmeister' },
  'GET /api/books': [],
  'GET /api/devices': [],
};

beforeEach(() => {
  resetCatalog();
  session.set({ status: 'loading' });
});
afterEach(() => cleanup());

describe('App shell', () => {
  it('renders navigation, main landmark and title', async () => {
    window.location.hash = '#/buecher';
    mockApi(base);
    render(App);
    const nav = await screen.findByRole('navigation', { name: 'Hauptnavigation' });
    expect(nav).toBeInTheDocument();
    const current = screen.getByRole('link', { name: 'Marschbücher' });
    expect(current).toHaveAttribute('aria-current', 'page');
    expect(screen.getByRole('link', { name: 'Musiker' })).not.toHaveAttribute('aria-current');
    expect(screen.getByRole('link', { name: 'Besetzungen' })).toHaveAttribute('href', '#/besetzungen');
    expect(screen.getByRole('main')).toBeInTheDocument();
    await waitFor(() => expect(document.title).toBe('Marschbücher — Tutti'));
    expect(await screen.findByText(/Server 2\.0\.0/)).toBeInTheDocument();
  });

  it('skip link focuses main without changing the route', async () => {
    window.location.hash = '#/buecher';
    mockApi(base);
    render(App);
    await screen.findByRole('navigation', { name: 'Hauptnavigation' });
    await userEvent.click(screen.getByRole('link', { name: 'Zum Inhalt springen' }));
    expect(document.activeElement).toBe(screen.getByRole('main'));
    expect(window.location.hash).toBe('#/buecher');
  });

  it('has no axe violations', async () => {
    window.location.hash = '#/buecher';
    mockApi(base);
    render(App);
    await screen.findByRole('navigation', { name: 'Hauptnavigation' });
    await expectNoA11yViolations();
  });

  it('without session redirects to login with next', async () => {
    window.location.hash = '#/geraete';
    mockApi({ ...base, 'GET /api/auth/me': apiError(401, 'unauthorized', 'Bitte anmelden') });
    render(App);
    await screen.findByRole('button', { name: 'Anmelden' });
    expect(window.location.hash).toBe('#/login?next=%2Fgeraete');
    expect(screen.queryByRole('navigation', { name: 'Hauptnavigation' })).toBeNull();
  });

  it('503 not_configured points to the Tutti window', async () => {
    window.location.hash = '#/buecher';
    mockApi({ ...base, 'GET /api/auth/me': apiError(503, 'not_configured', 'Kein Passwort gesetzt.') });
    render(App);
    expect(await screen.findByRole('alert')).toHaveTextContent('Im Tutti-Fenster am Server-PC festlegen');
  });

  it('theme toggle switches data-theme', async () => {
    window.location.hash = '#/buecher';
    mockApi(base);
    render(App);
    const btn = await screen.findByRole('button', { name: 'Dunkles Design' });
    const before = document.documentElement.dataset.theme;
    await userEvent.click(btn);
    expect(document.documentElement.dataset.theme).not.toBe(before);
    expect(btn).toHaveAttribute('aria-pressed', before === 'dark' ? 'false' : 'true');
  });

  it('logout returns to login', async () => {
    window.location.hash = '#/buecher';
    const api = mockApi({ ...base, 'POST /api/auth/logout': noContent() });
    render(App);
    await userEvent.click(await screen.findByRole('button', { name: 'Abmelden' }));
    await screen.findByRole('button', { name: 'Anmelden' });
    expect(api.calls.some((c) => c.method === 'POST' && c.url === '/api/auth/logout')).toBe(true);
    expect(window.location.hash).toBe('#/login');
  });

  it('unknown route shows a not-found page', async () => {
    window.location.hash = '#/gibtsnicht';
    mockApi(base);
    render(App);
    expect(await screen.findByRole('heading', { name: 'Seite nicht gefunden' })).toBeInTheDocument();
  });

  it('catalog failure shows a retry message', async () => {
    window.location.hash = '#/buecher';
    mockApi({ ...base, 'GET /api/catalog': json({ error: { code: 'x', message: 'y' } }, 500) });
    render(App);
    expect(await screen.findByRole('alert')).toHaveTextContent('Server nicht erreichbar');
    expect(screen.getByRole('button', { name: 'Erneut versuchen' })).toBeInTheDocument();
  });
});
