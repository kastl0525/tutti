<script lang="ts">
  import { onMount } from 'svelte';
  import {
    listBooks,
    listMarches,
    createMarch,
    updateMarch,
    deleteMarch,
    reorderMarches,
    type March,
  } from '../lib/api';
  import { setTitle } from '../lib/title';
  import { confirm } from '../lib/stores/dialog';
  import { toast } from '../lib/stores/toasts';
  import { errorText, isConflict, isNotFound } from '../lib/errors';
  import { autoNumber, filterMarches, moveId, sortingEnabled } from '../lib/marches';
  import { marchCount } from '../lib/format';
  import Breadcrumb from '../components/Breadcrumb.svelte';
  import EmptyState from '../components/EmptyState.svelte';
  import MarchTable from '../components/MarchTable.svelte';

  let { bookId }: { bookId: number } = $props();

  let bookName = $state('');
  let marches = $state<March[]>([]);
  let phase = $state<'loading' | 'ok' | 'notfound' | 'error'>('loading');
  let loadError = $state('');
  let query = $state('');
  let newName = $state('');
  let createError = $state('');
  let saving = $state(false);

  let shown = $derived(filterMarches(marches, query));
  let canSort = $derived(sortingEnabled(query));

  async function loadMarches() {
    marches = await listMarches(bookId);
  }

  async function load() {
    try {
      const [books] = await Promise.all([listBooks(), loadMarches()]);
      const b = books.find((x) => x.id === bookId);
      if (!b) {
        phase = 'notfound';
        return;
      }
      bookName = b.name;
      setTitle(b.name);
      phase = 'ok';
    } catch (e) {
      if (isNotFound(e)) phase = 'notfound';
      else {
        loadError = errorText(e, 'Märsche konnten nicht geladen werden');
        phase = 'error';
      }
    }
  }

  onMount(() => {
    setTitle('Marschbuch');
    load();
  });

  async function saveOrder(ids: number[]) {
    if (saving) return;
    const before = marches;
    const byId = new Map(marches.map((m) => [m.id, m]));
    marches = ids.map((id) => byId.get(id)!);
    saving = true;
    try {
      const fresh = await reorderMarches(bookId, ids);
      if (Array.isArray(fresh)) marches = fresh;
    } catch (e) {
      if (isConflict(e)) {
        toast('Die Reihenfolge wurde inzwischen geändert (anderer Tab?) – neu geladen.', 'error');
      } else {
        marches = before;
        toast(errorText(e), 'error');
      }
      await loadMarches().catch(() => {});
    } finally {
      saving = false;
    }
  }

  function move(m: March, delta: number) {
    saveOrder(
      moveId(
        marches.map((x) => x.id),
        m.id,
        delta,
      ),
    );
  }

  async function setLabel(m: March, label: string) {
    if (label === m.label) return;
    try {
      const u = await updateMarch(m.id, { label });
      marches = marches.map((x) => (x.id === m.id ? { ...x, ...u } : x));
    } catch (e) {
      toast(errorText(e), 'error');
    }
  }

  async function rename(m: March, name: string) {
    try {
      const u = await updateMarch(m.id, { name });
      marches = marches.map((x) => (x.id === m.id ? { ...x, ...u } : x));
    } catch (e) {
      toast(errorText(e), 'error');
      throw e;
    }
  }

  async function remove(m: March) {
    const ok = await confirm(
      'Marsch löschen?',
      `„${m.name}" mit allen Stimmen und Notenseiten wird gelöscht. Das lässt sich nicht rückgängig machen.`,
    );
    if (!ok) return;
    try {
      await deleteMarch(m.id);
      marches = marches.filter((x) => x.id !== m.id);
      toast(`„${m.name}" gelöscht`);
    } catch (e) {
      toast(errorText(e), 'error');
    }
  }

  async function create(e: SubmitEvent) {
    e.preventDefault();
    const name = newName.trim();
    if (!name) return;
    createError = '';
    try {
      const m = await createMarch(bookId, name);
      marches = [...marches, m];
      newName = '';
    } catch (err) {
      createError = errorText(err);
    }
  }

  async function numberAll() {
    const ok = await confirm(
      'Automatisch nummerieren?',
      'Alle Märsche bekommen die Anzeigenummern 1, 2, 3 … in der aktuellen Reihenfolge. Vorhandene Nummern werden überschrieben.',
      'Nummerieren',
      { danger: false },
    );
    if (!ok) return;
    const nums = autoNumber(marches);
    try {
      for (const m of marches) {
        const label = nums.get(m.id)!;
        if (m.label !== label) {
          const u = await updateMarch(m.id, { label });
          marches = marches.map((x) => (x.id === m.id ? { ...x, ...u } : x));
        }
      }
      toast('Märsche nummeriert');
    } catch (e) {
      toast(errorText(e), 'error');
    }
  }
</script>

<div class="page">
  {#if phase === 'notfound'}
    <h1>Marschbuch nicht gefunden</h1>
    <p class="muted" style="margin:8px 0 16px">Vielleicht wurde es inzwischen gelöscht.</p>
    <a class="btn" href="#/buecher">Zu den Marschbüchern</a>
  {:else if phase === 'error'}
    <p class="notice" role="alert">{loadError}</p>
  {:else if phase === 'loading'}
    <p class="muted" aria-busy="true">Lade …</p>
  {:else}
    <Breadcrumb items={[{ label: 'Marschbücher', href: '#/buecher' }, { label: bookName }]} />
    <div class="page-head">
      <div>
        <h1>{bookName}</h1>
        <p class="mono">{marchCount(marches.length)}</p>
      </div>
      <form class="create" onsubmit={create}>
        <input
          type="text"
          placeholder="Neuer Marsch …"
          aria-label="Name des neuen Marsches"
          maxlength="120"
          bind:value={newName}
          aria-invalid={createError ? 'true' : undefined}
          aria-describedby={createError ? 'march-create-error' : undefined}
        />
        <button class="btn btn-primary" type="submit" disabled={!newName.trim()}>Anlegen</button>
      </form>
    </div>
    {#if createError}<p class="notice" id="march-create-error" role="alert">{createError}</p>{/if}

    {#if marches.length === 0}
      <EmptyState
        title="Noch keine Märsche"
        text="Lege oben den ersten Marsch an. Danach kannst du für jede Stimme die Noten hochladen."
      />
    {:else}
      <div class="toolbar">
        <input
          type="search"
          class="search"
          placeholder="Suchen nach Name oder Nummer …"
          aria-label="Märsche durchsuchen"
          bind:value={query}
        />
        <button type="button" class="btn btn-sm" onclick={numberAll} disabled={!canSort}>Automatisch nummerieren</button>
      </div>
      {#if !canSort}
        <p class="hint muted" role="status">Sortieren ist während der Suche ausgeschaltet.</p>
      {/if}
      {#if shown.length === 0}
        <p class="muted">Kein Marsch passt zu „{query}".</p>
      {:else}
        <MarchTable
          marches={shown}
          {bookId}
          sortable={canSort}
          onmove={move}
          onreorder={saveOrder}
          onlabel={setLabel}
          onrename={rename}
          ondelete={remove}
        />
      {/if}
    {/if}
  {/if}
</div>

<style>
  .create {
    display: flex;
    gap: 8px;
  }
  .create input {
    width: 240px;
  }
  .notice {
    margin-bottom: 14px;
  }
  .toolbar {
    display: flex;
    gap: 10px;
    align-items: center;
    margin-bottom: 12px;
    flex-wrap: wrap;
  }
  .search {
    max-width: 320px;
    border-radius: 999px;
    padding-left: 14px;
  }
  .hint {
    font-size: 12.5px;
    margin: -4px 0 10px;
  }
</style>
