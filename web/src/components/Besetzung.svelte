<script lang="ts">
  // Besetzungsraster: die Stimmen der Besetzung des Buchs (ohne Variante alle), gruppiert. Volle Felder haben Noten,
  // gestrichelte zeigen, was noch fehlt, und führen direkt zum Hochladen.
  import type { Part } from '../lib/api';
  import { groups, shortLabel } from '../lib/catalog';
  import { plural } from '../lib/format';

  let {
    bookId,
    marchId,
    parts,
    instruments = null,
  }: { bookId: number; marchId: number; parts: Part[]; instruments?: string[] | null } = $props();

  let pages = $derived(new Map(parts.filter((p) => p.page_count > 0).map((p) => [p.instrument, p.page_count])));
  let rows = $derived(
    groups(instruments ?? undefined).map((g) => {
      const items = g.instruments.map((i) => ({ id: i.id, label: shortLabel(i.id), n: pages.get(i.id) ?? 0 }));
      const missing = items.filter((i) => i.n === 0).length;
      return {
        ...g,
        items,
        summary: missing === 0 ? 'vollständig' : missing === 1 ? '1 fehlt' : `${missing} fehlen`,
      };
    }),
  );
</script>

{#each rows as g (g.id)}
  <div class="group">
    <h3>{g.label} <span class="sum">{g.summary}</span></h3>
    <ul>
      {#each g.items as it (it.id)}
        <li>
          {#if it.n > 0}
            <a class="cell" href={`#/maersche/${marchId}?buch=${bookId}`}>
              <span class="name">{it.label}</span>
              <span class="meta">{plural(it.n, 'Seite', 'Seiten')}</span>
            </a>
          {:else}
            <a class="cell missing" href={`#/hochladen?buch=${bookId}&marsch=${marchId}`}>
              <span class="name">{it.label}</span>
              <span class="meta">fehlt</span>
            </a>
          {/if}
        </li>
      {/each}
    </ul>
  </div>
{/each}

<style>
  .group + .group {
    margin-top: var(--space-5);
  }
  h3 {
    font-size: var(--fs-body);
    margin-bottom: var(--space-2);
  }
  .sum {
    font-weight: 400;
    color: var(--text-muted);
  }
  ul {
    list-style: none;
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(112px, 1fr));
    gap: var(--space-2);
  }
  .cell {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-height: 60px;
    padding: var(--space-3) var(--space-3);
    border-radius: var(--radius);
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--text);
    text-decoration: none;
  }
  .cell:hover {
    border-color: var(--accent);
  }
  .name {
    font-weight: 600;
  }
  .meta {
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  .missing {
    border-style: dashed;
    border-color: var(--border-strong);
    background: var(--surface-2);
  }
  .missing .meta {
    color: var(--link);
    font-weight: 600;
  }
</style>
