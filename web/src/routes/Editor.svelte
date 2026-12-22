<script lang="ts">
  import { onMount, onDestroy } from 'svelte';
  import { previewEditorPage, saveEditorPage, closeEditorSession, editorImageUrl, getBook, type BookKind, type Crop } from '../lib/api';
  import { TERMS } from '../lib/terms';
  import { setTitle } from '../lib/title';
  import { errorText } from '../lib/errors';
  import { label } from '../lib/catalog';
  import { pageCount } from '../lib/format';
  import { confirm } from '../lib/stores/dialog';
  import { toast } from '../lib/stores/toasts';
  import { navigate, setLeaveGuard } from '../lib/router';
  import { getEditorSession, forgetEditorSession } from '../lib/editorSessions';
  import {
    canSave,
    debounce,
    defaultOps,
    isTypingTarget,
    opsForApi,
    propagateInstrument,
    type FullOps,
  } from '../lib/editor';
  import CropCanvas from '../components/CropCanvas.svelte';
  import EditControls from '../components/EditControls.svelte';
  import InstrumentPicker from '../components/InstrumentPicker.svelte';
  import TargetSelect from '../components/TargetSelect.svelte';

  let { sid }: { sid: string } = $props();

  interface PageState {
    ops: FullOps;
    instrument: string | null;
    explicit: boolean;
    saved: boolean;
    savedAs: { march_id: number; instrument: string; number: number } | null;
  }

  // svelte-ignore state_referenced_locally
  const info = getEditorSession(sid);
  const source = info?.source ?? null;

  let bookId = $state<number | null>(info?.bookId ?? null);
  let marchId = $state<number | null>(info?.marchId ?? source?.march_id ?? null);
  let pages = $state<PageState[]>(
    Array.from({ length: info?.pageCount ?? 0 }, () => ({
      ops: defaultOps(),
      instrument: info?.instrument ?? null,
      explicit: !!info?.instrument,
      saved: false,
      savedAs: null,
    })),
  );
  let current = $state(0);
  let previewUrl = $state<string | null>(null);
  let previewError = $state('');
  let saving = $state(false);
  let previewSeq = 0;

  // Besetzung des Ziel-Buchs: nur diese Stimmen sind wählbar (null = alle, z. B. beim Laden)
  let allowed = $state<string[] | null>(null);
  let lineupName = $state<string | null>(null);
  // Seitenformat folgt dem Ziel: Marschbuch quer (PocketBook), Konzertmappe A4 hoch (Tablet)
  let format = $state<BookKind>('marsch');
  let t = $derived(TERMS[format]);
  $effect(() => {
    const b = bookId;
    allowed = null;
    lineupName = null;
    if (b === null) return;
    getBook(b)
      .then((d) => {
        if (bookId !== b) return;
        allowed = d.instruments;
        lineupName = d.lineup_name ?? null;
        if ((d.kind ?? 'marsch') !== format) {
          format = d.kind ?? 'marsch';
          schedulePreview();
        }
      })
      .catch(() => {});
  });

  let page = $derived(pages[current]);
  let outside = $derived(!!(allowed && page?.instrument && !allowed.includes(page.instrument)));
  let unsaved = $derived(pages.filter((p) => !p.saved).length);
  let replaceNumber = $derived.by(() => {
    if (!page || !marchId || !page.instrument) return undefined;
    if (page.savedAs && page.savedAs.march_id === marchId && page.savedAs.instrument === page.instrument)
      return page.savedAs.number;
    if (source && current === 0 && source.march_id === marchId && source.instrument === page.instrument)
      return source.number;
    return undefined;
  });

  const requestPreview = debounce(async (i: number, ops: FullOps) => {
    const seq = ++previewSeq;
    try {
      const blob = await previewEditorPage(sid, i, opsForApi(ops), format);
      if (seq !== previewSeq || i !== current) return;
      if (previewUrl) URL.revokeObjectURL?.(previewUrl);
      previewUrl = URL.createObjectURL?.(blob) ?? null;
      previewError = '';
    } catch (e) {
      if (seq === previewSeq) previewError = errorText(e, 'Vorschau fehlgeschlagen');
    }
  }, 300);

  function schedulePreview() {
    if (page) requestPreview(current, $state.snapshot(page.ops) as FullOps);
  }

  function changeOps(patch: Partial<FullOps>) {
    pages[current] = { ...page, ops: { ...page.ops, ...patch }, saved: false };
    schedulePreview();
  }

  function resetOps() {
    changeOps(defaultOps());
  }

  function goto(i: number) {
    if (i < 0 || i >= pages.length || i === current) return;
    current = i;
    if (previewUrl) URL.revokeObjectURL?.(previewUrl);
    previewUrl = null;
    schedulePreview();
  }

  function pickInstrument(id: string) {
    pages = propagateInstrument(pages, current, id);
  }

  async function save() {
    if (saving || !page || !canSave(marchId, page.instrument)) return;
    const i = current;
    // Stand beim Absenden: während des Speicherns lässt sich weiter bearbeiten
    const sent = $state.snapshot(page) as PageState;
    const target = marchId!;
    saving = true;
    try {
      const res = await saveEditorPage(sid, i, {
        ops: opsForApi(sent.ops),
        march_id: target,
        instrument: sent.instrument!,
        ...(replaceNumber !== undefined ? { number: replaceNumber } : {}),
      });
      const unchanged =
        pages[i].instrument === sent.instrument &&
        JSON.stringify(opsForApi(pages[i].ops)) === JSON.stringify(opsForApi(sent.ops));
      pages[i] = {
        ...pages[i],
        saved: unchanged,
        savedAs: { march_id: target, instrument: sent.instrument!, number: res?.number ?? replaceNumber ?? 0 },
      };
      if (!unchanged) {
        toast(`Seite ${i + 1} ohne die letzte Änderung gespeichert. Erneut speichern.`, 'error');
        return;
      }
      toast(`Seite ${i + 1} gespeichert`);
      const next = pages.findIndex((p, n) => n > i && !p.saved);
      if (next >= 0) goto(next);
      else if (!pages.some((p) => !p.saved)) toast('Alle Seiten gespeichert');
    } catch (e) {
      toast(errorText(e, 'Speichern fehlgeschlagen'), 'error');
    } finally {
      saving = false;
    }
  }

  function onkeydown(e: KeyboardEvent) {
    if (!info) return;
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
      // überall: nach der Wahl einer Stimme oder an einem Regler steht der Fokus in einem Eingabefeld
      e.preventDefault();
      save();
    } else if (isTypingTarget(e.target)) {
      return;
    } else if (!e.ctrlKey && !e.metaKey && !e.altKey) {
      if ((e.target as HTMLElement)?.closest?.('[aria-label="Zuschnitt"]')) return;
      if (e.key === 'ArrowRight') goto(current + 1);
      else if (e.key === 'ArrowLeft') goto(current - 1);
    }
  }

  function onbeforeunload(e: BeforeUnloadEvent) {
    if (unsaved > 0) e.preventDefault();
  }

  function finish() {
    navigate(marchId ? `/maersche/${marchId}${bookId ? `?buch=${bookId}` : ''}` : '/buecher');
  }

  onMount(() => {
    setTitle('Bildeditor');
    if (!info) return;
    setLeaveGuard(async (to) => {
      if (to.name === 'editor' && to.params.sid === sid) return true;
      if (unsaved === 0) return true;
      return confirm(
        'Editor verlassen?',
        `${pageCount(unsaved)} ${unsaved === 1 ? 'ist' : 'sind'} noch nicht gespeichert und ${unsaved === 1 ? 'geht' : 'gehen'} verloren.`,
        'Verlassen',
      );
    });
    window.addEventListener('beforeunload', onbeforeunload);
    schedulePreview();
  });

  onDestroy(() => {
    requestPreview.cancel();
    if (!info) return;
    setLeaveGuard(null);
    window.removeEventListener('beforeunload', onbeforeunload);
    if (previewUrl) URL.revokeObjectURL?.(previewUrl);
    forgetEditorSession(sid);
    closeEditorSession(sid).catch(() => {});
  });
</script>

<svelte:window {onkeydown} />

<div class="page wide">
  {#if !info}
    <h1>Bearbeitung nicht mehr verfügbar</h1>
    <p class="muted" style="margin: var(--space-2) 0 var(--space-4)">
      Sitzung abgelaufen. Datei erneut hochladen.
    </p>
    <a class="btn btn-primary" href="#/hochladen">Noten hochladen</a>
  {:else}
    <div class="page-head">
      <div>
        <h1>Bildeditor</h1>
        <p>
          {info.filename ?? (source ? 'Bestehende Seite' : 'Upload')}, {pageCount(pages.length)},
          {unsaved === 0 ? 'alle gespeichert' : `${unsaved} noch nicht gespeichert`}
        </p>
      </div>
      <ul class="thumbs" aria-label="Seiten">
        {#each pages as p, i (i)}
          <li>
            <button
              type="button"
              class="thumb"
              class:saved={p.saved}
              aria-current={i === current ? 'true' : undefined}
              aria-label={`Seite ${i + 1}${p.saved ? ', gespeichert' : ''}`}
              onclick={() => goto(i)}
            >
              <img src={editorImageUrl(sid, i, 'original')} alt={`Vorschau Seite ${i + 1}`} loading="lazy" />
              <span class="no " aria-hidden="true">{i + 1}</span>
              {#if p.saved}<span class="check" aria-hidden="true">✓</span>{/if}
            </button>
          </li>
        {/each}
      </ul>
      <button type="button" class="btn" onclick={finish}>Fertig</button>
    </div>


    {#if page}
      <div class="workspace">
        <div class="card stage">
          <div class="nav">
            <button type="button" class="btn btn-sm" aria-label="Vorherige Seite" disabled={current === 0} onclick={() => goto(current - 1)}
              >‹</button
            >
            <span >Seite {current + 1} / {pages.length}</span>
            <button
              type="button"
              class="btn btn-sm"
              aria-label="Nächste Seite"
              disabled={current >= pages.length - 1}
              onclick={() => goto(current + 1)}>›</button
            >
            <span class="keys muted">Strg+S speichert, ← und → wechseln die Seite.</span>
            <button type="button" class="btn btn-ghost btn-sm reset" onclick={resetOps}>Alles zurücksetzen</button>
          </div>
          <div class="panes">
            <div class="pane">
              <h2 class="pane-title">Original</h2>
              {#key current}
                <CropCanvas
                  src={editorImageUrl(sid, current, 'original')}
                  rotate={page.ops.rotate}
                  crop={page.ops.crop}
                  onchange={(c: Crop | null) => changeOps({ crop: c })}
                />
              {/key}
            </div>
            <div class="pane">
              <h2 class="pane-title">
                {format === 'konzert' ? 'Ergebnis (A4 hoch, 1654 × 2339)' : 'Ergebnis (1680 × 1264)'}
              </h2>
              <div class="result" aria-live="polite">
                {#if previewError}
                  <p class="notice" role="alert">{previewError}</p>
                {:else if previewUrl}
                  <img src={previewUrl} alt={`Ergebnis Seite ${current + 1}`} />
                {:else}
                  <p class="muted">Vorschau wird berechnet …</p>
                {/if}
              </div>
            </div>
          </div>
        </div>

        <div class="side">
          <div class="card">
            <EditControls ops={page.ops} onchange={changeOps} />
          </div>
          <div class="card save">
            <h2>Speichern als</h2>
            <TargetSelect bind:bookId bind:marchId />
            {#if lineupName}<p class="muted">Stimmen der Besetzung „{lineupName}“.</p>{/if}
            <InstrumentPicker value={page.instrument} onchange={pickInstrument} {allowed} />
            {#if outside}
              <p class="notice notice-warn">
                {label(page.instrument!)} gehört nicht zur Besetzung {t.ofBook}. Eine andere Stimme wählen.
              </p>
            {/if}
            {#if replaceNumber !== undefined}
              <p class="notice notice-warn">Speichern ersetzt Seite {replaceNumber} von {label(page.instrument!)}.</p>
            {/if}
            <button
              type="button"
              class="btn btn-primary"
              disabled={saving || outside || !canSave(marchId, page.instrument)}
              onclick={save}>{page.instrument ? `Seite speichern als ${label(page.instrument)}` : 'Seite speichern'}</button
            >
          </div>
        </div>
      </div>
    {/if}
  {/if}
</div>

<style>
  .wide {
    max-width: 1500px;
    padding-top: var(--space-5);
    padding-bottom: var(--space-4);
  }
  .wide :global(.page-head) {
    margin-bottom: var(--space-4);
  }
  /* Seiten neben dem Titel: spart eine ganze Zeile, viele Seiten scrollen waagrecht */
  .thumbs {
    list-style: none;
    display: flex;
    gap: var(--space-2);
    overflow-x: auto;
    padding: var(--space-1) 2px;
    flex: 1 1 240px;
    min-width: 0;
    align-self: center;
  }
  .thumbs li:first-child {
    /* rechtsbündig, ohne dass bei vielen Seiten die ersten unerreichbar werden */
    margin-left: auto;
  }
  .thumb {
    position: relative;
    width: 64px;
    padding: var(--space-1);
    border: 2px solid var(--border);
    border-radius: var(--radius);
    background: var(--surface);
    cursor: pointer;
  }
  .thumb[aria-current='true'] {
    border-color: var(--accent);
  }
  .thumb img {
    display: block;
    width: 100%;
    aspect-ratio: 1680 / 1264;
    object-fit: contain;
    background: var(--paper);
  }
  .no {
    position: absolute;
    left: 6px;
    bottom: 5px;
    font-size: var(--fs-sm);
    padding: 0 var(--space-1);
    border-radius: var(--radius-sm);
    background: var(--surface);
    color: var(--text);
  }
  .check {
    position: absolute;
    right: 5px;
    top: 5px;
    width: 20px;
    height: 20px;
    display: grid;
    place-items: center;
    border-radius: 50%;
    background: var(--success);
    color: var(--success-bg);
    font-size: var(--fs-sm);
    font-weight: 700;
  }
  .workspace {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 380px;
    gap: var(--space-4);
    align-items: start;
  }
  .stage {
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
  }
  .nav {
    display: flex;
    align-items: center;
    gap: var(--space-3);
  }
  .panes {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: var(--space-4);
  }
  .pane-title {
    font: 650 var(--fs-sm) var(--font);
    color: var(--text-muted);
    margin-bottom: var(--space-2);
  }
  .result {
    background: var(--sunken);
    border-radius: var(--radius);
    min-height: 160px;
    display: grid;
    place-items: center;
    padding: var(--space-2);
  }
  .result img {
    display: block;
    width: auto;
    max-width: 100%;
    margin: 0 auto;
    height: auto;
    max-height: max(280px, calc(100vh - 400px));
    object-fit: contain;
    background: var(--paper);
  }
  .side {
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
  }
  .save {
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
  }
  .reset {
    margin-left: auto;
  }
  .keys {
    margin-left: var(--space-3);
    font-size: var(--fs-sm);
  }
  @media (max-width: 1100px) {
    .workspace,
    .panes {
      grid-template-columns: 1fr;
    }
  }
</style>
