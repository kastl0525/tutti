<script lang="ts">
  import { onMount } from 'svelte';
  import { listBooks, listMarches, type Book, type March } from '../lib/api';
  import { errorText } from '../lib/errors';

  let {
    bookId = $bindable(null),
    marchId = $bindable(null),
    onloaded,
  }: { bookId?: number | null; marchId?: number | null; onloaded?: (books: Book[]) => void } = $props();

  let books = $state<Book[]>([]);
  let marches = $state<March[]>([]);
  let error = $state('');

  async function loadMarches(id: number | null) {
    marches = [];
    if (id === null) return;
    try {
      marches = await listMarches(id);
      if (marchId !== null && !marches.some((m) => m.id === marchId)) marchId = null;
    } catch (e) {
      error = errorText(e);
    }
  }

  onMount(async () => {
    try {
      books = await listBooks();
      if (bookId !== null && !books.some((b) => b.id === bookId)) bookId = null;
      onloaded?.(books);
      await loadMarches(bookId);
    } catch (e) {
      error = errorText(e);
    }
  });

  function pickBook(e: Event & { currentTarget: HTMLSelectElement }) {
    const v = e.currentTarget.value;
    bookId = v ? Number(v) : null;
    marchId = null;
    loadMarches(bookId);
  }
</script>

<div class="target">
  <div class="field">
    <label for="target-book">Marschbuch</label>
    <select id="target-book" value={bookId ?? ''} onchange={pickBook} aria-required="true">
      <option value="">Bitte wählen</option>
      {#each books as b (b.id)}<option value={b.id}>{b.name}</option>{/each}
    </select>
  </div>
  <div class="field">
    <label for="target-march">Marsch</label>
    <select
      id="target-march"
      value={marchId ?? ''}
      disabled={bookId === null}
      aria-required="true"
      onchange={(e) => (marchId = e.currentTarget.value ? Number(e.currentTarget.value) : null)}
    >
      <option value="">Bitte wählen</option>
      {#each marches as m (m.id)}<option value={m.id}>{m.label ? `${m.label}  ` : ''}{m.name}</option>{/each}
    </select>
  </div>
  {#if error}<p class="notice" role="alert">{error}</p>{/if}
</div>

<style>
  .target {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 12px;
  }
</style>
