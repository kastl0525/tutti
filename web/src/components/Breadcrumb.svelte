<script lang="ts">
  export interface Crumb {
    label: string;
    href?: string;
  }
  let { items }: { items: Crumb[] } = $props();
</script>

<nav class="breadcrumb" aria-label="Navigationspfad">
  <ol>
    {#each items as item, i (i)}
      <li>
        {#if i > 0}<span class="sep" aria-hidden="true">›</span>{/if}
        {#if item.href && i < items.length - 1}
          <a href={item.href}>{item.label}</a>
        {:else}
          <span aria-current={i === items.length - 1 ? 'page' : undefined}>{item.label}</span>
        {/if}
      </li>
    {/each}
  </ol>
</nav>

<style>
  ol {
    list-style: none;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--space-2);
    font-size: var(--fs-sm);
    color: var(--text-muted);
    margin-bottom: var(--space-3);
  }
  li {
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
  }
  span[aria-current] {
    color: var(--text);
    font-weight: 500;
  }
  .sep {
    color: var(--text-muted);
  }
</style>
