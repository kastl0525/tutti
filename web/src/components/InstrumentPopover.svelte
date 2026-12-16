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
    <p class="none">Alle Instrumente sind schon zugewiesen.</p>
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
    border-radius: 11px;
    box-shadow: 0 16px 40px -14px rgba(0, 0, 0, 0.4);
    padding: 6px;
  }
  .pop:focus {
    outline: none;
  }
  .glabel {
    display: block;
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--text-muted);
    padding: 8px 10px 4px;
  }
  button {
    display: flex;
    align-items: center;
    gap: 9px;
    width: 100%;
    text-align: left;
    font: inherit;
    font-size: 13px;
    color: var(--text);
    padding: 7px 10px;
    border: none;
    background: none;
    border-radius: 7px;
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
    font-size: 12.5px;
    color: var(--text-muted);
    padding: 9px 10px;
  }
</style>
