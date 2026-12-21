<script lang="ts">
  import { onMount } from 'svelte';
  import {
    listMusicians,
    listDevices,
    getVersion,
    createMusician,
    renameMusician,
    setMusicianInstruments,
    deleteMusician,
    assignDevice,
    deleteDevice,
    type Device,
    type Musician,
  } from '../lib/api';
  import { sortByCatalog } from '../lib/catalog';
  import { setTitle } from '../lib/title';
  import { errorText } from '../lib/errors';
  import { confirm } from '../lib/stores/dialog';
  import { toast } from '../lib/stores/toasts';
  import { plural, relativeTime } from '../lib/format';
  import { deviceLabel, deviceSerial } from '../lib/devices';
  import PocketBookInstall from '../components/PocketBookInstall.svelte';
  import MusicianCard from '../components/MusicianCard.svelte';
  import MusicianTable from '../components/MusicianTable.svelte';
  import { FILTERS, filterMusicians, registers, type MusicianFilter, type MusicianView } from '../lib/musicians';
  import EmptyState from '../components/EmptyState.svelte';

  const NEW = 'neu';

  let musicians = $state<Musician[]>([]);
  let devices = $state<Device[]>([]);
  let loaded = $state(false);
  let loadError = $state('');
  let newName = $state('');
  let creating = $state(false);
  /** Neues Gerät, für das gerade ein neuer Musiker angelegt wird */
  let newFor = $state<number | null>(null);
  let newForName = $state('');

  let unassigned = $derived(devices.filter((d) => d.musician_id == null));

  // Ansicht (Kacheln/Liste) bleibt im Browser gemerkt; Suche und Filter gelten für beide.
  const VIEW_KEY = 'tutti.musiker.ansicht';
  function savedView(): MusicianView {
    try {
      return localStorage.getItem(VIEW_KEY) === 'liste' ? 'liste' : 'kacheln';
    } catch {
      return 'kacheln';
    }
  }
  let view = $state<MusicianView>(savedView());
  function setView(v: MusicianView) {
    view = v;
    try {
      localStorage.setItem(VIEW_KEY, v);
    } catch {
      /* ohne Speicher: nur für diesen Besuch */
    }
  }
  let serverVersion = $state('');
  let query = $state('');
  let filter = $state<MusicianFilter>('alle');
  let register = $state('');
  let shown = $derived(filterMusicians(musicians, { query, filter, register }));
  let registerOptions = $derived(registers(musicians));
  let filtering = $derived(query.trim() !== '' || filter !== 'alle' || register !== '');
  let deviceCount = $derived(devices.length);

  async function load() {
    try {
      [musicians, devices] = await Promise.all([listMusicians(), listDevices()]);
      serverVersion = await getVersion()
        .then((v) => v.version)
        .catch(() => '');
      loadError = '';
    } catch (e) {
      loadError = errorText(e, 'Musiker konnten nicht geladen werden');
    } finally {
      loaded = true;
    }
  }

  onMount(() => {
    setTitle('Musiker');
    load();
  });

  const replace = (m: Musician) => (musicians = musicians.map((x) => (x.id === m.id ? m : x)));

  // Stimmen sofort anzeigen und pro Musiker nacheinander senden, damit schnelle Klicks
  // auf dem jeweils neuesten Stand aufbauen und keine Änderung verloren geht.
  const queues: Record<number, Promise<void>> = {};

  function setParts(m: Musician, ids: string[]) {
    const wanted = sortByCatalog(ids);
    replace({ ...m, instruments: wanted });
    const run = async () => {
      try {
        const fresh = await setMusicianInstruments(m.id, wanted);
        const current = musicians.find((x) => x.id === m.id);
        if (current && current.instruments.join() === wanted.join()) replace(fresh);
      } catch (e) {
        toast(errorText(e), 'error');
        await load();
      }
    };
    queues[m.id] = (queues[m.id] ?? Promise.resolve()).then(run);
  }

  async function add(e: SubmitEvent) {
    e.preventDefault();
    const name = newName.trim();
    if (!name || creating) return;
    creating = true;
    try {
      const m = await createMusician(name);
      musicians = [...musicians, m].sort((a, b) => a.name.localeCompare(b.name, 'de'));
      newName = '';
      toast(`„${m.name}“ angelegt`);
    } catch (err) {
      toast(errorText(err), 'error');
    } finally {
      creating = false;
    }
  }

  async function rename(m: Musician, name: string) {
    try {
      replace(await renameMusician(m.id, name));
    } catch (e) {
      toast(errorText(e), 'error');
      throw e;
    }
  }

  async function remove(m: Musician) {
    const ok = await confirm(
      'Musiker löschen?',
      m.devices.length
        ? `„${m.name}“ wird gelöscht. ${m.devices.length === 1 ? 'Das Gerät steht' : 'Die Geräte stehen'} danach wieder unter „Neue Geräte“.`
        : `„${m.name}“ wird gelöscht.`,
    );
    if (!ok) return;
    try {
      await deleteMusician(m.id);
      toast(`„${m.name}“ gelöscht`);
      await load();
    } catch (e) {
      toast(errorText(e), 'error');
    }
  }

  async function assign(d: Device, musicianId: number | null) {
    try {
      await assignDevice(d.id, musicianId);
      const m = musicians.find((x) => x.id === musicianId);
      toast(m ? `${deviceLabel(d)} gehört jetzt zu ${m.name}` : `${deviceLabel(d)} gelöst`);
      await load();
    } catch (e) {
      toast(errorText(e), 'error');
    }
  }

  async function createFor(e: SubmitEvent, d: Device) {
    e.preventDefault();
    const name = newForName.trim();
    if (!name) return;
    try {
      const m = await createMusician(name);
      newFor = null;
      newForName = '';
      musicians = [...musicians, m];
      await assign(d, m.id);
    } catch (err) {
      toast(errorText(err), 'error');
    }
  }

  function pick(d: Device, value: string) {
    if (value === NEW) {
      newFor = d.id;
      newForName = d.name ?? '';
    } else if (value) {
      newFor = null;
      assign(d, Number(value));
    }
  }

  async function removeDevice(d: Device) {
    const ok = await confirm(
      'Gerät löschen?',
      `„${deviceLabel(d)}“ verliert den Zugang zum Server. Synchronisieren am Gerät meldet es wieder an.`,
    );
    if (!ok) return;
    try {
      await deleteDevice(d.id);
      devices = devices.filter((x) => x.id !== d.id);
      toast('Gerät gelöscht');
    } catch (e) {
      toast(errorText(e), 'error');
    }
  }
</script>

<div class="page">
  <div class="page-head">
    <div>
      <h1>Musiker</h1>
      <p>
        {plural(musicians.length, 'Musiker', 'Musiker')} mit {plural(deviceCount - unassigned.length, 'Gerät', 'Geräten')}.
        Stimmen gelten für alle Geräte eines Musikers.
      </p>
    </div>
    <button type="button" class="btn btn-sm" onclick={load}>Aktualisieren</button>
  </div>

  {#if !loaded}
    <p class="muted" aria-busy="true">Lädt …</p>
  {:else if loadError}
    <p class="notice" role="alert">{loadError}</p>
  {:else}
    {#if unassigned.length}
      <section class="card new" aria-labelledby="new-devices-h">
        <h2 id="new-devices-h">Neue Geräte</h2>
        <p class="muted">Diese Geräte haben sich angemeldet und gehören noch niemandem.</p>
        <ul>
          {#each unassigned as d (d.id)}
            <li>
              <div class="dev">
                <span class="dev-name">{deviceLabel(d)}</span>
                <span class="dev-meta" title={d.serial}
                  >{deviceSerial(d)}, {d.last_seen ? `zuletzt ${relativeTime(d.last_seen)}` : 'noch nie synchronisiert'}</span
                >
              </div>
              <div class="dev-actions">
                {#if newFor === d.id}
                  <form class="inline" onsubmit={(e) => createFor(e, d)}>
                    <label class="sr-only" for={`new-for-${d.id}`}>Name des neuen Musikers</label>
                    <input id={`new-for-${d.id}`} type="text" maxlength="60" placeholder="z. B. Florian" bind:value={newForName} />
                    <button type="submit" class="btn btn-primary">Anlegen</button>
                    <button type="button" class="btn btn-ghost" onclick={() => (newFor = null)}>Abbrechen</button>
                  </form>
                {:else}
                  <label class="sr-only" for={`assign-${d.id}`}>{deviceLabel(d)} zuordnen</label>
                  <select id={`assign-${d.id}`} value="" onchange={(e) => pick(d, e.currentTarget.value)}>
                    <option value="">Musiker zuordnen …</option>
                    {#each musicians as m (m.id)}
                      <option value={String(m.id)}>{m.name}</option>
                    {/each}
                    <option value={NEW}>Neuer Musiker …</option>
                  </select>
                {/if}
                <button
                  type="button"
                  class="btn btn-ghost btn-sm"
                  aria-label={`${deviceLabel(d)} löschen`}
                  onclick={() => removeDevice(d)}>Löschen</button
                >
              </div>
            </li>
          {/each}
        </ul>
      </section>
    {/if}

    <form class="create" onsubmit={add}>
      <label class="sr-only" for="musician-new">Name des neuen Musikers</label>
      <input id="musician-new" type="text" maxlength="60" placeholder="Neuer Musiker …" bind:value={newName} />
      <button type="submit" class="btn btn-primary" disabled={!newName.trim() || creating}>Anlegen</button>
    </form>

    {#if musicians.length > 0}
      <div class="toolbar">
        <input
          type="search"
          class="search"
          placeholder="Suchen nach Name, Stimme oder Gerät …"
          aria-label="Musiker durchsuchen"
          bind:value={query}
        />
        <select aria-label="Filter" bind:value={filter}>
          {#each FILTERS as f (f.id)}<option value={f.id}>{f.label}</option>{/each}
        </select>
        <select aria-label="Register" bind:value={register}>
          <option value="">Alle Register</option>
          {#each registerOptions as r (r)}<option value={r}>{r}</option>{/each}
        </select>
        <div class="view" role="group" aria-label="Ansicht">
          <button type="button" class="btn" aria-pressed={view === 'kacheln'} onclick={() => setView('kacheln')}>Kacheln</button>
          <button type="button" class="btn" aria-pressed={view === 'liste'} onclick={() => setView('liste')}>Liste</button>
        </div>
      </div>
      {#if filtering}
        <p class="muted count" role="status">
          {shown.length} von {musicians.length} Musikern
          <button type="button" class="link-btn" onclick={() => ((query = ''), (filter = 'alle'), (register = ''))}>Filter zurücksetzen</button>
        </p>
      {/if}
    {/if}

    {#if musicians.length === 0 && unassigned.length === 0}
      <EmptyState
        title="Noch keine Musiker"
        text="Oben Musiker anlegen und ihnen Stimmen zuweisen. Ein PocketBook oder Tablet erscheint hier unter „Neue Geräte“, sobald es zum ersten Mal synchronisiert (Gerät und PC im selben WLAN)."
      />
    {:else if filtering && shown.length === 0}
      <p class="muted">Kein Musiker passt zu Suche und Filter.</p>
    {:else if view === 'liste'}
      <MusicianTable
        musicians={shown}
        oninstruments={setParts}
        onrename={rename}
        ondelete={remove}
      />
    {:else}
      <div class="grid">
        {#each shown as m (m.id)}
          <MusicianCard
            musician={m}
            oninstruments={(ids) => setParts(m, ids)}
            onrename={(n) => rename(m, n)}
            onunassign={(d) => assign(d, null)}
            ondelete={() => remove(m)}
            {serverVersion}
          />
        {/each}
      </div>
    {/if}
  {/if}

  <PocketBookInstall />
</div>

<style>
  .new {
    margin-bottom: var(--space-6);
    border-color: var(--brass);
    box-shadow: inset 0 0 0 1px var(--brass);
  }
  .new h2 {
    font-size: var(--fs-h2);
  }
  .new ul {
    list-style: none;
    margin-top: var(--space-3);
  }
  .new li {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-4);
    flex-wrap: wrap;
    padding: var(--space-3) 0;
  }
  .new li + li {
    border-top: 1px solid var(--border);
  }
  .dev {
    display: flex;
    flex-direction: column;
    min-width: 0;
  }
  .dev-name {
    font-weight: 650;
  }
  .dev-meta {
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  .dev-actions,
  .inline {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    flex-wrap: wrap;
  }
  .dev-actions select {
    width: auto;
    min-width: 220px;
  }
  .inline input {
    width: 220px;
  }
  .create {
    display: flex;
    gap: var(--space-2);
    max-width: 520px;
    margin-bottom: var(--space-6);
  }
  .toolbar {
    display: flex;
    gap: var(--space-2);
    flex-wrap: wrap;
    align-items: center;
    margin-bottom: var(--space-4);
  }
  .toolbar .search {
    flex: 1;
    min-width: 240px;
  }
  .toolbar select {
    width: auto;
  }
  .view {
    display: flex;
    margin-left: auto;
  }
  .view .btn {
    border-radius: 0;
  }
  .view .btn:first-child {
    border-radius: var(--radius) 0 0 var(--radius);
  }
  .view .btn:last-child {
    border-radius: 0 var(--radius) var(--radius) 0;
    margin-left: -1px;
  }
  .view .btn[aria-pressed='true'] {
    background: var(--accent);
    border-color: var(--accent);
    color: var(--accent-text);
  }
  .count {
    margin-bottom: var(--space-3);
  }
  .link-btn {
    background: none;
    border: none;
    padding: 0;
    margin-left: var(--space-2);
    color: var(--link);
    text-decoration: underline;
    font: inherit;
    cursor: pointer;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: var(--space-5);
    align-items: start;
  }
</style>
