<script lang="ts">
  import { onMount } from 'svelte';
  import { listBooks, listMarches, type Book, type March } from '../lib/api';
  import { errorText } from '../lib/errors';
  import { TERMS } from '../lib/terms';

  let {
    bookId = $bindable(null),
    marchId = $bindable(null),
    onloaded,
  }: { bookId?: number | null; marchId?: number | null; onloaded?: (books: Book[]) => void } = $props();

  let books = $state<Book[]>([]);
  let marschBooks = $derived(books.filter((b) => (b.kind ?? 'marsch') === 'marsch'));
  let konzertBooks = $derived(books.filter((b) => b.kind === 'konzert'));
  let selectedKind = $derived(books.find((b) => b.id === bookId)?.kind ?? 'marsch');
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
    <label for="target-book">{konzertBooks.length ? 'Marschbuch oder Konzertmappe' : 'Marschbuch'}</label>
    <select id="target-book" value={bookId ?? ''} onchange={pickBook} aria-required="true">
      <option value="">Auswählen</option>
      {#if konzertBooks.length}
        <optgroup label="Marschbücher">
          {#each marschBooks as b (b.id)}<option value={b.id}>{b.name}</option>{/each}
        </optgroup>
        <optgroup label="Konzertmappen">
          {#each konzertBooks as b (b.id)}<option value={b.id}>{b.name}</option>{/each}
        </optgroup>
      {:else}
        {#each books as b (b.id)}<option value={b.id}>{b.name}</option>{/each}
      {/if}
    </select>
  </div>
  <div class="field">
    <label for="target-march">{TERMS[selectedKind].piece}</label>
    <select
      id="target-march"
      value={marchId ?? ''}
      disabled={bookId === null}
      aria-required="true"
      onchange={(e) => (marchId = e.currentTarget.value ? Number(e.currentTarget.value) : null)}
    >
      <option value="">Auswählen</option>
      {#each marches as m (m.id)}<option value={m.id}>{m.label ? `${m.label}  ` : ''}{m.name}</option>{/each}
    </select>
  </div>
  {#if error}<p class="notice" role="alert">{error}</p>{/if}
</div>

<style>
  .target {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    align-items: end;
    gap: var(--space-3);
  }
</style>
