<script lang="ts">
  import { onMount } from 'svelte';
  import {
    getBackup,
    getVersion,
    listBooks,
    listMarches,
    listDevices,
    listMusicians,
    type BackupStatus,
    type Book,
    type March,
    type Device,
    type Musician,
  } from '../lib/api';
  import { appStatus } from '../lib/versions';
  import { deviceLabel, deviceSerial } from '../lib/devices';
  import { pieceCount, termsFor } from '../lib/terms';
  import { setTitle } from '../lib/title';
  import { errorText } from '../lib/errors';
  import { parseServerTime } from '../lib/format';

  interface Todo {
    key: string;
    title: string;
    detail: string;
    action: string;
    href: string;
    primary?: boolean;
  }

  const STALE_DAYS = 14;

  let phase = $state<'loading' | 'ok' | 'error'>('loading');
  let loadError = $state('');
  let books = $state<Book[]>([]);
  let todos = $state<Todo[]>([]);

  function build(
    devs: Device[],
    musicians: Musician[],
    marches: { book: Book; march: March }[],
    backup: BackupStatus | null,
    serverVersion: string,
  ): Todo[] {
    const out: Todo[] = [];
    if (backup?.failed) {
      out.push({
        key: 'backup',
        title: 'Backup fehlgeschlagen',
        detail: backup.failed.error,
        action: 'Sicherung ansehen',
        href: '#/einstellungen',
        primary: true,
      });
    }
    if (backup?.copy_dir && backup.copy && !backup.copy.ok) {
      out.push({
        key: 'backup-copy',
        title: 'Backup-Kopie fehlgeschlagen',
        detail: backup.copy.error,
        action: 'Sicherung ansehen',
        href: '#/einstellungen',
        primary: true,
      });
    }
    for (const d of devs.filter((x) => x.musician_id == null)) {
      out.push({
        key: `dev-${d.id}`,
        title: `Neues Gerät: ${deviceLabel(d)}`,
        detail: deviceSerial(d),
        action: 'Musiker zuordnen',
        href: '#/musiker',
        primary: true,
      });
    }
    for (const m of musicians.filter((x) => x.instruments.length === 0)) {
      out.push({
        key: `mus-${m.id}`,
        title: `${m.name} hat noch keine Stimme`,
        detail: 'Ohne Stimme bekommen die Geräte keine Noten.',
        action: 'Stimme zuweisen',
        href: '#/musiker',
        primary: true,
      });
    }
    for (const { book, march } of marches.filter((x) => x.march.page_count === 0)) {
      out.push({
        key: `march-${march.id}`,
        title: `${march.name} hat noch keine Noten`,
        detail: march.label ? `${book.name}, Nr. ${march.label}` : `${book.name}, noch ohne Nummer`,
        action: 'Noten hochladen',
        href: `#/hochladen?buch=${book.id}&marsch=${march.id}`,
      });
    }
    const now = Date.now();
    for (const d of devs.filter((x) => x.instruments.length > 0)) {
      const seen = parseServerTime(d.last_seen);
      if (!seen) continue;
      const days = Math.floor((now - seen.getTime()) / 86400000);
      if (days >= STALE_DAYS) {
        out.push({
          key: `stale-${d.id}`,
          title: `${d.musician_name ? `${deviceLabel(d)} von ${d.musician_name}` : deviceLabel(d)} hat seit ${days} Tagen nicht synchronisiert`,
          detail: 'Neue Noten fehlen dort vielleicht noch.',
          action: 'Musiker ansehen',
          href: '#/musiker',
        });
      }
    }
    for (const d of devs.filter((x) => x.musician_id != null && appStatus(x, serverVersion).outdated)) {
      const tablet = d.platform === 'android';
      out.push({
        key: `app-${d.id}`,
        title: `${deviceLabel(d)} von ${d.musician_name} hat noch App ${d.app_version}`,
        detail: tablet
          ? `Server hat ${serverVersion}. Das Tablet bietet das Update an.`
          : `Server hat ${serverVersion}. Per USB aktualisieren.`,
        action: tablet ? 'Musiker ansehen' : 'Per USB aktualisieren',
        href: '#/musiker',
      });
    }
    if (backup && !backup.copy_dir) {
      out.push({
        key: 'backup-only-here',
        title: 'Backups liegen nur auf diesem PC',
        detail: 'Bei einem Festplattenschaden sind die Noten weg.',
        action: 'Zweiten Ort einstellen',
        href: '#/einstellungen',
      });
    }
    return out;
  }

  async function load() {
    try {
      const [b, devs, mus, backup, v] = await Promise.all([
        listBooks(),
        listDevices(),
        listMusicians(),
        getBackup().catch(() => null),
        getVersion().catch(() => ({ version: '' })),
      ]);
      const lists = await Promise.all(b.map((book) => listMarches(book.id).then((ms) => ms.map((march) => ({ book, march })))));
      books = b;
      todos = build(devs, mus, lists.flat(), backup, v.version);
      phase = 'ok';
    } catch (e) {
      loadError = errorText(e, 'Übersicht konnte nicht geladen werden');
      phase = 'error';
    }
  }

  onMount(() => {
    setTitle('Übersicht');
    load();
  });
</script>

<div class="page">
  <a class="drop" href="#/hochladen">
    <span class="drop-text">
      <span class="drop-title">Noten hinzufügen</span>
      <span class="drop-sub">PDF, Scan oder Handyfoto – Ziel und Stimme danach wählen.</span>
    </span>
    <svg viewBox="0 0 24 24" width="36" height="36" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
      <path d="M12 15V4" /><path d="m7 9 5-5 5 5" /><path d="M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4" />
    </svg>
  </a>

  {#if phase === 'loading'}
    <p class="muted" aria-busy="true">Lädt …</p>
  {:else if phase === 'error'}
    <p class="notice" role="alert">{loadError}</p>
  {:else}
    <div class="cols">
      <section class="todo" aria-labelledby="todo-h">
        <h1 id="todo-h">Zu erledigen</h1>
        {#if todos.length === 0}
          <p class="done">Alles erledigt.</p>
        {:else}
          <ul>
            {#each todos as t (t.key)}
              <li>
                <div class="what">
                  <p class="t">{t.title}</p>
                  <p class="d">{t.detail}</p>
                </div>
                <a class="btn btn-sm" class:btn-primary={t.primary} href={t.href}>{t.action}</a>
              </li>
            {/each}
          </ul>
        {/if}
      </section>

      <nav class="books" aria-labelledby="books-h">
        <h2 id="books-h">Marschbücher und Konzertmappen</h2>
        <ul>
          {#each books as b (b.id)}
            <li>
              <a href={`#/buecher/${b.id}`}
                ><span>{b.name}</span><span class="n">{pieceCount(b.march_count, termsFor(b.kind))}</span></a
              >
            </li>
          {/each}
        </ul>
        <a class="all" href="#/buecher">Alle Marschbücher</a>
        <a class="all" href="#/konzertmappen">Alle Konzertmappen</a>
      </nav>
    </div>
  {/if}
</div>

<style>
  .drop {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-5);
    padding: var(--space-7) var(--space-8);
    margin-bottom: var(--space-9);
    border-radius: var(--radius-lg);
    border: 2px dashed var(--border-strong);
    background: var(--surface);
    color: var(--text);
    text-decoration: none;
  }
  .drop:hover {
    border-color: var(--accent);
  }
  .drop svg {
    color: var(--accent);
    flex: none;
  }
  .drop-text {
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
  }
  .drop-title {
    font-size: var(--fs-h2);
    font-weight: 650;
    letter-spacing: -0.01em;
  }
  .drop-sub {
    color: var(--text-muted);
  }
  .cols {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-10);
    align-items: flex-start;
  }
  .todo {
    flex: 3 1 460px;
    min-width: 0;
  }
  .todo h1 {
    font-size: var(--fs-h2);
    margin-bottom: var(--space-3);
  }
  .todo ul {
    list-style: none;
  }
  .todo li {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--space-2) var(--space-4);
    padding: var(--space-4) 0;
    border-top: 1px solid var(--border);
  }
  .todo li:last-child {
    border-bottom: 1px solid var(--border);
  }
  .what {
    flex: 1 1 260px;
  }
  .t {
    font-weight: 650;
  }
  .d {
    color: var(--text-muted);
    font-size: var(--fs-ui);
  }
  .done {
    padding: var(--space-5) var(--space-5);
    border-radius: var(--radius-lg);
    background: var(--success-bg);
    color: var(--text);
  }
  .books {
    flex: 2 1 280px;
    min-width: 0;
  }
  .books h2 {
    font-size: var(--fs-h2);
    margin-bottom: var(--space-3);
  }
  .books ul {
    list-style: none;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
  }
  .books li + li {
    border-top: 1px solid var(--border);
  }
  .books li a {
    display: flex;
    justify-content: space-between;
    gap: var(--space-3);
    padding: var(--space-3) var(--space-4);
    color: var(--text);
    text-decoration: none;
    font-weight: 600;
  }
  .books li a:hover span:first-child {
    text-decoration: underline;
    text-decoration-color: var(--brass);
    text-decoration-thickness: 2px;
    text-underline-offset: 4px;
  }
  .n {
    color: var(--text-muted);
    font-weight: 400;
  }
  .all {
    display: inline-block;
    margin: var(--space-3) var(--space-4) 0 0;
    font-weight: 600;
  }
</style>
