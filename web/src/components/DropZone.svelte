<script lang="ts">
  let { disabled = false, onfile }: { disabled?: boolean; onfile: (f: File) => void } = $props();
  let over = $state(false);

  function ondrop(e: DragEvent) {
    e.preventDefault();
    over = false;
    if (disabled) return;
    const f = e.dataTransfer?.files?.[0];
    if (f) onfile(f);
  }
</script>

<div
  class="zone"
  class:over
  class:disabled
  role="presentation"
  ondragover={(e) => {
    e.preventDefault();
    if (!disabled) over = true;
  }}
  ondragleave={() => (over = false)}
  {ondrop}
>
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
    <polyline points="16 16 12 12 8 16" /><line x1="12" y1="12" x2="12" y2="21" />
    <path d="M20.39 18.39A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.3" />
  </svg>
  <label for="upload-file">
    <span class="btn btn-primary as-btn">Datei auswählen</span>
    <span class="sr-only">(PNG, JPG oder PDF)</span>
  </label>
  <input
    id="upload-file"
    class="sr-only"
    type="file"
    accept=".png,.jpg,.jpeg,.pdf,image/png,image/jpeg,application/pdf"
    {disabled}
    onchange={(e) => {
      const f = e.currentTarget.files?.[0];
      if (f) onfile(f);
      e.currentTarget.value = '';
    }}
  />
  <p class="muted">oder hierher ziehen. PNG, JPG oder PDF, auch mehrseitig.</p>
</div>

<style>
  .zone {
    border: 1.5px dashed var(--border-strong);
    border-radius: var(--radius-lg);
    background: var(--surface-2);
    padding: var(--space-8) var(--space-5);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--space-3);
    text-align: center;
  }
  .zone.over {
    border-color: var(--accent);
    background: var(--accent-soft);
  }
  /* gesperrt ohne Transparenz: der Text muss lesbar bleiben (4.5:1) */
  .zone.disabled {
    background: var(--surface-2);
    border-color: var(--border);
  }
  svg {
    width: 30px;
    height: 30px;
    color: var(--text-muted);
  }
  label {
    color: inherit;
    font-size: inherit;
  }
  .zone:focus-within .as-btn {
    outline: 3px solid var(--focus);
    outline-offset: 2px;
  }
  .zone.disabled .as-btn {
    cursor: not-allowed;
    background: var(--sunken);
    border-color: var(--border-strong);
    color: var(--text-muted);
  }
</style>
