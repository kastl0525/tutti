<script lang="ts">
  import { groups, label, color } from '../lib/catalog';

  let {
    value,
    onchange,
    name = 'instrument',
    allowed = null,
  }: {
    value: string | null;
    onchange: (id: string) => void;
    name?: string;
    /** Nur diese Stimmen anbieten (Besetzung des Ziel-Buchs); null = alle. */
    allowed?: string[] | null;
  } = $props();
</script>

<fieldset class="picker">
  <legend>Instrument</legend>
  {#each groups(allowed ?? undefined) as g (g.id)}
    <div class="group" role="group" aria-labelledby={`${name}-g-${g.id}`}>
      <span class="glabel" id={`${name}-g-${g.id}`}>{g.label}</span>
      <div class="chips">
        {#each g.instruments as i (i.id)}
          <label class="chip" class:checked={value === i.id}>
            <input type="radio" {name} value={i.id} checked={value === i.id} onchange={() => onchange(i.id)} />
            <span class="dot" style:background={color(i.id)} aria-hidden="true"></span>
            {label(i.id)}
          </label>
        {/each}
      </div>
    </div>
  {/each}
</fieldset>

<style>
  .picker {
    border: none;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  legend {
    font-size: 14px;
    font-weight: 600;
    color: var(--text-muted);
    margin-bottom: 6px;
  }
  .glabel {
    display: block;
    font-size: 14px;
    font-weight: 650;
    color: var(--text-muted);
    margin-bottom: 5px;
  }
  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
  }
  .chip {
    position: relative;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    border: 1px solid var(--border-strong);
    background: var(--surface);
    color: var(--text);
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
  }
  .chip input {
    position: absolute;
    opacity: 0;
    width: 1px;
    height: 1px;
  }
  .chip:focus-within {
    outline: 3px solid var(--focus);
    outline-offset: 2px;
  }
  .chip.checked {
    background: var(--accent);
    border-color: var(--accent);
    color: var(--accent-text);
    font-weight: 600;
  }
  .dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
  }
</style>
