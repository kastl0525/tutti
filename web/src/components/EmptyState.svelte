<script lang="ts">
  import type { Snippet } from 'svelte';
  let { title, text = '', children }: { title: string; text?: string; children?: Snippet } = $props();
</script>

<div class="empty">
  <svg class="staff" viewBox="0 0 120 40" aria-hidden="true">
    {#each [6, 13, 20, 27, 34] as y (y)}<line x1="0" x2="120" y1={y} y2={y} />{/each}
  </svg>
  <h2>{title}</h2>
  {#if text}<p>{text}</p>{/if}
  {#if children}<div class="action">{@render children()}</div>{/if}
</div>

<style>
  .empty {
    text-align: center;
    padding: 40px 20px 44px;
    border: 1.5px dashed var(--border-strong);
    border-radius: var(--radius-lg);
    background: var(--surface-2);
  }
  .staff {
    width: 120px;
    height: 40px;
    margin-bottom: 14px;
  }
  .staff line {
    stroke: var(--border-strong);
    stroke-width: 1;
  }
  h2 {
    font-size: 18px;
    margin-bottom: 6px;
  }
  p {
    color: var(--text-muted);
    max-width: 460px;
    margin: 0 auto;
  }
  .action {
    margin-top: 16px;
    display: flex;
    justify-content: center;
    gap: 8px;
    flex-wrap: wrap;
  }
</style>
