<script lang="ts">
  // Stimme in zwei Schritten: erst das Register (Horn), dann die Nummer (2).
  // Register mit nur einer Stimme (Fagott, eigene Stimmen) werden direkt gewählt.
  import { instruments, label, color, get, registerLabel, partLabel, type Instrument } from '../lib/catalog';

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

  interface Register {
    key: string;
    label: string;
    color: string;
    parts: Instrument[];
  }

  const keyOf = (i: Instrument) => (i.custom ? `eigen:${i.id}` : i.register);

  let registers = $derived.by(() => {
    const keep = allowed ? new Set(allowed) : null;
    const out: Register[] = [];
    for (const i of instruments()) {
      if (keep && !keep.has(i.id)) continue;
      const k = keyOf(i);
      let r = out.find((x) => x.key === k);
      if (!r) out.push((r = { key: k, label: registerLabel(i), color: color(i.id), parts: [] }));
      r.parts.push(i);
    }
    return out;
  });

  // Gewähltes Register: das der aktuellen Stimme
  let current = $derived(value ? get(value) : undefined);
  let regKey = $derived(current ? keyOf(current) : null);
  let reg = $derived(registers.find((r) => r.key === regKey) ?? null);

  function pickRegister(r: Register) {
    if (r.key === regKey) return;
    onchange(r.parts[0].id);
  }
</script>

<fieldset class="picker">
  <legend>Stimme</legend>
  <div class="regs" role="radiogroup" aria-label="Register">
    {#each registers as r (r.key)}
      <label class="opt" class:checked={r.key === regKey}>
        <input type="radio" name={`${name}-register`} value={r.key} checked={r.key === regKey} onchange={() => pickRegister(r)} />
        <span class="dot" style:background={r.color} aria-hidden="true"></span>
        <span class="txt">{r.label}</span>
      </label>
    {/each}
  </div>
  {#if reg && reg.parts.length > 1}
    <div class="parts" role="radiogroup" aria-label="Stimme">
      <span class="plabel" aria-hidden="true">Nummer</span>
      {#each reg.parts as i (i.id)}
        <label class="opt part" class:checked={i.id === value}>
          <input type="radio" {name} value={i.id} checked={i.id === value} aria-label={label(i.id)} onchange={() => onchange(i.id)} />
          {partLabel(i)}
        </label>
      {/each}
    </div>
  {/if}
</fieldset>

<style>
  .picker {
    border: none;
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }
  legend {
    font-size: var(--fs-sm);
    font-weight: 600;
    color: var(--text-muted);
    margin-bottom: var(--space-2);
  }
  .regs {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: var(--space-1);
  }
  .parts {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--space-2);
    margin-top: 2px;
  }
  .plabel {
    font-size: var(--fs-sm);
    font-weight: 600;
    color: var(--text-muted);
    margin-right: var(--space-1);
  }
  .opt {
    position: relative;
    display: inline-flex;
    align-items: center;
    gap: var(--space-2);
    min-height: 34px;
    padding: var(--space-1) var(--space-2);
    border-radius: var(--radius);
    border: 1px solid var(--border-strong);
    background: var(--surface);
    color: var(--text);
    font-size: var(--fs-sm);
    font-weight: 500;
    cursor: pointer;
    min-width: 0;
  }
  .txt {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .part {
    justify-content: center;
    min-width: 44px;
    font-size: var(--fs-ui);
  }
  .opt input {
    position: absolute;
    opacity: 0;
    width: 1px;
    height: 1px;
  }
  .opt:focus-within {
    outline: 3px solid var(--focus);
    outline-offset: 2px;
  }
  .opt:hover {
    background: var(--sunken);
  }
  .opt.checked {
    background: var(--accent);
    border-color: var(--accent);
    color: var(--accent-text);
    font-weight: 650;
  }
  .dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    flex: none;
  }
</style>
