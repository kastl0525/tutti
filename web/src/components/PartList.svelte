<script lang="ts">
  import type { Part } from '../lib/api';
  import { label, color } from '../lib/catalog';
  import { pageCount } from '../lib/format';

  let {
    parts,
    selected,
    onselect,
  }: { parts: Part[]; selected: string | null; onselect: (instrument: string) => void } = $props();
</script>

<ul class="parts" aria-label="Stimmen">
  {#each parts as p (p.instrument)}
    <li>
      <button
        type="button"
        class="part"
        aria-pressed={selected === p.instrument}
        onclick={() => onselect(p.instrument)}
      >
        <span class="dot" style:background={color(p.instrument)} aria-hidden="true"></span>
        <span class="name">{label(p.instrument)}</span>
        <span class="count ">{pageCount(p.page_count)}</span>
      </button>
    </li>
  {/each}
</ul>

<style>
  .parts {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .part {
    width: 100%;
    display: flex;
    align-items: center;
    gap: var(--space-3);
    padding: var(--space-2) var(--space-3);
    border: 1px solid transparent;
    border-radius: var(--radius);
    background: transparent;
    color: var(--text);
    font: inherit;
    text-align: left;
    cursor: pointer;
  }
  .part:hover {
    background: var(--sunken);
  }
  .part[aria-pressed='true'] {
    background: var(--accent-soft);
    color: var(--accent-ink);
    font-weight: 600;
  }
  .dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    flex: none;
  }
  .name {
    flex: 1;
  }
  .count {
    font-size: var(--fs-sm);
    color: inherit;
    opacity: 0.9;
  }
</style>
