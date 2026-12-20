<script lang="ts">
  import { onMount } from 'svelte';
  import { groups, label, color } from '../lib/catalog';

  let {
    assigned,
    title,
    anchor,
    onpick,
    onclose,
  }: {
    assigned: string[];
    title: string;
    anchor: HTMLElement | undefined;
    onpick: (id: string) => void;
    onclose: (restoreFocus: boolean) => void;
  } = $props();

  let pop: HTMLDivElement | undefined = $state();
  let available = $derived(
    groups()
      .map((g) => ({ ...g, instruments: g.instruments.filter((i) => !assigned.includes(i.id)) }))
      .filter((g) => g.instruments.length > 0),
  );

  onMount(() => {
    pop?.querySelector<HTMLButtonElement>('button')?.focus();
    const outside = (e: Event) => {
      const t = e.target as Node;
      if (pop && !pop.contains(t) && !anchor?.contains(t)) onclose(false);
    };
    document.addEventListener('pointerdown', outside, true);
    return () => document.removeEventListener('pointerdown', outside, true);
  });

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      onclose(true);
    }
  }
</script>

<div class="pop" role="dialog" aria-label={title} bind:this={pop} {onkeydown} tabindex="-1">
  {#if available.length === 0}
    <p class="none">Alle Stimmen sind schon zugewiesen.</p>
  {:else}
    {#each available as g (g.id)}
      <div role="group" aria-label={g.label} class="grp">
        <span class="glabel" aria-hidden="true">{g.label}</span>
        {#each g.instruments as i (i.id)}
          <button type="button" onclick={() => onpick(i.id)}>
            <span class="dot" style:background={color(i.id)} aria-hidden="true"></span>{label(i.id)}
          </button>
        {/each}
      </div>
    {/each}
  {/if}
</div>

<style>
  .pop {
    position: absolute;
    top: calc(100% + 6px);
    left: 0;
    z-index: 30;
    width: 230px;
    max-height: 340px;
    overflow-y: auto;
    background: var(--surface);
    border: 1px solid var(--border-strong);
    border-radius: var(--radius-lg);
    box-shadow: var(--shadow-pop);
    padding: var(--space-2);
  }
  .pop:focus {
    outline: none;
  }
  .glabel {
    display: block;
    font-size: var(--fs-sm);
    font-weight: 650;
    color: var(--text-muted);
    padding: var(--space-2) var(--space-3) var(--space-1);
  }
  button {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    width: 100%;
    text-align: left;
    font: inherit;
    font-size: var(--fs-sm);
    color: var(--text);
    padding: var(--space-2) var(--space-3);
    border: none;
    background: none;
    border-radius: var(--radius);
    cursor: pointer;
  }
  button:hover {
    background: var(--sunken);
  }
  .dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    flex: none;
  }
  .none {
    font-size: var(--fs-sm);
    color: var(--text-muted);
    padding: var(--space-3) var(--space-3);
  }
</style>
