<script lang="ts">
  import { onMount } from 'svelte';
  import {
    getBook,
    listBooks,
    listMarches,
    listParts,
    listPages,
    deletePage,
    deletePart,
    editorSessionFromPage,
    type March,
    type Part,
    type Page,
  } from '../lib/api';
  import { setTitle } from '../lib/title';
  import { TERMS, type Terms } from '../lib/terms';
  import { label, sortByCatalog } from '../lib/catalog';
  import { confirm } from '../lib/stores/dialog';
  import { toast } from '../lib/stores/toasts';
  import { section } from '../lib/stores/section';
  import { errorText } from '../lib/errors';
  import { plural } from '../lib/format';
  import { navigate } from '../lib/router';
  import { rememberEditorSession } from '../lib/editorSessions';
  import Breadcrumb from '../components/Breadcrumb.svelte';
  import EmptyState from '../components/EmptyState.svelte';
  import PartList from '../components/PartList.svelte';
  import PageViewer from '../components/PageViewer.svelte';

  let { marchId, bookHint = null }: { marchId: number; bookHint?: number | null } = $props();

  let march = $state<March | null>(null);
  let bookId = $state(0);
  let bookName = $state('');
  let t = $state<Terms>(TERMS.marsch);
  let parts = $state<Part[]>([]);
  /** Stimmen der Besetzung des Buchs; null, solange unbekannt */
  let total = $state<number | null>(null);
  let selected = $state<string | null>(null);
  let pages = $state<Page[]>([]);
  let phase = $state<'loading' | 'ok' | 'notfound' | 'error'>('loading');
  let loadError = $state('');

  // Es gibt keine Einzelabfrage für Märsche: zuerst im Buch aus dem Link suchen,
  // sonst alle Bücher durchgehen.
  async function findMarch() {
    const books = await listBooks();
    const order = [...books].sort((a, b) => (a.id === bookHint ? -1 : b.id === bookHint ? 1 : 0));
    for (const b of order) {
      const ms = await listMarches(b.id);
      const m = ms.find((x) => x.id === marchId);
      if (m) return { m, b };
    }
    return null;
  }

  async function loadParts() {
    const ps = await listParts(marchId);
    const byId = new Map(ps.map((p) => [p.instrument, p]));
    parts = sortByCatalog(ps.map((p) => p.instrument)).map((id) => byId.get(id)!);
  }

  async function load() {
    try {
      const found = await findMarch();
      if (!found) {
        phase = 'notfound';
        setTitle('Nicht gefunden');
        return;
      }
      march = found.m;
      bookId = found.b.id;
      bookName = found.b.name;
      t = TERMS[found.b.kind ?? 'marsch'];
      section.set(t.kind);
      setTitle(found.m.name);
      const [detail] = await Promise.all([getBook(bookId).catch(() => null), loadParts()]);
      total = detail?.instruments?.length ?? null;
      phase = 'ok';
    } catch (e) {
      loadError = errorText(e, 'Konnte nicht geladen werden');
      phase = 'error';
    }
  }

  onMount(() => {
    setTitle('Marsch');
    load();
  });

  async function select(instrument: string) {
    if (instrument !== selected) pages = [];
    selected = instrument;
    try {
      const loaded = await listPages(marchId, instrument);
      // Inzwischen eine andere Stimme gewählt: deren Seiten nicht überschreiben (Löschen träfe die falschen)
      if (selected === instrument) pages = loaded;
    } catch (e) {
      if (selected === instrument) toast(errorText(e), 'error');
    }
  }

  async function removePage(p: Page) {
    if (!selected) return;
    const ok = await confirm('Seite löschen?', `Seite ${p.number} von ${label(selected)} wird gelöscht.`);
    if (!ok) return;
    try {
      await deletePage(p.id);
      toast('Seite gelöscht');
      await Promise.all([select(selected), loadParts()]);
    } catch (e) {
      toast(errorText(e), 'error');
    }
  }

  async function removePart() {
    if (!selected) return;
    const inst = selected;
    const ok = await confirm('Stimme löschen?', `Alle Seiten von ${label(inst)} ${t.inThisPiece} werden gelöscht.`);
    if (!ok) return;
    try {
      await deletePart(marchId, inst);
      selected = null;
      pages = [];
      await loadParts();
      toast(`${label(inst)} gelöscht`);
    } catch (e) {
      toast(errorText(e), 'error');
    }
  }

  async function openEditor(p: Page) {
    try {
      const s = await editorSessionFromPage(p.id);
      rememberEditorSession({
        sessionId: s.session_id,
        pageCount: s.pages.length,
        source: s.source,
        bookId,
        marchId,
        instrument: s.source.instrument,
      });
      navigate('/editor/' + s.session_id);
    } catch (e) {
      toast(errorText(e), 'error');
    }
  }
</script>

<div class="page">
  {#if phase === 'notfound'}
    <h1>Nicht gefunden</h1>
    <p class="muted" style="margin: var(--space-2) 0 var(--space-4)">Vielleicht wurde es inzwischen gelöscht.</p>
    <a class="btn" href="#/buecher">Zu den Marschbüchern</a>
  {:else if phase === 'error'}
    <p class="notice" role="alert">{loadError}</p>
  {:else if phase === 'loading' || !march}
    <p class="muted" aria-busy="true">Lädt …</p>
  {:else}
    <Breadcrumb
      items={[
        { label: t.books, href: t.path },
        { label: bookName, href: `#/buecher/${bookId}` },
        { label: march.name },
      ]}
    />
    <div class="page-head">
      <div>
        <div class="title">
          {#if march.label}<span class="plaque big" title="Nummer">{march.label}</span>{/if}
          <h1>{march.name}</h1>
        </div>
        <p>{total === null ? plural(parts.length, 'Stimme', 'Stimmen') : `${parts.length} von ${plural(total, 'Stimme', 'Stimmen')}`} mit Noten</p>
      </div>
      <a class="btn btn-primary" href={`#/hochladen?buch=${bookId}&marsch=${marchId}`}>Noten hochladen</a>
    </div>

    {#if parts.length === 0}
      <EmptyState title="Noch keine Noten" />
    {:else}
      <div class="layout">
        <div class="card list">
          <PartList {parts} {selected} onselect={select} />
        </div>
        <div class="card view">
          {#if selected}
            {#key selected}
              <PageViewer
                instrument={selected}
                {pages}
                ondeletepage={removePage}
                onopeneditor={openEditor}
                ondeletepart={removePart}
              />
            {/key}
          {:else}
            <p class="muted">Links eine Stimme wählen.</p>
          {/if}
        </div>
      </div>
    {/if}
  {/if}
</div>

<style>
  .title {
    display: flex;
    align-items: center;
    gap: var(--space-4);
  }
  .plaque.big {
    font-size: 24px;
  }
  .layout {
    display: grid;
    grid-template-columns: 250px minmax(0, 1fr);
    gap: var(--space-4);
    align-items: start;
  }
  /* lange Stimmenlisten scrollen in sich, die Seite selbst passt ins Fenster */
  .list {
    padding: var(--space-2);
    max-height: max(280px, calc(100vh - 330px));
    overflow-y: auto;
  }
  @media (max-width: 860px) {
    .layout {
      grid-template-columns: 1fr;
    }
  }
</style>
