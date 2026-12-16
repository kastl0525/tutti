<script lang="ts">
  import { onMount } from 'svelte';
  import { setTitle } from '../lib/title';
  let { sid }: { sid: string } = $props();
  onMount(() => setTitle('Bildeditor'));
</script>

<div class="page">
  <h1>Bildeditor</h1>
  <p class="muted">{sid}</p>
</div>
