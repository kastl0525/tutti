<script lang="ts">
  import { theme, toggleTheme } from '../lib/stores/theme';
  import { session } from '../lib/stores/session';
  import { logout } from '../lib/api';
  import { navigate } from '../lib/router';
  import { toastError } from '../lib/stores/toasts';

  let busy = $state(false);

  async function doLogout() {
    busy = true;
    try {
      await logout();
      navigate('/login');
      session.set({ status: 'anon' });
    } catch (e) {
      toastError(e, 'Abmelden fehlgeschlagen');
    } finally {
      busy = false;
    }
  }
</script>

<header class="topbar">
  <div class="spacer"></div>
  {#if $session.status === 'authed'}
    <span class="user">Angemeldet als <strong>{$session.username}</strong></span>
  {/if}
  <button
    type="button"
    class="btn btn-ghost btn-sm theme"
    aria-label="Dunkles Design"
    aria-pressed={$theme === 'dark'}
    onclick={toggleTheme}
  >
    <span class="switch" aria-hidden="true"></span>
    <span aria-hidden="true">{$theme === 'dark' ? 'Dunkel' : 'Hell'}</span>
  </button>
  <button type="button" class="btn btn-sm" onclick={doLogout} disabled={busy}>Abmelden</button>
</header>

<style>
  .topbar {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 28px;
    min-height: 56px;
    border-bottom: 1px solid var(--border);
    background: var(--surface-2);
  }
  .spacer {
    flex: 1;
  }
  .user {
    color: var(--text-muted);
    font-size: 13px;
  }
  .user strong {
    color: var(--text);
    font-weight: 600;
  }
  .theme {
    gap: 8px;
  }
  .switch {
    position: relative;
    width: 28px;
    height: 17px;
    border-radius: 999px;
    background: var(--border-strong);
    flex: none;
  }
  .switch::after {
    content: '';
    position: absolute;
    top: 2px;
    left: 2px;
    width: 13px;
    height: 13px;
    border-radius: 50%;
    background: var(--surface);
    transition: transform 0.2s;
  }
  [aria-pressed='true'] .switch {
    background: var(--accent);
  }
  [aria-pressed='true'] .switch::after {
    transform: translateX(11px);
  }
  @media (max-width: 760px) {
    .topbar {
      padding: 8px 12px;
    }
    .user {
      display: none;
    }
  }
</style>
