<script lang="ts">
  import { onMount } from 'svelte';
  import Sortable from 'sortablejs';
  import type { March } from '../lib/api';
  import { plural, pageCount } from '../lib/format';
  import InlineRename from './InlineRename.svelte';

  let {
    marches,
    bookId,
    sortable,
    onmove,
    onreorder,
    onlabel,
    onrename,
    ondelete,
  }: {
    marches: March[];
    bookId: number;
    sortable: boolean;
    onmove: (m: March, delta: number) => void;
    onreorder: (ids: number[]) => void;
    onlabel: (m: March, label: string) => void;
    onrename: (m: March, name: string) => Promise<void>;
    ondelete: (m: March) => void;
  } = $props();

  let tbody: HTMLTableSectionElement | undefined = $state();
  let editing = $state<number | null>(null);
  let sorter: Sortable | null = null;

  onMount(() => {
    if (!tbody) return;
    sorter = Sortable.create(tbody, {
      handle: '.handle',
      animation: 150,
      disabled: !sortable,
      onEnd: (evt) => {
        const { oldIndex, newIndex, item, from } = evt;
        if (oldIndex === undefined || newIndex === undefined || oldIndex === newIndex) return;
        // DOM-Verschiebung zurücknehmen – Svelte rendert die neue Reihenfolge selbst.
        from.removeChild(item);
        from.insertBefore(item, from.children[oldIndex] ?? null);
        const ids = marches.map((m) => m.id);
        const [moved] = ids.splice(oldIndex, 1);
        ids.splice(newIndex, 0, moved);
        onreorder(ids);
      },
    });
    return () => sorter?.destroy();
  });

  $effect(() => {
    sorter?.option('disabled', !sortable);
  });
</script>

<table class="marches">
  <thead>
    <tr>
      {#if sortable}<th class="col-handle"><span class="sr-only">Ziehen</span></th>{/if}
      <th class="col-nr">Nr.</th>
      <th>Marsch</th>
      <th class="col-num">Stimmen</th>
      <th class="col-num">Seiten</th>
      <th class="col-acts"><span class="sr-only">Aktionen</span></th>
    </tr>
  </thead>
  <tbody bind:this={tbody}>
    {#each marches as m, i (m.id)}
      <tr class:empty={m.page_count === 0}>
        {#if sortable}
          <td class="col-handle"><span class="handle" aria-hidden="true" title="Ziehen zum Sortieren">⠿</span></td>
        {/if}
        <td class="col-nr">
          <input
            class="label"
            class:filled={m.label}
            type="text"
            placeholder="–"
            maxlength="12"
            value={m.label}
            aria-label={`Anzeigenummer für ${m.name}`}
            onchange={(e) => onlabel(m, e.currentTarget.value.trim())}
          />
        </td>
        <td class="col-name">
          {#if editing === m.id}
            <InlineRename
              value={m.name}
              label={`Neuer Name für ${m.name}`}
              onsave={async (n) => {
                await onrename(m, n);
                editing = null;
              }}
              oncancel={() => (editing = null)}
            />
          {:else}
            <a href={`#/maersche/${m.id}?buch=${bookId}`}>{m.name}</a>
            {#if m.page_count === 0}<span class="nonotes">noch keine Noten</span>{/if}
          {/if}
        </td>
        <td class="col-num">{m.part_count}<span class="sr-only"> {m.part_count === 1 ? 'Stimme' : 'Stimmen'}</span></td>
        <td class="col-num" title={pageCount(m.page_count)}>{m.page_count}</td>
        <td class="col-acts">
          {#if sortable}
            <button
              type="button"
              class="icon-btn"
              aria-label={`${m.name} nach oben`}
              disabled={i === 0}
              onclick={() => onmove(m, -1)}>↑</button
            >
            <button
              type="button"
              class="icon-btn"
              aria-label={`${m.name} nach unten`}
              disabled={i === marches.length - 1}
              onclick={() => onmove(m, 1)}>↓</button
            >
          {/if}
          <button type="button" class="btn btn-ghost btn-sm" aria-label={`${m.name} umbenennen`} onclick={() => (editing = m.id)}
            >Umbenennen</button
          >
          <button type="button" class="btn btn-ghost btn-sm" aria-label={`${m.name} löschen`} onclick={() => ondelete(m)}
            >Löschen</button
          >
        </td>
      </tr>
    {/each}
  </tbody>
</table>
<p class="sr-only">{plural(marches.length, 'Marsch', 'Märsche')} angezeigt</p>

<style>
  .marches {
    width: 100%;
    border-collapse: collapse;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    overflow: hidden;
  }
  th {
    text-align: left;
    font-size: 14px;
    font-weight: 650;
    color: var(--text-muted);
    padding: 10px 12px;
    background: var(--surface-2);
    border-bottom: 1px solid var(--border);
  }
  td {
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    vertical-align: middle;
  }
  tr:last-child td {
    border-bottom: none;
  }
  .col-handle {
    width: 28px;
    padding-right: 0;
  }
  .handle {
    cursor: grab;
    color: var(--text-muted);
    font-size: 16px;
    user-select: none;
  }
  .col-nr {
    width: 84px;
  }
  /* Anzeigenummer als Messing-Plakette; leer nur als Umriss */
  .label {
    width: 60px;
    min-height: 36px;
    padding: 4px 6px;
    text-align: center;
    font-weight: 500;
    font-stretch: 90%;
    border-radius: var(--radius-sm);
    border: 1px dashed var(--border-strong);
    background: transparent;
  }
  .label.filled {
    background: var(--brass);
    color: var(--brass-ink);
    border: 1px solid var(--brass);
    font-weight: 700;
    font-size: 17px;
  }
  .label.filled:focus {
    background: var(--surface);
    color: var(--text);
  }
  .col-name a {
    color: var(--text);
    font-size: 17px;
    font-weight: 600;
    text-decoration: none;
    overflow-wrap: break-word;
    hyphens: auto;
  }
  .nonotes {
    display: block;
    color: var(--text-muted);
    font-size: 14px;
  }
  .col-name a:hover {
    color: var(--accent-ink);
    text-decoration: underline;
  }
  .col-num {
    width: 80px;
    text-align: right;
    color: var(--text-muted);
  }
  .col-acts {
    width: 1%;
    white-space: nowrap;
    text-align: right;
  }
  @media (max-width: 700px) {
    .col-num {
      display: none;
    }
    td,
    th {
      padding-left: 6px;
      padding-right: 6px;
    }
    .col-acts {
      white-space: normal;
      width: 96px;
    }
    .col-acts :global(.btn) {
      width: 100%;
      justify-content: flex-end;
    }
    .col-name a {
      font-size: 16px;
    }
    .col-nr {
      width: 56px;
    }
    .label {
      width: 46px;
    }
    .col-handle {
      display: none;
    }
  }
</style>
