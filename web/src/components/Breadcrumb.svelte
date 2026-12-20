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
    gap: 6px;
    font-size: var(--fs-sm);
    color: var(--text-muted);
    margin-bottom: 12px;
  }
  li {
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }
  span[aria-current] {
    color: var(--text);
    font-weight: 500;
  }
  .sep {
    color: var(--text-muted);
  }
</style>
