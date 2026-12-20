<script lang="ts">
  import { onMount } from 'svelte';
  import { listBooks, listLineups, createBook, renameBook, deleteBook, type Book, type BookKind, type Lineup } from '../lib/api';
  import { TERMS } from '../lib/terms';
  import { setTitle } from '../lib/title';
  import { confirm } from '../lib/stores/dialog';
  import { toast } from '../lib/stores/toasts';
  import { errorText } from '../lib/errors';
  import BookTile from '../components/BookTile.svelte';
  import EmptyState from '../components/EmptyState.svelte';

  let { kind = 'marsch' }: { kind?: BookKind } = $props();
  // svelte-ignore state_referenced_locally
  const t = TERMS[kind];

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
      books = (await listBooks()).filter((b) => (b.kind ?? 'marsch') === kind);
      loadError = '';
    } catch (e) {
      loadError = errorText(e, `${t.books} konnten nicht geladen werden`);
    } finally {
      loaded = true;
    }
  }

  onMount(() => {
    setTitle(t.books);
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
      const b = await createBook(name, newLineup === '' ? null : Number(newLineup), kind);
      books = [...books, b].sort((a, c) => a.name.localeCompare(c.name, 'de'));
      newName = '';
      toast(`„${b.name}“ angelegt`);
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
      `${t.book} löschen?`,
      `„${b.name}“ und alle ${t.pieces} darin werden gelöscht. Das lässt sich nicht rückgängig machen.`,
    );
    if (!ok) return;
    try {
      await deleteBook(b.id);
      books = books.filter((x) => x.id !== b.id);
      toast(`„${b.name}“ gelöscht`);
    } catch (err) {
      toast(errorText(err), 'error');
    }
  }
</script>

<div class="page">
  <div class="page-head">
    <div>
      <h1>{t.books}</h1>
      {#if kind === 'konzert'}
        <p>Konzertmappen enthalten Stücke für Konzerte und Proben, nummeriert wie Märsche. Sie erscheinen nur auf Tablets.</p>
      {:else}
        <p>Jedes Marschbuch enthält die Märsche in fester Reihenfolge, wie auf der Marschkarte.</p>
      {/if}
    </div>
    <form class="create" onsubmit={create}>
      <input
        type="text"
        placeholder={`${t.newBook} …`}
        aria-label={`Name ${t.ofNewBook}`}
        maxlength="120"
        bind:value={newName}
        aria-invalid={createError ? 'true' : undefined}
        aria-describedby={createError ? 'book-create-error' : undefined}
      />
      <select aria-label={`Besetzung ${t.ofNewBook}`} bind:value={newLineup}>
        <option value="">Alle Stimmen</option>
        {#each lineups as l (l.id)}<option value={String(l.id)}>{l.name}</option>{/each}
      </select>
      <button class="btn btn-primary" type="submit" disabled={busy || !newName.trim()}>Anlegen</button>
    </form>
  </div>
  {#if createError}<p class="notice" id="book-create-error" role="alert">{createError}</p>{/if}

  {#if !loaded}
    <p class="muted" aria-busy="true">Lädt …</p>
  {:else if loadError}
    <p class="notice" role="alert">{loadError}</p>
  {:else if books.length === 0}
    {#if kind === 'konzert'}
      <EmptyState
        title="Noch keine Konzertmappen"
        text="Oben die erste Konzertmappe anlegen, zum Beispiel „Frühjahrskonzert“. Danach Stücke hinzufügen und Noten hochladen."
      />
    {:else}
      <EmptyState
        title="Noch keine Marschbücher"
        text="Oben das erste Marschbuch anlegen, zum Beispiel „Marschbuch 1“. Danach Märsche hinzufügen und Noten hochladen."
      />
    {/if}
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
    gap: var(--space-2);
  }
  .create input {
    width: 260px;
  }
  .notice {
    margin-bottom: var(--space-4);
  }
  .list {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
  }
</style>
