<script lang="ts">
  import { onMount } from 'svelte';
  import { installOnPocketBook, listPocketBooks, type PocketBookDrive } from '../lib/api';
  import { errorText } from '../lib/errors';

  let drives = $state<PocketBookDrive[]>([]);
  let bundled = $state(true);
  let loaded = $state(false);
  let loadError = $state('');
  let addToBar = $state(true);
  let busy = $state('');
  let done = $state('');
  let failure = $state('');

  const STATE: Record<PocketBookDrive['app'], string> = {
    missing: 'Tutti ist noch nicht installiert',
    outdated: 'Ältere Tutti-Version installiert',
    current: 'Tutti ist aktuell',
  };
  const ACTION: Record<PocketBookDrive['app'], string> = {
    missing: 'Tutti installieren',
    outdated: 'Tutti aktualisieren',
    current: 'Erneut installieren',
  };

  async function scan() {
    loadError = '';
    try {
      const r = await listPocketBooks();
      drives = r.devices;
      bundled = r.bundled;
    } catch (e) {
      loadError = errorText(e, 'Suche nach PocketBooks fehlgeschlagen');
    } finally {
      loaded = true;
    }
  }

  async function install(d: PocketBookDrive) {
    busy = d.root;
    done = '';
    failure = '';
    try {
      const { device } = await installOnPocketBook(d.root, addToBar);
      drives = drives.map((x) => (x.root === d.root ? device : x));
      done = `Fertig. PocketBook (${d.label}) am PC sicher auswerfen und neu starten (Einschalttaste lang drücken › Neustart). Danach steht Tutti mit eigenem Symbol${addToBar ? ' auch in der Bodenleiste der Startseite' : ' in den Programmen'}.`;
    } catch (e) {
      failure = errorText(e, 'Installation fehlgeschlagen');
    } finally {
      busy = '';
    }
  }

  onMount(scan);
</script>

<section class="card pb" aria-labelledby="pb-head">
  <div class="head">
    <div>
      <h2 id="pb-head">Tutti auf ein PocketBook installieren</h2>
      <p class="muted">
        PocketBook per USB an diesen PC anschließen. Tutti wird mit eigenem Symbol installiert oder aktualisiert.
      </p>
    </div>
    <button type="button" class="btn btn-sm" onclick={scan}>Erneut suchen</button>
  </div>

  {#if !loaded}
    <p class="muted" aria-busy="true">Suche …</p>
  {:else if loadError}
    <p class="muted">{loadError}</p>
  {:else if !bundled}
    <p class="notice">Diese Server-Version enthält keine PocketBook-App. Die fertige exe aus dem Release bringt sie mit.</p>
  {:else if drives.length === 0}
    <p class="muted">
      Kein PocketBook per USB angeschlossen. Am Gerät „PC-Verbindung“ wählen, kurz warten und auf „Erneut suchen“
      tippen.
    </p>
  {:else}
    <label class="bar">
      <input type="checkbox" bind:checked={addToBar} />
      Auch in die Bodenleiste der Startseite legen
    </label>
    <ul class="drives">
      {#each drives as d (d.root)}
        <li>
          <div>
            <strong>{d.label}</strong>
            <span class="state" class:ok={d.app === 'current'}>{STATE[d.app]}</span>
          </div>
          <button
            type="button"
            class="btn btn-primary btn-sm"
            disabled={busy !== ''}
            aria-label={`${ACTION[d.app]} auf ${d.label}`}
            onclick={() => install(d)}>{busy === d.root ? 'Installiere …' : ACTION[d.app]}</button
          >
        </li>
      {/each}
    </ul>
  {/if}

  {#if done}<p class="done" role="status">{done}</p>{/if}
  {#if failure}<p class="notice" role="alert">{failure}</p>{/if}
</section>

<style>
  .pb {
    display: flex;
    flex-direction: column;
    gap: 14px;
    margin-top: 28px;
  }
  .head {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;
  }
  h2 {
    font-size: 19px;
  }
  .head p {
    margin-top: 4px;
    max-width: 60ch;
  }
  .bar {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .bar input {
    width: 20px;
    height: 20px;
    accent-color: var(--accent);
  }
  .drives {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .drives li {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    padding: 10px 14px;
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    background: var(--surface-2);
  }
  .state {
    margin-left: 12px;
    color: var(--text-muted);
  }
  .state.ok {
    color: var(--success);
  }
  .done {
    padding: 10px 14px;
    border-radius: var(--radius-sm);
    background: var(--success-bg);
    color: var(--text);
  }
</style>
