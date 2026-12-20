<script lang="ts">
  import { onMount } from 'svelte';

  let {
    value,
    label,
    maxlength = 120,
    onsave,
    oncancel,
  }: {
    value: string;
    label: string;
    maxlength?: number;
    onsave: (name: string) => Promise<void> | void;
    oncancel: () => void;
  } = $props();

  // svelte-ignore state_referenced_locally
  let draft = $state(value);
  let input: HTMLInputElement | undefined = $state();
  let busy = false;
  let done = false;

  onMount(() => {
    input?.focus();
    input?.select();
  });

  async function commit() {
    if (busy || done) return;
    const name = draft.trim();
    if (!name || name === value) {
      done = true;
      oncancel();
      return;
    }
    busy = true;
    try {
      await onsave(name);
      done = true;
    } catch {
      // onsave zeigt den Fehler selbst an; das Feld bleibt zum Korrigieren offen
    } finally {
      busy = false;
    }
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Enter') {
      e.preventDefault();
      commit();
    } else if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      done = true;
      oncancel();
    }
  }
</script>

<input
  class="rename"
  type="text"
  aria-label={label}
  {maxlength}
  bind:value={draft}
  bind:this={input}
  {onkeydown}
  onblur={commit}
/>

<style>
  .rename {
    font: inherit;
    min-height: 32px;
    padding: var(--space-1) var(--space-2);
  }
</style>
