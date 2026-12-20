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
    padding: var(--space-8) var(--space-7);
    border-radius: var(--radius-lg);
    background: var(--surface);
    border: 1px solid var(--border);
  }
  h2 {
    margin-bottom: var(--space-2);
  }
  p {
    color: var(--text-muted);
    max-width: 56ch;
  }
  .action {
    margin-top: var(--space-5);
    display: flex;
    gap: var(--space-2);
    flex-wrap: wrap;
  }
</style>
