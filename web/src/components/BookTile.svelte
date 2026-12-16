<script lang="ts">
  import type { Book } from '../lib/api';
  import { bookColor } from '../lib/marches';
  import { marchCount } from '../lib/format';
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
  let c = $derived(bookColor(book.id));
</script>

<li class="tile">
  {#if editing}
    <div class="cover" style:--cover={c.cover} style:--spine={c.spine}></div>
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
      <span class="cover" style:--cover={c.cover} style:--spine={c.spine}>
        <span class="tag mono" aria-hidden="true">{book.march_count}</span>
        <span class="cover-label" aria-hidden="true">{book.name}</span>
      </span>
      <span class="name">{book.name}</span>
      <span class="sub mono">{marchCount(book.march_count)}</span>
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
  .tile {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-width: 0;
  }
  .link {
    display: flex;
    flex-direction: column;
    gap: 2px;
    color: var(--text);
    text-decoration: none;
  }
  .cover {
    position: relative;
    aspect-ratio: 3 / 4;
    border-radius: var(--radius);
    background: var(--cover);
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    padding: 13px 13px 13px 21px;
    overflow: hidden;
    box-shadow: -3px 5px 14px -8px rgba(40, 28, 16, 0.55);
    transition: transform 0.15s, box-shadow 0.15s;
    margin-bottom: 8px;
  }
  .cover::before {
    content: '';
    position: absolute;
    inset: 0 auto 0 0;
    width: 12px;
    background: var(--spine);
    border-right: 1px solid rgba(0, 0, 0, 0.22);
  }
  .link:hover .cover {
    transform: translateY(-3px);
    box-shadow: -5px 10px 20px -10px rgba(40, 28, 16, 0.6);
  }
  .tag {
    position: absolute;
    top: 10px;
    right: 10px;
    font-size: 11px;
    font-weight: 500;
    padding: 2px 7px;
    border-radius: 5px;
    background: rgba(0, 0, 0, 0.25);
    color: #fbf4e8;
  }
  .cover-label {
    font-family: var(--font-display);
    font-size: 15px;
    font-weight: 600;
    line-height: 1.2;
    color: #fbf4e8;
    overflow-wrap: anywhere;
  }
  .name {
    font-weight: 600;
    overflow-wrap: anywhere;
  }
  .sub {
    font-size: 12px;
    color: var(--text-muted);
  }
  .acts {
    display: flex;
    gap: 2px;
    margin-left: -8px;
  }
</style>
