<script lang="ts">
  import { onMount } from 'svelte';
  import { route, navigate, parse, syncFromLocation } from './lib/router';
  import { session, checkSession } from './lib/stores/session';
  import { loadCatalog } from './lib/catalog';
  import { getVersion } from './lib/api';
  import Topbar from './components/Topbar.svelte';
  import Toasts from './components/Toasts.svelte';
  import ConfirmDialog from './components/ConfirmDialog.svelte';
  import Login from './routes/Login.svelte';
  import Books from './routes/Books.svelte';
  import Book from './routes/Book.svelte';
  import Overview from './routes/Overview.svelte';
  import March from './routes/March.svelte';
  import Upload from './routes/Upload.svelte';
  import Editor from './routes/Editor.svelte';
  import Musicians from './routes/Musicians.svelte';
  import Lineups from './routes/Lineups.svelte';
  import Settings from './routes/Settings.svelte';
  import NotFound from './routes/NotFound.svelte';

  let catalogState = $state<'loading' | 'ok' | 'error'>('loading');
  let mainEl: HTMLElement | undefined = $state();

  async function start() {
    catalogState = 'loading';
    session.set({ status: 'loading' });
    const cat = loadCatalog().then(
      () => (catalogState = 'ok'),
      () => (catalogState = 'error'),
    );
    await Promise.all([cat, checkSession()]);
  }

  let version = $state<string | null>(null);

  onMount(() => {
    syncFromLocation();
    start();
    getVersion()
      .then((v) => (version = v.version))
      .catch(() => (version = null));
  });

  // Ohne Session auf geschützten Seiten → Login mit Rücksprungziel.
  $effect(() => {
    // window.location ist maßgeblich: die 401-Weiterleitung der API kann schon
    // gelaufen sein, bevor der hashchange-Event den Router-Store erreicht.
    if ($session.status === 'anon' && $route.name !== 'login' && parse(window.location.hash).name !== 'login') {
      const q = new URLSearchParams($route.query).toString();
      navigate('/login?next=' + encodeURIComponent($route.path + (q ? '?' + q : '')), { replace: true });
    }
  });

  const qid = (v: string | undefined) => (v && /^[1-9]\d{0,15}$/.test(v) ? Number(v) : null);

  function skip(e: MouseEvent) {
    e.preventDefault();
    mainEl?.focus();
  }

  let offline = $derived(catalogState === 'error' || $session.status === 'offline');
</script>

{#if offline}
  <main class="center" id="main">
    <div class="card status">
      <h1>Tutti</h1>
      <p class="notice" role="alert">Server nicht erreichbar. Läuft Tutti am PC?</p>
      <button class="btn btn-primary" type="button" onclick={start}>Erneut versuchen</button>
    </div>
  </main>
{:else if $session.status === 'not_configured'}
  <Login notConfigured={true} />
{:else if $route.name === 'login' || $session.status === 'anon'}
  <Login next={$route.query.next ?? null} />
{:else if $session.status === 'loading' || catalogState === 'loading'}
  <main class="center" id="main" aria-busy="true">
    <p class="muted">Lädt …</p>
  </main>
{:else}
  <a class="skip-link" href="#main" onclick={skip}>Zum Inhalt springen</a>
  <div class="shell">
    <Topbar />
    <div class="content">
      <main id="main" tabindex="-1" bind:this={mainEl}>
        {#key $route.path}
          {#if $route.name === 'home'}
            <Overview />
          {:else if $route.name === 'books'}
            <Books kind="marsch" />
          {:else if $route.name === 'concerts'}
            <Books kind="konzert" />
          {:else if $route.name === 'book'}
            <Book bookId={$route.params.bookId!} marchId={qid($route.query.marsch)} />
          {:else if $route.name === 'march'}
            <March
              marchId={$route.params.marchId!}
              bookHint={qid($route.query.buch)}
            />
          {:else if $route.name === 'upload'}
            <Upload bookHint={qid($route.query.buch)} marchHint={qid($route.query.marsch)} />
          {:else if $route.name === 'editor'}
            <Editor sid={$route.params.sid!} />
          {:else if $route.name === 'musicians'}
            <Musicians />
          {:else if $route.name === 'lineups'}
            <Lineups />
          {:else if $route.name === 'settings'}
            <Settings />
          {:else}
            <NotFound />
          {/if}
        {/key}
      </main>
      {#if $route.name !== 'editor'}<footer class="foot">{version ? `Tutti-Server ${version}` : ''}</footer>{/if}
    </div>
  </div>
{/if}

<Toasts />
<ConfirmDialog />

<style>
  .shell {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
  }
  .content {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
  }
  main {
    flex: 1;
  }
  .foot {
    max-width: var(--content-w);
    width: 100%;
    margin: 0 auto;
    padding: 0 var(--space-7) var(--space-6);
    font-size: var(--fs-sm);
    color: var(--text-muted);
    min-height: 1.5em;
  }
  main:focus {
    outline: none;
  }
  .center {
    min-height: 100vh;
    display: grid;
    place-items: center;
    padding: var(--space-5);
  }
  .status {
    max-width: 420px;
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
    align-items: flex-start;
  }
</style>
