// Snipload – Memes: fertige Meme-Vorlagen fuer Shorts (z. B. alle Clown-Jumpscares von @itsevantan).
// Ein Klick macht das fertige Video ohne Text: Facecam-Reaktion oben, Meme unten, ab dem Jumpscare sein Schrei aus dem
// Original-Clip. Mehrere ausgewaehlt: hintereinander in einem Video. Ansehen, nur laden und Facecam finden geht weiter.
import { S, api, on, runTask, t, h, icon, img, clear, go, definePage, toast, modal, menu, Btn, Seg, busy, Empty, compact, clock, fire } from './core.js';
import { openVideo } from './editor.js';

const V = {
  cols: [], coll: null, tab: 'all', sort: 'views', loaded: false, req: 0, thumbs: new Map(), tried: new Set(), queue: [], active: 0, watching: new Set(),
  sel: [],            // fuer ein Video mit mehreren Memes ausgewaehlt (in dieser Reihenfolge)
  reacts: null,       // {found, reactions: [{id, name, lead}], pick}
  render: null,       // laufendes fertiges Video: {ids, progress, label, handle}
  editors: null,      // gefundene Schnittprogramme (After Effects, Premiere)
};
let root, seen = null;

export function initMemes() {
  root = document.getElementById('page-memes');
  definePage('memes', { show: () => load() });
  // Laufende Downloads verfolgen: ist einer fertig, die Liste neu holen (dann steht die Datei dabei)
  on('jobs-changed', j => {
    if (!j || !V.watching.has(j.id) || j.status === 'running' || j.status === 'waiting') return;
    V.watching.delete(j.id);
    load(true);
  });
}

async function load(quiet) {
  const req = ++V.req;
  if (!quiet && !V.loaded) clear(root, h('div.wide', head(), skeleton()));
  let res;
  try { res = await api('memes'); } catch (e) {
    if (req !== V.req || quiet) return;
    clear(root, h('div.wide', head(), Empty(t('The memes couldn’t be loaded'), e.message,
      Btn(t('Try again'), { icon: 'refresh-cw', onclick: () => load() }))));
    return;
  }
  if (req !== V.req) return;
  V.cols = res.collections || [];
  V.loaded = true;
  if (!quiet || !V.reacts) loadReactions();
  if (V.editors == null) api('editors').then(r => { V.editors = r.editors || []; }).catch(() => { V.editors = []; });
  if (!V.cols.some(c => c.id === V.coll)) V.coll = V.cols[0] ? V.cols[0].id : null;
  for (const c of V.cols) {
    for (const it of c.items) {
      if (it.thumb) V.thumbs.set(it.id, it.thumb);
      else if (it.files && it.files.video) V.tried.delete(it.id);   // jetzt geht das Bild aus der geladenen Datei
      for (const jid of Object.values(it.jobs || {})) V.watching.add(jid);
    }
  }
  if (S.page === 'memes') paint();
}

async function loadReactions() {
  try { V.reacts = await api('jumpscare_reactions'); } catch (e) { V.reacts = { found: false, reactions: [], pick: null }; }
  if (S.page === 'memes' && V.loaded) paint();
}

function head() {
  return h('div.page-head',
    h('div.grow', h('h1.page-title', t('Memes')),
      h('div.page-sub', t('Ready-made memes for your shorts. Watch them, download one with a click and find the matching facecam right away.'))),
    Btn(t('Refresh'), { kind: 'ghost', icon: 'refresh-cw', onclick: e => busy(e.currentTarget, () => load()) }));
}

function skeleton() {
  return h('div.sg-grid', Array.from({ length: 10 }, () => h('div.sg-card', h('div.thumb.sg-thumb.skel'), h('div.skel.skel-line'), h('div.skel.skel-line.short'))));
}

const coll = () => V.cols.find(c => c.id === V.coll) || null;
const hasFile = it => Object.keys(it.files || {}).length > 0;
const busyKinds = it => Object.keys(it.jobs || {});
const secs = s => (Math.round((s || 0) * 10) / 10).toLocaleString(S.lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + ' s';
const label = (it, c) => it.text || `${c.prefix} ${String(it.rank || 0).padStart(2, '0')}`;

function day(iso) {
  if (!iso) return '';
  const d = new Date(iso + 'T12:00:00');
  if (isNaN(d)) return iso;
  try { return new Intl.DateTimeFormat(S.lang, { day: 'numeric', month: 'short', year: 'numeric' }).format(d); }
  catch (_) { return iso; }
}

function paint() {
  if (!root) return;
  const c = coll();
  if (!c) { clear(root, h('div.wide', head(), Empty(t('No memes yet'), null))); return; }
  const groups = {
    all: c.items.filter(it => !it.state),
    downloaded: c.items.filter(it => !it.state && hasFile(it)),      // geladen, aber noch nicht benutzt
    used: c.items.filter(it => it.state === 'used'),
    hidden: c.items.filter(it => it.state === 'dismissed'),
  };
  if (!groups[V.tab] || (V.tab !== 'all' && !groups[V.tab].length)) V.tab = 'all';
  const tabs = h('div.tabs',
    tab('all', t('All'), groups.all.length),
    groups.downloaded.length ? tab('downloaded', t('Downloaded'), groups.downloaded.length) : null,
    groups.used.length ? tab('used', t('Used'), groups.used.length) : null,
    groups.hidden.length ? tab('hidden', t('Hidden'), groups.hidden.length) : null);
  const list = groups[V.tab].slice().sort(V.sort === 'date'
    ? (a, b) => (b.date || '').localeCompare(a.date || '') || (b.views || 0) - (a.views || 0)
    : (a, b) => (b.views || 0) - (a.views || 0));
  const colls = V.cols.length > 1 ? Seg(V.cols.map(x => [x.id, x.title]), V.coll, v => { V.coll = v; V.tab = 'all'; paint(); }) : null;
  const bar = h('div.mm-bar',
    colls || h('div.mm-coll', h('b', c.title), c.creator ? h('span', c.creator) : null),
    h('div.grow'),
    aeButton(),
    c.kind === 'fake' ? null : reactButton(),
    Seg([['views', t('Most popular')], ['date', t('Newest')]], V.sort, v => { V.sort = v; paint(); }));
  const dest = c.download_folder ? h('div.sg-dest', icon('folder'), h('span', t('Memes are saved to {folder}', { folder: c.download_folder })),
    c.download_folder_exists ? h('a', { onclick: () => api('open_file', { path: c.download_folder }).catch(e => toast(e.message, 'error')) }, t('Open the folder')) : null) : null;
  const content = list.length ? h('div.sg-grid', list.map(it => card(it, c))) : Empty(t('Nothing here yet'), null);
  clear(root, h('div.wide' + (V.sel.length ? '.mm-has-sel' : ''), head(), bar, dest, tabs, content, selBar()));
  watchThumbs();
}

function tab(key, text, n) {
  return h('button', { type: 'button', class: key === V.tab ? 'on' : '', onclick: () => { V.tab = key; paint(); } },
    text, n ? h('span.sg-n', String(n)) : null);
}

function card(it, c) {
  const th = h('button.thumb.sg-thumb', { type: 'button', onclick: () => watch(it, c), 'aria-label': t('Watch'), data: { meme: it.id } });
  const src = V.thumbs.get(it.id);
  th.append(src ? img(src) : h('span.mm-ph', icon('ghost')), h('span.sg-play', icon('play')));
  if (it.duration) th.append(h('span.tag.br', clock(it.duration)));
  const fake = c.kind === 'fake';
  if (fake && it.art === 'traurig') th.append(h('span.tag.tl.mm-at', icon('heart-crack'), t('Sad – he only watches')));
  else if (it.at != null) th.append(fake ? h('span.tag.tl.mm-at', icon('sparkles'), t('Highlight at {time}', { time: secs(it.at) }))
    : h('span.tag.tl.mm-at', icon('zap'), t('Jumpscare at {time}', { time: secs(it.at) })));
  if (it.eigen) th.append(h('span.tag.bl.mm-own', icon('wand-sparkles'), t('Own clown')));
  if (it.ohne_titel) th.append(h('span.tag.mm-notitle', { title: t('After Effects: no title, only your watermark') }, icon('type'), t('Only watermark')));
  const pos = V.sel.indexOf(it.id);
  if (pos >= 0) th.append(h('span.mm-pos', String(pos + 1)));
  const loading = busyKinds(it).length > 0;
  const mine = V.render && V.render.ids.length === 1 && V.render.ids[0] === it.id;
  const stateLine = mine ? progressBox()
    : loading ? h('div.sg-state.mm-busy', icon('download'), t('Downloading …'))
      : it.state === 'used' ? h('div.sg-state.ok', icon('circle-check'), t('Used'))
        : it.state === 'dismissed' ? h('div.sg-state', icon('x'), t('Hidden'))
          : hasFile(it) ? h('div.sg-state.ok', icon('circle-check'), t('Downloaded')) : null;
  const more = Btn('', { sm: true, kind: 'ghost', icon: 'ellipsis', tip: t('More'), onclick: e => moreMenu(it, c, e.currentTarget) });
  const acts = [
    Btn(t('Make the video'), { sm: true, kind: 'primary', icon: 'clapperboard', disabled: !!V.render, tip: t('Facecam on top, the meme below, his scream from the original clip – without text'), onclick: () => makeVideo([it.id]) }),
    Btn('', { sm: true, kind: 'ghost', icon: pos >= 0 ? 'check' : 'list-plus', class: pos >= 0 ? 'mm-picked' : '', tip: pos >= 0 ? t('Remove from the selection') : t('Add to one video with several memes'), onclick: () => toggleSel(it) }),
    more,
  ];
  return h('article.sg-card' + (it.state ? '.gone' : '') + (pos >= 0 ? '.mm-in' : ''), { data: { id: it.id } },
    th,
    h('div.sg-title', label(it, c)),
    h('div.vcard-meta', [it.views ? h('span', t('{n} views', { n: compact(it.views) })) : null, it.date ? h('span', day(it.date)) : null]),
    stateLine,
    h('div.sg-acts', acts));
}

function moreMenu(it, c, anchor) {
  if (it.eigen) { ownMenu(it, c, anchor); return; }
  const file = (it.files || {}).video;
  menu(anchor, [
    { label: t('Watch'), icon: 'play', onClick: () => watch(it, c) },
    file ? { label: t('Show in folder'), icon: 'folder-open', onClick: () => reveal(file) }
      : { label: t('Download the video'), icon: 'download', disabled: !!(it.jobs || {}).video, onClick: () => download(it, c, 'video') },
    file ? { label: t('Find the facecam'), icon: 'scan-face', onClick: () => findFacecam(it) } : null,
    { label: t('Audio only (MP3)'), icon: 'music', onClick: () => download(it, c, 'audio') },
    it.at != null ? { label: t('Just the scream (MP3)'), icon: 'audio-lines', onClick: () => download(it, c, 'scream') } : null,
    { label: t('Open in the editor'), icon: 'scissors', onClick: () => edit(it) },
    '-',
    ...titleItems(it),
    '-',
    { label: t('Open in the browser'), icon: 'external-link', onClick: () => api('open_url', { url: it.url }) },
    { label: t('Copy link'), icon: 'link', onClick: () => copy(it.url) },
    '-',
    it.state === 'used' ? { label: t('Mark as not used'), icon: 'undo-2', onClick: () => setState(it, null) }
      : { label: t('Mark as used'), icon: 'circle-check', onClick: () => setState(it, 'used') },
    it.state === 'dismissed' ? { label: t('Show again'), icon: 'undo-2', onClick: () => setState(it, null) }
      : { label: t('Hide'), icon: 'x', onClick: () => setState(it, 'dismissed') },
  ], { right: true });
}

/** After Effects: mit Titel oder nur Watermark (z. B. wenn das Meme oben schon eigenen Text hat). */
function titleItems(it) {
  const set = async ohne => {
    try {
      const r = await api('meme_titel', { id: it.id, ohne });
      it.ohne_titel = r.ohne_titel;
      it.ohne_titel_wahl = r.ohne_titel_wahl;
      paint();
    } catch (e) { toast(e.message, 'error'); }
  };
  const auto = !it.ohne_titel_wahl;
  return [
    { label: t('Without title (only watermark)'), icon: 'type', checked: it.ohne_titel === true,
      hint: auto && it.ohne_titel === true ? t('the meme has its own text') : '', onClick: () => set(it.ohne_titel !== true) },
    auto ? null : { label: t('Decide automatically'), icon: 'wand-sparkles', hint: t('no title when the meme has its own text at the top'), onClick: () => set(null) },
  ].filter(Boolean);
}

/** Eigener Clown: nichts zu laden - Snipload baut das Video selbst (Szene + Clown + Nachbild). */
function ownMenu(it, c, anchor) {
  const file = (it.files || {}).video;
  menu(anchor, [
    { label: t('Watch'), icon: 'play', onClick: () => watch(it, c) },
    file ? { label: t('Show in folder'), icon: 'folder-open', onClick: () => reveal(file) }
      : { label: t('Build the clown video'), icon: 'wand-sparkles', disabled: !!V.render || it.clown_ok === false, onClick: () => buildClown(it) },
    { label: t('Original scene in the browser'), icon: 'external-link', onClick: () => api('open_url', { url: it.url }) },
    '-',
    ...titleItems(it),
    '-',
    it.state === 'used' ? { label: t('Mark as not used'), icon: 'undo-2', onClick: () => setState(it, null) }
      : { label: t('Mark as used'), icon: 'circle-check', onClick: () => setState(it, 'used') },
    it.state === 'dismissed' ? { label: t('Show again'), icon: 'undo-2', onClick: () => setState(it, null) }
      : { label: t('Hide'), icon: 'x', onClick: () => setState(it, 'dismissed') },
  ], { right: true });
}

function watchOwn(it, c) {
  const missing = it.clown_ok === false;
  const player = it.file_url
    ? h('div.mm-player', h('video', { src: it.file_url, controls: true, autoplay: true, playsInline: true, preload: 'auto' }))
    : h('div.mm-player.mm-empty', h('span.mm-ph', icon('wand-sparkles')),
      h('p', missing ? t('The clown parts are missing on this PC (settings folder, “clown”).') : t('Not built yet – Snipload puts the clown in when you make the video.')));
  const info = h('div.sg-info',
    h('div.vcard-meta', [h('span', t('Own clown')), it.at != null ? h('span.mm-at-text', t('Jumpscare at {time}', { time: secs(it.at) })) : null]),
    h('div.ff-small', t('The scene comes from another jumpscare video – Snipload puts the clown in itself.')),
    h('div.sg-links', h('a', { onclick: () => api('open_url', { url: it.url }) }, icon('external-link'), t('Original scene in the browser'))));
  const foot = [
    it.file_url ? Btn(t('Show in folder'), { kind: 'ghost', icon: 'folder-open', onclick: () => reveal(it.files.video) })
      : Btn(t('Build the clown video'), { kind: 'ghost', icon: 'wand-sparkles', disabled: !!V.render || missing, onclick: () => { m.close(); buildClown(it); } }),
    Btn(t('Make the video'), { kind: 'primary', icon: 'clapperboard', disabled: !!V.render || missing, onclick: () => { m.close(); makeVideo([it.id]); } }),
  ];
  const m = modal({ title: label(it, c), cls: 'sg-modal mm-modal mm-result', body: [player, info], foot });
}

/** Nur den eigenen Clown-Jumpscare bauen (ohne Facecam) - danach gleich anschauen. */
async function buildClown(it) {
  if (V.render) return;
  const handle = {};
  V.render = { ids: [it.id], progress: 0, label: t('Building in the clown …'), handle };
  paint();
  try {
    await runTask('meme_eigen', { id: it.id }, d => {
      if (!V.render) return;
      V.render.progress = d.progress || 0;
      if (d.label) V.render.label = d.label;
      paintProgress();
    }, handle);
    V.render = null;
    await load(true);
    if (S.page !== 'memes') paint();
    const f = findItem(it.id);
    if (f) watchOwn(f[0], f[1]);
  } catch (e) {
    V.render = null;
    paint();
    if (!e.cancelled) toast(e.message, 'error');
  }
}

async function download(it, c, kind, btn) {
  const run = async () => {
    try {
      const res = await api('meme_download', { id: it.id, kind });
      const jobs = res.jobs || [];
      for (const j of jobs) V.watching.add(j);
      if (jobs.length) it.jobs = Object.assign({}, it.jobs, { [kind]: jobs[0] });
      if (res.folder) { c.download_folder = res.folder; c.download_folder_exists = true; }
      const title = label(it, c);
      const text = kind === 'audio' ? t('Downloading the audio of “{title}”', { title })
        : kind === 'scream' ? t('Downloading the scream of “{title}”', { title }) : t('Downloading “{title}”', { title });
      toast(text, 'info', { action: { label: t('Show'), fn: () => go('exports') } });
      if (S.page === 'memes') paint();
    } catch (e) { toast(e.message, 'error'); }
  };
  if (btn) await busy(btn, run); else await run();
}

/** Geladenes Meme an die Facecams-Seite geben: sie schaut es an und schlaegt die passende Reaktion vor. */
function findFacecam(it) {
  const p = (it.files || {}).video;
  if (p) fire('meme_drop', { path: p });
}

function reveal(path) {
  api('reveal', { path }).catch(e => toast(e.message, 'error'));
}

function edit(it) {
  const a = it.at != null ? Math.max(0, it.at - 3) : 0;
  const b = it.at != null ? Math.min(it.duration || it.at + 3, it.at + 3) : 0;
  openVideo(it.url, b > a ? { a, b } : null);
}

function copy(text) {
  navigator.clipboard.writeText(text).then(() => toast(t('Link copied'), 'success')).catch(() => {});
}

async function setState(it, state) {
  try {
    await api('meme_state', { id: it.id, state });
    it.state = state;
    paint();
  } catch (e) { toast(e.message, 'error'); }
}

function watch(it, c) {
  if (it.eigen) { watchOwn(it, c); return; }
  const tiktok = /tiktok\.com\//.test(it.url);
  const yt = !tiktok && /youtube\.com\/(shorts\/|watch)|youtu\.be\//.test(it.url);
  const player = tiktok ? h('div.mm-player', h('iframe', {
    src: `https://www.tiktok.com/embed/v2/${encodeURIComponent(it.id)}`, allow: 'autoplay; encrypted-media; fullscreen; picture-in-picture',
    referrerPolicy: 'strict-origin-when-cross-origin', title: label(it, c),
  })) : yt ? h('div.mm-player', h('iframe', {
    src: `https://www.youtube-nocookie.com/embed/${encodeURIComponent(it.id)}?rel=0&playsinline=1`,
    allow: 'autoplay; encrypted-media; fullscreen; picture-in-picture', referrerPolicy: 'strict-origin-when-cross-origin',
    title: label(it, c),
  })) : null;
  const info = h('div.sg-info',
    h('div.vcard-meta', [it.author ? h('span', '@' + it.author) : c.creator ? h('span', c.creator) : null, it.views ? h('span', t('{n} views', { n: compact(it.views) })) : null,
      it.date ? h('span', day(it.date)) : null, it.at != null && it.art !== 'traurig' ? h('span.mm-at-text', c.kind === 'fake' ? t('Highlight at {time}', { time: secs(it.at) })
        : t('Jumpscare at {time}', { time: secs(it.at) })) : null]),
    h('div.sg-links',
      h('a', { onclick: () => api('open_url', { url: it.url }) }, icon('external-link'), t('Open in the browser')),
      h('a', { onclick: () => copy(it.url) }, icon('link'), t('Copy link')),
      h('a', { onclick: () => { m.close(); edit(it); } }, icon('scissors'), t('Open in the editor'))));
  const foot = [
    it.files && it.files.video ? Btn(t('Find the facecam'), { kind: 'ghost', icon: 'scan-face', onclick: () => { m.close(); findFacecam(it); } })
      : Btn(t('Download'), { kind: 'ghost', icon: 'download', disabled: !!(it.jobs || {}).video, onclick: e => download(it, c, 'video', e.currentTarget).then(() => m.close()) }),
    Btn(t('Make the video'), { kind: 'primary', icon: 'clapperboard', disabled: !!V.render, onclick: () => { m.close(); makeVideo([it.id]); } }),
  ];
  const m = modal({ title: label(it, c), cls: 'sg-modal mm-modal', body: [player, info], foot });
}

// ------------------------------------------------------------------ Fertiges Video
function findItem(id) {
  for (const c of V.cols) { const it = c.items.find(x => x.id === id); if (it) return [it, c]; }
  return null;
}

function toggleSel(it) {
  const i = V.sel.indexOf(it.id);
  if (i >= 0) V.sel.splice(i, 1); else V.sel.push(it.id);
  paint();
}

/** Ungefaehre Laenge: jedes Meme bis zum Jumpscare plus gut eine Sekunde Reaktion. */
function guessSeconds(ids) {
  return ids.reduce((sum, id) => {
    const f = findItem(id);
    if (!f) return sum;
    const [it, c] = f;
    // normale Clips laufen ganz (das Video endet mit dem Clip), Jumpscares kurz nach dem Knall
    if (c.kind === 'fake') return sum + (it.duration || (it.at != null ? it.at + 2.5 : 0));
    return sum + (it.at != null ? it.at + 1.4 : (it.duration || 0));
  }, 0);
}

function selBar() {
  if (!V.sel.length) return null;
  const ids = V.sel.filter(id => findItem(id));
  const mine = V.render && V.render.ids.length > 1;
  return h('div.mm-selbar',
    h('div.mm-selinfo',
      h('b', t('{n} selected', { n: ids.length })),
      h('span', ids.length > 1 ? t('One video, about {time}', { time: clock(guessSeconds(ids)) })
        : (findItem(ids[0]) && findItem(ids[0])[1].kind === 'fake') ? (findItem(ids[0])[0].art === 'traurig'
          ? t('Donut watches sadly the whole time – the clip runs to the end.') : t('Donut watches quietly and reacts right at the highlight.'))
        : t('Pick more memes for one video with several jumpscares'))),
    mine ? progressBox() : h('div.grow'),
    mine ? null : Btn(t('Clear'), { kind: 'ghost', sm: true, onclick: () => { V.sel = []; paint(); } }),
    mine ? null : Btn(ids.length > 1 ? t('Make one video') : t('Make the video'), { kind: 'primary', sm: true, icon: 'clapperboard', disabled: !!V.render || !ids.length, onclick: () => makeVideo(ids) }));
}

function progressBox() {
  const r = V.render;
  const pct = Math.round((r ? r.progress : 0) * 100);
  return h('div.mm-prog',
    h('div.mm-prog-bar', h('div.mm-prog-fill', { style: { width: pct + '%' } })),
    h('div.mm-prog-row', h('span.mm-prog-label', (r && r.label) || t('Cutting the video …')), h('span.mm-prog-pct', pct + ' %'),
      h('a', { onclick: () => r && r.handle.cancel && r.handle.cancel() }, t('Cancel'))));
}

function paintProgress() {
  if (!root || !V.render) return;
  const pct = Math.round(V.render.progress * 100);
  for (const el of root.querySelectorAll('.mm-prog-fill')) el.style.width = pct + '%';
  for (const el of root.querySelectorAll('.mm-prog-pct')) el.textContent = pct + ' %';
  for (const el of root.querySelectorAll('.mm-prog-label')) el.textContent = V.render.label || '';
}

function pickName() {
  const rs = (V.reacts && V.reacts.reactions) || [];
  const p = V.reacts && V.reacts.pick && rs.find(r => r.id === V.reacts.pick);
  return p ? p.name.replace(/^Jumpscare\s*-\s*/, '') : t('Alternating');
}

function aeButton() {
  if (!V.reacts || !V.reacts.ae) return null;
  const on = V.reacts.ae_auto !== false;
  return Btn(t('Straight into After Effects'), { sm: true, kind: 'ghost', icon: on ? 'circle-check' : 'square', class: 'mm-aeauto' + (on ? ' on' : ''),
    tip: t('If After Effects is open, every finished video goes straight into your template, gets a title and is rendered into your Videos folder.'),
    onclick: async () => {
      try { const r = await api('meme_ae_auto', { on: !on }); V.reacts.ae_auto = r.ae_auto; paint(); } catch (e) { toast(e.message, 'error'); }
    } });
}

function reactButton() {
  if (!V.reacts || !V.reacts.reactions.length) return null;
  return Btn(t('Reaction: {name}', { name: pickName() }), { sm: true, kind: 'ghost', icon: 'scan-face', after: 'chevron-down', class: 'mm-react',
    tip: t('Which facecam reaction the finished video uses'), onclick: e => reactMenu(e.currentTarget) });
}

function reactMenu(anchor) {
  const rs = V.reacts.reactions;
  const set = async id => {
    try { const r = await api('jumpscare_pick', { id }); V.reacts.pick = r.pick; paint(); } catch (e) { toast(e.message, 'error'); }
  };
  menu(anchor, [
    { label: t('Alternate automatically'), icon: 'repeat', checked: !V.reacts.pick, hint: t('a different one each time'), onClick: () => set(null) },
    '-',
    { heading: t('Always this one') },
    ...rs.map(r => ({ label: r.name.replace(/^Jumpscare\s*-\s*/, ''), icon: 'scan-face', checked: V.reacts.pick === r.id,
      hint: t('{time} lead-in', { time: clock(r.lead) }), onClick: () => set(r.id) })),
  ], { right: true });
}

function noReactions() {
  const folder = V.reacts && V.reacts.folder;
  modal({ title: t('No jumpscare reaction yet'), body: [
    h('p', t('For the finished video Snipload needs facecam clips where he gets scared – in your facecam collection, folder “Schreck”.')),
    folder ? h('p.sg-where', folder) : null,
  ], foot: [Btn(t('Open the facecams'), { kind: 'primary', icon: 'scan-face', onclick: () => go('facecams') })] });
}

async function makeVideo(ids) {
  if (V.render || !ids.length) return;
  const first = findItem(ids[0]);
  const isFake = !!(first && first[1].kind === 'fake');
  if (isFake && V.reacts && V.reacts.fake && !V.reacts.fake.length) { toast(t('Your facecam collection has no reactions with a lead-in yet (folder Fake-Reactions).'), 'error'); return; }
  if (!isFake && V.reacts && !V.reacts.reactions.length) { noReactions(); return; }
  const handle = {};
  V.render = { ids: ids.slice(), progress: 0, label: t('Starting …'), handle };
  paint();
  try {
    const res = await runTask('meme_render', { ids, ae: V.reacts && V.reacts.ae ? V.reacts.ae_auto !== false : false }, d => {
      if (!V.render) return;
      V.render.progress = d.progress || 0;
      if (d.label) V.render.label = d.label;
      paintProgress();
    }, handle);
    V.render = null;
    if (ids.length > 1 || V.sel.includes(ids[0])) V.sel = V.sel.filter(id => !ids.includes(id));
    await load(true);
    if (S.page !== 'memes') paint();
    showResult(res);
  } catch (e) {
    V.render = null;
    paint();
    if (!e.cancelled) toast(e.message, 'error');
  }
}

function showResult(res) {
  const done = res.ae_done || null;          // schon in After Effects fertig gemacht (Automatik)
  const video = h('video', { src: done ? done.url : res.url, controls: true, autoplay: true, playsInline: true, preload: 'auto' });
  const parts = res.parts || [];
  const list = parts.length > 1
    ? h('ol.mm-parts', parts.map(p => h('li', h('b', p.label), h('span', p.reaction.replace(/^Jumpscare\s*-\s*/, '')))))
    : parts.length ? h('div.mm-parts-one', t('Reaction: {name}', { name: parts[0].reaction.replace(/^Jumpscare\s*-\s*/, '') })) : null;
  const ae = (V.editors || []).find(e => e.kind === 'aftereffects');
  const pr = (V.editors || []).find(e => e.kind === 'premiere');
  const send = ed => api('send_to_editor', { editor: ed.id, files: [res.file] }).catch(e => toast(e.message, 'error'));
  const titles = res.titles || [];
  const canFinish = !!((res.ae || ae) && titles.length);
  let cur = done ? done.file : res.file;   // was "Im Ordner zeigen" markiert (nach After Effects: der fertige Short)
  let m = null;
  let finishRow = null, finishBtn = null, openBtn = null, finish = null;
  if (canFinish) {
    let idx = 0;
    let noTitle = done ? !!done.no_title : !!res.no_title;      // nur das Watermark, kein Titel
    const noTitle0 = !!res.no_title;                             // was Snipload selbst gewaehlt hat
    const dl = h('datalist#mm-title-list', titles.map(x => h('option', { value: x })));
    const titleIn = h('input.field.mm-title', { value: done && done.title ? done.title : titles[0], spellcheck: false, maxLength: 80, list: 'mm-title-list',
      'aria-label': t('Title'), onkeydown: e => { if (e.key === 'Enter' && finish) finish(); } });
    const status = h('div.mm-ae-status' + (done ? '.ok' : res.ae_error ? '.err' : ''),
      done ? t('Done in After Effects: {name}', { name: done.name }) : res.ae_error ? res.ae_error : '');
    const next = Btn('', { icon: 'refresh-cw', kind: 'ghost', sm: true, tip: t('Other title'),
      onclick: () => { idx = (idx + 1) % titles.length; titleIn.value = titles[idx]; } });
    const hint = h('div.mm-ae-hint');
    const noBtn = Btn(t('Without title'), { sm: true, kind: 'ghost', class: 'mm-notitle-btn', tip: t('No title in After Effects – only your watermark (for memes that have their own text at the top).'),
      onclick: () => { noTitle = !noTitle; sync(); } });
    const sync = () => {
      titleIn.disabled = noTitle;
      next.classList.toggle('disabled', noTitle);
      noBtn.classList.toggle('on', noTitle);
      const ic = noBtn.querySelector('svg, i');
      if (ic) ic.replaceWith(icon(noTitle ? 'circle-check' : 'square'));
      else noBtn.prepend(icon(noTitle ? 'circle-check' : 'square'));
      titleIn.placeholder = noTitle ? t('Only your watermark') : '';
      if (noTitle) { titleIn.dataset.keep = titleIn.value; titleIn.value = ''; }
      else if (!titleIn.value) titleIn.value = titleIn.dataset.keep || titles[idx];
      hint.textContent = noTitle
        ? (res.no_title_auto && !done ? t('No title – the meme has its own text at the top, so only your watermark goes on.') : t('No title – only your watermark goes on.'))
        : done ? t('Other title? Change it and render again.')
          : t('Both use your After Effects template with title and watermark – “Finish” renders it right away.');
    };
    finishRow = h('div.mm-ae',
      h('div.mm-ae-row', h('label.mm-ae-label', t('Title')), titleIn, next, dl, noBtn),
      hint,
      status);
    sync();
    const run = async (render) => {
      const title = noTitle ? '' : titleIn.value.trim();
      if (!title && !noTitle) { toast(t('Enter a title first.'), 'error'); titleIn.focus(); return; }
      if (finishBtn.classList.contains('disabled')) return;
      for (const b of [finishBtn, openBtn, noBtn]) b.classList.add('disabled');
      titleIn.disabled = true;
      status.classList.remove('ok', 'err');
      status.textContent = t('Sending to After Effects …');
      try {
        // selbst umgestellt: fuer diese Memes gilt das auch beim naechsten Mal
        const r = await runTask('meme_ae', { file: res.file, title, render, no_title: noTitle, name: res.plain_name || null,
          ids: noTitle !== noTitle0 ? (res.ids || null) : null, band: res.band || null },
          d => { if (d.label) status.textContent = d.label; });
        status.classList.add('ok');
        if (r.opened) {
          status.textContent = t('Opened in After Effects: {name}', { name: r.comp });
          toast(t('Opened in After Effects: {name}', { name: r.comp }), 'success');
          return;
        }
        cur = r.file;
        status.textContent = t('Done in After Effects: {name}', { name: r.name });
        video.src = r.url;
        video.play().catch(() => {});
        if (m && !m.closed) { const ti = m.el.querySelector('.modal-title'); if (ti) ti.textContent = t('Your short is ready'); }
        toast(t('Done in After Effects: {name}', { name: r.name }), 'success');
      } catch (e) {
        status.textContent = '';
        if (!e.cancelled) toast(e.message, 'error');
      } finally {
        for (const b of [finishBtn, openBtn, noBtn]) b.classList.remove('disabled');
        titleIn.disabled = noTitle;
      }
    };
    finish = () => run(true);
    finishBtn = Btn(done ? t('Render again') : t('Finish in After Effects'), { kind: done ? 'ghost' : 'primary', icon: 'send', tip: t('Puts the video into your template, sets the title and renders it.'), onclick: () => run(true) });
    openBtn = Btn(t('Open in After Effects'), { kind: 'ghost', icon: 'external-link', tip: t('Puts the video into your template with this title and opens it – you render yourself.'), onclick: () => run(false) });
  }
  m = modal({ title: done ? t('Your short is ready') : t('Your video is ready'), cls: 'sg-modal mm-modal mm-result', body: [
    h('div.mm-player', video),
    h('div.sg-info',
      h('div.vcard-meta', [h('span', done ? done.name : res.name), h('span', clock(res.duration)),
        canFinish ? null : h('span', t('no text – add title and watermark yourself'))]),
      list,
      parts.some(p => (p.skip || 0) > 0.05) ? h('div.mm-parts-one', t('The meme starts {n} s later – no facecam can watch that long without looping.', { n: Math.round(Math.max(...parts.map(p => p.skip || 0))) })) : null),
    finishRow,
  ], foot: [
    Btn(t('Show in folder'), { kind: 'ghost', icon: 'folder-open', onclick: () => reveal(cur) }),
    Btn(t('Copy file'), { kind: 'ghost', icon: 'copy', tip: t('Then paste it into your editing program with Ctrl+V'), onclick: () => api('copy_file', { path: cur }).then(ok => toast(ok ? t('File copied – paste it with Ctrl+V.') : t('Couldn’t copy the file.'), ok ? 'success' : 'error')).catch(e => toast(e.message, 'error')) }),
    canFinish ? openBtn : null,
    canFinish ? finishBtn
      : ae ? Btn(t('Open in After Effects'), { kind: 'primary', icon: 'send', onclick: () => { send(ae); m.close(); } })
        : pr ? Btn(t('Send to Premiere'), { kind: 'primary', icon: 'send', onclick: () => { send(pr); m.close(); } })
          : Btn(t('Play'), { kind: 'primary', icon: 'play', onclick: () => api('open_file', { path: res.file }).catch(e => toast(e.message, 'error')) }),
  ] });
  return m;
}

// ------------------------------------------------------------------ Vorschaubilder: nur fuer sichtbare Karten, je 2 gleichzeitig
function watchThumbs() {
  if (seen) seen.disconnect();
  seen = new IntersectionObserver(entries => {
    for (const e of entries) {
      if (!e.isIntersecting) continue;
      seen.unobserve(e.target);
      const id = e.target.dataset.meme;
      if (id && !V.thumbs.has(id) && !V.tried.has(id)) { V.tried.add(id); V.queue.push(id); }
    }
    pump();
  }, { rootMargin: '300px' });
  for (const el of root.querySelectorAll('[data-meme]')) if (!V.thumbs.has(el.dataset.meme)) seen.observe(el);
}

function pump() {
  while (V.active < 2 && V.queue.length) {
    const id = V.queue.shift();
    V.active++;
    api('meme_thumb', { id }).then(res => {
      if (!res || !res.url) return;
      V.thumbs.set(id, res.url);
      for (const el of root.querySelectorAll(`[data-meme="${CSS.escape(id)}"]`)) {
        const ph = el.querySelector('.mm-ph');
        if (ph) ph.replaceWith(img(res.url));
      }
    }).catch(() => { /* kein Bild – Platzhalter bleibt */ }).finally(() => { V.active--; pump(); });
  }
}
