<script lang="ts">
  import type { FullOps } from '../lib/editor';
  import { normalizeRotation, rotateCrop } from '../lib/editor';

  let {
    ops,
    onchange,
    onreset,
  }: { ops: FullOps; onchange: (patch: Partial<FullOps>) => void; onreset?: () => void } = $props();

  const rot = (d: number) => onchange({ rotate: normalizeRotation(ops.rotate + d), crop: rotateCrop(ops.crop, d) });
</script>

<!-- Kompakt: Beschriftung links, je Einstellung eine Zeile, damit die Stimmenauswahl darunter ohne Scrollen Platz hat -->
<div class="controls">
  <div class="line" role="group" aria-labelledby="ed-rotate-h">
    <span class="name" id="ed-rotate-h">Drehen</span>
    <div class="row">
      <button type="button" class="btn btn-sm" aria-label="90° nach links drehen" onclick={() => rot(-90)}>↺ 90°</button>
      <button type="button" class="btn btn-sm" aria-label="90° nach rechts drehen" onclick={() => rot(90)}>↻ 90°</button>
      <button type="button" class="btn btn-sm" aria-label="180° drehen" onclick={() => rot(180)}>180°</button>
    </div>
  </div>
  <div class="line">
    <label class="name" for="ed-brightness">Helligkeit</label>
    <input
      id="ed-brightness"
      type="range"
      min="20"
      max="300"
      step="5"
      value={Math.round(ops.brightness * 100)}
      oninput={(e) => onchange({ brightness: Number(e.currentTarget.value) / 100 })}
    />
    <output for="ed-brightness">{Math.round(ops.brightness * 100)} %</output>
  </div>
  <div class="line">
    <label class="name" for="ed-contrast">Kontrast</label>
    <input
      id="ed-contrast"
      type="range"
      min="20"
      max="300"
      step="5"
      value={Math.round(ops.contrast * 100)}
      oninput={(e) => onchange({ contrast: Number(e.currentTarget.value) / 100 })}
    />
    <output for="ed-contrast">{Math.round(ops.contrast * 100)} %</output>
  </div>
  <div class="line" role="group" aria-labelledby="ed-options-h">
    <span class="name" id="ed-options-h">Optionen</span>
    <div class="row wrap">
      <label class="check">
        <input type="checkbox" checked={ops.sharpen} onchange={(e) => onchange({ sharpen: e.currentTarget.checked })} />
        Schärfen
      </label>
      <label class="check">
        <input type="checkbox" checked={ops.bw} onchange={(e) => onchange({ bw: e.currentTarget.checked })} />
        Schwarz/Weiß
      </label>
    </div>
  </div>
  {#if ops.bw}
    <div class="line">
      <label class="name" for="ed-threshold">Schwellenwert</label>
      <input
        id="ed-threshold"
        type="range"
        min="0"
        max="255"
        value={ops.bw_threshold}
        oninput={(e) => onchange({ bw_threshold: Number(e.currentTarget.value) })}
      />
      <output for="ed-threshold">{ops.bw_threshold}</output>
    </div>
  {/if}
  {#if onreset}
    <button type="button" class="btn btn-ghost btn-sm reset" onclick={onreset}>Alles zurücksetzen</button>
  {/if}
</div>

<style>
  .controls {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }
  .line {
    display: grid;
    grid-template-columns: 96px minmax(0, 1fr) auto;
    align-items: center;
    gap: var(--space-2);
    min-height: 34px;
  }
  .line .row {
    grid-column: 2 / -1;
  }
  .name {
    font-size: var(--fs-sm);
    font-weight: 650;
    color: var(--text-muted);
  }
  .row {
    display: flex;
    gap: var(--space-2);
  }
  .wrap {
    flex-wrap: wrap;
    gap: var(--space-1) var(--space-4);
  }
  input[type='range'] {
    width: 100%;
    accent-color: var(--accent);
  }
  output {
    font-size: var(--fs-sm);
    color: var(--text-muted);
    min-width: 44px;
    text-align: right;
  }
  .check {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    font-size: var(--fs-ui);
    font-weight: 500;
    color: var(--text);
  }
  .check input {
    accent-color: var(--accent);
    width: 16px;
    height: 16px;
  }
  .reset {
    align-self: flex-end;
  }
</style>
