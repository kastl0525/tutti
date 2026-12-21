import { describe, it, expect, afterEach, beforeEach } from 'vitest';
import { render, screen, cleanup, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { get } from 'svelte/store';
import Login from './Login.svelte';
import { mockApi, noContent, apiError, json } from '../test/fetch';
import { expectNoA11yViolations } from '../test/axe';
import { session } from '../lib/stores/session';

beforeEach(() => {
  window.location.hash = '#/login';
  session.set({ status: 'anon' });
});
afterEach(() => cleanup());

async function submit(user = 'kapellmeister', pw = 'falsch123') {
  await userEvent.type(screen.getByLabelText('Benutzername'), user);
  await userEvent.type(screen.getByLabelText('Passwort'), pw);
  await userEvent.click(screen.getByRole('button', { name: 'Anmelden' }));
}

describe('Login', () => {
  it('wrong password sets aria-invalid and an alert', async () => {
    mockApi({ 'POST /api/auth/login': apiError(401, 'invalid_credentials', 'Benutzername oder Passwort falsch') });
    render(Login, { props: { next: null } });
    await submit();
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('Benutzername oder Passwort falsch');
    expect(screen.getByLabelText('Passwort')).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByLabelText('Benutzername')).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByLabelText('Passwort')).toHaveValue('');
    expect(window.location.hash).toBe('#/login');
  });

  it('429 asks to wait', async () => {
    mockApi({
      'POST /api/auth/login': apiError(429, 'too_many_attempts', 'x', { 'Retry-After': '240' }),
    });
    render(Login, { props: { next: null } });
    await submit();
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('Zu viele Versuche. Kurz warten');
    expect(alert).toHaveTextContent('4 Minuten');
  });

  it('503 not_configured points to the Tutti window', async () => {
    mockApi({ 'POST /api/auth/login': apiError(503, 'not_configured', 'Kein Passwort gesetzt.') });
    render(Login, { props: { next: null, notConfigured: false } });
    await submit();
    expect(await screen.findByRole('alert')).toHaveTextContent('Im Tutti-Fenster am Server-PC festlegen');
  });

  it('shows the not_configured hint up front', () => {
    mockApi({});
    render(Login, { props: { next: null, notConfigured: true } });
    expect(screen.getByRole('alert')).toHaveTextContent('Im Tutti-Fenster am Server-PC festlegen');
  });

  it('network error is explained', async () => {
    mockApi({ 'POST /api/auth/login': () => Promise.reject(new TypeError('offline')) });
    render(Login, { props: { next: null } });
    await submit();
    expect(await screen.findByRole('alert')).toHaveTextContent('Server nicht erreichbar');
  });

  it('success goes to next and sets the session', async () => {
    mockApi({ 'POST /api/auth/login': noContent(), 'GET /api/auth/me': json({ username: 'kapellmeister' }) });
    render(Login, { props: { next: '/geraete' } });
    await submit('kapellmeister', 'richtig123');
    await waitFor(() => expect(window.location.hash).toBe('#/geraete'));
    expect(get(session)).toEqual({ status: 'authed', username: 'kapellmeister' });
  });

  it('ignores external next', async () => {
    mockApi({ 'POST /api/auth/login': noContent(), 'GET /api/auth/me': json({ username: 'k' }) });
    render(Login, { props: { next: '//evil.example/x' } });
    await submit('k', 'richtig123');
    await waitFor(() => expect(window.location.hash).toBe('#/uebersicht'));
  });

  it('has no axe violations (also with error)', async () => {
    mockApi({ 'POST /api/auth/login': apiError(401, 'invalid_credentials', 'Benutzername oder Passwort falsch') });
    render(Login, { props: { next: null } });
    await expectNoA11yViolations();
    await submit();
    await screen.findByRole('alert');
    await expectNoA11yViolations();
  });

  it('sets the page title', () => {
    mockApi({});
    render(Login, { props: { next: null } });
    expect(document.title).toBe('Anmelden — Tutti');
  });
});
