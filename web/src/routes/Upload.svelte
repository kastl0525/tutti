<script lang="ts">
  import { onDestroy, onMount } from 'svelte';
  import { closeEditorSession, createEditorSession, type Book } from '../lib/api';
  import { setTitle } from '../lib/title';
  import { errorText } from '../lib/errors';
  import { navigate } from '../lib/router';
  import { rememberEditorSession } from '../lib/editorSessions';
  import TargetSelect from '../components/TargetSelect.svelte';
  import DropZone from '../components/DropZone.svelte';
  import EmptyState from '../components/EmptyState.svelte';

  let { bookHint = null, marchHint = null }: { bookHint?: number | null; marchHint?: number | null } = $props();

  // svelte-ignore state_referenced_locally
  let bookId = $state<number | null>(bookHint);
  // svelte-ignore state_referenced_locally
  let marchId = $state<number | null>(marchHint);
  let noBooks = $state(false);
  let busy = $state(false);
  let error = $state('');

  onMount(() => setTitle('Noten hochladen'));

  // Seite während des Hochladens verlassen: nicht nachträglich in den Editor springen
  let left = false;
  onDestroy(() => (left = true));

  async function upload(file: File) {
    error = '';
    if (!/\.(png|jpe?g|pdf)$/i.test(file.name)) {
      error = 'Nur PNG, JPG oder PDF möglich.';
      return;
    }
    if (bookId === null || marchId === null) return;
    busy = true;
    try {
      const s = await createEditorSession(file);
      if (left) {
        closeEditorSession(s.session_id).catch(() => {});
        return;
      }
      rememberEditorSession({
        sessionId: s.session_id,
        pageCount: s.pages.length,
        filename: file.name,
        bookId,
        marchId,
      });
      navigate('/editor/' + s.session_id);
    } catch (e) {
      error = errorText(e, 'Hochladen fehlgeschlagen');
    } finally {
      busy = false;
    }
  }

  function loaded(books: Book[]) {
    noBooks = books.length === 0;
  }
</script>

<div class="page">
  <div class="page-head">
    <div>
      <h1>Noten hochladen</h1>
    </div>
  </div>

  {#if noBooks}
    <EmptyState
      title="Noch keine Marschbücher"
      text="Zuerst ein Marschbuch mit einem Marsch anlegen."
    >
      <a class="btn btn-primary" href="#/buecher">Marschbuch anlegen</a>
      <a class="btn" href="#/konzertmappen">Konzertmappe anlegen</a>
    </EmptyState>
  {:else}
    <div class="card step">
      <h2><span class="num" aria-hidden="true">1</span> Ziel</h2>
      <TargetSelect bind:bookId bind:marchId onloaded={loaded} />
    </div>
    <div class="card step">
      <h2><span class="num" aria-hidden="true">2</span> Datei</h2>
      {#if error}<p class="notice" role="alert">{error}</p>{/if}
      {#if busy}<p class="muted" role="status">Wird hochgeladen und aufbereitet …</p>{/if}
      <DropZone disabled={busy || bookId === null || marchId === null} onfile={upload} />
      {#if bookId === null || marchId === null}
        <p class="muted hint">Erst das Ziel wählen.</p>
      {/if}
    </div>
  {/if}
</div>

<style>
  .step {
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
    margin-bottom: var(--space-4);
  }
  h2 {
    display: flex;
    align-items: center;
    gap: var(--space-3);
  }
  .num {
    display: inline-grid;
    place-items: center;
    width: 24px;
    height: 24px;
    border-radius: 50%;
    background: var(--accent);
    color: var(--accent-text);
    font: 600 var(--fs-sm) var(--font);
  }
  .hint {
    font-size: var(--fs-sm);
  }
</style>
