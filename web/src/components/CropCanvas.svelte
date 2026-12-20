<script lang="ts">
  import type { Crop, Rotation } from '../lib/api';
  import { clampCrop, toRelativeCrop } from '../lib/editor';

  let {
    src,
    rotate,
    crop,
    onchange,
  }: { src: string; rotate: Rotation; crop: Crop | null; onchange: (c: Crop | null) => void } = $props();

  const STEP = 0.01;
  type Mode = 'new' | 'move' | 'nw' | 'ne' | 'sw' | 'se';

  let area: HTMLDivElement | undefined = $state();
  let canvas: HTMLCanvasElement | undefined = $state();
  let draft = $state<Crop | null>(null);
  let drag: { mode: Mode; x0: number; y0: number; start: Crop } | null = null;

  let shown = $derived(draft ?? crop);
  // Seitenverhältnis des gezeichneten Bilds: begrenzt die Breite so, dass die Höhe ins Fenster passt
  let ratio = $state(1680 / 1264);

  // Original laden und gedreht zeichnen – der Rahmen bezieht sich auf das gedrehte Bild.
  $effect(() => {
    const c = canvas;
    const r = rotate;
    if (!c || !src) return;
    const img = new Image();
    img.onload = () => {
      const swap = r === 90 || r === 270;
      c.width = swap ? img.naturalHeight : img.naturalWidth;
      c.height = swap ? img.naturalWidth : img.naturalHeight;
      ratio = c.width / c.height;
      const ctx = c.getContext('2d');
      if (!ctx) return;
      ctx.save();
      ctx.translate(c.width / 2, c.height / 2);
      ctx.rotate((r * Math.PI) / 180);
      ctx.drawImage(img, -img.naturalWidth / 2, -img.naturalHeight / 2);
      ctx.restore();
    };
    img.src = src;
  });

  function frac(e: PointerEvent): [number, number, number, number] {
    const b = area!.getBoundingClientRect();
    return [e.clientX - b.left, e.clientY - b.top, b.width, b.height];
  }

  function inside(c: Crop | null, fx: number, fy: number) {
    return !!c && fx >= c[0] && fx <= c[2] && fy >= c[1] && fy <= c[3];
  }

  function onpointerdown(e: PointerEvent) {
    if (e.button !== 0 || !area) return;
    const [x, y, w, h] = frac(e);
    if (!(w > 0 && h > 0)) return;
    const handle = (e.target as HTMLElement).dataset?.handle as Mode | undefined;
    const fx = x / w;
    const fy = y / h;
    const start: Crop = crop ?? [0, 0, 1, 1];
    const mode: Mode = handle ?? (inside(crop, fx, fy) ? 'move' : 'new');
    drag = { mode, x0: x, y0: y, start };
    area.setPointerCapture?.(e.pointerId);
    e.preventDefault();
  }

  function onpointermove(e: PointerEvent) {
    if (!drag) return;
    const [x, y, w, h] = frac(e);
    if (drag.mode === 'new') {
      draft = toRelativeCrop({ x: drag.x0, y: drag.y0, w: x - drag.x0, h: y - drag.y0 }, w, h);
      return;
    }
    const dx = (x - drag.x0) / w;
    const dy = (y - drag.y0) / h;
    let [l, t, r, b] = drag.start;
    if (drag.mode === 'move') {
      const mx = Math.min(Math.max(dx, -l), 1 - r);
      const my = Math.min(Math.max(dy, -t), 1 - b);
      draft = clampCrop([l + mx, t + my, r + mx, b + my]);
      return;
    }
    if (drag.mode.includes('n')) t += dy;
    if (drag.mode.includes('s')) b += dy;
    if (drag.mode.includes('w')) l += dx;
    if (drag.mode.includes('e')) r += dx;
    draft = clampCrop([l, t, r, b]);
  }

  function onpointerup(e: PointerEvent) {
    if (!drag) return;
    onpointermove(e);
    drag = null;
    const result = draft;
    draft = null;
    onchange(result);
  }

  function onkeydown(e: KeyboardEvent) {
    const dirs: Record<string, [number, number]> = {
      ArrowLeft: [-STEP, 0],
      ArrowRight: [STEP, 0],
      ArrowUp: [0, -STEP],
      ArrowDown: [0, STEP],
    };
    const d = dirs[e.key];
    if (!d) return;
    e.preventDefault();
    e.stopPropagation();
    const [l, t, r, b] = crop ?? [0, 0, 1, 1];
    if (e.shiftKey) {
      // Größe ändern: rechte bzw. untere Kante
      onchange(clampCrop([l, t, Math.max(l + STEP, r + d[0]), Math.max(t + STEP, b + d[1])]) ?? null);
    } else {
      const mx = Math.min(Math.max(d[0], -l), 1 - r);
      const my = Math.min(Math.max(d[1], -t), 1 - b);
      onchange(clampCrop([l + mx, t + my, r + mx, b + my]));
    }
  }

  const pct = (n: number) => `${(n * 100).toFixed(2)}%`;
</script>

<div class="crop-wrap">
  <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
  <div
    class="area"
    role="group"
    aria-label="Zuschnitt"
    aria-describedby="crop-help"
    tabindex="0"
    bind:this={area}
    style:--ratio={ratio}
    {onpointerdown}
    {onpointermove}
    {onpointerup}
    onpointercancel={() => {
      drag = null;
      draft = null;
    }}
    {onkeydown}
  >
    <canvas bind:this={canvas} width="1680" height="1264" aria-hidden="true"></canvas>
    {#if shown}
      <div
        class="frame"
        style:left={pct(shown[0])}
        style:top={pct(shown[1])}
        style:width={pct(shown[2] - shown[0])}
        style:height={pct(shown[3] - shown[1])}
      >
        {#each ['nw', 'ne', 'sw', 'se'] as h (h)}
          <span class="handle {h}" data-handle={h} data-testid={`handle-${h}`}></span>
        {/each}
      </div>
    {/if}
  </div>
  <div class="below">
    <p id="crop-help" class="help muted">Rahmen ziehen; Pfeiltasten verschieben, Umschalt+Pfeile ändern die Größe.</p>
    <button type="button" class="btn btn-sm" onclick={() => onchange(null)} disabled={!crop}>Zuschnitt zurücksetzen</button>
  </div>
</div>

<style>
  .crop-wrap {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    align-items: flex-start;
  }
  .area {
    position: relative;
    /* so breit, dass die Höhe (Breite / ratio) ins Fenster passt; der Rahmen rechnet in Prozent der Fläche */
    width: min(100%, calc(max(280px, 100vh - 410px) * var(--ratio)));
    background: var(--sunken);
    border-radius: var(--radius);
    overflow: hidden;
    cursor: crosshair;
    touch-action: none;
    user-select: none;
  }
  canvas {
    display: block;
    width: 100%;
    height: auto;
    background: var(--paper);
  }
  .frame {
    position: absolute;
    border: 2px solid var(--accent);
    box-shadow: 0 0 0 9999px rgba(20, 14, 8, 0.45);
    cursor: move;
  }
  .handle {
    position: absolute;
    width: 14px;
    height: 14px;
    background: var(--accent);
    border: 2px solid var(--accent-text);
    border-radius: var(--radius-sm);
  }
  .nw {
    left: -8px;
    top: -8px;
    cursor: nwse-resize;
  }
  .ne {
    right: -8px;
    top: -8px;
    cursor: nesw-resize;
  }
  .sw {
    left: -8px;
    bottom: -8px;
    cursor: nesw-resize;
  }
  .se {
    right: -8px;
    bottom: -8px;
    cursor: nwse-resize;
  }
  .below {
    display: flex;
    align-items: center;
    gap: var(--space-3);
    flex-wrap: wrap;
    width: 100%;
  }
  .help {
    flex: 1 1 200px;
    font-size: var(--fs-sm);
  }
</style>
