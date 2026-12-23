<script lang="ts">
  import { onMount } from 'svelte';
  import {
    listBooks,
    listMarches,
    createMarch,
    updateMarch,
    deleteMarch,
    reorderMarches,
    listParts,
    getBook,
    listLineups,
    setBookLineup,
    type Lineup,
    type BookKind,
    type Book as BookT,
    type March,
    type Part,
  } from '../lib/api';
  import { setTitle } from '../lib/title';
  import { TERMS, pieceCount } from '../lib/terms';
  import { confirm } from '../lib/stores/dialog';
  import { toast } from '../lib/stores/toasts';
  import { section } from '../lib/stores/section';
  import { errorText, isConflict, isNotFound } from '../lib/errors';
  import { autoNumber, filterMarches, moveId, sortingEnabled } from '../lib/marches';
  import { plural } from '../lib/format';
  import { instruments as allInstruments } from '../lib/catalog';
  import Breadcrumb from '../components/Breadcrumb.svelte';
  import EmptyState from '../components/EmptyState.svelte';
  import MarchTable from '../components/MarchTable.svelte';
  import Besetzung from '../components/Besetzung.svelte';

  let { bookId, marchId = null }: { bookId: number; marchId?: number | null } = $props();

  let bookName = $state('');
  let marches = $state<March[]>([]);
  let phase = $state<'loading' | 'ok' | 'notfound' | 'error'>('loading');
  let loadError = $state('');
  let query = $state('');
  let newName = $state('');
  let createError = $state('');
  let creating = false;
  let saving = $state(false);

  let shown = $derived(filterMarches(marches, query));
  let canSort = $derived(sortingEnabled(query));

  let allBooks = $state<BookT[]>([]);
  let kind = $state<BookKind>('marsch');
  let t = $derived(TERMS[kind]);
  let railBooks = $derived(allBooks.filter((b) => (b.kind ?? 'marsch') === kind));
  let parts = $state<Part[] | null>(null);
  let partsError = $state('');
  let selected = $derived(marchId ? (marches.find((m) => m.id === marchId) ?? null) : null);
  let filled = $derived(parts ? parts.filter((p) => p.page_count > 0).length : 0);

  // Besetzung des Buchs: wirksame Stimmen (ohne Variante alle) und Auswahl der Variante
  let bookInstruments = $state<string[] | null>(null);
  let lineups = $state<Lineup[]>([]);
  let lineupValue = $state('');
  let lineupMsg = $state('');
  let partsVersion = $state(0);
  let lineupParts = $derived(bookInstruments ?? allInstruments().map((i) => i.id));

  async function loadDetail() {
    try {
      const b = await getBook(bookId);
      bookInstruments = b.instruments;
      lineupValue = b.lineup_id == null ? '' : String(b.lineup_id);
    } catch {
      bookInstruments = null;
    }
  }

  async function changeLineup() {
    const value = lineupValue;
    lineupMsg = '';
    try {
      await setBookLineup(bookId, value === '' ? null : Number(value));
      await Promise.all([loadDetail(), loadMarches()]);
      partsVersion++;
      const name = lineups.find((l) => String(l.id) === value)?.name;
      lineupMsg = name ? `Besetzung „${name}“ gilt jetzt für ${t.thisBook}.` : `${t.theBook[0].toUpperCase()}${t.theBook.slice(1)} zeigt jetzt alle Stimmen.`;
    } catch (e) {
      toast(errorText(e), 'error');
      await loadDetail();
    }
  }

  $effect(() => {
    void partsVersion;
    const id = marchId;
    parts = null;
    partsError = '';
    if (!id) return;
    listParts(id)
      .then((p) => {
        if (marchId === id) parts = p;
      })
      .catch((e) => {
        if (marchId === id) partsError = errorText(e, 'Stimmen konnten nicht geladen werden');
      });
  });

  async function loadMarches() {
    marches = await listMarches(bookId);
  }

  async function load() {
    try {
      const [books] = await Promise.all([listBooks(), loadMarches()]);
      allBooks = books;
      const b = books.find((x) => x.id === bookId);
      if (!b) {
        phase = 'notfound';
        return;
      }
      bookName = b.name;
      kind = b.kind ?? 'marsch';
      section.set(kind);
      setTitle(b.name);
      phase = 'ok';
    } catch (e) {
      if (isNotFound(e)) phase = 'notfound';
      else {
        loadError = errorText(e, `${t.pieces} konnten nicht geladen werden`);
        phase = 'error';
      }
    }
  }

  onMount(() => {
    setTitle('Marschbuch');
    load();
    loadDetail();
    listLineups()
      .then((l) => (lineups = l))
      .catch(() => (lineups = []));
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
        toast('Die Reihenfolge wurde woanders geändert und neu geladen.', 'error');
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
      `${t.piece} löschen?`,
      `„${m.name}“ und alle Noten darin werden gelöscht. Das lässt sich nicht rückgängig machen.`,
    );
    if (!ok) return;
    try {
      await deleteMarch(m.id);
      marches = marches.filter((x) => x.id !== m.id);
      toast(`„${m.name}“ gelöscht`);
    } catch (e) {
      toast(errorText(e), 'error');
    }
  }

  async function create(e: SubmitEvent) {
    e.preventDefault();
    const name = newName.trim();
    if (!name || creating) return;
    creating = true;
    createError = '';
    try {
      const m = await createMarch(bookId, name);
      marches = [...marches, m];
      newName = '';
    } catch (err) {
      createError = errorText(err);
    } finally {
      creating = false;
    }
  }

  async function numberAll() {
    const ok = await confirm(
      'Automatisch nummerieren?',
      `Alle ${t.pieces} werden in der aktuellen Reihenfolge mit 1, 2, 3 … nummeriert. Vorhandene Nummern werden überschrieben.`,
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
      toast(`${t.pieces} nummeriert`);
    } catch (e) {
      toast(errorText(e), 'error');
    }
  }
</script>

<div class="page page-wide">
  {#if phase === 'notfound'}
    <h1>Nicht gefunden</h1>
    <p class="muted" style="margin: var(--space-2) 0 var(--space-4)">Vielleicht wurde es inzwischen gelöscht.</p>
    <a class="btn" href="#/buecher">Zu den Marschbüchern</a>
  {:else if phase === 'error'}
    <p class="notice" role="alert">{loadError}</p>
  {:else if phase === 'loading'}
    <p class="muted" aria-busy="true">Lädt …</p>
  {:else}
    <div class="lib">
    <nav class="rail" aria-label={t.books}>
      <ul>
        {#each railBooks as b (b.id)}
          <li>
            <a href={`#/buecher/${b.id}`} aria-current={b.id === bookId ? 'page' : undefined}>
              <span>{b.name}</span><span class="n">{b.march_count}</span>
            </a>
          </li>
        {/each}
      </ul>
      <a class="rail-all" href={t.path}>Alle {t.books}</a>
    </nav>
    <div class="main">
    <Breadcrumb items={[{ label: t.books, href: t.path }, { label: bookName }]} />
    <div class="page-head">
      <div>
        <h1>{bookName}</h1>
        <p>{pieceCount(marches.length, t)}{kind === 'konzert' ? ', nur auf Tablets' : ''}</p>
        <div class="lineup">
          <label for="book-lineup">Besetzung</label>
          <select id="book-lineup" bind:value={lineupValue} onchange={changeLineup}>
            <option value="">Alle Stimmen</option>
            {#each lineups as l (l.id)}<option value={String(l.id)}>{l.name}</option>{/each}
          </select>
          <a href="#/besetzungen">Besetzungen verwalten</a>
        </div>
        {#if lineupMsg}<p class="lineup-msg" role="status">{lineupMsg}</p>{/if}
      </div>
      <form class="create" onsubmit={create}>
        <input
          type="text"
          placeholder={`${t.newPiece} …`}
          aria-label={`Name ${t.ofNewPiece}`}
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
        title={`Noch keine ${t.pieces}`}
        text={`Oben ${t.firstPiece} anlegen.`}
      />
    {:else}
      <div class="toolbar">
        <input
          type="search"
          class="search"
          placeholder="Suchen nach Name oder Nummer …"
          aria-label={`${t.pieces} durchsuchen`}
          bind:value={query}
        />
        <button type="button" class="btn" onclick={numberAll} disabled={!canSort}>Automatisch nummerieren</button>
      </div>
      {#if !canSort}
        <p class="hint muted" role="status">Sortieren nur ohne Suche.</p>
      {/if}
      {#if shown.length === 0}
        <p class="muted">{t.noPiece} passt zu „{query}“.</p>
      {:else}
        <MarchTable
          marches={shown}
          {bookId}
          selectedId={marchId}
          sortable={canSort}
          onmove={move}
          onreorder={saveOrder}
          onlabel={setLabel}
          onrename={rename}
          ondelete={remove}
          terms={t}
        />
      {/if}
    {/if}
    </div>
    {#if selected}
      <section class="detail" aria-labelledby="detail-h">
        <div class="detail-head">
          {#if selected.label}<span class="plaque">{selected.label}</span>{/if}
          <h2 id="detail-h">{selected.name}</h2>
        </div>
        {#if partsError}
          <p class="notice" role="alert">{partsError}</p>
        {:else if parts === null}
          <p class="muted" aria-busy="true">Stimmen werden geladen …</p>
        {:else}
          <p class="detail-sum">{filled} von {lineupParts.length} Stimmen haben Noten.</p>
          {#if selected.hidden_part_count}
            <p class="muted hidden-note">
              {plural(selected.hidden_part_count, 'Stimme mit Noten gehört', 'Stimmen mit Noten gehören')} nicht zur Besetzung
              und {selected.hidden_part_count === 1 ? 'ist' : 'sind'} ausgeblendet. Die Noten bleiben erhalten.
            </p>
          {/if}
          <div class="detail-acts">
            <a class="btn btn-primary btn-sm" href={`#/hochladen?buch=${bookId}&marsch=${selected.id}`}>Noten hochladen</a>
            <a class="btn btn-sm" href={`#/maersche/${selected.id}?buch=${bookId}`}>Seiten verwalten</a>
          </div>
          <Besetzung {bookId} marchId={selected.id} {parts} instruments={lineupParts} />
        {/if}
      </section>
    {:else if marches.length > 0}
      <p class="detail detail-empty muted">Links {t.aPiece} wählen.</p>
    {/if}
    </div>
  {/if}
</div>

<style>
  .page-wide {
    max-width: 1600px;
  }
  .lineup {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    margin-top: var(--space-2);
    flex-wrap: wrap;
  }
  .lineup label {
    font-weight: 600;
  }
  .lineup select {
    width: auto;
    min-width: 180px;
    max-width: 260px;
  }
  .hidden-note {
    margin-bottom: var(--space-2);
  }
  .lineup-msg {
    margin-top: var(--space-2);
    color: var(--success);
  }
  .hidden-note {
    margin-top: var(--space-1);
    max-width: 60ch;
  }
  .lib {
    display: grid;
    grid-template-columns: 190px minmax(380px, 1fr) minmax(0, 1fr);
    gap: var(--space-7);
    align-items: start;
  }
  .rail ul {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .rail a {
    display: flex;
    justify-content: space-between;
    gap: var(--space-2);
    padding: var(--space-3) var(--space-3);
    border-radius: var(--radius);
    color: var(--text);
    text-decoration: none;
  }
  .rail a:hover {
    background: var(--surface);
  }
  .rail a[aria-current='page'] {
    background: var(--surface);
    box-shadow: inset 0 0 0 1px var(--border);
    font-weight: 650;
  }
  .rail .n {
    color: var(--text-muted);
    font-weight: 400;
  }
  .rail-all {
    display: inline-block;
    margin: var(--space-3) var(--space-3) 0;
    font-size: var(--fs-ui);
  }
  .main {
    min-width: 0;
  }
  .detail {
    position: sticky;
    top: 84px;
    min-width: 0;
  }
  .detail-empty {
    padding: var(--space-5);
    border: 1px dashed var(--border-strong);
    border-radius: var(--radius-lg);
  }
  .detail-head {
    display: flex;
    align-items: center;
    gap: var(--space-3);
  }
  .detail-head h2 {
    font-size: var(--fs-h2);
    letter-spacing: -0.02em;
  }
  .detail-head .plaque {
    font-size: var(--fs-h3);
  }
  .detail-sum {
    margin: var(--space-2) 0 var(--space-3);
  }
  .detail-acts {
    display: flex;
    gap: var(--space-2);
    flex-wrap: wrap;
    margin-bottom: var(--space-5);
  }
  @media (max-width: 1180px) {
    .lib {
      grid-template-columns: 180px minmax(0, 1fr);
    }
    .detail {
      grid-column: 1 / -1;
      position: static;
    }
  }
  @media (max-width: 760px) {
    .lib {
      grid-template-columns: minmax(0, 1fr);
    }
    .rail {
      display: none;
    }
  }
  .create {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2);
  }
  .create input {
    width: 240px;
  }
  .notice {
    margin-bottom: var(--space-4);
  }
  .toolbar {
    display: flex;
    gap: var(--space-3);
    align-items: center;
    margin-bottom: var(--space-3);
    flex-wrap: wrap;
  }
  .search {
    max-width: 320px;
    padding-left: var(--space-3);
  }
  .hint {
    font-size: var(--fs-sm);
    margin: -4px 0 var(--space-3);
  }
</style>
