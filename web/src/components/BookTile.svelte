<script lang="ts">
  import type { Book } from '../lib/api';
  import { pieceCount, termsFor } from '../lib/terms';
  import InlineRename from './InlineRename.svelte';

  let {
    book,
    onrename,
    ondelete,
  }: {
    book: Book;
    onrename: (name: string) => Promise<void>;
    ondelete: () => void;
  } = $props();

  let editing = $state(false);
</script>

<li class="row">
  {#if editing}
    <InlineRename
      value={book.name}
      label={`Neuer Name für ${book.name}`}
      onsave={async (n) => {
        await onrename(n);
        editing = false;
      }}
      oncancel={() => (editing = false)}
    />
  {:else}
    <a class="link" href={`#/buecher/${book.id}`}>
      <span class="name">{book.name}</span>
      <span class="sub">{pieceCount(book.march_count, termsFor(book.kind))}</span>
      {#if book.lineup_name}<span class="sub">Besetzung {book.lineup_name}</span>{/if}
    </a>
    <div class="acts">
      <button type="button" class="btn btn-ghost btn-sm" aria-label={`${book.name} umbenennen`} onclick={() => (editing = true)}
        >Umbenennen</button
      >
      <button type="button" class="btn btn-ghost btn-sm" aria-label={`${book.name} löschen`} onclick={ondelete}>Löschen</button>
    </div>
  {/if}
</li>

<style>
  .row {
    list-style: none;
    display: flex;
    align-items: center;
    gap: var(--space-3);
    padding: var(--space-2) var(--space-3) var(--space-2) 0;
    min-height: 76px;
  }
  .row + :global(.row) {
    border-top: 1px solid var(--border);
  }
  .link {
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: baseline;
    gap: var(--space-4);
    padding: var(--space-4) var(--space-5);
    color: var(--text);
    text-decoration: none;
    border-radius: var(--radius);
  }
  .link:hover .name {
    text-decoration: underline;
    text-decoration-color: var(--brass);
    text-decoration-thickness: 3px;
    text-underline-offset: 6px;
  }
  .name {
    font-size: var(--fs-h2);
    font-weight: 650;
    letter-spacing: -0.01em;
    overflow-wrap: anywhere;
  }
  .sub {
    color: var(--text-muted);
    white-space: nowrap;
  }
  .acts {
    display: flex;
    gap: 2px;
  }
  .row :global(form) {
    flex: 1;
    padding: var(--space-2) var(--space-5);
  }
  @media (max-width: 600px) {
    .row {
      flex-wrap: wrap;
      padding: var(--space-2) 0 var(--space-3);
    }
    .link {
      flex-direction: column;
      gap: 2px;
      padding: var(--space-3) var(--space-4) var(--space-1);
    }
    .acts {
      padding-left: var(--space-2);
    }
  }
</style>
