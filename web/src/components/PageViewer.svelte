<script lang="ts">
  import type { Page } from '../lib/api';
  import { label } from '../lib/catalog';

  let {
    instrument,
    pages,
    ondeletepage,
    onopeneditor,
    ondeletepart,
  }: {
    instrument: string;
    pages: Page[];
    ondeletepage: (p: Page) => void;
    onopeneditor: (p: Page) => void;
    ondeletepart: () => void;
  } = $props();

  let index = $state(0);
  let name = $derived(label(instrument));
  let total = $derived(pages.length);
  let current = $derived(pages[Math.min(index, Math.max(0, total - 1))]);

  $effect(() => {
    if (index > total - 1) index = Math.max(0, total - 1);
  });

  function go(delta: number) {
    index = Math.min(Math.max(0, index + delta), Math.max(0, total - 1));
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'ArrowRight' || e.key === 'PageDown') {
      e.preventDefault();
      go(1);
    } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
      e.preventDefault();
      go(-1);
    }
  }
</script>

<section class="viewer" aria-labelledby="viewer-title">
  <header>
    <h2 id="viewer-title">{name}</h2>
    <button type="button" class="btn btn-ghost btn-sm" aria-label={`Stimme löschen: ${name}`} onclick={ondeletepart}
      >Stimme löschen</button
    >
  </header>
  {#if current}
    <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
    <div class="stage" role="group" aria-label={`Seitenansicht ${name}`} tabindex="0" {onkeydown}>
      <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
      <img
        src={current.image_url}
        alt={`${name}, Seite ${current.number} von ${total}`}
        width="1680"
        height="1264"
        onclick={() => go(1)}
      />
    </div>
    <div class="controls">
      <button type="button" class="btn btn-sm" aria-label="Zurück, vorherige Seite" disabled={index === 0} onclick={() => go(-1)}
        >‹ Zurück</button
      >
      <span class="pos " aria-live="polite">Seite {current.number} / {total}</span>
      <button
        type="button"
        class="btn btn-sm"
        aria-label="Weiter, nächste Seite"
        disabled={index >= total - 1}
        onclick={() => go(1)}>Weiter ›</button
      >
      <span class="spacer"></span>
      <button type="button" class="btn btn-sm" onclick={() => onopeneditor(current)}>Im Editor öffnen</button>
      <button type="button" class="btn btn-danger btn-sm" onclick={() => ondeletepage(current)}>Seite löschen</button>
    </div>
  {:else}
    <p class="muted">Diese Stimme hat keine Seiten.</p>
  {/if}
</section>

<style>
  .viewer {
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
    min-width: 0;
  }
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-3);
  }
  .stage {
    background: var(--sunken);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: var(--space-3);
  }
  /* Die ganze Seite passt ohne Scrollen ins Fenster (quer wie hoch) */
  img {
    display: block;
    margin: 0 auto;
    width: auto;
    height: auto;
    max-width: 100%;
    max-height: max(280px, calc(100vh - 450px));
    background: var(--paper);
    cursor: pointer;
    border: 1px solid var(--border);
  }
  .controls {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    flex-wrap: wrap;
  }
  .pos {
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  .spacer {
    flex: 1;
  }
</style>
