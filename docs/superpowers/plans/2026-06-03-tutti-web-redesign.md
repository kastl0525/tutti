# Tutti Web Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the sidebar-based UI in `templates/index.html` with a warm, kachel-based design featuring a horizontal topbar.

**Architecture:** Single-file rewrite of `templates/index.html` — all JS logic preserved, only CSS variables, layout HTML, and render functions change. No new files, no build pipeline, Flask API untouched.

**Tech Stack:** Vanilla JS, Notyf, SortableJS, hotkeys-js (all existing CDN imports)

---

## File Map

| File | Change |
|---|---|
| `templates/index.html` | Full rewrite of CSS + HTML structure; targeted updates to `_doShowPage`, `loadBuecher`, `loadMaersche`, `loadDashboard` |
| `templates/index.html.bak` | Created in Task 1 as safety backup |

---

## Task 1: Backup + Serverstart

**Files:**
- Create: `templates/index.html.bak`

- [ ] **Schritt 1: Backup anlegen**

```powershell
Copy-Item "C:\tutti\templates\index.html" "C:\tutti\templates\index.html.bak"
```

- [ ] **Schritt 2: Server starten**

```cmd
python C:\tutti\server.py
```

Lass ihn in einem Terminal laufen. Öffne `http://localhost:5000` — das ist die Ausgangslage, Sidebar sichtbar.

- [ ] **Schritt 3: Commit Backup**

```bash
git add templates/index.html.bak
git commit -m "chore: backup index.html vor Redesign"
```

---

## Task 2: CSS-Variablen ersetzen

**Files:**
- Modify: `templates/index.html` — `:root` und `[data-dark]` Blöcke (ca. Zeile 9–25)

- [ ] **Schritt 1: `:root`-Block ersetzen**

Suche den Block der mit `:root{` beginnt (Zeile 9) und ersetze alles bis zur schließenden `}` durch:

```css
:root{
  --bg:#faf7f3;--bg2:#fff5eb;--bg3:#f5ede1;
  --text:#1c1007;--text2:#78523a;--text3:#b5866a;
  --border:#f0e6d6;--border2:#e5d0b8;
  --accent:#c2410c;--accent-text:#fff;
  --accent-lt:#fff7ed;
  --orange:#f97316;
  --success:#16a34a;--success-bg:#dcfce7;
  --warn:#854F0B;--warn-bg:#FAEEDA;
  --danger:#A32D2D;--danger-bg:#FCEBEB;
  --info:#185FA5;--info-bg:#E6F1FB;
  --radius:8px;--radius-lg:12px;
}
```

- [ ] **Schritt 2: `[data-dark]`-Block ersetzen**

```css
[data-dark]{
  --bg:#1a1209;--bg2:#231810;--bg3:#2a1e12;
  --text:#f5ede1;--text2:#c9a882;--text3:#8a6040;
  --border:rgba(255,200,150,0.1);--border2:rgba(255,200,150,0.2);
  --accent:#fb923c;--accent-text:#1a1209;
  --accent-lt:rgba(251,146,60,0.15);
}
```

- [ ] **Schritt 3: Browser reload** — `http://localhost:5000` — Farben sollten sich leicht ändern (noch Sidebar sichtbar, das ist OK).

---

## Task 3: Topbar-CSS ergänzen + Sidebar-CSS entfernen

**Files:**
- Modify: `templates/index.html` — CSS-Block

- [ ] **Schritt 1: Sidebar-CSS-Blöcke entfernen**

Entferne die CSS-Regeln für folgende Selektoren vollständig (suche und lösche):
- `.shell{...}`
- `.sidebar{...}`
- `.logo{...}` (nur den Sidebar-Logo-Block)
- `.logo-title{...}`
- `.logo-sub{...}`
- `.nav{...}`
- `.nav-item{...}`
- `.nav-item:hover{...}`
- `.nav-item.active{...}`
- `.nav-item svg{...}`
- `.sidebar-footer{...}`
- `.main{...}` (den Block mit `margin-left:220px`)

- [ ] **Schritt 2: Topbar-CSS einfügen** — direkt nach dem `body{...}` Block:

```css
/* ── Topbar ── */
.topbar-nav{height:52px;background:var(--bg);border-bottom:1.5px solid var(--border);display:flex;align-items:center;padding:0 20px;gap:0;position:sticky;top:0;z-index:10}
.tb-logo{display:flex;align-items:center;gap:8px;margin-right:28px;text-decoration:none}
.tb-logo-icon{width:28px;height:28px;border-radius:8px;background:linear-gradient(135deg,var(--orange),var(--accent));display:flex;align-items:center;justify-content:center;flex-shrink:0}
.tb-logo-icon svg{width:15px;height:15px;fill:#fff}
.tb-logo-text{font-size:16px;font-weight:800;color:var(--accent);letter-spacing:-.4px}
.tb-tab{padding:0 14px;height:52px;display:flex;align-items:center;font-size:13px;color:var(--text3);border-bottom:2.5px solid transparent;font-weight:500;cursor:pointer;white-space:nowrap;background:none;border-left:none;border-right:none;border-top:none;transition:color .15s}
.tb-tab:hover{color:var(--text2)}
.tb-tab.active{color:var(--accent);border-bottom-color:var(--accent);font-weight:700}
.tb-space{flex:1}
.tb-action{padding:7px 14px;background:var(--accent);color:var(--accent-text);border:none;border-radius:var(--radius);font-size:12px;font-weight:600;cursor:pointer;display:flex;align-items:center;gap:5px}
.tb-action:hover{opacity:.9}
.tb-ghost{padding:7px 14px;background:var(--accent-lt);color:var(--accent);border:1.5px solid #fed7aa;border-radius:var(--radius);font-size:12px;font-weight:600;cursor:pointer}
.main-content{padding:24px;max-width:1400px;margin:0 auto}

/* ── Kacheln ── */
.stat-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:28px}
.stat-card{background:var(--bg);border:1.5px solid var(--border);border-radius:var(--radius-lg);padding:14px 16px}
.stat-val{font-size:26px;font-weight:800;color:var(--text);line-height:1}
.stat-lbl{font-size:11px;color:var(--text3);margin-top:4px;text-transform:uppercase;letter-spacing:.5px}
.buch-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.buch-kachel{background:var(--bg);border:1.5px solid var(--border);border-radius:14px;overflow:hidden;cursor:pointer;transition:box-shadow .15s,transform .15s}
.buch-kachel:hover{box-shadow:0 6px 20px rgba(194,65,12,.12);transform:translateY(-2px)}
.buch-cover{height:90px;position:relative}
.buch-badge-sm{position:absolute;bottom:8px;left:8px;background:rgba(0,0,0,.35);backdrop-filter:blur(4px);color:#fff;font-size:9px;font-weight:600;padding:2px 7px;border-radius:20px}
.buch-body{padding:10px 12px 12px}
.buch-kachel-name{font-size:13px;font-weight:700;color:var(--text);margin-bottom:2px}
.buch-kachel-sub{font-size:11px;color:var(--text3);margin-bottom:8px}
.prog-wrap{height:4px;background:var(--border);border-radius:2px;overflow:hidden}
.prog-fill{height:100%;background:linear-gradient(90deg,var(--orange),var(--accent));border-radius:2px}
.prog-lbl{font-size:9px;color:var(--text3);margin-top:4px}
.buch-add{background:var(--bg);border:2px dashed var(--border2);border-radius:14px;min-height:152px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;cursor:pointer;color:var(--border2);transition:border-color .15s,color .15s}
.buch-add:hover{border-color:var(--accent);color:var(--accent)}

/* ── Märsche-Liste ── */
.march-row-new{background:var(--bg);border:1.5px solid var(--border);border-radius:10px;padding:10px 14px;display:flex;align-items:center;gap:12px;cursor:pointer;transition:border-color .15s,box-shadow .15s;margin-bottom:4px}
.march-row-new:hover{border-color:var(--accent);box-shadow:0 2px 8px rgba(194,65,12,.08)}
.march-row-new.incomplete{border-color:#fed7aa;background:#fffbf5}
.march-num-badge{width:26px;height:26px;border-radius:8px;background:var(--accent-lt);border:1.5px solid #fed7aa;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;color:var(--accent);flex-shrink:0}
.march-name-cell{flex:1;font-size:13px;font-weight:600;color:var(--text)}
.instr-dots{display:flex;gap:3px;align-items:center}
.idot{width:7px;height:7px;border-radius:50%}
.idot-ok{background:#16a34a}
.idot-miss{background:#fca5a5}
.idot-empty{background:var(--border2)}
.march-pct{font-size:11px;color:var(--text3);min-width:32px;text-align:right}
.march-pct.full{color:#16a34a;font-weight:700}
.march-pct.low{color:var(--accent);font-weight:700}
.march-hover-acts{display:flex;gap:4px;opacity:0;transition:opacity .15s}
.march-row-new:hover .march-hover-acts{opacity:1}
.missing-banner{background:var(--accent-lt);border:1.5px solid #fed7aa;border-radius:10px;padding:10px 14px;display:flex;align-items:center;gap:10px;font-size:12px;margin-bottom:16px}

/* ── Aktivitätsliste ── */
.activity-list{display:flex;flex-direction:column;gap:1px}
.act-row-new{background:var(--bg);border:1px solid var(--border);padding:10px 14px;display:flex;align-items:center;gap:12px;font-size:12px}
.act-row-new:first-child{border-radius:10px 10px 0 0}
.act-row-new:last-child{border-radius:0 0 10px 10px;border-bottom:1px solid var(--border)}
.act-dot-new{width:8px;height:8px;border-radius:50%;flex-shrink:0}

@media(max-width:800px){
  .buch-grid{grid-template-columns:1fr 1fr}
  .stat-grid{grid-template-columns:1fr 1fr}
}
```

- [ ] **Schritt 3: `.main` aus dem alten Block durch neues Layout ersetzen**

Suche `.main{flex:1;margin-left:220px;padding:24px}` und ersetze mit:

```css
.main{flex:1;padding:0}
```

- [ ] **Schritt 4: Browser reload** — Seite sollte geladen sein (noch Sidebar sichtbar, das ist OK).

---

## Task 4: HTML-Layout — Sidebar durch Topbar ersetzen

**Files:**
- Modify: `templates/index.html` — HTML body, ca. Zeile 295–330

- [ ] **Schritt 1: `<div class="shell">` und `<aside>` entfernen**

Suche und entferne:
```html
<div class="shell">

<aside class="sidebar" role="complementary" aria-label="Navigation">
  ...gesamter Aside-Block bis </aside>...
</aside>
```

- [ ] **Schritt 2: `<main class="main">` ersetzen**

Ersetze `<main class="main" id="main-content" role="main" aria-label="Hauptinhalt">` durch:

```html
<nav class="topbar-nav" role="navigation" aria-label="Hauptnavigation">
  <a class="tb-logo" href="#" onclick="showPage('buecher',this);return false" aria-label="Tutti Notenserver — Startseite">
    <div class="tb-logo-icon" aria-hidden="true">
      <svg viewBox="0 0 15 15"><path d="M2 4h11v2H9.5v6h-4V6H2z"/></svg>
    </div>
    <span class="tb-logo-text">tutti</span>
  </a>
  <button class="tb-tab active" data-page="buecher" onclick="showPage('buecher',this)" aria-label="Marschbücher verwalten">Marschbücher</button>
  <button class="tb-tab" data-page="upload" onclick="showPage('upload',this)" aria-label="Noten hochladen">Noten hochladen</button>
  <button class="tb-tab" data-page="editor" onclick="showPage('editor',this)" aria-label="Bildeditor öffnen">Bildeditor</button>
  <button class="tb-tab" data-page="geraete" onclick="showPage('geraete',this)" aria-label="Verbundene Geräte anzeigen">Geräte</button>
  <div class="tb-space"></div>
  <button class="tb-ghost" onclick="toggleDark()" id="darkmode-btn" aria-label="Dark Mode umschalten" aria-pressed="false">
    <span id="darkmode-label">Dark Mode</span>
  </button>
</nav>
<main id="main-content" role="main" aria-label="Hauptinhalt">
```

- [ ] **Schritt 3: Schließende `</div>` der `.shell` entfernen**

Am Ende des `<body>` (vor `</body>`) gibt es ein `</div>` das die `.shell` schließt — entfernen.

- [ ] **Schritt 4: Browser reload** — Topbar sollte oben erscheinen, Sidebar weg.

---

## Task 5: `_doShowPage()` für Topbar anpassen

**Files:**
- Modify: `templates/index.html` — Funktion `_doShowPage` (ca. Zeile 643)

- [ ] **Schritt 1: Funktion ersetzen**

Suche:
```javascript
function _doShowPage(id,btn){
  document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(b=>{b.classList.remove('active');b.removeAttribute('aria-current');});
  document.getElementById('page-'+id).classList.add('active');
  if(btn){btn.classList.add('active');btn.setAttribute('aria-current','page');}
  const titles={dashboard:'Dashboard',buecher:'Marschbücher',upload:'Noten hochladen',geraete:'Geräte',editor:'Bildeditor'};
  document.title=(titles[id]||id)+' — Tutti Notenserver';
  if(id==='dashboard')loadDashboard();
  if(id==='buecher')loadBuecher();
  if(id==='upload'){loadUploadBuecher();}
  if(id==='geraete')loadGeraetePage();
}
```

Ersetze durch:
```javascript
function _doShowPage(id,btn){
  document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));
  document.querySelectorAll('.tb-tab').forEach(b=>{b.classList.remove('active');b.removeAttribute('aria-current');});
  const page=document.getElementById('page-'+id);
  if(page)page.classList.add('active');
  /* btn ist entweder das geklickte .tb-tab oder null (programmatisch) */
  const activeTab=btn&&btn.classList&&btn.classList.contains('tb-tab')
    ? btn
    : document.querySelector(`.tb-tab[data-page="${id}"]`);
  if(activeTab){activeTab.classList.add('active');activeTab.setAttribute('aria-current','page');}
  const titles={buecher:'Marschbücher',upload:'Noten hochladen',geraete:'Geräte',editor:'Bildeditor'};
  document.title=(titles[id]||id)+' — Tutti Notenserver';
  if(id==='buecher')loadBuecher();
  if(id==='upload')loadUploadBuecher();
  if(id==='geraete')loadGeraetePage();
}
```

- [ ] **Schritt 2: `showPage`-Aufrufe mit `.nav-item` Index reparieren**

Suche alle Stellen mit `document.querySelectorAll('.nav-item')[N]` und ersetze:
- `document.querySelectorAll('.nav-item')[1]` → `document.querySelector('.tb-tab[data-page="buecher"]')`
- `document.querySelectorAll('.nav-item')[2]` → `document.querySelector('.tb-tab[data-page="upload"]')`
- `document.querySelectorAll('.nav-item')[3]` → `document.querySelector('.tb-tab[data-page="geraete"]')`

- [ ] **Schritt 3: Browser reload** — Tab-Wechsel sollte funktionieren.

---

## Task 6: Dashboard-Seite entfernen + in Marschbücher integrieren

**Files:**
- Modify: `templates/index.html` — HTML `page-dashboard`, `page-buecher`; JS `loadBuecher()`

- [ ] **Schritt 1: Dashboard-Page-HTML entfernen**

Lösche den kompletten Block:
```html
<!-- DASHBOARD -->
<div class="page active" id="page-dashboard">
  ...alles bis...
</div>
```

- [ ] **Schritt 2: `page-buecher` als erste aktive Seite setzen**

Ändere `<div class="page" id="page-buecher">` zu `<div class="page active" id="page-buecher">`.

- [ ] **Schritt 3: Stats-IDs in `page-buecher` einfügen**

Ersetze den bestehenden `page-buecher`-HTML durch:

```html
<!-- MARSCHBÜCHER -->
<div class="page active" id="page-buecher">
  <div class="main-content">
    <div id="status-buecher" class="status-msg" role="alert" aria-live="assertive"></div>

    <!-- Stats -->
    <div class="stat-grid">
      <div class="stat-card"><div class="stat-val" id="m-buecher">–</div><div class="stat-lbl">Marschbücher</div></div>
      <div class="stat-card"><div class="stat-val" id="m-maersche">–</div><div class="stat-lbl">Märsche</div></div>
      <div class="stat-card"><div class="stat-val" id="m-stimmen">–</div><div class="stat-lbl">Stimmen</div></div>
      <div class="stat-card"><div class="stat-val" id="m-geraete">–</div><div class="stat-lbl">Geräte online</div></div>
    </div>

    <!-- Bücher-Kacheln -->
    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:14px">
      <span class="section-title" style="margin:0">Marschbücher</span>
      <div style="display:flex;gap:8px">
        <input type="text" id="new-buch-name" placeholder="Neues Marschbuch..." style="width:220px" aria-label="Name des neuen Marschbuchs">
        <button class="tb-action" onclick="createBuch()">+ Anlegen</button>
      </div>
    </div>
    <div id="buecher-list"></div>

    <!-- Marsch-Detail (inline, wird eingeblendet) -->
    <div id="marsch-detail" style="display:none;margin-top:28px">
      <nav id="breadcrumb" class="breadcrumb" style="display:none" aria-label="Navigationspfad"></nav>
      <div id="status-maersche" class="status-msg" role="status" aria-live="polite"></div>
      <div id="buch-detail-header"></div>
      <div id="missing-banner-wrap"></div>
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px">
        <span class="section-title" style="margin:0">Märsche</span>
        <div style="display:flex;gap:8px">
          <button class="tb-ghost" onclick="autoNummerieren(curBuch)">Auto-nummerieren</button>
          <input type="text" id="new-marsch-name" placeholder="Neuer Marsch..." style="width:180px" aria-label="Name des neuen Marsches">
          <button class="tb-action" onclick="createMarsch()">+ Anlegen</button>
          <button class="btn btn-sm" onclick="closeDetail()">Schliessen</button>
        </div>
      </div>
      <div id="maersche-list"></div>

      <!-- Stimmen-Detail -->
      <div id="stimmen-detail" style="display:none;margin-top:20px">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px">
          <h2 id="detail-marsch-title" style="font-size:16px;font-weight:700;color:var(--text)"></h2>
          <button class="btn btn-sm" onclick="closeStimmenDetail()">Schliessen</button>
        </div>
        <div id="status-stimmen" class="status-msg" role="status" aria-live="polite"></div>
        <div class="card"><div id="stimmen-list"></div></div>
      </div>
    </div>

    <!-- Letzte Aktivität -->
    <div id="activity-section" style="margin-top:28px;display:none">
      <div class="section-title">Letzte Aktivität</div>
      <div id="activity-list" class="activity-list"></div>
    </div>
  </div>
</div>
```

- [ ] **Schritt 4: `loadDashboard()` in `loadBuecher()` aufrufen**

Suche die Funktion `loadBuecher()` und füge als erste Zeile ein:

```javascript
async function loadBuecher(){
  loadBuecherStats(); // neu
  // ...rest bleibt
```

Füge diese neue Funktion direkt vor `loadBuecher` ein:
```javascript
async function loadBuecherStats(){
  const [rb,rg]=await Promise.all([fetch('/api/buecher'),fetch('/api/geraete')]);
  const bdata=await rb.json(); const gdata=await rg.json();
  const el_b=document.getElementById('m-buecher');
  const el_g=document.getElementById('m-geraete');
  if(el_b)el_b.textContent=bdata.buecher.length;
  if(el_g)el_g.textContent=gdata.geraete.length;
  /* Märsche + Stimmen zählen */
  let tm=0,ts=0;
  const overviews=await Promise.all(
    bdata.buecher.map(b=>fetch('/api/overview/'+encodeURIComponent(b)).then(r=>r.json()))
  );
  overviews.forEach(od=>{
    tm+=od.marsche.length;
    od.marsche.forEach(m=>ts+=m.datei_count);
  });
  const el_m=document.getElementById('m-maersche');
  const el_s=document.getElementById('m-stimmen');
  if(el_m)el_m.textContent=tm;
  if(el_s)el_s.textContent=ts;
}
```

- [ ] **Schritt 5: Browser reload** — Marschbücher-Tab sollte Stats zeigen.

---

## Task 7: `loadBuecher()` — Tabelle durch Kacheln ersetzen

**Files:**
- Modify: `templates/index.html` — Funktion `loadBuecher()` (ca. Zeile 793)

Die Farbpalette für Cover-Gradienten wird per Index gewählt, kein DB-Eintrag nötig.

- [ ] **Schritt 1: Funktion komplett ersetzen**

Suche den Block `async function loadBuecher(){...}` und ersetze ihn durch:

```javascript
const BUCH_GRADIENTS=[
  'linear-gradient(140deg,#fde68a 0%,#f97316 60%,#c2410c 100%)',
  'linear-gradient(140deg,#bbf7d0 0%,#4ade80 60%,#16a34a 100%)',
  'linear-gradient(140deg,#bfdbfe 0%,#60a5fa 60%,#2563eb 100%)',
  'linear-gradient(140deg,#e9d5ff 0%,#c084fc 60%,#9333ea 100%)',
  'linear-gradient(140deg,#fecdd3 0%,#fb7185 60%,#e11d48 100%)',
  'linear-gradient(140deg,#fed7aa 0%,#fb923c 60%,#ea580c 100%)',
  'linear-gradient(140deg,#cffafe 0%,#22d3ee 60%,#0891b2 100%)',
];

async function loadBuecher(){
  loadBuecherStats();
  const data=await(await fetch('/api/buecher')).json();
  const container=document.getElementById('buecher-list');
  if(!data.buecher.length){
    container.innerHTML='<div class="empty-state"><div class="empty-state-icon" aria-hidden="true">📚</div><div class="empty-state-title">Noch keine Marschbücher</div><div class="empty-state-desc">Lege dein erstes Marschbuch oben an.</div></div>';
    return;
  }
  /* Overviews parallel laden */
  const overviews=await Promise.all(
    data.buecher.map(b=>fetch('/api/overview/'+encodeURIComponent(b)).then(r=>r.json()).then(d=>({b,d})))
  );
  let html='<div class="buch-grid">';
  overviews.forEach(({b,d:od},i)=>{
    const total=od.marsche.length;
    const complete=od.marsche.filter(m=>m.datei_count>0).length;
    const pct=total>0?Math.round(complete/total*100):0;
    const grad=BUCH_GRADIENTS[i%BUCH_GRADIENTS.length];
    const esc=b.replace(/'/g,"\\'");
    html+=`<div class="buch-kachel" onclick="openBuch('${esc}')" role="button" tabindex="0"
      aria-label="${b.replace(/_/g,' ')} öffnen"
      onkeydown="if(event.key==='Enter'||event.key===' ')openBuch('${esc}')">
      <div class="buch-cover" style="background:${grad}">
        <span class="buch-badge-sm">${total} Märsche</span>
      </div>
      <div class="buch-body">
        <div class="buch-kachel-name">${b.replace(/_/g,' ')}</div>
        <div class="buch-kachel-sub">${pct===100?'Vollständig ✓':pct+'% vollständig'}</div>
        <div class="prog-wrap"><div class="prog-fill" style="width:${pct}%;${pct===100?'background:linear-gradient(90deg,#4ade80,#16a34a)':''}"></div></div>
      </div>
    </div>`;
  });
  html+=`<div class="buch-add" onclick="document.getElementById('new-buch-name').focus()" role="button" tabindex="0" aria-label="Neues Marschbuch anlegen">
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 8v8M8 12h8"/></svg>
    <span style="font-size:12px;font-weight:600">Buch hinzufügen</span>
  </div>`;
  html+='</div>';
  container.innerHTML=html;
}
```

- [ ] **Schritt 2: Browser reload** — Marschbücher sollten als bunte Kacheln erscheinen.

- [ ] **Schritt 3: Commit**

```bash
git add templates/index.html
git commit -m "feat: Kachel-Übersicht für Marschbücher, Stats-Zeile, Topbar"
```

---

## Task 8: `openBuch()` — Buch-Detail-Header ergänzen

**Files:**
- Modify: `templates/index.html` — Funktion `openBuch()` (ca. Zeile 850)

- [ ] **Schritt 1: Buch-Header HTML bauen**

Suche `function openBuch(buch){` und ergänze nach `document.getElementById('marsch-detail').style.display='block';`:

```javascript
/* Buch-Header rendern */
const ov=await(await fetch('/api/overview/'+encodeURIComponent(buch))).json();
const total=ov.marsche.length;
const complete=ov.marsche.filter(m=>m.datei_count>0).length;
const pct=total>0?Math.round(complete/total*100):0;
const buchIdx=[...document.querySelectorAll('.buch-kachel')].findIndex(el=>el.getAttribute('aria-label').startsWith(buch.replace(/_/g,' ')));
const grad=BUCH_GRADIENTS[(buchIdx>=0?buchIdx:0)%BUCH_GRADIENTS.length];
document.getElementById('buch-detail-header').innerHTML=`
  <div style="background:var(--bg);border:1.5px solid var(--border);border-radius:14px;padding:16px 20px;display:flex;align-items:center;gap:18px;margin-bottom:16px">
    <div style="width:60px;height:60px;border-radius:10px;background:${grad};flex-shrink:0"></div>
    <div style="flex:1">
      <div style="font-size:18px;font-weight:800;color:var(--text);margin-bottom:2px">${buch.replace(/_/g,' ')}</div>
      <div style="font-size:12px;color:var(--text3)">${total} Märsche · erstellt in DB</div>
      <div style="display:flex;align-items:center;gap:8px;margin-top:6px">
        <div style="flex:1;max-width:200px;height:5px;background:var(--border);border-radius:3px;overflow:hidden">
          <div style="height:100%;width:${pct}%;background:${pct===100?'linear-gradient(90deg,#4ade80,#16a34a)':'linear-gradient(90deg,var(--orange),var(--accent))'};border-radius:3px"></div>
        </div>
        <span style="font-size:11px;color:var(--text2);font-weight:600">${complete} / ${total} vollständig</span>
      </div>
    </div>
  </div>`;
/* Missing Banner */
const missing=total-complete;
const mb=document.getElementById('missing-banner-wrap');
if(mb) mb.innerHTML=missing>0
  ? `<div class="missing-banner">⚠️ <div style="flex:1;color:var(--text2)"><strong style="color:var(--accent)">${missing} ${missing===1?'Marsch hat':'Märsche haben'}</strong> fehlende Stimmen.</div></div>`
  : '';
```

Damit `openBuch` async ist, ändere die Funktionssignatur:
```javascript
async function openBuch(buch){
```

- [ ] **Schritt 2: Browser reload** — Buch-Header mit Thumbnail + Fortschritt sollte erscheinen.

---

## Task 9: `loadMaersche()` — Tabelle durch Dot-Liste ersetzen

**Files:**
- Modify: `templates/index.html` — Funktion `loadMaersche()` (ca. Zeile 861)

Vollständigkeitswert je Marsch: `datei_count > 0` = vorhanden. Dots zeigen bis zu 8 Instrumente.

- [ ] **Schritt 1: Funktion ersetzen**

```javascript
async function loadMaersche(buch){
  const [data,od]=await Promise.all([
    fetch('/api/marsche/'+encodeURIComponent(buch)).then(r=>r.json()),
    fetch('/api/overview/'+encodeURIComponent(buch)).then(r=>r.json())
  ]);
  const container=document.getElementById('maersche-list');
  if(!data.marsche.length){container.innerHTML='<p style="color:var(--text3)">Keine Märsche.</p>';return;}
  const anzeigenummern=data.anzeigenummern||{};
  /* Alle bekannten Instrumente sammeln (aus Overview) */
  const allInstrs=[...new Set(od.marsche.flatMap(m=>m.instrumente||[]))].slice(0,10);
  let html='<div id="maersche-tbody">';
  for(const m of data.marsche){
    const md=od.marsche.find(x=>x.marsch===m)||{instrumente:[],datei_count:0};
    const vorhanden=md.instrumente||[];
    const pct=allInstrs.length>0?Math.round(vorhanden.length/allInstrs.length*100):0;
    const pctClass=pct===100?'full':pct<50?'low':'';
    const isLow=pct<50&&allInstrs.length>0;
    const esc=m.replace(/'/g,"\\'");const besc=buch.replace(/'/g,"\\'");
    const nr=(anzeigenummern[m]||'').replace(/"/g,'&quot;');
    /* Dots: max 8 Instrumente anzeigen */
    const dots=allInstrs.slice(0,8).map(i=>{
      const has=vorhanden.includes(i);
      return `<div class="idot ${has?'idot-ok':'idot-miss'}" title="${i.replace(/_/g,' ')}"></div>`;
    }).join('');
    html+=`<div class="march-row-new ${isLow?'incomplete':''}" data-marsch="${m}">
      <span style="color:var(--text3);cursor:grab;font-size:16px;padding:0 2px" title="Ziehen zum Sortieren" aria-hidden="true">⠿</span>
      <div class="march-num-badge">${nr||'–'}</div>
      <input type="text" value="${nr}" placeholder="Nr."
        style="width:50px;font-size:11px;padding:2px 5px;display:none"
        onchange="saveAnzeigenummer('${besc}','${esc}',this.value)"
        aria-label="Anzeigenummer für ${m.replace(/_/g,' ')}">
      <div class="march-name-cell">${m.replace(/_/g,' ')}</div>
      <div class="instr-dots" title="${vorhanden.length} von ${allInstrs.length} Instrumenten">${dots}</div>
      <div class="march-pct ${pctClass}">${allInstrs.length>0?pct+'%':md.datei_count+' Dateien'}</div>
      <div class="march-hover-acts">
        <button class="btn btn-sm" onclick="openStimmenDetail('${besc}','${esc}');event.stopPropagation()">Noten</button>
        <button class="btn btn-sm btn-danger" onclick="deleteMarsch('${besc}','${esc}');event.stopPropagation()">Löschen</button>
      </div>
    </div>`;
  }
  html+='</div>';
  container.innerHTML=html;
  /* Anzeigenummer-Badge → Klick öffnet Input */
  container.querySelectorAll('.march-num-badge').forEach((badge,i)=>{
    const row=badge.closest('.march-row-new');
    const input=row.querySelector('input[type=text]');
    badge.style.cursor='pointer';
    badge.title='Klicken zum Bearbeiten';
    badge.onclick=e=>{
      e.stopPropagation();
      badge.style.display='none';
      input.style.display='';
      input.focus();
      input.onblur=()=>{badge.textContent=input.value||'–';badge.style.display='';input.style.display='none';};
    };
  });
  /* Drag & Drop */
  const tbody=document.getElementById('maersche-tbody');
  if(tbody) new Sortable(tbody,{
    animation:150,
    ghostClass:'sortable-ghost',
    handle:'[title="Ziehen zum Sortieren"]',
    onEnd:()=>{
      if(curBuch){saveMaerscheOrder(curBuch).then(()=>showAutosaveIndicator());}
    }
  });
}
```

- [ ] **Schritt 2: `saveMaerscheOrder()` auf neue Klasse anpassen**

In `saveMaerscheOrder()` ändere den Selector:
```javascript
// alt:
const tbody=document.getElementById('maersche-tbody');
const reihenfolge=[...tbody.querySelectorAll('tr')].map(r=>r.dataset.marsch);
// neu:
const tbody=document.getElementById('maersche-tbody');
const reihenfolge=[...tbody.querySelectorAll('[data-marsch]')].map(r=>r.dataset.marsch);
```

- [ ] **Schritt 3: `filterMaersche()` anpassen**

```javascript
function filterMaersche(q){
  const rows=document.querySelectorAll('#maersche-tbody [data-marsch]');
  const ql=q.toLowerCase().trim();
  rows.forEach(r=>{
    const name=r.querySelector('.march-name-cell');
    const visible=!ql||!name||(name.textContent.toLowerCase().includes(ql));
    r.style.display=visible?'':'none';
  });
}
```

- [ ] **Schritt 4: Browser reload + Test** — Marsch-Liste mit Dots; Drag & Drop; Anzeigenummer per Klick editierbar.

- [ ] **Schritt 5: Commit**

```bash
git add templates/index.html
git commit -m "feat: Märsche-Liste mit Instrument-Dots, Dot-Vollständigkeit, Drag-Handle"
```

---

## Task 10: Upload-Tab + Geräte-Tab — Wrapper und Padding

**Files:**
- Modify: `templates/index.html` — HTML der `page-upload` und `page-geraete`

- [ ] **Schritt 1: `page-upload` in `.main-content` einwickeln**

Suche `<div class="page" id="page-upload"` und ergänze direkt nach dem öffnenden Tag:
```html
<div class="main-content">
```
und füge `</div>` direkt vor `</div><!-- /page-upload -->` ein.

Außerdem: Den bestehenden `.topbar`-Unterblock (mit `<h1>Noten hochladen</h1>`) entfernen — der Tab-Header ist jetzt die Topbar-Nav.

- [ ] **Schritt 2: `page-geraete` gleich behandeln**

Selbes Muster: `.main-content`-Wrapper einfügen, lokalen `.topbar`-Unterblock entfernen.

- [ ] **Schritt 3: `page-editor` gleich behandeln**

Selbes Muster für den Editor-Tab.

- [ ] **Schritt 4: Browser reload** — alle Tabs korrekt eingerückt.

---

## Task 11: Dark Mode — warme Dunkelvariablen anpassen

**Files:**
- Modify: `templates/index.html` — `[data-dark]` CSS-Block (bereits in Task 2 gesetzt)

- [ ] **Schritt 1: Dark-Mode-Toggle testen**

Dark Mode Button klicken → Hintergrund sollte auf `#1a1209` (tiefes Dunkelbraun) wechseln, Akzentfarbe auf `#fb923c` (warmes Orange).

- [ ] **Schritt 2: Kontrast prüfen**

`--text3:#8a6040` auf `--bg:#1a1209` → mind. 4.5:1 Kontrast. Falls der Browser-DevTools Kontrast-Checker Probleme zeigt: `--text3` auf `#a07850` anheben.

---

## Task 12: WCAG-Checks + Aufräumen

**Files:**
- Modify: `templates/index.html`

- [ ] **Schritt 1: Skip-Link prüfen**

`<a href="#main-content" class="skip-link">Zum Inhalt springen</a>` muss als erstes Element im `<body>` stehen — sicherstellen.

- [ ] **Schritt 2: `focus-visible`-Outline prüfen**

Tabs per Tastatur durchklicken (Tab-Taste) — aktiver Button muss blau umrandet sein (`outline:3px solid #1a6bd4`).

- [ ] **Schritt 3: `aria-current` prüfen**

Öffne DevTools → im aktiven `.tb-tab` muss `aria-current="page"` gesetzt sein.

- [ ] **Schritt 4: Backup-Datei entfernen** (optional, erst nach vollständigem Test)

```bash
git rm templates/index.html.bak
git commit -m "chore: Backup nach erfolgreichem Redesign entfernen"
```

- [ ] **Schritt 5: Final-Commit**

```bash
git add templates/index.html
git commit -m "feat: Tutti Web Redesign — warm, Topbar, Kachel-Übersicht, Instrument-Dots"
```

---

## Selbst-Review Checkliste

- [x] **Spec Coverage:** Topbar ✓, Warm-Palette ✓, Stats ✓, Buch-Kacheln ✓, Fortschrittsbalken ✓, Instrument-Dots ✓, Drag&Drop ✓, Anzeigenummer ✓, Upload/Geräte/Editor gestylt ✓, Dark Mode ✓, WCAG ✓
- [x] **Keine Placeholders:** Alle Schritte haben konkreten Code
- [x] **Typ-Konsistenz:** `BUCH_GRADIENTS` definiert in Task 7, verwendet in Task 8 — OK. `loadBuecherStats()` definiert in Task 6 — OK. `maersche-tbody` in Task 9 + `saveMaerscheOrder` in Task 9 — OK.
- [x] **`loadDashboard()`-Referenzen:** `loadDashboard` wird in `_doShowPage` nicht mehr aufgerufen (Task 5). Verbleibende Referenzen (`dbSync` ruft `loadDashboard`) — `loadDashboard` durch `loadBuecher` ersetzen in `dbSync`:
  ```javascript
  async function dbSync(){
    const d=await(await fetch('/api/db_sync')).json();
    showStatus('status-buecher',d.message,'ok');
    loadBuecher();
  }
  ```
