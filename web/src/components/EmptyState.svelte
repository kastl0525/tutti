<script lang="ts">
  import type { Snippet } from 'svelte';
  let { title, text = '', children }: { title: string; text?: string; children?: Snippet } = $props();
</script>

<div class="empty">
  <h2>{title}</h2>
  {#if text}<p>{text}</p>{/if}
  {#if children}<div class="action">{@render children()}</div>{/if}
</div>

<style>
  .empty {
    padding: 32px 28px;
    border-radius: var(--radius-lg);
    background: var(--surface);
    border: 1px solid var(--border);
  }
  h2 {
    margin-bottom: 6px;
  }
  p {
    color: var(--text-muted);
    max-width: 56ch;
  }
  .action {
    margin-top: 18px;
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }
</style>
