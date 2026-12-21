<script lang="ts">
  // Einstellungen des Servers: Sicherung (zweiter Ort, jetzt sichern) und Autostart unter Windows.
  import { onMount } from 'svelte';
  import {
    getAutostart,
    getBackup,
    getVersion,
    runBackup,
    setAutostart,
    setBackupCopyDir,
    type AutostartState,
    type BackupStatus,
  } from '../lib/api';
  import { setTitle } from '../lib/title';
  import { errorText } from '../lib/errors';
  import { plural } from '../lib/format';
  import { toast, toastError } from '../lib/stores/toasts';

  let backup = $state<BackupStatus | null>(null);
  let autostart = $state<AutostartState | null>(null);
  let version = $state('');
  let loadError = $state('');
  let copyDir = $state('');
  let copyError = $state('');
  let busy = $state(false);

  const when = (iso: string | null) =>
    iso
      ? new Date(iso).toLocaleString('de-AT', { dateStyle: 'medium', timeStyle: 'short' })
      : 'noch nie';
  const mb = (bytes: number) => `${Math.max(1, Math.round(bytes / 1_000_000))} MB`;

  onMount(async () => {
    setTitle('Einstellungen');
    try {
      const [b, a, v] = await Promise.all([getBackup(), getAutostart(), getVersion()]);
      backup = b;
      autostart = a;
      version = v.version;
      copyDir = b.copy_dir ?? '';
    } catch (e) {
      loadError = errorText(e, 'Einstellungen konnten nicht geladen werden');
    }
  });

  async function saveCopyDir(e: SubmitEvent) {
    e.preventDefault();
    copyError = '';
    busy = true;
    try {
      backup = await setBackupCopyDir(copyDir.trim() || null);
      toast(backup.copy_dir ? 'Zweiter Ort gespeichert' : 'Zweiter Ort entfernt');
    } catch (err) {
      copyError = errorText(err, 'Nicht gespeichert');
    } finally {
      busy = false;
    }
  }

  async function removeCopyDir() {
    copyDir = '';
    busy = true;
    try {
      backup = await setBackupCopyDir(null);
      toast('Zweiter Ort entfernt');
    } catch (err) {
      toastError(err, 'Nicht gespeichert');
    } finally {
      busy = false;
    }
  }

  async function backupNow() {
    busy = true;
    try {
      backup = await runBackup();
      toast(backup.copy && !backup.copy.ok ? 'Gesichert, Kopie fehlgeschlagen' : 'Gesichert');
    } catch (err) {
      toastError(err, 'Sichern fehlgeschlagen');
    } finally {
      busy = false;
    }
  }

  async function toggleAutostart(e: Event) {
    const enabled = (e.currentTarget as HTMLInputElement).checked;
    try {
      autostart = await setAutostart(enabled);
      toast(enabled ? 'Autostart an' : 'Autostart aus');
    } catch (err) {
      toastError(err, 'Autostart nicht geändert');
      autostart = autostart ? { ...autostart } : autostart;
    }
  }
</script>

<div class="page">
  <div class="page-head">
    <div>
      <h1>Einstellungen</h1>
      <p>Sicherung und Start des Servers auf diesem PC.</p>
    </div>
  </div>

  {#if loadError}
    <p class="notice" role="alert">{loadError}</p>
  {:else if !backup || !autostart}
    <p class="muted" aria-busy="true">Lädt …</p>
  {:else}
    <div class="sections">
      <section class="card" aria-labelledby="backup-h">
        <h2 id="backup-h">Sicherung</h2>
        <p>
          Jeden Tag ein Backup aus Datenbank und Notenseiten. {plural(backup.count, 'Backup', 'Backups')} in
          <code>{backup.dir}</code>, die letzten {backup.keep} bleiben.
        </p>
        <p class="muted">Letztes Backup: {when(backup.last)}{backup.last ? `, ${mb(backup.last_size)}` : ''}</p>

        {#if !backup.copy_dir}
          <p class="notice notice-warn">
            Nur auf diesem PC: Fällt die Festplatte aus, sind Noten und Backups weg. Einen zweiten Ort einstellen, z. B. einen USB-Stick
            oder ein Netzlaufwerk.
          </p>
        {:else if backup.copy && !backup.copy.ok}
          <p class="notice" role="alert">Kopie fehlgeschlagen: {backup.copy.error}. USB-Stick eingesteckt, Netzlaufwerk verbunden?</p>
        {:else}
          <p class="ok">
            Kopie nach <code>{backup.copy_dir}</code>{backup.copy ? `, zuletzt ${when(backup.copy.at)}` : ', ab dem nächsten Backup'}.
          </p>
        {/if}

        <form class="copy" onsubmit={saveCopyDir}>
          <div class="field">
            <label for="copy-dir">Zweiter Ort</label>
            <input
              id="copy-dir"
              type="text"
              bind:value={copyDir}
              placeholder="z. B. E:\Tutti-Backup"
              aria-invalid={copyError ? 'true' : undefined}
              aria-describedby={copyError ? 'copy-err' : 'copy-hint'}
              autocomplete="off"
              spellcheck="false"
            />
            {#if copyError}
              <p id="copy-err" class="err">{copyError}</p>
            {:else}
              <p id="copy-hint" class="muted hint">Vollständiger Pfad eines Ordners, den es schon gibt.</p>
            {/if}
          </div>
          <div class="row">
            <button class="btn" type="submit" disabled={busy}>Speichern</button>
            {#if backup.copy_dir}
              <button class="btn btn-ghost" type="button" onclick={removeCopyDir} disabled={busy}>Entfernen</button>
            {/if}
          </div>
        </form>

        <div class="row">
          <button class="btn btn-primary" type="button" onclick={backupNow} disabled={busy}>Jetzt sichern</button>
        </div>
        <p class="muted hint">
          Wiederherstellen: Server beenden, dann im Ordner von Tutti <code>tutti-server.exe restore backups\tutti-….zip</code> ausführen.
          Die bisherigen Daten bleiben daneben erhalten.
        </p>
      </section>

      <section class="card" aria-labelledby="auto-h">
        <h2 id="auto-h">Autostart</h2>
        {#if autostart.supported}
          <label class="check">
            <input type="checkbox" checked={autostart.enabled} onchange={toggleAutostart} />
            Nach der Windows-Anmeldung starten
          </label>
          <p class="muted hint">Tutti startet dann minimiert, sobald sich jemand an diesem PC anmeldet.</p>
        {:else}
          <p class="muted">Autostart gibt es nur für tutti-server.exe unter Windows.</p>
        {/if}
      </section>

      <p class="muted">Tutti-Server {version}</p>
    </div>
  {/if}
</div>

<style>
  .sections {
    display: flex;
    flex-direction: column;
    gap: var(--space-6);
    max-width: 820px;
  }
  section {
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
  }
  h2 {
    font-size: var(--fs-h2);
  }
  code {
    font-size: var(--fs-ui);
    overflow-wrap: anywhere;
  }
  .copy {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
  }
  .copy input {
    max-width: 480px;
  }
  .row {
    display: flex;
    gap: var(--space-2);
    flex-wrap: wrap;
  }
  .hint {
    font-size: var(--fs-sm);
  }
  .err {
    color: var(--danger);
    font-size: var(--fs-sm);
  }
  .ok {
    padding: var(--space-3) var(--space-4);
    border-radius: var(--radius);
    background: var(--success-bg);
    font-size: var(--fs-ui);
  }
  .check {
    display: flex;
    align-items: center;
    gap: var(--space-2);
    font-weight: 600;
    min-height: var(--control-h);
  }
  .check input {
    width: 20px;
    height: 20px;
  }
</style>
