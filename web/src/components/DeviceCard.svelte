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

  let title = $derived(device.name || `${device.model || 'Gerät'} ${shortSerial(device.serial)}`);
  let waiting = $derived(device.instruments.length === 0);
  let headId = $derived(`device-${device.id}-name`);

  function close(restore: boolean) {
    open = false;
    if (restore) addBtn?.focus();
  }
</script>

<article class="card device" class:waiting aria-labelledby={headId}>
  <div class="top">
    <div class="ereader" aria-hidden="true"><i></i></div>
    <div class="ident">
      <h2 id={headId}>{title}</h2>
      <p class="serial mono" title={device.serial}>{shortSerial(device.serial)}</p>
    </div>
    {#if waiting}<span class="badge">wartet auf Zuweisung</span>{/if}
  </div>

  <div class="instr">
    <h3>Instrumente</h3>
    {#if waiting}
      <p class="note">Das Gerät hat sich angemeldet. Weise ihm mindestens ein Instrument zu – beim nächsten Sync kann der Musiker dann wählen.</p>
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
          onclick={() => (open = !open)}><span aria-hidden="true">+ </span>Instrument hinzufügen</button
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
    border: 2px solid var(--warn);
    background: var(--surface);
  }
  .top {
    display: flex;
    align-items: center;
    gap: 13px;
  }
  .ereader {
    width: 40px;
    height: 54px;
    border-radius: 6px;
    background: var(--sunken);
    border: 1.5px solid var(--border-strong);
    flex: none;
    position: relative;
  }
  .ereader::after {
    content: '';
    position: absolute;
    inset: 5px 5px 11px;
    border-radius: 2px;
    background: linear-gradient(160deg, #eee7da, #ddd4c2);
  }
  .ereader i {
    position: absolute;
    bottom: 4px;
    left: 50%;
    transform: translateX(-50%);
    width: 12px;
    height: 3px;
    border-radius: 2px;
    background: var(--border-strong);
  }
  .ident {
    min-width: 0;
    flex: 1;
  }
  h2 {
    font-size: 16px;
    overflow-wrap: anywhere;
  }
  .serial {
    font-size: 11.5px;
    color: var(--text-muted);
  }
  .badge {
    font-size: 12px;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 999px;
    background: var(--warn-bg);
    color: var(--warn);
    white-space: nowrap;
  }
  .instr {
    border-top: 1px solid var(--border);
    padding-top: 12px;
  }
  h3 {
    font: 600 11px var(--font-ui);
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--text-muted);
    margin-bottom: 8px;
  }
  .note {
    font-size: 12.5px;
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
    font: 600 12.5px var(--font-ui);
    color: var(--accent);
    padding: 5px 12px;
    min-height: 30px;
    border-radius: 999px;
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
    font-size: 13px;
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
    font-weight: 600;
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
