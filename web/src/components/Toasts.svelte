<script lang="ts">
  import { toasts, dismiss } from '../lib/stores/toasts';
</script>

<div class="toasts" aria-live="polite">
  {#each $toasts as t (t.id)}
    <div class="toast" class:error={t.kind === 'error'}>
      <span class="dot" aria-hidden="true"></span>
      <span class="msg">{t.kind === 'error' ? 'Fehler: ' : ''}{t.message}</span>
      <button type="button" class="close" aria-label="Meldung schließen" onclick={() => dismiss(t.id)}>×</button>
    </div>
  {/each}
</div>

<style>
  .toasts {
    position: fixed;
    bottom: 24px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 300;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    pointer-events: none;
    width: max-content;
    max-width: calc(100vw - 32px);
  }
  .toast {
    pointer-events: auto;
    display: inline-flex;
    align-items: center;
    gap: 9px;
    padding: 8px 8px 8px 16px;
    border-radius: 999px;
    background: var(--toast-bg);
    color: var(--toast-text);
    font-weight: 600;
    font-size: 13.5px;
    box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.45);
    animation: toast-in 0.2s ease-out both;
  }
  .toast.error {
    background: var(--toast-error-bg);
    color: var(--toast-error-text);
  }
  .dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: currentColor;
    flex: none;
  }
  .msg {
    overflow-wrap: anywhere;
  }
  .close {
    border: none;
    background: transparent;
    color: inherit;
    width: 26px;
    height: 26px;
    border-radius: 50%;
    cursor: pointer;
    font-size: 16px;
    line-height: 1;
  }
  @keyframes toast-in {
    from {
      opacity: 0;
      transform: translateY(8px);
    }
  }
</style>
