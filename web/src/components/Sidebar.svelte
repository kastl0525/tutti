<script lang="ts">
  import { onMount } from 'svelte';
  import { route, type RouteName } from '../lib/router';
  import { getVersion } from '../lib/api';

  const LINKS: { href: string; label: string; match: RouteName[] }[] = [
    { href: '#/buecher', label: 'Marschbücher', match: ['books', 'book', 'march'] },
    { href: '#/hochladen', label: 'Hochladen', match: ['upload', 'editor'] },
    { href: '#/geraete', label: 'Geräte', match: ['devices'] },
  ];

  let version = $state<string | null>(null);

  onMount(() => {
    getVersion()
      .then((v) => (version = v.version))
      .catch(() => (version = null));
  });
</script>

<aside class="sidebar">
  <a class="brand" href="#/buecher">
    <img src="/logo.png" alt="" width="34" height="33" />
    <span class="name">tutti</span>
    <span class="sr-only">– zu den Marschbüchern</span>
  </a>
  <nav aria-label="Hauptnavigation">
    <ul>
      {#each LINKS as l (l.href)}
        <li>
          <a href={l.href} aria-current={l.match.includes($route.name) ? 'page' : undefined}>{l.label}</a>
        </li>
      {/each}
    </ul>
  </nav>
  <p class="foot mono">{version ? `Server ${version}` : ''}</p>
</aside>

<style>
  .sidebar {
    position: sticky;
    top: 0;
    height: 100vh;
    display: flex;
    flex-direction: column;
    gap: 22px;
    padding: 20px 14px;
    background: var(--surface-2);
    border-right: 1px solid var(--border);
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 0 8px;
    text-decoration: none;
    color: var(--text);
  }
  .brand img {
    width: 34px;
    height: auto;
  }
  .name {
    font-family: var(--font-display);
    font-size: 22px;
    font-weight: 600;
    letter-spacing: -0.01em;
  }
  ul {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  nav a {
    display: block;
    padding: 9px 12px;
    border-radius: 8px;
    color: var(--text-muted);
    text-decoration: none;
    font-weight: 500;
  }
  nav a:hover {
    background: var(--sunken);
    color: var(--text);
  }
  nav a[aria-current='page'] {
    background: var(--accent-soft);
    color: var(--accent-ink);
    font-weight: 600;
  }
  .foot {
    margin-top: auto;
    padding: 0 8px;
    font-size: 11.5px;
    color: var(--text-muted);
    min-height: 1.5em;
  }
  @media (max-width: 760px) {
    .sidebar {
      position: static;
      height: auto;
      flex-direction: row;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
      padding: 10px 12px;
      border-right: none;
      border-bottom: 1px solid var(--border);
    }
    ul {
      flex-direction: row;
    }
    .foot {
      display: none;
    }
  }
</style>
