<script lang="ts">
  import type { FullOps } from '../lib/editor';
  import { normalizeRotation } from '../lib/editor';

  let {
    ops,
    onchange,
    onreset,
  }: { ops: FullOps; onchange: (patch: Partial<FullOps>) => void; onreset: () => void } = $props();

  const rot = (d: number) => onchange({ rotate: normalizeRotation(ops.rotate + d) });
</script>

<div class="controls">
  <section>
    <h3>Drehen</h3>
    <div class="row">
      <button type="button" class="btn btn-sm" aria-label="90° nach links drehen" onclick={() => rot(-90)}>↺ 90°</button>
      <button type="button" class="btn btn-sm" aria-label="90° nach rechts drehen" onclick={() => rot(90)}>↻ 90°</button>
      <button type="button" class="btn btn-sm" aria-label="180° drehen" onclick={() => rot(180)}>180°</button>
    </div>
  </section>
  <section>
    <h3>Helligkeit &amp; Kontrast</h3>
    <div class="slider">
      <label for="ed-brightness">Helligkeit</label>
      <output for="ed-brightness" class="mono">{Math.round(ops.brightness * 100)} %</output>
      <input
        id="ed-brightness"
        type="range"
        min="20"
        max="300"
        step="5"
        value={Math.round(ops.brightness * 100)}
        oninput={(e) => onchange({ brightness: Number(e.currentTarget.value) / 100 })}
      />
    </div>
    <div class="slider">
      <label for="ed-contrast">Kontrast</label>
      <output for="ed-contrast" class="mono">{Math.round(ops.contrast * 100)} %</output>
      <input
        id="ed-contrast"
        type="range"
        min="20"
        max="300"
        step="5"
        value={Math.round(ops.contrast * 100)}
        oninput={(e) => onchange({ contrast: Number(e.currentTarget.value) / 100 })}
      />
    </div>
  </section>
  <section>
    <h3>Optionen</h3>
    <label class="check">
      <input type="checkbox" checked={ops.sharpen} onchange={(e) => onchange({ sharpen: e.currentTarget.checked })} />
      Schärfen
    </label>
    <label class="check">
      <input type="checkbox" checked={ops.bw} onchange={(e) => onchange({ bw: e.currentTarget.checked })} />
      Schwarz/Weiß
    </label>
    {#if ops.bw}
      <div class="slider">
        <label for="ed-threshold">Schwellenwert</label>
        <output for="ed-threshold" class="mono">{ops.bw_threshold}</output>
        <input
          id="ed-threshold"
          type="range"
          min="0"
          max="255"
          value={ops.bw_threshold}
          oninput={(e) => onchange({ bw_threshold: Number(e.currentTarget.value) })}
        />
      </div>
    {/if}
  </section>
  <button type="button" class="btn btn-sm" onclick={onreset}>Alles zurücksetzen</button>
</div>

<style>
  .controls {
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  section {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  h3 {
    font-family: var(--font-ui);
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--text-muted);
  }
  .row {
    display: flex;
    gap: 6px;
  }
  .slider {
    display: grid;
    grid-template-columns: 1fr auto;
    gap: 2px 8px;
  }
  .slider input {
    grid-column: 1 / -1;
    accent-color: var(--accent);
  }
  output {
    font-size: 12px;
    color: var(--text-muted);
  }
  .check {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13.5px;
    font-weight: 500;
    color: var(--text);
  }
  .check input {
    accent-color: var(--accent);
    width: 16px;
    height: 16px;
  }
</style>
