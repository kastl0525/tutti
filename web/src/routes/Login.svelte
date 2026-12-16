<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { login, ApiError } from '../lib/api';
  import { navigate, safeNext } from '../lib/router';
  import { checkSession, session } from '../lib/stores/session';
  import { setTitle } from '../lib/title';

  let { next = null, notConfigured = false }: { next?: string | null; notConfigured?: boolean } = $props();

  let username = $state('');
  let password = $state('');
  let error = $state('');
  let invalid = $state(false);
  let needsSetup = $state(false);
  let busy = $state(false);
  let pwInput: HTMLInputElement | undefined = $state();

  onMount(() => setTitle('Anmelden'));

  function waitText(s: number): string {
    if (s < 60) return s === 1 ? '1 Sekunde' : `${s} Sekunden`;
    const m = Math.ceil(s / 60);
    return m === 1 ? '1 Minute' : `${m} Minuten`;
  }

  async function submit(e: SubmitEvent) {
    e.preventDefault();
    if (busy) return;
    busy = true;
    error = '';
    invalid = false;
    try {
      await login(username, password);
      const s = await checkSession();
      if (s.status !== 'authed') session.set({ status: 'authed', username });
      navigate(safeNext(next));
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        error = 'Benutzername oder Passwort falsch.';
        invalid = true;
        password = '';
        await tick();
        pwInput?.focus();
      } else if (err instanceof ApiError && err.status === 429) {
        error =
          'Zu viele Versuche, bitte warten' + (err.retryAfter ? ` (noch etwa ${waitText(err.retryAfter)}).` : '.');
      } else if (err instanceof ApiError && err.code === 'not_configured') {
        needsSetup = true;
      } else if (err instanceof ApiError && err.status === 0) {
        error = 'Server nicht erreichbar. Läuft tutti-server auf dem PC?';
      } else {
        error = err instanceof Error ? err.message : 'Anmeldung fehlgeschlagen.';
      }
    } finally {
      busy = false;
    }
  }

  let showSetup = $derived(notConfigured || needsSetup);
</script>

<main class="login-wrap" id="main" tabindex="-1">
  <form class="card login" onsubmit={submit} novalidate>
    <div class="brand">
      <img src="/logo.png" alt="" width="40" height="39" />
      <span class="name">tutti</span>
    </div>
    <h1>Anmelden</h1>
    <p class="sub">Notenserver der Kapelle</p>

    {#if showSetup}
      <div class="notice notice-warn" role="alert">
        Es ist noch kein Passwort gesetzt. Bitte auf dem Server-PC einmalig
        <code>tutti-server set-password</code> ausführen und danach diese Seite neu laden.
      </div>
    {:else if error}
      <div class="notice" role="alert" id="login-error">{error}</div>
    {/if}

    <div class="field">
      <label for="username">Benutzername</label>
      <input
        id="username"
        name="username"
        type="text"
        autocomplete="username"
        required
        bind:value={username}
        aria-invalid={invalid ? 'true' : undefined}
        aria-describedby={invalid ? 'login-error' : undefined}
        disabled={showSetup}
      />
    </div>
    <div class="field">
      <label for="password">Passwort</label>
      <input
        id="password"
        name="password"
        type="password"
        autocomplete="current-password"
        required
        bind:value={password}
        bind:this={pwInput}
        aria-invalid={invalid ? 'true' : undefined}
        aria-describedby={invalid ? 'login-error' : undefined}
        disabled={showSetup}
      />
    </div>
    <button class="btn btn-primary submit" type="submit" disabled={busy || showSetup}>Anmelden</button>
  </form>
</main>

<style>
  .login-wrap {
    min-height: 100vh;
    display: grid;
    place-items: center;
    padding: 20px;
  }
  .login-wrap:focus {
    outline: none;
  }
  .login {
    width: 100%;
    max-width: 380px;
    padding: 30px;
    box-shadow: var(--shadow);
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .brand img {
    width: 40px;
    height: auto;
  }
  .name {
    font-family: var(--font-display);
    font-size: 24px;
    font-weight: 600;
  }
  h1 {
    font-size: 22px;
    margin-top: 8px;
  }
  .sub {
    color: var(--text-muted);
    margin-top: -10px;
  }
  .submit {
    width: 100%;
    margin-top: 4px;
    min-height: 40px;
  }
</style>
