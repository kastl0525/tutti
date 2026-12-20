<script lang="ts">
  import { onMount } from 'svelte';
  import { listBooks, listLineups, createBook, renameBook, deleteBook, type Book, type Lineup } from '../lib/api';
  import { setTitle } from '../lib/title';
  import { confirm } from '../lib/stores/dialog';
  import { toast } from '../lib/stores/toasts';
  import { errorText } from '../lib/errors';
  import BookTile from '../components/BookTile.svelte';
  import EmptyState from '../components/EmptyState.svelte';

  let books = $state<Book[]>([]);
  let loaded = $state(false);
  let loadError = $state('');
  let newName = $state('');
  let createError = $state('');
  let busy = $state(false);
  let lineups = $state<Lineup[]>([]);
  let newLineup = $state('');

  async function load() {
    try {
      books = await listBooks();
      loadError = '';
    } catch (e) {
      loadError = errorText(e, 'Marschbücher konnten nicht geladen werden');
    } finally {
      loaded = true;
    }
  }

  onMount(() => {
    setTitle('Marschbücher');
    load();
    listLineups()
      .then((l) => (lineups = l))
      .catch(() => (lineups = []));
  });

  async function create(e: SubmitEvent) {
    e.preventDefault();
    const name = newName.trim();
    if (!name || busy) return;
    busy = true;
    createError = '';
    try {
      const b = await createBook(name, newLineup === '' ? null : Number(newLineup));
      books = [...books, b].sort((a, c) => a.name.localeCompare(c.name, 'de'));
      newName = '';
      toast(`„${b.name}" angelegt`);
    } catch (err) {
      createError = errorText(err);
    } finally {
      busy = false;
    }
  }

  async function rename(b: Book, name: string) {
    try {
      const nb = await renameBook(b.id, name);
      books = books.map((x) => (x.id === b.id ? { ...x, ...nb } : x));
    } catch (err) {
      toast(errorText(err), 'error');
      throw err;
    }
  }

  async function remove(b: Book) {
    const ok = await confirm(
      'Marschbuch löschen?',
      `„${b.name}" mit allen Märschen und Notenseiten wird gelöscht. Das lässt sich nicht rückgängig machen.`,
    );
    if (!ok) return;
    try {
      await deleteBook(b.id);
      books = books.filter((x) => x.id !== b.id);
      toast(`„${b.name}" gelöscht`);
    } catch (err) {
      toast(errorText(err), 'error');
    }
  }
</script>

<div class="page">
  <div class="page-head">
    <div>
      <h1>Marschbücher</h1>
      <p>Jedes Buch hält seine Märsche in der Reihenfolge der Mappe.</p>
    </div>
    <form class="create" onsubmit={create}>
      <input
        type="text"
        placeholder="Neues Marschbuch …"
        aria-label="Name des neuen Marschbuchs"
        maxlength="120"
        bind:value={newName}
        aria-invalid={createError ? 'true' : undefined}
        aria-describedby={createError ? 'book-create-error' : undefined}
      />
      <select aria-label="Besetzung des neuen Marschbuchs" bind:value={newLineup}>
        <option value="">Alle Stimmen</option>
        {#each lineups as l (l.id)}<option value={String(l.id)}>{l.name}</option>{/each}
      </select>
      <button class="btn btn-primary" type="submit" disabled={busy || !newName.trim()}>Anlegen</button>
    </form>
  </div>
  {#if createError}<p class="notice" id="book-create-error" role="alert">{createError}</p>{/if}

  {#if !loaded}
    <p class="muted" aria-busy="true">Lade …</p>
  {:else if loadError}
    <p class="notice" role="alert">{loadError}</p>
  {:else if books.length === 0}
    <EmptyState
      title="Noch keine Marschbücher"
      text="Lege oben dein erstes Marschbuch an, zum Beispiel „Marschbuch 1“. Danach kannst du Märsche hinzufügen und Noten hochladen."
    />
  {:else}
    <ul class="list">
      {#each books as b (b.id)}
        <BookTile book={b} onrename={(n) => rename(b, n)} ondelete={() => remove(b)} />
      {/each}
    </ul>
  {/if}
</div>

<style>
  .create {
    display: flex;
    gap: 8px;
  }
  .create input {
    width: 260px;
  }
  .notice {
    margin-bottom: 16px;
  }
  .list {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
  }
</style>
