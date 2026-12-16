<script lang="ts">
  import { onMount } from 'svelte';
  import { setTitle } from '../lib/title';
  let { bookId }: { bookId: number } = $props();
  onMount(() => setTitle('Marschbuch'));
</script>

<div class="page">
  <h1>Marschbuch</h1>
  <p class="muted">{bookId}</p>
</div>
