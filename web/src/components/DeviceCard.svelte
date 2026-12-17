<script lang="ts">
  import type { Device } from '../lib/api';
  import { relativeTime, shortSerial } from '../lib/format';
  import InstrumentChip from './InstrumentChip.svelte';
  import InstrumentPopover from './InstrumentPopover.svelte';

  let {
    device,
    oninstruments,
    onrename,
    ondelete,
  }: {
    device: Device;
    oninstruments: (ids: string[]) => void;
    onrename: (name: string) => void;
    ondelete: () => void;
  } = $props();

  let open = $state(false);
  let addBtn: HTMLButtonElement | undefined = $state();

  let title = $derived(device.name || device.model || 'Neues Gerät');
  let waiting = $derived(device.instruments.length === 0);
  let headId = $derived(`device-${device.id}-name`);

  function close(restore: boolean) {
    open = false;
    if (restore) addBtn?.focus();
  }
</script>

<article class="card device" class:waiting aria-labelledby={headId}>
  <div class="top">
    <div class="ident">
      <h2 id={headId}>{title}</h2>
      <p class="serial" title={device.serial}>Seriennummer {shortSerial(device.serial)}</p>
      {#if waiting}<span class="badge">wartet auf Zuweisung</span>{/if}
    </div>
  </div>

  <div class="instr">
    <h3>Instrumente</h3>
    {#if waiting}
      <p class="note">Das Gerät hat sich angemeldet. Weise ihm mindestens ein Instrument zu. Beim nächsten Sync kann der Musiker dann wählen.</p>
    {/if}
    <div class="chips">
      {#each device.instruments as id (id)}
        <InstrumentChip {id} onremove={() => oninstruments(device.instruments.filter((x) => x !== id))} />
      {/each}
      <div class="add-wrap">
        <button
          type="button"
          class="add"
          bind:this={addBtn}
          aria-expanded={open}
          aria-haspopup="dialog"
          onclick={() => (open = !open)}><span aria-hidden="true">+</span> Instrument hinzufügen</button
        >
        {#if open}
          <InstrumentPopover
            assigned={device.instruments}
            title={`Instrument für ${title} hinzufügen`}
            anchor={addBtn}
            onpick={(id) => {
              close(true);
              oninstruments([...device.instruments, id]);
            }}
            onclose={close}
          />
        {/if}
      </div>
    </div>
  </div>

  <dl class="rows">
    <div>
      <dt>Zuletzt gesehen</dt>
      <dd>{device.last_seen ? relativeTime(device.last_seen) : 'noch nie'}</dd>
    </div>
    <div>
      <dt>Modell</dt>
      <dd>{device.model || '–'}</dd>
    </div>
  </dl>

  <div class="foot">
    <div class="field name">
      <label for={`device-${device.id}-rename`}>Name des Geräts</label>
      <input
        id={`device-${device.id}-rename`}
        type="text"
        maxlength="60"
        placeholder="z. B. Horn Florian"
        value={device.name ?? ''}
        onchange={(e) => onrename(e.currentTarget.value.trim())}
        onkeydown={(e) => e.key === 'Enter' && e.currentTarget.blur()}
      />
    </div>
    <button type="button" class="btn btn-ghost btn-sm" aria-label={`Gerät ${title} löschen`} onclick={ondelete}>Löschen</button>
  </div>
</article>

<style>
  .device {
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  .device.waiting {
    border-color: var(--brass);
    box-shadow: inset 0 0 0 1px var(--brass);
  }
  .top {
    display: flex;
    align-items: center;
    gap: 13px;
  }
  .ident {
    min-width: 0;
    flex: 1;
  }
  h2 {
    font-size: 19px;
    overflow-wrap: anywhere;
  }
  .serial {
    font-size: 14px;
    color: var(--text-muted);
  }
  .badge {
    display: inline-block;
    margin-top: 8px;
    font-size: 14px;
    font-weight: 650;
    padding: 4px 10px;
    border-radius: var(--radius-sm);
    background: var(--brass);
    color: var(--brass-ink);
    white-space: nowrap;
  }
  .instr {
    border-top: 1px solid var(--border);
    padding-top: 12px;
  }
  h3 {
    font: 650 14px var(--font);
    color: var(--text-muted);
    margin-bottom: 8px;
  }
  .note {
    font-size: 15px;
    color: var(--text-muted);
    margin-bottom: 10px;
  }
  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
  }
  .add-wrap {
    position: relative;
  }
  .add {
    font: 600 14px var(--font);
    color: var(--accent-ink);
    padding: 6px 12px;
    min-height: 34px;
    border-radius: var(--radius);
    border: 1px dashed var(--accent);
    background: transparent;
    cursor: pointer;
  }
  .add:hover {
    background: var(--accent-soft);
    color: var(--accent-ink);
  }
  .rows {
    border-top: 1px solid var(--border);
    padding-top: 10px;
    display: flex;
    flex-direction: column;
    gap: 4px;
    font-size: 15px;
  }
  .rows div {
    display: flex;
    justify-content: space-between;
    gap: 10px;
  }
  dt {
    color: var(--text-muted);
  }
  dd {
    font-weight: 550;
  }
  .foot {
    display: flex;
    align-items: flex-end;
    gap: 8px;
  }
  .name {
    flex: 1;
  }
</style>
