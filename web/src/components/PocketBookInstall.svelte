<script lang="ts">
  import { onMount } from 'svelte';
  import {
    BAND_LOGO_URL,
    deleteBandLogo,
    installOnPocketBook,
    listPocketBooks,
    uploadBandLogo,
    type PocketBookDrive,
  } from '../lib/api';
  import { errorText } from '../lib/errors';

  let drives = $state<PocketBookDrive[]>([]);
  let bundled = $state(true);
  let loaded = $state(false);
  let loadError = $state('');
  let addToBar = $state(true);
  let bandLogo = $state(false);
  let setLogo = $state(true);
  let logoVersion = $state(0);
  let logoBusy = $state(false);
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
      bandLogo = r.band_logo;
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
      const { device } = await installOnPocketBook(d.root, addToBar, bandLogo && setLogo);
      drives = drives.map((x) => (x.root === d.root ? device : x));
      done = `Fertig. PocketBook (${d.label}) am PC sicher auswerfen und neu starten (Einschalttaste lang drücken › Neustart). Danach steht Tutti mit eigenem Symbol${addToBar ? ' auch in der Bodenleiste der Startseite' : ' in den Programmen'}.`;
    } catch (e) {
      failure = errorText(e, 'Installation fehlgeschlagen');
    } finally {
      busy = '';
    }
  }

  async function onLogo(e: Event) {
    const input = e.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';
    if (!file) return;
    logoBusy = true;
    failure = '';
    try {
      await uploadBandLogo(file);
      bandLogo = true;
      setLogo = true;
      logoVersion++;
    } catch (err) {
      failure = errorText(err, 'Logo konnte nicht gespeichert werden');
    } finally {
      logoBusy = false;
    }
  }

  async function removeLogo() {
    failure = '';
    try {
      await deleteBandLogo();
      bandLogo = false;
    } catch (err) {
      failure = errorText(err, 'Logo konnte nicht entfernt werden');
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
    <p class="notice">Diese Server-Version enthält keine PocketBook-App. Die exe aus dem GitHub-Release enthält sie.</p>
  {:else}
    <div class="logo">
      {#if bandLogo}
        <img src={`${BAND_LOGO_URL}?v=${logoVersion}`} alt="Kapellen-Logo" width="168" height="126" />
      {/if}
      <div>
        <h3>Logo der Kapelle</h3>
        <p class="muted">
          Erscheint auf dem PocketBook, wenn es ausgeschaltet ist oder schläft. Das Logo als PNG mit
          transparentem Hintergrund hochladen. Es wird in Graustufen umgewandelt, der Hintergrund bleibt am Gerät
          durchsichtig.
        </p>
        <div class="logo-actions">
          <label class="btn btn-sm file">
            {bandLogo ? 'Anderes Logo wählen' : 'Logo hochladen'}
            <input
              type="file"
              accept="image/png,image/webp,image/gif,image/bmp"
              aria-label="Kapellen-Logo hochladen"
              disabled={logoBusy}
              onchange={onLogo}
            />
          </label>
          {#if bandLogo}
            <button type="button" class="btn btn-sm btn-ghost" onclick={removeLogo}>Logo entfernen</button>
          {/if}
        </div>
      </div>
    </div>
  {/if}

  {#if !loaded || loadError || !bundled}
    <!-- oben schon erklärt -->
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
    {#if bandLogo}
      <label class="bar">
        <input type="checkbox" bind:checked={setLogo} />
        Kapellen-Logo als Ausschaltbild setzen
      </label>
    {/if}
    <ul class="drives">
      {#each drives as d (d.root)}
        <li>
          <div>
            <strong>{d.label}</strong>
            <span class="state" class:ok={d.app === 'current'}>{STATE[d.app]}</span>
            {#if d.logo}<span class="state ok">Kapellen-Logo ist gesetzt</span>{/if}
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
    gap: var(--space-4);
    margin-top: var(--space-7);
  }
  .head {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: var(--space-4);
  }
  h2 {
    font-size: var(--fs-h2);
  }
  .head p {
    margin-top: var(--space-1);
    max-width: 60ch;
  }
  .bar {
    display: flex;
    align-items: center;
    gap: var(--space-3);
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
    gap: var(--space-2);
  }
  .drives li {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--space-4);
    padding: var(--space-3) var(--space-4);
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    background: var(--surface-2);
  }
  .state {
    margin-left: var(--space-3);
    color: var(--text-muted);
  }
  .state.ok {
    color: var(--success);
  }
  .logo {
    display: flex;
    gap: var(--space-5);
    align-items: flex-start;
    padding: var(--space-4) 0;
    border-top: 1px solid var(--border);
    border-bottom: 1px solid var(--border);
  }
  .logo img {
    width: 168px;
    height: 126px;
    object-fit: contain;
    border-radius: var(--radius-sm);
    border: 1px solid var(--border);
    background: var(--surface-2);
  }
  h3 {
    font-size: var(--fs-body);
  }
  .logo p {
    margin-top: var(--space-1);
    max-width: 60ch;
  }
  .logo-actions {
    display: flex;
    gap: var(--space-2);
    margin-top: var(--space-3);
  }
  .file {
    position: relative;
    cursor: pointer;
  }
  .file input {
    position: absolute;
    inset: 0;
    opacity: 0;
    cursor: pointer;
  }
  .file:focus-within {
    outline: 2px solid var(--focus);
    outline-offset: 2px;
  }
  .done {
    padding: var(--space-3) var(--space-4);
    border-radius: var(--radius-sm);
    background: var(--success-bg);
    color: var(--text);
  }
</style>
