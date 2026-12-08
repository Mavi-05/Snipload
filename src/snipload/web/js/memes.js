// Snipload – Memes: fertige Meme-Vorlagen fuer Shorts (z. B. alle Clown-Jumpscares von @itsevantan).
// Ansehen, als Video oder nur den Ton laden und danach direkt die passende Facecam finden.
import { S, api, on, t, h, icon, img, clear, go, definePage, toast, modal, menu, Btn, Seg, busy, Empty, compact, clock, fire } from './core.js';
import { openVideo } from './editor.js';

const V = { cols: [], coll: null, tab: 'all', sort: 'views', loaded: false, req: 0, thumbs: new Map(), tried: new Set(), queue: [], active: 0, watching: new Set() };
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
    downloaded: c.items.filter(it => it.state !== 'dismissed' && hasFile(it)),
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
    Seg([['views', t('Most popular')], ['date', t('Newest')]], V.sort, v => { V.sort = v; paint(); }));
  const dest = c.download_folder ? h('div.sg-dest', icon('folder'), h('span', t('Memes are saved to {folder}', { folder: c.download_folder })),
    c.download_folder_exists ? h('a', { onclick: () => api('open_file', { path: c.download_folder }).catch(e => toast(e.message, 'error')) }, t('Open the folder')) : null) : null;
  const content = list.length ? h('div.sg-grid', list.map(it => card(it, c))) : Empty(t('Nothing here yet'), null);
  clear(root, h('div.wide', head(), bar, dest, tabs, content));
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
  if (it.at != null) th.append(h('span.tag.tl.mm-at', icon('zap'), t('Jumpscare at {time}', { time: secs(it.at) })));
  const loading = busyKinds(it).length > 0;
  const stateLine = loading ? h('div.sg-state.mm-busy', icon('download'), t('Downloading …'))
    : it.state === 'used' ? h('div.sg-state.ok', icon('circle-check'), t('Used'))
      : it.state === 'dismissed' ? h('div.sg-state', icon('x'), t('Hidden'))
        : hasFile(it) ? h('div.sg-state.ok', icon('circle-check'), t('Downloaded')) : null;
  const more = Btn('', { sm: true, kind: 'ghost', icon: 'ellipsis', tip: t('More'), onclick: e => moreMenu(it, c, e.currentTarget) });
  const watchBtn = Btn('', { sm: true, kind: 'ghost', icon: 'play', tip: t('Watch'), onclick: () => watch(it, c) });
  const acts = it.files && it.files.video ? [
    Btn(t('Find the facecam'), { sm: true, kind: 'primary', icon: 'scan-face', onclick: () => findFacecam(it) }),
    Btn('', { sm: true, kind: 'ghost', icon: 'folder-open', tip: t('Show in folder'), onclick: () => reveal(it.files.video) }),
    more,
  ] : [
    Btn(t('Download'), { sm: true, kind: 'primary', icon: 'download', disabled: !!(it.jobs || {}).video, onclick: e => download(it, c, 'video', e.currentTarget) }),
    watchBtn, more,
  ];
  return h('article.sg-card' + (it.state ? '.gone' : ''), { data: { id: it.id } },
    th,
    h('div.sg-title', label(it, c)),
    h('div.vcard-meta', [it.views ? h('span', t('{n} views', { n: compact(it.views) })) : null, it.date ? h('span', day(it.date)) : null]),
    stateLine,
    h('div.sg-acts', acts));
}

function moreMenu(it, c, anchor) {
  menu(anchor, [
    { label: t('Audio only (MP3)'), icon: 'music', onClick: () => download(it, c, 'audio') },
    it.at != null ? { label: t('Just the scream (MP3)'), icon: 'audio-lines', onClick: () => download(it, c, 'scream') } : null,
    { label: t('Open in the editor'), icon: 'scissors', onClick: () => edit(it) },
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
  const tiktok = /tiktok\.com\//.test(it.url);
  const player = tiktok ? h('div.mm-player', h('iframe', {
    src: `https://www.tiktok.com/embed/v2/${encodeURIComponent(it.id)}`, allow: 'autoplay; encrypted-media; fullscreen; picture-in-picture',
    referrerPolicy: 'strict-origin-when-cross-origin', title: label(it, c),
  })) : null;
  const info = h('div.sg-info',
    h('div.vcard-meta', [c.creator ? h('span', c.creator) : null, it.views ? h('span', t('{n} views', { n: compact(it.views) })) : null,
      it.date ? h('span', day(it.date)) : null, it.at != null ? h('span.mm-at-text', t('Jumpscare at {time}', { time: secs(it.at) })) : null]),
    h('div.sg-links',
      h('a', { onclick: () => api('open_url', { url: it.url }) }, icon('external-link'), t('Open in the browser')),
      h('a', { onclick: () => copy(it.url) }, icon('link'), t('Copy link')),
      h('a', { onclick: () => { m.close(); edit(it); } }, icon('scissors'), t('Open in the editor'))));
  const foot = it.files && it.files.video ? [
    Btn(t('Show in folder'), { kind: 'ghost', icon: 'folder-open', onclick: () => reveal(it.files.video) }),
    Btn(t('Find the facecam'), { kind: 'primary', icon: 'scan-face', onclick: () => { m.close(); findFacecam(it); } }),
  ] : [
    Btn(t('Audio only (MP3)'), { kind: 'ghost', icon: 'music', onclick: e => download(it, c, 'audio', e.currentTarget) }),
    Btn(t('Download'), { kind: 'primary', icon: 'download', disabled: !!(it.jobs || {}).video, onclick: e => download(it, c, 'video', e.currentTarget).then(() => m.close()) }),
  ];
  const m = modal({ title: label(it, c), cls: 'sg-modal mm-modal', body: [player, info], foot });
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
