<script lang="ts">
  import { onMount } from 'svelte';
  import { listDevices, setDeviceInstruments, renameDevice, deleteDevice, type Device } from '../lib/api';
  import { sortByCatalog } from '../lib/catalog';
  import { setTitle } from '../lib/title';
  import { errorText } from '../lib/errors';
  import { confirm } from '../lib/stores/dialog';
  import { toast } from '../lib/stores/toasts';
  import { plural } from '../lib/format';
  import PocketBookInstall from '../components/PocketBookInstall.svelte';
  import DeviceCard from '../components/DeviceCard.svelte';
  import EmptyState from '../components/EmptyState.svelte';

  let devices = $state<Device[]>([]);
  let loaded = $state(false);
  let loadError = $state('');
  let waiting = $derived(devices.filter((d) => d.instruments.length === 0).length);

  async function load() {
    try {
      devices = await listDevices();
      loadError = '';
    } catch (e) {
      loadError = errorText(e, 'Geräte konnten nicht geladen werden');
    } finally {
      loaded = true;
    }
  }

  onMount(() => {
    setTitle('Geräte');
    load();
  });

  const replace = (d: Device) => (devices = devices.map((x) => (x.id === d.id ? d : x)));

  // Zuweisungen sofort anzeigen und pro Gerät nacheinander senden, damit schnelle Klicks
  // auf dem jeweils neuesten Stand aufbauen und keine Änderung verloren geht.
  const queues: Record<number, Promise<void>> = {};

  function assign(d: Device, ids: string[]) {
    const wanted = sortByCatalog(ids);
    replace({ ...d, instruments: wanted });
    const run = async () => {
      try {
        const fresh = await setDeviceInstruments(d.id, wanted);
        const current = devices.find((x) => x.id === d.id);
        if (current && current.instruments.join() === wanted.join()) replace(fresh);
      } catch (e) {
        toast(errorText(e), 'error');
        await load();
      }
    };
    queues[d.id] = (queues[d.id] ?? Promise.resolve()).then(run);
  }

  async function rename(d: Device, name: string) {
    if (name === (d.name ?? '')) return;
    try {
      replace(await renameDevice(d.id, name));
    } catch (e) {
      toast(errorText(e), 'error');
    }
  }

  async function remove(d: Device) {
    const name = d.name || d.serial;
    const ok = await confirm(
      'Gerät löschen?',
      `„${name}" verliert den Zugang zum Server. Um es wieder zu nutzen, muss es sich am Gerät neu registrieren (Sync drücken).`,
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
      <h1>Geräte</h1>
      <p>
        {plural(devices.length, 'PocketBook', 'PocketBooks')} registriert{waiting
          ? `, davon ${waiting} ${waiting === 1 ? 'wartet' : 'warten'} auf Zuweisung`
          : ''}
      </p>
    </div>
    <button type="button" class="btn btn-sm" onclick={load}>Aktualisieren</button>
  </div>

  {#if !loaded}
    <p class="muted" aria-busy="true">Lade …</p>
  {:else if loadError}
    <p class="notice" role="alert">{loadError}</p>
  {:else if devices.length === 0}
    <EmptyState
      title="Noch keine Geräte"
      text="Ein PocketBook erscheint hier, sobald es sich zum ersten Mal meldet: Tutti-App am Gerät öffnen und Sync drücken (Gerät und PC im selben WLAN). Danach hier Instrumente zuweisen."
    />
  {:else}
    <div class="grid">
      {#each devices as d (d.id)}
        <DeviceCard
          device={d}
          oninstruments={(ids) => assign(d, ids)}
          onrename={(n) => rename(d, n)}
          ondelete={() => remove(d)}
        />
      {/each}
    </div>
  {/if}

  <PocketBookInstall />
</div>

<style>
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
    gap: 18px;
    align-items: start;
  }
</style>
