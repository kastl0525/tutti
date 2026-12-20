<script lang="ts">
  import { onMount } from 'svelte';
  import { setTitle } from '../lib/title';
  onMount(() => setTitle('Seite nicht gefunden'));
</script>

<div class="page">
  <h1>Seite nicht gefunden</h1>
  <p class="muted" style="margin: var(--space-2) 0 var(--space-4)">Diese Adresse gibt es in Tutti nicht.</p>
  <a class="btn" href="#/buecher">Zu den Marschbüchern</a>
</div>
