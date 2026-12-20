<script lang="ts">
  import { label, color } from '../lib/catalog';
  let { id, onremove }: { id: string; onremove?: () => void } = $props();
</script>

<span class="chip">
  <span class="dot" style:background={color(id)} aria-hidden="true"></span>
  <span>{label(id)}</span>
  {#if onremove}
    <button type="button" class="x" aria-label={`${label(id)} entfernen`} onclick={onremove}>×</button>
  {/if}
</span>

<style>
  .chip {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    font-size: var(--fs-sm);
    font-weight: 600;
    padding: var(--space-1) var(--space-2) var(--space-1) var(--space-3);
    border-radius: var(--radius-pill);
    border: 1px solid var(--border-strong);
    background: var(--surface-2);
    color: var(--text);
    min-height: 30px;
  }
  .dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    flex: none;
  }
  .x {
    width: 22px;
    height: 22px;
    border-radius: 50%;
    border: none;
    background: transparent;
    color: var(--text-muted);
    cursor: pointer;
    font-size: var(--fs-ui);
    line-height: 1;
  }
  .x:hover {
    background: var(--accent-soft);
    color: var(--accent-ink);
  }
</style>
