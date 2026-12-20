<script lang="ts">
  import { tick } from 'svelte';
  import { dialog, closeDialog } from '../lib/stores/dialog';
  import { trapTab } from '../lib/focus';

  let box: HTMLDivElement | undefined = $state();
  let cancelBtn: HTMLButtonElement | undefined = $state();
  let opener: HTMLElement | null = null;

  $effect(() => {
    if ($dialog) {
      if (!opener) opener = document.activeElement as HTMLElement | null;
      // Fokus auf die harmlose Aktion (Abbrechen); Effekte laufen nach dem DOM-Update.
      cancelBtn?.focus();
    }
  });

  function close(ok: boolean) {
    const o = opener;
    opener = null;
    closeDialog(ok);
    tick().then(() => {
      if (o && document.contains(o)) o.focus();
    });
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      close(false);
    } else if (box) {
      trapTab(e, box);
    }
  }

  function onBackdrop(e: MouseEvent) {
    if (e.target === e.currentTarget) close(false);
  }
</script>

{#if $dialog}
  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
  <div class="backdrop" onclick={onBackdrop}>
    <div
      class="dialog"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-title"
      aria-describedby="confirm-text"
      tabindex="-1"
      bind:this={box}
      {onkeydown}
    >
      <h2 id="confirm-title">{$dialog.title}</h2>
      <p id="confirm-text">{$dialog.text}</p>
      <div class="actions">
        <button type="button" class="btn" bind:this={cancelBtn} onclick={() => close(false)}>Abbrechen</button>
        <button
          type="button"
          class="btn {$dialog.danger ? 'btn-danger' : 'btn-primary'}"
          onclick={() => close(true)}>{$dialog.confirmLabel}</button
        >
      </div>
    </div>
  </div>
{/if}

<style>
  .backdrop {
    position: fixed;
    inset: 0;
    z-index: 200;
    display: grid;
    place-items: center;
    background: rgba(20, 14, 8, 0.5);
    backdrop-filter: blur(2px);
    padding: var(--space-4);
  }
  .dialog {
    width: min(420px, 100%);
    background: var(--surface);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    box-shadow: var(--shadow-pop);
    padding: var(--space-6) var(--space-6);
  }
  .dialog:focus {
    outline: none;
  }
  h2 {
    font-size: var(--fs-h2);
    margin-bottom: var(--space-2);
  }
  p {
    color: var(--text-muted);
    margin-bottom: var(--space-5);
    overflow-wrap: anywhere;
  }
  .actions {
    display: flex;
    justify-content: flex-end;
    gap: var(--space-2);
  }
</style>
