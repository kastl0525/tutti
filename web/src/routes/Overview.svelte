<script lang="ts">
  import { onMount } from 'svelte';
  import { listBooks, listMarches, listDevices, type Book, type March, type Device } from '../lib/api';
  import { setTitle } from '../lib/title';
  import { errorText } from '../lib/errors';
  import { marchCount, parseServerTime } from '../lib/format';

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

  function deviceName(d: Device): string {
    return d.name || d.model || 'Gerät';
  }

  function build(devs: Device[], marches: { book: Book; march: March }[]): Todo[] {
    const out: Todo[] = [];
    for (const d of devs.filter((x) => x.instruments.length === 0)) {
      out.push({
        key: `dev-${d.id}`,
        title: d.name ? `${d.name} wartet auf ein Instrument` : 'Neues Gerät wartet auf ein Instrument',
        detail: `${d.model || 'PocketBook'}, Seriennummer ${d.serial}`,
        action: 'Instrument zuweisen',
        href: '#/geraete',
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
          title: `${deviceName(d)} war seit ${days} Tagen nicht mehr da`,
          detail: 'Auf dem Gerät fehlen eventuell neue Noten, bis es wieder synchronisiert.',
          action: 'Gerät ansehen',
          href: '#/geraete',
        });
      }
    }
    return out;
  }

  async function load() {
    try {
      const [b, devs] = await Promise.all([listBooks(), listDevices()]);
      const lists = await Promise.all(b.map((book) => listMarches(book.id).then((ms) => ms.map((march) => ({ book, march })))));
      books = b;
      todos = build(devs, lists.flat());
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
      <span class="drop-sub">PDF, Scan oder Handyfoto. Danach wählst du Marsch und Stimme.</span>
    </span>
    <svg viewBox="0 0 24 24" width="36" height="36" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
      <path d="M12 15V4" /><path d="m7 9 5-5 5 5" /><path d="M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4" />
    </svg>
  </a>

  {#if phase === 'loading'}
    <p class="muted" aria-busy="true">Lade …</p>
  {:else if phase === 'error'}
    <p class="notice" role="alert">{loadError}</p>
  {:else}
    <div class="cols">
      <section class="todo" aria-labelledby="todo-h">
        <h1 id="todo-h">Zu erledigen</h1>
        {#if todos.length === 0}
          <p class="done">Alles erledigt. Alle Geräte haben Instrumente, alle Märsche haben Noten.</p>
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
        <h2 id="books-h">Marschbücher</h2>
        <ul>
          {#each books as b (b.id)}
            <li><a href={`#/buecher/${b.id}`}><span>{b.name}</span><span class="n">{marchCount(b.march_count)}</span></a></li>
          {/each}
        </ul>
        <a class="all" href="#/buecher">Alle Marschbücher verwalten</a>
      </nav>
    </div>
  {/if}
</div>

<style>
  .drop {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
    padding: 26px 30px;
    margin-bottom: 36px;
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
    gap: 4px;
  }
  .drop-title {
    font-size: 24px;
    font-weight: 650;
    letter-spacing: -0.01em;
  }
  .drop-sub {
    color: var(--text-muted);
  }
  .cols {
    display: flex;
    flex-wrap: wrap;
    gap: 40px;
    align-items: flex-start;
  }
  .todo {
    flex: 3 1 460px;
    min-width: 0;
  }
  .todo h1 {
    font-size: 24px;
    margin-bottom: 10px;
  }
  .todo ul {
    list-style: none;
  }
  .todo li {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px 16px;
    padding: 14px 0;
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
    font-size: 15px;
  }
  .done {
    padding: 18px 20px;
    border-radius: var(--radius-lg);
    background: var(--success-bg);
    color: var(--text);
  }
  .books {
    flex: 2 1 280px;
    min-width: 0;
  }
  .books h2 {
    font-size: 21px;
    margin-bottom: 10px;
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
    gap: 12px;
    padding: 12px 16px;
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
    margin-top: 12px;
    font-weight: 600;
  }
</style>
