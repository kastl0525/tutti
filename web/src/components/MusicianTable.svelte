<script lang="ts">
  import type { Musician } from '../lib/api';
  import { relativeTime } from '../lib/format';
  import { deviceLabel } from '../lib/devices';
  import { lastSync } from '../lib/musicians';
  import InstrumentChip from './InstrumentChip.svelte';
  import InstrumentPopover from './InstrumentPopover.svelte';
  import InlineRename from './InlineRename.svelte';

  let {
    musicians,
    oninstruments,
    onrename,
    ondelete,
  }: {
    musicians: Musician[];
    oninstruments: (m: Musician, ids: string[]) => void;
    onrename: (m: Musician, name: string) => Promise<void>;
    ondelete: (m: Musician) => void;
  } = $props();

  let openFor = $state<number | null>(null);
  let renaming = $state<number | null>(null);
  const anchors: Record<number, HTMLButtonElement> = {};

  function synced(m: Musician): string {
    if (m.devices.length === 0) return '–';
    const t = lastSync(m);
    return t ? relativeTime(t.toISOString()) : 'noch nie';
  }
</script>

<div class="wrap">
  <table>
    <thead>
      <tr>
        <th scope="col">Name</th>
        <th scope="col">Stimmen</th>
        <th scope="col">Geräte</th>
        <th scope="col">Zuletzt synchronisiert</th>
        <th scope="col"><span class="sr-only">Aktionen</span></th>
      </tr>
    </thead>
    <tbody>
      {#each musicians as m (m.id)}
        <tr class:waiting={m.instruments.length === 0}>
          <th scope="row" class="name">
            {#if renaming === m.id}
              <InlineRename
                value={m.name}
                label={`Neuer Name für ${m.name}`}
                maxlength={60}
                onsave={async (n) => {
                  await onrename(m, n);
                  renaming = null;
                }}
                oncancel={() => (renaming = null)}
              />
            {:else}
              {m.name}
            {/if}
          </th>
          <td>
            <div class="chips">
              {#each m.instruments as id (id)}
                <InstrumentChip {id} onremove={() => oninstruments(m, m.instruments.filter((x) => x !== id))} />
              {/each}
              <div class="add-wrap">
                <button
                  type="button"
                  class="add"
                  bind:this={anchors[m.id]}
                  aria-expanded={openFor === m.id}
                  aria-haspopup="dialog"
                  aria-label={`Stimme für ${m.name} hinzufügen`}
                  onclick={() => (openFor = openFor === m.id ? null : m.id)}>+</button
                >
                {#if openFor === m.id}
                  <InstrumentPopover
                    assigned={m.instruments}
                    title={`Stimme für ${m.name} hinzufügen`}
                    anchor={anchors[m.id]}
                    onpick={(id) => {
                      openFor = null;
                      anchors[m.id]?.focus();
                      oninstruments(m, [...m.instruments, id]);
                    }}
                    onclose={(restore) => {
                      openFor = null;
                      if (restore) anchors[m.id]?.focus();
                    }}
                  />
                {/if}
              </div>
            </div>
          </td>
          <td class="devices">
            {#if m.devices.length === 0}
              <span class="muted">keins</span>
            {:else}
              {m.devices.map(deviceLabel).join(', ')}
            {/if}
          </td>
          <td class="muted">{synced(m)}</td>
          <td class="acts">
            <button type="button" class="btn btn-ghost btn-sm" aria-label={`${m.name} umbenennen`} onclick={() => (renaming = m.id)}
              >Umbenennen</button
            >
            <button type="button" class="btn btn-ghost btn-sm" aria-label={`${m.name} löschen`} onclick={() => ondelete(m)}
              >Löschen</button
            >
          </td>
        </tr>
      {/each}
    </tbody>
  </table>
</div>

<style>
  /* kein overflow hier: sonst schneidet die Tabelle die Stimmenauswahl (Popover) ab */
  .wrap {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
  }
  thead th:first-child {
    border-top-left-radius: var(--radius-lg);
  }
  thead th:last-child {
    border-top-right-radius: var(--radius-lg);
  }
  @media (max-width: 900px) {
    .wrap {
      overflow-x: auto;
    }
  }
  table {
    width: 100%;
    border-collapse: collapse;
  }
  th,
  td {
    text-align: left;
    padding: var(--space-3) var(--space-4);
    vertical-align: middle;
  }
  thead th {
    font-size: var(--fs-sm);
    font-weight: 650;
    color: var(--text-muted);
    background: var(--surface-2);
    border-bottom: 1px solid var(--border);
  }
  tbody tr + tr {
    border-top: 1px solid var(--border);
  }
  tbody tr.waiting .name {
    box-shadow: inset 4px 0 0 var(--brass);
  }
  .name {
    font-weight: 650;
    font-size: var(--fs-h3);
    min-width: 160px;
  }
  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2);
    align-items: center;
  }
  .add-wrap {
    position: relative;
  }
  .add {
    width: 30px;
    height: 30px;
    border-radius: var(--radius-pill);
    border: 1px dashed var(--accent);
    background: transparent;
    color: var(--accent-ink);
    font: 600 var(--fs-body) var(--font);
    cursor: pointer;
  }
  .add:hover {
    background: var(--accent-soft);
  }
  .devices {
    font-size: var(--fs-ui);
  }
  .acts {
    white-space: nowrap;
    text-align: right;
  }
</style>
