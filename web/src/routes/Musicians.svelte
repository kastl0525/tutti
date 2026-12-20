<script lang="ts">
  import { onMount } from 'svelte';
  import {
    listMusicians,
    listDevices,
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
  let deviceCount = $derived(devices.length);

  async function load() {
    try {
      [musicians, devices] = await Promise.all([listMusicians(), listDevices()]);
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
                    <button type="submit" class="btn btn-primary btn-sm">Anlegen</button>
                    <button type="button" class="btn btn-ghost btn-sm" onclick={() => (newFor = null)}>Abbrechen</button>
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

    {#if musicians.length === 0 && unassigned.length === 0}
      <EmptyState
        title="Noch keine Musiker"
        text="Oben Musiker anlegen und ihnen Stimmen zuweisen. Ein PocketBook oder Tablet erscheint hier unter „Neue Geräte“, sobald es zum ersten Mal synchronisiert (Gerät und PC im selben WLAN)."
      />
    {:else}
      <div class="grid">
        {#each musicians as m (m.id)}
          <MusicianCard
            musician={m}
            oninstruments={(ids) => setParts(m, ids)}
            onrename={(n) => rename(m, n)}
            onunassign={(d) => assign(d, null)}
            ondelete={() => remove(m)}
          />
        {/each}
      </div>
    {/if}
  {/if}

  <PocketBookInstall />
</div>

<style>
  .new {
    margin-bottom: 24px;
    border-color: var(--brass);
    box-shadow: inset 0 0 0 1px var(--brass);
  }
  .new h2 {
    font-size: 21px;
  }
  .new ul {
    list-style: none;
    margin-top: 12px;
  }
  .new li {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
    padding: 10px 0;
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
    font-size: 14px;
    color: var(--text-muted);
  }
  .dev-actions,
  .inline {
    display: flex;
    align-items: center;
    gap: 8px;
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
    gap: 8px;
    max-width: 520px;
    margin-bottom: 24px;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: 18px;
    align-items: start;
  }
</style>
