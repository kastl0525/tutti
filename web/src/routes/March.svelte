<script lang="ts">
  import { onMount } from 'svelte';
  import { setTitle } from '../lib/title';
  let { marchId }: { marchId: number } = $props();
  onMount(() => setTitle('Marsch'));
</script>

<div class="page">
  <h1>Marsch</h1>
  <p class="muted">{marchId}</p>
</div>
