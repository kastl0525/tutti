<script lang="ts">
  // Wortmarke „tutti“ (Literata, Bogen + Achtelnote). Hell/Dunkel per data-theme.
  let { height = 32, alt = 'tutti' }: { height?: number; alt?: string } = $props();
  const ratio = 2.0; // Breite/Höhe der Wortmarke (viewBox)
</script>

<span class="logo" style:height={`${height}px`}>
  <img class="light" src="/logo.svg" {alt} height={height} width={Math.round(height * ratio)} />
  <img class="dark" src="/logo-dark.svg" alt="" aria-hidden="true" height={height} width={Math.round(height * ratio)} />
</span>

<style>
  .logo {
    display: inline-flex;
    align-items: center;
  }
  img {
    display: block;
    height: 100%;
    width: auto;
  }
  .dark {
    display: none;
  }
  :global([data-theme='dark']) .light {
    display: none;
  }
  :global([data-theme='dark']) .dark {
    display: block;
  }
</style>
