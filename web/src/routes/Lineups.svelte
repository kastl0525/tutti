<script lang="ts">
  // Besetzungsvarianten (z. B. „Kirche“, „Kleine Besetzung“) und eigene Stimmen der Kapelle.
  // Ein Marschbuch ist mit einer Variante verknüpft: Änderungen gelten für alle seine Bücher.
  import { onMount, tick } from 'svelte';
  import { SvelteSet } from 'svelte/reactivity';
  import {
    createCustomInstrument,
    createLineup,
    deleteCustomInstrument,
    deleteLineup,
    listCustomInstruments,
    listLineups,
    updateCustomInstrument,
    updateLineup,
    type CustomInstrument,
    type Lineup,
  } from '../lib/api';
  import { groups, label, reloadCatalog, shortLabel, sortByCatalog } from '../lib/catalog';
  import { plural } from '../lib/format';
  import { setTitle } from '../lib/title';
  import { confirm } from '../lib/stores/dialog';
  import { toast } from '../lib/stores/toasts';
  import { errorText } from '../lib/errors';
  import EmptyState from '../components/EmptyState.svelte';
  import InlineRename from '../components/InlineRename.svelte';

  const REGISTERS = [
    { id: 'holz', label: 'Holzbläser' },
    { id: 'blech', label: 'Blechbläser' },
    { id: 'schlagwerk', label: 'Schlagwerk' },
    { id: 'sonstige', label: 'Sonstige' },
  ];
  const SHOWN = 12;

  let lineups = $state<Lineup[]>([]);
  let custom = $state<CustomInstrument[]>([]);
  let loaded = $state(false);
  let loadError = $state('');
  let pageError = $state('');
  let catalogVersion = $state(0);

  // Editor: null = zu, sonst neue (id null) oder bestehende Variante
  let editing = $state<{ id: number | null; name: string; picked: SvelteSet<string>; books: number } | null>(null);
  let editError = $state('');
  let saving = $state(false);
  let nameInput = $state<HTMLInputElement | null>(null);

  let newPart = $state('');
  let newGroup = $state('sonstige');
  let partError = $state('');
  let renamingId = $state<string | null>(null);

  let editGroups = $derived.by(() => {
    void catalogVersion;
    return groups();
  });

  async function load() {
    try {
      [lineups, custom] = await Promise.all([listLineups(), listCustomInstruments()]);
      loadError = '';
    } catch (e) {
      loadError = errorText(e, 'Besetzungen konnten nicht geladen werden');
    } finally {
      loaded = true;
    }
  }

  onMount(() => {
    setTitle('Besetzungen');
    load();
  });

  function usage(l: Lineup): string {
    const parts = plural(l.instruments.length, 'Stimme', 'Stimmen');
    if (l.book_count === 0) return `${parts}, noch in keinem Marschbuch`;
    return `${parts}, in ${plural(l.book_count, 'Marschbuch', 'Marschbüchern')}`;
  }

  function summary(l: Lineup): string {
    const names = l.instruments.slice(0, SHOWN).map(shortLabel).join(', ');
    const rest = l.instruments.length - SHOWN;
    return rest > 0 ? `${names} und ${rest} weitere` : names;
  }

  async function open(l: Lineup | null) {
    editError = '';
    editing = l
      ? { id: l.id, name: l.name, picked: new SvelteSet(l.instruments), books: l.book_count }
      : { id: null, name: '', picked: new SvelteSet(), books: 0 };
    await tick();
    nameInput?.focus();
  }

  function toggle(idv: string) {
    if (!editing) return;
    if (editing.picked.has(idv)) editing.picked.delete(idv);
    else editing.picked.add(idv);
  }

  function toggleGroup(ids: string[]) {
    if (!editing) return;
    const s = editing.picked;
    const all = ids.every((i) => s.has(i));
    for (const i of ids) {
      if (all) s.delete(i);
      else s.add(i);
    }
  }

  async function save(e: SubmitEvent) {
    e.preventDefault();
    if (!editing || saving) return;
    const name = editing.name.trim();
    const instruments = sortByCatalog([...editing.picked]);
    if (!name) {
      editError = 'Einen Namen eingeben.';
      return;
    }
    if (instruments.length === 0) {
      editError = 'Mindestens eine Stimme wählen.';
      return;
    }
    saving = true;
    editError = '';
    try {
      if (editing.id === null) {
        const l = await createLineup(name, instruments);
        lineups = [...lineups, l].sort((a, b) => a.name.localeCompare(b.name, 'de'));
        toast(`Besetzung „${l.name}“ angelegt`);
      } else {
        const l = await updateLineup(editing.id, { name, instruments });
        lineups = lineups.map((x) => (x.id === l.id ? l : x));
        toast(`Besetzung „${l.name}“ gespeichert`);
      }
      editing = null;
    } catch (err) {
      editError = errorText(err, 'Speichern fehlgeschlagen');
    } finally {
      saving = false;
    }
  }

  async function remove(l: Lineup) {
    const ok = await confirm('Besetzung löschen?', `„${l.name}“ wird gelöscht. Noten und Marschbücher bleiben erhalten.`);
    if (!ok) return;
    pageError = '';
    try {
      await deleteLineup(l.id);
      lineups = lineups.filter((x) => x.id !== l.id);
      toast(`Besetzung „${l.name}“ gelöscht`);
    } catch (err) {
      pageError = errorText(err, 'Löschen fehlgeschlagen');
    }
  }

  async function refreshCatalog() {
    try {
      await reloadCatalog();
    } catch {
      /* Katalog bleibt beim alten Stand; Anzeige der neuen Stimme folgt beim nächsten Laden */
    }
    catalogVersion++;
  }

  async function addPart(e: SubmitEvent) {
    e.preventDefault();
    const name = newPart.trim();
    if (!name) return;
    partError = '';
    try {
      const c = await createCustomInstrument(name, newGroup);
      custom = [...custom, c];
      newPart = '';
      toast(`Stimme „${c.name}“ angelegt`);
      await refreshCatalog();
    } catch (err) {
      partError = errorText(err, 'Stimme konnte nicht angelegt werden');
    }
  }

  async function renamePart(c: CustomInstrument, name: string) {
    partError = '';
    try {
      const u = await updateCustomInstrument(c.id, { name });
      custom = custom.map((x) => (x.id === u.id ? u : x));
      renamingId = null;
      toast(`Stimme heißt jetzt „${u.name}“`);
      await refreshCatalog();
    } catch (err) {
      partError = errorText(err, 'Stimme konnte nicht umbenannt werden');
      throw err;
    }
  }

  async function removePart(c: CustomInstrument) {
    const ok = await confirm(
      'Stimme löschen?',
      `„${c.name}“ wird aus allen Besetzungen und bei allen Musikern entfernt. Hat die Stimme noch Noten, lässt sie sich nicht löschen.`,
    );
    if (!ok) return;
    partError = '';
    try {
      await deleteCustomInstrument(c.id);
      custom = custom.filter((x) => x.id !== c.id);
      lineups = lineups.map((l) => ({ ...l, instruments: l.instruments.filter((i) => i !== c.id) }));
      await refreshCatalog();
    } catch (err) {
      partError = errorText(err, 'Stimme konnte nicht gelöscht werden');
    }
  }

  const registerLabel = (g: string) => REGISTERS.find((r) => r.id === g)?.label ?? g;
</script>

<div class="page">
  <div class="page-head">
    <div>
      <h1>Besetzungen</h1>
      <p>
        Welche Stimmen ein Marschbuch oder eine Konzertmappe braucht. Angezeigt und verteilt werden nur die Stimmen
        der Besetzung.
      </p>
    </div>
    <button type="button" class="btn btn-primary" onclick={() => open(null)}>Neue Besetzung</button>
  </div>

  {#if pageError}<p class="notice" role="alert">{pageError}</p>{/if}

  {#if editing}
    <div class="card editor" role="dialog" aria-labelledby="lineup-edit-h">
      <h2 id="lineup-edit-h">{editing.id === null ? 'Neue Besetzung' : 'Besetzung bearbeiten'}</h2>
      {#if editing.books > 0}
        <p class="notice notice-warn">
          {plural(editing.books, 'Marschbuch verwendet', 'Marschbücher verwenden')} diese Besetzung. Änderungen gelten
          für alle.
        </p>
      {/if}
      <form onsubmit={save}>
        <label class="field">
          <span>Name</span>
          <input type="text" maxlength="60" bind:value={editing.name} bind:this={nameInput} placeholder="z. B. Kirche" />
        </label>
        {#each editGroups as g (g.id)}
          {@const ids = g.instruments.map((i) => i.id)}
          <fieldset class="grp">
            <legend>{g.label}</legend>
            <button type="button" class="btn btn-sm btn-ghost all" onclick={() => toggleGroup(ids)}>Alle {g.label}</button>
            <div class="checks">
              {#each g.instruments as i (i.id)}
                <label class="check">
                  <input type="checkbox" checked={editing.picked.has(i.id)} onchange={() => toggle(i.id)} />
                  {label(i.id)}
                </label>
              {/each}
            </div>
          </fieldset>
        {/each}
        {#if editError}<p class="notice" role="alert">{editError}</p>{/if}
        <div class="acts">
          <span class="muted">{plural(editing.picked.size, 'Stimme', 'Stimmen')} gewählt</span>
          <button type="button" class="btn" onclick={() => (editing = null)}>Abbrechen</button>
          <button type="submit" class="btn btn-primary" disabled={saving}>Speichern</button>
        </div>
      </form>
    </div>
  {/if}

  {#if !loaded}
    <p class="muted" aria-busy="true">Lädt …</p>
  {:else if loadError}
    <p class="notice" role="alert">{loadError}</p>
  {:else}
    {#if lineups.length === 0}
      <EmptyState
        title="Noch keine Besetzungen"
        text="Ohne Besetzung zeigt ein Marschbuch alle Stimmen. Eine Besetzung, zum Beispiel „Kirche“, beschränkt ein Marschbuch auf einen Teil der Stimmen."
      />
    {:else}
      <ul class="lineups">
        {#each lineups as l (l.id)}
          <li>
            <article class="card lineup" aria-labelledby={`lu-${l.id}`}>
              <div class="lu-head">
                <h2 id={`lu-${l.id}`}>{l.name}</h2>
                <div class="lu-acts">
                  <button type="button" class="btn btn-sm" onclick={() => open(l)}>Bearbeiten</button>
                  <button type="button" class="btn btn-sm btn-ghost" onclick={() => remove(l)}>Löschen</button>
                </div>
              </div>
              <p class="muted">{usage(l)}</p>
              <p class="parts">{summary(l)}</p>
            </article>
          </li>
        {/each}
      </ul>
    {/if}

    <section class="custom" aria-labelledby="custom-h">
      <h2 id="custom-h">Eigene Stimmen</h2>
      <p class="muted">
        Stimmen, die es im Standardkatalog nicht gibt, zum Beispiel „Akkordeon“ oder „Horn 1+2“. Sie lassen sich in
        Besetzungen wählen und Musikern zuweisen. Ein neuer Name erscheint auf den Geräten beim nächsten Synchronisieren.
      </p>
      {#if custom.length > 0}
        <ul class="parts-list">
          {#each custom as c (c.id)}
            <li>
              {#if renamingId === c.id}
                <InlineRename
                  value={c.name}
                  label={`Neuer Name für ${c.name}`}
                  maxlength={40}
                  onsave={(n) => renamePart(c, n)}
                  oncancel={() => (renamingId = null)}
                />
              {:else}
                <span><strong>{c.name}</strong> <span class="muted">{registerLabel(c.group)}</span></span>
                <span class="part-acts">
                  <button
                    type="button"
                    class="btn btn-sm btn-ghost"
                    aria-label={`${c.name} umbenennen`}
                    onclick={() => (renamingId = c.id)}>Umbenennen</button
                  >
                  <button type="button" class="btn btn-sm btn-ghost" aria-label={`${c.name} löschen`} onclick={() => removePart(c)}
                    >Löschen</button
                  >
                </span>
              {/if}
            </li>
          {/each}
        </ul>
      {/if}
      <form class="add" aria-label="Eigene Stimme anlegen" onsubmit={addPart}>
        <label class="field">
          <span>Name der Stimme</span>
          <input type="text" maxlength="40" bind:value={newPart} placeholder="z. B. Akkordeon" />
        </label>
        <label class="field">
          <span>Register</span>
          <select bind:value={newGroup}>
            {#each REGISTERS as r (r.id)}<option value={r.id}>{r.label}</option>{/each}
          </select>
        </label>
        <button type="submit" class="btn btn-primary" disabled={!newPart.trim()}>Anlegen</button>
      </form>
      {#if partError}<p class="notice" role="alert">{partError}</p>{/if}
    </section>
  {/if}
</div>

<style>
  .editor {
    margin-bottom: var(--space-6);
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
  }
  .editor form {
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
  }
  h2 {
    font-size: var(--fs-h2);
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
    font-weight: 600;
    font-size: var(--fs-sm);
  }
  .field input {
    max-width: 320px;
    font-weight: 400;
  }
  .grp {
    border: none;
    border-top: 1px solid var(--border);
    padding-top: var(--space-3);
  }
  legend {
    font-weight: 600;
    font-size: var(--fs-ui);
    float: left;
    margin-right: var(--space-3);
  }
  .all {
    margin-bottom: var(--space-2);
  }
  .checks {
    clear: both;
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
    gap: var(--space-1) var(--space-4);
  }
  .check {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    min-height: 32px;
  }
  .check input {
    width: 18px;
    height: 18px;
    accent-color: var(--accent);
  }
  .acts {
    display: flex;
    gap: var(--space-2);
    align-items: center;
    justify-content: flex-end;
  }
  .acts .muted {
    margin-right: auto;
  }
  .lineups {
    list-style: none;
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: var(--space-4);
  }
  .lineup {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    height: 100%;
  }
  .lu-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: var(--space-3);
  }
  .lu-acts {
    display: flex;
    gap: var(--space-1);
  }
  .parts {
    line-height: 1.5;
  }
  .custom {
    margin-top: var(--space-9);
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
  }
  .custom > p {
    max-width: 70ch;
  }
  .parts-list {
    list-style: none;
    display: flex;
    flex-direction: column;
    border: 1px solid var(--border);
    border-radius: var(--radius-sm);
    background: var(--surface);
  }
  .parts-list li {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: var(--space-2) var(--space-3);
  }
  .parts-list li + li {
    border-top: 1px solid var(--border);
  }
  .part-acts {
    display: flex;
    gap: var(--space-1);
  }
  .add {
    display: flex;
    gap: var(--space-3);
    align-items: flex-end;
    flex-wrap: wrap;
  }
</style>
