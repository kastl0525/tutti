<script lang="ts">
  import { route, navigate, type RouteName } from '../lib/router';
  import { theme, toggleTheme } from '../lib/stores/theme';
  import Logo from './Logo.svelte';
  import { session } from '../lib/stores/session';
  import { section } from '../lib/stores/section';
  import { logout, type BookKind } from '../lib/api';
  import { toastError } from '../lib/stores/toasts';

  const LINKS: { href: string; label: string; match: RouteName[]; section?: BookKind }[] = [
    { href: '#/uebersicht', label: 'Übersicht', match: ['home'] },
    { href: '#/buecher', label: 'Marschbücher', match: ['books'], section: 'marsch' },
    { href: '#/konzertmappen', label: 'Konzertmappen', match: ['concerts'], section: 'konzert' },
    { href: '#/besetzungen', label: 'Besetzungen', match: ['lineups'] },
    { href: '#/musiker', label: 'Musiker', match: ['musicians'] },
  ];

  // Buch und Stück haben keine eigene Liste in der Adresse: markiert wird die, zu der sie gehören
  let inBook = $derived($route.name === 'book' || $route.name === 'march');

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
  <div class="inner">
    <a class="brand" href="#/uebersicht">
      <Logo height={34} alt="tutti, zur Startseite" />
    </a>
    <nav aria-label="Hauptnavigation">
      <ul>
        {#each LINKS as l (l.href)}
          <li>
            <a href={l.href} aria-current={l.match.includes($route.name) || (inBook && l.section === $section) ? 'page' : undefined}>{l.label}</a>
          </li>
        {/each}
      </ul>
    </nav>
    <div class="me">
      <a class="btn btn-primary btn-sm upload" href="#/hochladen" aria-current={['upload', 'editor'].includes($route.name) ? 'page' : undefined}>Noten hochladen</a>
      {#if $session.status === 'authed'}
        <span class="user" title="Angemeldet">{$session.username}</span>
      {/if}
      <a class="btn btn-ghost btn-sm" href="#/einstellungen" aria-current={$route.name === 'settings' ? 'page' : undefined}>Einstellungen</a>
      <button
        type="button"
        class="icon-btn"
        aria-label="Dunkles Design"
        aria-pressed={$theme === 'dark'}
        title={$theme === 'dark' ? 'Helles Design' : 'Dunkles Design'}
        onclick={toggleTheme}
      >
        <svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true">
          {#if $theme === 'dark'}
            <circle cx="10" cy="10" r="4" fill="currentColor" />
            <g stroke="currentColor" stroke-width="1.6" stroke-linecap="round">
              <path d="M10 1.5v2M10 16.5v2M1.5 10h2M16.5 10h2M4 4l1.4 1.4M14.6 14.6 16 16M4 16l1.4-1.4M14.6 5.4 16 4" />
            </g>
          {:else}
            <path d="M15.5 12.6A6.5 6.5 0 0 1 7.4 4.5a6.5 6.5 0 1 0 8.1 8.1Z" fill="currentColor" />
          {/if}
        </svg>
      </button>
      <button type="button" class="btn btn-ghost btn-sm" onclick={doLogout} disabled={busy}>Abmelden</button>
    </div>
  </div>
</header>

<style>
  .topbar {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    position: sticky;
    top: 0;
    z-index: 10;
  }
  .inner {
    max-width: var(--content-w);
    margin: 0 auto;
    padding: 0 var(--space-7);
    display: flex;
    align-items: center;
    gap: var(--space-8);
    min-height: 64px;
  }
  nav,
  .brand,
  .me > :global(*) {
    flex: none;
  }
  .brand {
    display: flex;
    align-items: center;
    text-decoration: none;
  }
  ul {
    list-style: none;
    display: flex;
    gap: var(--space-1);
  }
  nav a {
    display: block;
    padding: var(--space-6) var(--space-3) var(--space-5);
    color: var(--text-muted);
    text-decoration: none;
    font-weight: 550;
    border-bottom: 3px solid transparent;
  }
  nav a:hover {
    color: var(--text);
  }
  nav a[aria-current='page'] {
    color: var(--text);
    border-bottom-color: var(--brass);
  }
  .me {
    margin-left: auto;
    min-width: 0;
    display: flex;
    align-items: center;
    gap: var(--space-3);
  }
  .upload {
    margin-right: var(--space-2);
  }
  .user {
    color: var(--text-muted);
    font-size: var(--fs-ui);
    margin-right: var(--space-1);
  }
  /* langer Benutzername: kürzen statt „Abmelden“ hinausschieben */
  .me > .user {
    flex: 0 1 auto;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  @media (min-width: 1241px) and (max-width: 1340px) {
    .me > .user {
      display: none;
    }
  }
  /* darunter passt alles nicht mehr in eine Zeile: Navigation in die zweite */
  @media (max-width: 1240px) {
    .inner {
      flex-wrap: wrap;
      gap: 0 var(--space-4);
      padding: var(--space-2) var(--space-4) 0;
    }
    nav {
      order: 3;
      width: 100%;
      overflow-x: auto;
    }
    nav a {
      padding: var(--space-3) var(--space-2) var(--space-3);
    }
  }
  @media (max-width: 760px) {
    .me > .user {
      display: none;
    }
  }
  /* Handy: Hochladen neben das Logo, der Rest darunter */
  @media (max-width: 520px) {
    .topbar {
      position: static;
    }
    .me {
      display: contents;
    }
    .upload {
      margin: 0 0 0 auto;
    }
    .inner::after {
      content: '';
      order: 1;
      width: 100%;
    }
    .me > :global(:not(.upload)) {
      order: 2;
    }
  }
</style>
