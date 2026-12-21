<script lang="ts">
  import type { Device, Musician } from '../lib/api';
  import { relativeTime } from '../lib/format';
  import { deviceLabel, platformLabel } from '../lib/devices';
  import { appStatus } from '../lib/versions';
  import InstrumentChip from './InstrumentChip.svelte';
  import InstrumentPopover from './InstrumentPopover.svelte';
  import InlineRename from './InlineRename.svelte';

  let {
    musician,
    oninstruments,
    onrename,
    onunassign,
    ondelete,
    serverVersion = '',
  }: {
    musician: Musician;
    serverVersion?: string;
    oninstruments: (ids: string[]) => void;
    onrename: (name: string) => Promise<void>;
    onunassign: (d: Device) => void;
    ondelete: () => void;
  } = $props();

  let open = $state(false);
  let renaming = $state(false);
  let addBtn: HTMLButtonElement | undefined = $state();
  let headId = $derived(`musician-${musician.id}-name`);
  let noParts = $derived(musician.instruments.length === 0);

  function close(restore: boolean) {
    open = false;
    if (restore) addBtn?.focus();
  }
</script>

<article class="card musician" class:waiting={noParts} aria-labelledby={headId}>
  <div class="top">
    {#if renaming}
      <InlineRename
        value={musician.name}
        label={`Neuer Name für ${musician.name}`}
        maxlength={60}
        onsave={async (n) => {
          await onrename(n);
          renaming = false;
        }}
        oncancel={() => (renaming = false)}
      />
    {:else}
      <h2 id={headId}>{musician.name}</h2>
      <button type="button" class="btn btn-ghost btn-sm" aria-label={`${musician.name} umbenennen`} onclick={() => (renaming = true)}
        >Umbenennen</button
      >
    {/if}
  </div>

  <div class="block">
    <h3>Stimmen</h3>
    {#if noParts}
      <p class="note">Noch keine Stimme. Sie gilt dann für alle Geräte von {musician.name}.</p>
    {/if}
    <div class="chips">
      {#each musician.instruments as id (id)}
        <InstrumentChip {id} onremove={() => oninstruments(musician.instruments.filter((x) => x !== id))} />
      {/each}
      <div class="add-wrap">
        <button
          type="button"
          class="add"
          bind:this={addBtn}
          aria-expanded={open}
          aria-haspopup="dialog"
          onclick={() => (open = !open)}><span aria-hidden="true">+</span> Stimme hinzufügen</button
        >
        {#if open}
          <InstrumentPopover
            assigned={musician.instruments}
            title={`Stimme für ${musician.name} hinzufügen`}
            anchor={addBtn}
            onpick={(id) => {
              close(true);
              oninstruments([...musician.instruments, id]);
            }}
            onclose={close}
          />
        {/if}
      </div>
    </div>
  </div>

  <div class="block">
    <h3>Geräte</h3>
    {#if musician.devices.length === 0}
      <p class="note">Noch kein Gerät. Neue Geräte oben zuordnen.</p>
    {:else}
      <ul class="devices">
        {#each musician.devices as d (d.id)}
          <li>
            <div class="dev">
              <span class="dev-name">{deviceLabel(d)}</span>
              <span class="dev-meta" title={d.serial}
                >{d.name ? `${platformLabel(d)}, ` : ''}{d.last_seen ? `zuletzt ${relativeTime(d.last_seen)}` : 'noch nie synchronisiert'}{d.app_version
                  ? `, ${appStatus(d, serverVersion).text}`
                  : ''}</span
              >
              {#if appStatus(d, serverVersion).outdated}<span class="old">Update fällig</span>{/if}
            </div>
            <button
              type="button"
              class="btn btn-ghost btn-sm"
              aria-label={`${deviceLabel(d)} von ${musician.name} lösen`}
              onclick={() => onunassign(d)}>Lösen</button
            >
          </li>
        {/each}
      </ul>
    {/if}
  </div>

  <div class="foot">
    <button type="button" class="btn btn-ghost btn-sm" aria-label={`${musician.name} löschen`} onclick={ondelete}>Löschen</button>
  </div>
</article>

<style>
  .musician {
    display: flex;
    flex-direction: column;
    gap: var(--space-4);
  }
  .musician.waiting {
    border-color: var(--brass);
    box-shadow: inset 0 0 0 1px var(--brass);
  }
  .top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-3);
    min-height: 40px;
  }
  .top :global(form) {
    flex: 1;
  }
  h2 {
    font-size: var(--fs-h2);
    overflow-wrap: anywhere;
  }
  .block {
    border-top: 1px solid var(--border);
    padding-top: var(--space-3);
  }
  h3 {
    font: 650 var(--fs-sm) var(--font);
    color: var(--text-muted);
    margin-bottom: var(--space-2);
  }
  .note {
    font-size: var(--fs-ui);
    color: var(--text-muted);
    margin-bottom: var(--space-3);
  }
  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2);
  }
  .add-wrap {
    position: relative;
  }
  .add {
    font: 600 var(--fs-sm) var(--font);
    color: var(--accent-ink);
    padding: var(--space-2) var(--space-3);
    min-height: 34px;
    border-radius: var(--radius);
    border: 1px dashed var(--accent);
    background: transparent;
    cursor: pointer;
  }
  .add:hover {
    background: var(--accent-soft);
  }
  .devices {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: var(--space-1);
  }
  .devices li {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-3);
  }
  .dev {
    display: flex;
    flex-direction: column;
    min-width: 0;
  }
  .dev-name {
    font-weight: 600;
    overflow-wrap: anywhere;
  }
  .old {
    align-self: flex-start;
    margin-top: var(--space-1);
    padding: 0 var(--space-2);
    border-radius: var(--radius-pill);
    background: var(--warn-bg);
    color: var(--warn);
    font-size: var(--fs-sm);
    font-weight: 600;
  }
  .dev-meta {
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  .foot {
    display: flex;
    justify-content: flex-end;
    border-top: 1px solid var(--border);
    padding-top: var(--space-2);
  }
</style>
